import ast
import copy
from dataclasses import replace
from datetime import datetime, timezone
import itertools
import json
import math
from pathlib import Path
import random
import sys
import tempfile
import unittest
import threading
import time
from http.server import ThreadingHTTPServer
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from planner import Slot, flow, optimise, ev_advice, advise, peak_reserve
from sources import (IDS, HISTORY_IDS, RawClient, make_slots, inventory, fuse_ev,
                     build_profile, bootstrap, price_rows, clean_channel)
from app import Shadow, public_result, read_json, handler

POLICY=json.loads((ROOT/'policy.json').read_text())
NOW=datetime(2026,11,13,12,tzinfo=timezone.utc).timestamp()


def iso(t):return datetime.fromtimestamp(t,timezone.utc).isoformat()


def raw_states():
    def state(value,attrs=None):return dict(state=str(value),attributes=attrs or {},last_updated=iso(NOW),last_reported=iso(NOW))
    states={name:state(0) for name in IDS}
    for key,price in [('buy',.15),('sell',.1)]:
        states[key]=state(price,dict(unit_of_measurement='$/kWh',start_time=iso(NOW+1),end_time=iso(NOW+300),duration=5))
    for key,price in [('buys',.15),('sells',.1)]:
        rows=[dict(start_time=iso(NOW+301),end_time=iso(NOW+1800),duration=25,per_kwh=price)]
        rows += [dict(start_time=iso(NOW+i*1800+1),end_time=iso(NOW+(i+1)*1800),duration=30,per_kwh=price) for i in range(1,48)]
        states[key]=state(price,dict(unit_of_measurement='$/kWh',forecasts=rows))
    for key,offset in [('solar_today',0),('solar_tomorrow',48)]:
        states[key]=state(0,dict(dataCorrect=True,detailedForecast=[
            dict(period_start=iso(NOW+i*1800),pv_estimate=2,pv_estimate10=1) for i in range(offset,offset+48)]))
    states['soc']=state(70);states['floor']=state(5);states['ceiling']=state(100)
    states['load']=state(1,{'unit_of_measurement':'kW'});states['ev_power']=state(0,{'unit_of_measurement':'kW'})
    states['fleet_soc']=state(94);states['tm_soc']=state(94)
    states['fleet_plug']=state('off');states['tm_plug']=state('off');states['tm_health']=state('on')
    states['home']=state('home');states['ev_limit']=state(0,dict(max=16))
    return states


class Physics(unittest.TestCase):
    def assert_physical(self,plan,slots,p):
        previous=plan['initial_kwh']
        for s,r in zip(slots,plan['schedule']):
            self.assertAlmostEqual(previous+r['delta_kwh'],r['energy_kwh'])
            # At/above the floor it holds; below it, no discharge (recovery).
            lowest=plan['floor_kwh'] if previous>=plan['floor_kwh']-1e-8 else previous
            self.assertGreaterEqual(r['energy_kwh']+1e-8,lowest)
            self.assertLessEqual(r['energy_kwh'],plan['ceiling_kwh']+1e-8)
            self.assertAlmostEqual(r['solar_used_kwh']+r['import_kwh']-r['export_kwh']-r['battery_ac_kwh'],r['demand_kwh'])
            self.assertEqual(min(r['import_kwh'],r['export_kwh']),0)
            self.assertLessEqual(r['import_kwh'],p['import_kw']*s.hours+1e-7)
            self.assertLessEqual(r['export_kwh'],p['export_kw']*s.hours+1e-7)
            self.assertLessEqual(r['solar_used_kwh']-r['battery_ac_kwh'],p['inverter_kw']*s.hours+1e-7)
            self.assertLessEqual(r['battery_ac_kwh'],p['charge_kw']*s.hours+1e-7)
            self.assertGreaterEqual(r['battery_ac_kwh'],-p['discharge_kw']*s.hours-1e-7)
            previous=r['energy_kwh']
        self.assertAlmostEqual(previous,plan['baseline_schedule'][-1]['energy_kwh'])
        self.assertAlmostEqual(plan['ev_service_kwh'],sum(s.ev_kw*s.hours for s in slots))
        self.assertGreaterEqual(plan['conditional_benefit_aud'],-1e-7)

    def test_randomised_conservation_and_baseline_inclusion(self):
        rng=random.Random(459)
        for _ in range(30):
            slots=[Slot(i*1800,(i+1)*1800,rng.uniform(-.2,.8),rng.uniform(-.1,.7),rng.uniform(0,18),rng.uniform(.2,4),rng.uniform(0,2)) for i in range(6)]
            p=dict(POLICY,capacity_kwh=5,energy_step_kwh=.5)
            plan=optimise(slots,3,.5,5,p)
            self.assert_physical(plan,slots,p)

    def test_wear_cost_trims_marginal_cycling(self):
        # A 1c spread is worth cycling with no wear cost, but not at 2c/kWh.
        p=dict(POLICY,capacity_kwh=2,round_trip_efficiency=1,energy_step_kwh=.5)
        slots=[Slot(0,1800,.10,.09,0,0),Slot(1800,3600,.12,.11,0,0)]
        free=optimise(slots,1,0,2,dict(p,wear_cost_per_kwh=0))
        worn=optimise(slots,1,0,2,dict(p,wear_cost_per_kwh=.02))
        moved=lambda plan:sum(abs(x['battery_ac_kwh']) for x in plan['schedule'])
        self.assertLess(moved(worn),moved(free))
        self.assertGreaterEqual(worn['wear_cost_aud'],0)

    def test_brute_force_optimal_cost(self):
        p=dict(POLICY,capacity_kwh=2,round_trip_efficiency=1,energy_step_kwh=.5,wear_cost_per_kwh=0)
        slots=[Slot(0,1800,-.1,.05,0,1),Slot(1800,3600,.5,.4,0,1),Slot(3600,5400,.2,.1,0,0)]
        plan=optimise(slots,1,0,2,p)
        target=plan['terminal_kwh'];best=math.inf
        for trajectory in itertools.product([0,.5,1,1.5,2],repeat=2):
            energies=[1,*trajectory,target];cost=0
            for i,s in enumerate(slots):
                f=flow(s,energies[i+1]-energies[i],p)
                if f is None:break
                cost+=f['cost']
            else:best=min(best,cost)
        self.assertAlmostEqual(plan['optimised_cost_aud'],best)
        self.assert_physical(plan,slots,p)

    def test_negative_export_curtailed_not_charged_as_credit(self):
        s=Slot(0,1800,.2,-.1,10,1)
        f=flow(s,0,POLICY)
        self.assertEqual(f['export_kwh'],0)
        self.assertGreater(f['curtailed_kwh'],0)

    def test_negative_import_may_prefer_curtailment(self):
        s=Slot(0,1800,-.1,-.05,10,1)
        f=flow(s,1,POLICY)
        self.assertEqual(f['solar_used_kwh'],0)
        self.assertLess(f['cost'],0)

    def test_nan_and_impossible_reserve_rejected(self):
        for initial in [math.nan,-1,50]:
            with self.assertRaises(ValueError):optimise([Slot(0,1800,.1,.1,0,1)],initial,4,40,POLICY)

    def test_below_reserve_start_plans_recovery_without_discharge(self):
        p=dict(POLICY,capacity_kwh=5,energy_step_kwh=.25)
        # Dear evening export that would reward discharging, then morning PV.
        slots=[Slot(0,1800,.4,.35,0,1),Slot(1800,3600,.3,.25,0,1),
               Slot(3600,5400,.05,.02,6,.5),Slot(5400,7200,.05,.02,6,.5)]
        plan=optimise(slots,.2,.5,5,p)
        self.assert_physical(plan,slots,p)
        self.assertTrue(plan['start_below_reserve'])
        energies=[.2]+[r['energy_kwh'] for r in plan['schedule']]
        for a,b in zip(energies,energies[1:]):
            if a<.5-1e-8:self.assertGreaterEqual(b,a-1e-8)  # never discharge below floor
            else:self.assertGreaterEqual(b,.5-1e-8)          # never fall back under it
        self.assertIsNotNone(plan['reserve_recovered_ts'])
        for r in plan['baseline_schedule']:
            self.assertGreaterEqual(r['battery_ac_kwh'],-1e-9) if r['energy_kwh']<.5-1e-8 else None
        rng=random.Random(4590)
        for _ in range(30):
            rs=[Slot(i*1800,(i+1)*1800,rng.uniform(-.2,.8),rng.uniform(-.1,.7),rng.uniform(0,18),rng.uniform(.2,4),rng.uniform(0,2)) for i in range(6)]
            self.assert_physical(optimise(rs,rng.uniform(0,.5),.5,5,p),rs,p)

    def test_below_reserve_brute_force_optimal(self):
        p=dict(POLICY,capacity_kwh=2,round_trip_efficiency=1,energy_step_kwh=.5)
        slots=[Slot(0,1800,.3,.6,0,1),Slot(1800,3600,-.1,.05,4,0),Slot(3600,5400,.5,.4,0,1)]
        plan=optimise(slots,0,1,2,p)
        target=plan['terminal_kwh'];best=math.inf
        for trajectory in itertools.product([0,.5,1,1.5,2],repeat=2):
            energies=[0,*trajectory,target];cost=0
            for i,s in enumerate(slots):
                lowest=1 if energies[i]>=1 else energies[i]
                f=flow(s,energies[i+1]-energies[i],p)
                if f is None or energies[i+1]<lowest:break
                cost+=f['cost']
            else:best=min(best,cost)
        self.assertAlmostEqual(plan['optimised_cost_aud'],best)
        self.assert_physical(plan,slots,p)

    def test_at_or_above_reserve_plan_unchanged_by_recovery_rule(self):
        p=dict(POLICY,capacity_kwh=5,energy_step_kwh=.5)
        slots=[Slot(0,1800,.01,0,0,1),Slot(1800,3600,.6,.5,0,1),Slot(3600,5400,.3,.1,0,1)]
        for initial in (.5,3):
            plan=optimise(slots,initial,.5,5,p)
            self.assertFalse(plan['start_below_reserve'])
            self.assertIsNone(plan['reserve_recovered_ts'])
            self.assertEqual(plan['state_count'],len(set([.5+i*.5 for i in range(10)]+[.5,5,initial,plan['terminal_kwh']]+[r['energy_kwh'] for r in plan['baseline_schedule']])))

    def test_advice_stable_as_first_slot_shrinks_to_boundary(self):
        # Live 0.1.4 flapped Force <-> Self Use every few minutes: the first
        # slot ends at the next price boundary, and in its last minute the plan
        # was indifferent between acting now and a moment later.
        def run(left, now_price, peak_buy, peak_sell, solar):
            slots=[Slot(0,left,now_price,now_price*.6,solar,3.4)]
            t=left
            for b,s in [(now_price,now_price*.6)]*6+[(.2,.1)]*12+[(peak_buy,peak_sell)]*24+[(.22,.14)]*24:
                slots.append(Slot(t,t+300,b,s,0,3.0));t+=300
            return optimise(slots,8.1,4.03,40.32,POLICY)
        for left in (290,240,180,120,90,60,30,5):
            plan=run(left,.125,.42,.29,4.0)
            self.assertEqual(plan['advisory_mode'],'Force Charge',left)
            self.assertGreater(plan['advisory_battery_kw'],1,left)
        # Discharge side: evening peak now, cheap later.
        for left in (290,120,60,30,5):
            slots=[Slot(0,left,.45,.32,0,1.0)]
            t=left
            for b,s in [(.45,.32)]*6+[(.2,.05)]*36:
                slots.append(Slot(t,t+300,b,s,0,1.0));t+=300
            plan=optimise(slots,36,4.03,40.32,POLICY)
            self.assertEqual(plan['advisory_mode'],'Force Discharge',left)

    def test_advise_ignores_solar_trickle_with_import_in_another_slot(self):
        # Recorded live plan, 7 Dec 16:43:12 (first three rows). 0.1.5 summed the
        # window, saw battery charging (+0.014 kWh, from PV) and import (0.043
        # kWh, in later slots with the battery idle) and advised Force Charge.
        rows=[dict(start=0.0,end=107.08,import_kwh=0.0,export_kwh=0.0,battery_ac_kwh=0.0141),
              dict(start=107.08,end=407.08,import_kwh=0.04258,export_kwh=0.0,battery_ac_kwh=0.0),
              dict(start=407.08,end=707.08,import_kwh=0.04258,export_kwh=0.0,battery_ac_kwh=0.0)]
        slots=[Slot(r['start'],r['end'],.284,.12,0,0) for r in rows]
        self.assertEqual(advise(rows,slots,POLICY)[0],'Self Use')

    def test_advise_waits_for_cheaper_charging_later_in_window(self):
        # Plan idles now at 40c and grid-charges at full rate from 5 min at 10c.
        rows=[dict(start=0.,end=300.,import_kwh=0.,export_kwh=0.,battery_ac_kwh=0.)]+\
             [dict(start=300.*i,end=300.*(i+1),import_kwh=.9,export_kwh=0.,battery_ac_kwh=.8) for i in (1,2)]
        late=[Slot(0,300,.40,.10,0,0),Slot(300,600,.10,.05,0,0),Slot(600,900,.10,.05,0,0)]
        self.assertEqual(advise(rows,late,POLICY)[0],'Self Use')
        # Same price now: 0.8 kWh in the window is under advice_min_kwh (0.1.7),
        # so this waits for the next cycle, when the charging is under way.
        same=[Slot(0,300,.10,.05,0,0)]+late[1:]
        self.assertEqual(advise(rows,same,POLICY)[0],'Self Use')
        self.assertEqual(advise(rows[1:],same[1:],POLICY)[0],'Force Charge')

    def test_advise_ignores_one_energy_step_of_export(self):
        # Replayed live plan, 9 Dec 17:33 AEST (0.1.6): one 0.25 kWh step exported in
        # the 92 s left of the slot (7.7 kW), then 2.1 kW to the house. Over
        # 600 s that is 0.91 kW of grid discharge, and 1.5 kW a minute earlier,
        # so 0.1.6 flipped Force Discharge <-> Self Use every 1-3 minutes.
        def rows(first_s):
            out=[dict(start=0.,end=first_s,import_kwh=0.,export_kwh=.22,battery_ac_kwh=-.25)]
            t=first_s
            for _ in range(3):
                out.append(dict(start=t,end=t+300,import_kwh=0.,export_kwh=0.,battery_ac_kwh=-.175));t+=300
            return out
        for first_s in (212.,152.,92.):
            r=rows(first_s)
            slots=[Slot(x['start'],x['end'],.38,.246,0,2.1) for x in r]
            self.assertEqual(advise(r,slots,POLICY)[0],'Self Use',first_s)

    def test_advise_holds_force_but_leaves_on_price_spike(self):
        # Charging at 6c now; plan pauses this window, charges again in 30 min.
        def plan(buy_now):
            r=[dict(start=300.*i,end=300.*(i+1),import_kwh=0.,export_kwh=0.,battery_ac_kwh=0.) for i in range(6)]
            r+=[dict(start=300.*i,end=300.*(i+1),import_kwh=.8,export_kwh=0.,battery_ac_kwh=.75) for i in range(6,12)]
            s=[Slot(x['start'],x['end'],buy_now if i<6 else .06,.03,0,0) for i,x in enumerate(r)]
            return r,s
        r,s=plan(.07)
        self.assertEqual(advise(r,s,POLICY)[0],'Self Use')
        # Already in Force Charge: the hour-long hold window keeps it.
        self.assertEqual(advise(r,s,POLICY,('Force Charge',-600.))[0],'Force Charge')
        # Price jumps to 30c now: leave at once, even inside the minimum hold.
        r,s=plan(.30)
        self.assertEqual(advise(r,s,POLICY,('Force Charge',-60.))[0],'Self Use')
        # Entering a Force mode is never delayed by a recent change.
        r=[dict(start=300.*i,end=300.*(i+1),import_kwh=.9,export_kwh=0.,battery_ac_kwh=.8) for i in range(3)]
        s=[Slot(x['start'],x['end'],.05,.02,0,0) for x in r]
        self.assertEqual(advise(r,s,POLICY,('Self Use',-10.))[0],'Force Charge')

    def test_force_charge_advice_requires_grid_import(self):
        p=dict(POLICY,capacity_kwh=5,energy_step_kwh=.5)
        # Surplus PV charges the battery with no grid import: ordinary Self Use.
        solar=optimise([Slot(0,1800,.3,.05,5,1),Slot(1800,3600,.5,.05,0,2)],2,.5,5,p)
        first=solar['schedule'][0]
        self.assertGreater(first['battery_ac_kwh'],.001);self.assertAlmostEqual(first['import_kwh'],0)
        self.assertEqual(solar['advisory_mode'],'Self Use')
        # Near-free import ahead of a dear export interval: a real grid charge.
        grid=optimise([Slot(0,1800,.01,0,0,1),Slot(1800,3600,.6,.5,0,1),Slot(3600,5400,.3,.1,0,1)],3,.5,5,p)
        first=grid['schedule'][0]
        self.assertGreater(first['battery_ac_kwh'],.001);self.assertGreater(first['import_kwh'],.001)
        self.assertEqual(grid['advisory_mode'],'Force Charge')

    def test_hard_power_cap_infeasible(self):
        self.assertIsNone(flow(Slot(0,300,.1,.1,0,30),0,POLICY))


class Sources(unittest.TestCase):
    def test_raw_only_fixture_and_solar_power_units(self):
        s=raw_states();slots=make_slots(s,bootstrap(NOW),NOW,dict(POLICY,solar_scale=1.0))
        self.assertAlmostEqual(sum(x.solar_kw*x.hours for x in slots),48)
        scaled=make_slots(s,bootstrap(NOW),NOW,dict(POLICY,solar_scale=.75))
        self.assertAlmostEqual(sum(x.solar_kw*x.hours for x in scaled),36)
        self.assertEqual(len(slots),49)
        self.assertEqual(inventory(s,NOW,POLICY)[1],4.032)
        self.assertTrue(fuse_ev(s,NOW,POLICY)['known'])

    def test_inventory_at_and_below_reserve_is_planned_not_refused(self):
        # 23 Nov 2026: SoC 9-10% overnight made every cycle invalid for ~90 min.
        for soc,expected in [(10,.09*40.32),(9,.08*40.32),(0.5,0.)]:
            s=raw_states();s['soc']['state']=str(soc)
            e,f,c=inventory(s,NOW,POLICY)
            self.assertAlmostEqual(e,expected);self.assertAlmostEqual(f,4.032)
            plan=optimise(make_slots(s,bootstrap(NOW),NOW,POLICY),e,f,c,POLICY)
            self.assertTrue(plan['start_below_reserve'])
        s=raw_states();s['ceiling']['state']='5'
        with self.assertRaises(ValueError):inventory(s,NOW,POLICY)

    def test_gap_overlap_and_duration_refused(self):
        for mutation in ('gap','overlap','duration','unit','nan','stale','coverage'):
            with self.subTest(mutation=mutation):
                s=raw_states()
                if mutation=='gap':s['buys']['attributes']['forecasts'].pop(2)
                if mutation=='overlap':s['buys']['attributes']['forecasts'].append(dict(s['buys']['attributes']['forecasts'][2],per_kwh=.99))
                if mutation=='duration':s['buy']['attributes']['start_time']=iso(NOW+10)
                if mutation=='unit':s['buy']['attributes']['unit_of_measurement']='c/kWh'
                if mutation=='nan':s['buy']['state']='nan'
                if mutation=='stale':s['buys']['last_reported']=iso(NOW-1000)
                if mutation=='coverage':s['buys']['attributes']['forecasts']=s['buys']['attributes']['forecasts'][:2]
                with self.assertRaises(ValueError):make_slots(s,bootstrap(NOW),NOW,POLICY)

    def test_current_price_valid_for_its_whole_interval(self):
        # Amber reports once per five-minute interval: a price reported at the
        # start is still the current price just before the interval ends.
        s=raw_states();late=NOW+290
        for key in s:s[key]['last_reported']=s[key]['last_updated']=iso(late)
        for key in ('buy','sell'):s[key]['last_reported']=s[key]['last_updated']=iso(NOW)
        self.assertEqual(make_slots(s,bootstrap(NOW),late,POLICY)[0].buy,.15)
        # Past the interval the same price is refused, whatever its age.
        with self.assertRaises(ValueError) as caught:make_slots(s,bootstrap(NOW),NOW+301,POLICY)
        self.assertEqual(str(caught.exception),'current_price_interval_invalid')
        # A report older than the limit is stale even inside a longer interval.
        s=raw_states()
        for key in ('buy','sell'):s[key]['last_reported']=iso(NOW-POLICY['current_price_max_age_s']-1)
        with self.assertRaises(ValueError) as caught:make_slots(s,bootstrap(NOW),NOW,POLICY)
        self.assertEqual(str(caught.exception),'price_stale')

    def test_no_retained_ev_without_health_and_safe_disagreement(self):
        s=raw_states();s['fleet_plug']['last_reported']=iso(NOW-2000)
        s['fleet_soc']['last_reported']=iso(NOW-2000);s['tm_health']['state']='off'
        self.assertFalse(fuse_ev(s,NOW,POLICY)['known'])
        s=raw_states();s['tm_plug']['state']='on'
        self.assertTrue(fuse_ev(s,NOW,POLICY)['plugged'])
        s['ev_limit']['attributes'].pop('max')
        self.assertFalse(fuse_ev(s,NOW,POLICY)['known'])

    def test_profile_is_time_weighted_and_ev_subtracted(self):
        hist=[[dict(entity_id=e,state=str(v),last_changed=iso(NOW-7*86400))] for e,v in zip(HISTORY_IDS,[4,2])]
        p=build_profile(hist,NOW-7*86400,NOW)
        self.assertTrue(p['mature']);self.assertEqual(p['p50_kw'],[2.]*48)
        hist[1][0]['state']='unavailable'
        self.assertFalse(build_profile(hist,NOW-7*86400,NOW)['mature'])

    def test_api_boundary_refuses_services_and_unapproved_entities(self):
        client=RawClient('unit-test-placeholder')
        for path in ['/services/select/select_option','/states/sensor.unapproved',
                     '/history/period/2026?filter_entity_id=sensor.unapproved','https://example.com/states/'+IDS['soc']]:
            with self.assertRaises(ValueError):client._get(path)
        with self.assertRaises(ValueError):client.state('unapproved')

    def test_ev_policy_mirror_and_laundry_fail_closed(self):
        args=(60,100,True,True,'Idle',32,1,.05,70,'Self Use',POLICY)
        self.assertEqual(ev_advice(*args),32)
        self.assertEqual(ev_advice(*args[:4],'Active',*args[5:]),6)
        self.assertEqual(ev_advice(*args[:4],'Heavy',*args[5:]),0)
        self.assertEqual(ev_advice(*args[:4],'unknown',*args[5:]),0)
        self.assertEqual(ev_advice(60,100,True,True,'Idle',32,.15,.3,70,'Self Use',POLICY),0)
        self.assertEqual(ev_advice(60,100,True,True,'Idle',32,.46,.3,70,'Self Use',POLICY),2)


class Runtime(unittest.TestCase):
    def test_ingress_status_and_write_route_rejection(self):
        class ReadOnlyShadow:
            last_heartbeat=time.time()
            def snapshot(self):return {'status':'observing','shadow_only':True}
        server=ThreadingHTTPServer(('127.0.0.1',0),handler(ReadOnlyShadow()))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            base='http://127.0.0.1:'+str(server.server_port)
            with urlopen(base+'/api/status',timeout=3) as response:
                self.assertTrue(json.load(response)['shadow_only'])
            with self.assertRaises(HTTPError) as caught:urlopen(Request(base+'/api/status',data=b'{}',method='POST'),timeout=3)
            self.assertEqual(caught.exception.code,501)
            caught.exception.close()
            with self.assertRaises(HTTPError) as caught:urlopen(base+'/../../data/options.json',timeout=3)
            self.assertEqual(caught.exception.code,404)
            caught.exception.close()
        finally:server.shutdown();server.server_close();thread.join()

    def test_raw_only_cycle_no_write_client_and_restart(self):
        class Client:
            def states(self):return raw_states()
            def history(self,start,end):return []
        with tempfile.TemporaryDirectory() as directory:
            s=Shadow(directory,POLICY,Client())
            s.profile=dict(bootstrap(NOW),mature=True)
            r=s.cycle(NOW)
            self.assertEqual(r['status'],'observing')
            self.assertFalse(r['live_promotion_ready']);self.assertEqual(r['actuation_path'],'none')
            self.assertEqual(public_result(r,NOW+121)['status'],'expired')
            s2=Shadow(directory,POLICY,Client())
            self.assertEqual(s2.result['status'],'starting')
            self.assertNotIn('central',s2.result)

    def test_version_matches_manifest(self):
        import app
        self.assertEqual(app.VERSION,json.loads((ROOT/'config.json').read_text())['version'])

    def test_cycle_publishes_plan_entity(self):
        sent=[]
        class Client:
            def states(self):return raw_states()
            def history(self,start,end):return []
            def publish_plan(self,state,attrs):sent.append((state,attrs))
        with tempfile.TemporaryDirectory() as directory:
            s=Shadow(directory,POLICY,Client());s.profile=dict(bootstrap(NOW),mature=True)
            r=s.cycle(NOW)
            self.assertEqual(sent[-1][0],r['central']['advisory_mode'])
            self.assertEqual(sent[-1][1]['status'],'observing')
            self.assertIn('valid_until',sent[-1][1])

    def test_corrupt_file_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'profile.json';path.write_text('not-json')
            self.assertEqual(read_json(path,{'mature':False}),{'mature':False})
            self.assertEqual(len(list(Path(directory).glob('*.corrupt.*'))),1)

    def test_nonfinite_raw_payload_is_invalid_and_can_be_archived(self):
        class Client:
            def states(self):
                s=raw_states();s['buy']['state']=float('nan');return s
            def history(self,start,end):return []
        with tempfile.TemporaryDirectory() as directory:
            s=Shadow(directory,POLICY,Client());s.profile=dict(bootstrap(NOW),mature=True)
            r=s.cycle(NOW)
            self.assertEqual(r['status'],'invalid')
            self.assertNotIn('central',r)
            archive=next(Path(directory).glob('inputs-*.jsonl'))
            self.assertNotIn('NaN',archive.read_text())

    def test_archive_keeps_first_valid_plan_of_each_bucket(self):
        class Client:
            bad=True
            def states(self):
                s=raw_states()
                if self.bad:s['buy']['state']='nan'
                return s
            def history(self,start,end):return []
        def lines(directory):
            return [json.loads(x) for p in Path(directory).glob('inputs-*.jsonl') for x in p.read_text().splitlines()]
        with tempfile.TemporaryDirectory() as directory:
            client=Client();s=Shadow(directory,POLICY,client);s.profile=dict(bootstrap(NOW),mature=True)
            s.cycle(NOW);s.cycle(NOW+15)          # invalid twice: one entry only
            client.bad=False
            s.cycle(NOW+30);s.cycle(NOW+90)       # first valid kept, repeat is not
            self.assertEqual([x['result']['status'] for x in lines(directory)],['invalid','observing'])
            client.bad=True;s.cycle(NOW+150)      # later invalid in a served bucket: no entry
            self.assertEqual(len(lines(directory)),2)
            # The fixture's price interval ends at NOW+300, so the next bucket
            # opens invalid; a new bucket always records its first cycle once.
            client.bad=False;s.cycle(NOW+300);s.cycle(NOW+360)
            self.assertEqual([x['result']['status'] for x in lines(directory)],['invalid','observing','invalid'])

    def test_no_predecessor_dependency_or_write_http_in_runtime(self):
        banned=('brain4_', 'arb_', 'sensor.ev_', 'input_number.ev_', 'input_boolean.ev_')
        for path in [ROOT/x for x in ('app.py','planner.py','sources.py','policy.json','config.json','Dockerfile')]:
            text=path.read_text()
            self.assertFalse(any(x in text for x in banned),path.name)
        tree=ast.parse((ROOT/'sources.py').read_text())
        methods=[kw.value.value for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='Request' for kw in n.keywords if kw.arg=='method' and isinstance(kw.value,ast.Constant)]
        # One write only: publish_plan() to the add-on's own advisory entity.
        self.assertEqual(sorted(methods),['GET','POST'])
        import sources
        self.assertEqual(sources.PLAN_ENTITY,'sensor.brain5_plan')
        posts=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='Request'
               and any(kw.arg=='method' and getattr(kw.value,'value',None)=='POST' for kw in n.keywords)]
        self.assertIn('PLAN_ENTITY',ast.unparse(posts[0].args[0]))
        manifest=json.loads((ROOT/'config.json').read_text())
        for capability in ('map','devices','privileged','docker_api','host_network','ports'):
            self.assertNotIn(capability,manifest)


class PeakReserve(unittest.TestCase):
    """0.1.8: keep enough to run the house through the rest of a high-price run."""
    P=dict(POLICY,peak_reserve_buy=.30,wear_cost_per_kwh=0.)

    def evening(self):
        # Two 1 h peak slots at 45c buy / 35c sell, then cheap 15c / 5c slots.
        h=3600
        return [Slot(0,h,.45,.35,0,1),Slot(h,2*h,.45,.35,0,1),
                Slot(2*h,3*h,.15,.05,0,1),Slot(3*h,4*h,.15,.05,0,1)]

    def test_reserve_covers_rest_of_run_only(self):
        slots=self.evening();eta=math.sqrt(self.P['round_trip_efficiency'])
        r=peak_reserve(slots,self.P)
        self.assertAlmostEqual(r[0],1/eta)   # slot 1 still to cover
        self.assertEqual(r[1:],[0.,0.,0.])   # run over after slot 1

    def test_stress_load_is_used(self):
        slots=self.evening();stress=[replace(s,load_kw=2) for s in slots]
        eta=math.sqrt(self.P['round_trip_efficiency'])
        self.assertAlmostEqual(peak_reserve(slots,self.P,stress)[0],2/eta)

    def test_disabled_without_threshold(self):
        p=dict(POLICY);p.pop('peak_reserve_buy',None)
        self.assertEqual(peak_reserve(self.evening(),p),[0.]*4)

    def test_optimiser_keeps_reserve_when_selling(self):
        slots=self.evening();floor,cap=4.,40.
        free=optimise(slots,20,floor,cap,self.P)
        kept=optimise(slots,20,floor,cap,self.P,reserve=peak_reserve(slots,self.P))
        self.assertGreater(free['schedule'][0]['export_kwh'],kept['schedule'][0]['export_kwh']-1e-9)
        eta=math.sqrt(self.P['round_trip_efficiency'])
        self.assertGreaterEqual(kept['schedule'][0]['energy_kwh'],floor+1/eta-1e-6)
        # Self use is not limited: the house still runs from the battery in slot 1.
        self.assertAlmostEqual(kept['schedule'][1]['import_kwh'],0.,places=6)

    def test_reserve_never_forces_grid_charging(self):
        # Starting below the reserve must not buy at peak prices to fill it.
        slots=self.evening()
        plan=optimise(slots,5,4.,40.,self.P,reserve=peak_reserve(slots,self.P))
        self.assertLessEqual(plan['schedule'][0]['battery_ac_kwh'],1e-9)


if __name__=='__main__':unittest.main()
