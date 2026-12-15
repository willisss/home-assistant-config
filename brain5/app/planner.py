"""Pure battery cashflow model. No I/O, HA API or predecessor imports."""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass, replace
import math


@dataclass(frozen=True)
class Slot:
    start: float
    end: float
    buy: float
    sell: float
    solar_kw: float
    load_kw: float
    ev_kw: float = 0.0

    @property
    def hours(self):
        return (self.end - self.start) / 3600


def validate(policy, slots, initial, floor, ceiling):
    keys = ('capacity_kwh', 'charge_kw', 'discharge_kw', 'inverter_kw',
            'import_kw', 'export_kw', 'energy_step_kwh')
    if any(not math.isfinite(policy[k]) or policy[k] <= 0 for k in keys):
        raise ValueError('invalid_power_or_capacity')
    if not 0 < policy['round_trip_efficiency'] <= 1:
        raise ValueError('invalid_efficiency')
    if not all(math.isfinite(v) for v in (initial, floor, ceiling)):
        raise ValueError('invalid_inventory')
    # A start below the reserve floor is a real operating state (overnight
    # drain), not invalid input: the plan must recover from it. Only
    # physically impossible inventory is refused.
    if not (0 <= floor <= ceiling <= policy['capacity_kwh'] and 0 <= initial <= ceiling):
        raise ValueError('inventory_outside_envelope')
    if not slots or len(slots) > 400:
        raise ValueError('invalid_slot_count')
    for i, s in enumerate(slots):
        if not all(math.isfinite(v) for v in vars(s).values()):
            raise ValueError('nonfinite_slot')
        if not 0 < s.hours <= 1 or min(s.solar_kw, s.load_kw, s.ev_kw) < 0:
            raise ValueError('invalid_slot')
        if i and abs(s.start - slots[i-1].end) > .01:
            raise ValueError('noncontiguous_slots')


def flow(s, delta, p, optimise_solar=True):
    """delta is DC inventory kWh, positive charging. Return feasible AC flows."""
    eta = math.sqrt(p['round_trip_efficiency'])
    h = s.hours
    battery = delta / eta if delta >= 0 else delta * eta
    if battery > p['charge_kw']*h + 1e-8 or -battery > p['discharge_kw']*h + 1e-8:
        return None
    demand = (s.load_kw + s.ev_kw)*h
    pv = s.solar_kw*h
    # n = demand + battery - PVused; AC supply = PVused - battery.
    lo = max(0., demand + battery - p['import_kw']*h)
    hi = min(pv, demand + battery + p['export_kw']*h,
             p['inverter_kw']*h + battery)
    if lo > hi + 1e-8:
        return None
    candidates = [lo, max(lo, hi), min(max(demand+battery, lo), max(lo, hi))]
    if not optimise_solar:
        # Use solar for demand first, curtail only negatively priced surplus.
        candidates = [min(max(demand+battery, lo), hi) if s.sell < 0 else hi]
    best = None
    for used in candidates:
        net = demand + battery - used
        imp, exp = max(net, 0.), max(-net, 0.)
        cost = imp*s.buy - exp*s.sell
        result = dict(cost=cost, import_kwh=imp, export_kwh=exp,
                      battery_ac_kwh=battery, delta_kwh=delta,
                      solar_used_kwh=used, curtailed_kwh=max(0.,pv-used),
                      demand_kwh=demand)
        if best is None or (cost, -used) < (best['cost'], -best['solar_used_kwh']):
            best = result
    return best


def lowest_allowed(energy, floor):
    """Below-reserve recovery rule, a function of current inventory only.

    At or above the floor the floor holds. Below it the battery may not
    discharge, so the minimum ratchets upward as it recovers and can never
    fall back under the floor once regained.
    """
    return floor if energy >= floor - 1e-9 else energy


def baseline(slots, initial, floor, ceiling, p):
    eta = math.sqrt(p['round_trip_efficiency'])
    energy, rows = initial, []
    for s in slots:
        surplus = (s.solar_kw-s.load_kw-s.ev_kw)*s.hours
        if surplus >= 0:
            delta = min(ceiling-energy, p['charge_kw']*s.hours*eta, surplus*eta)
        else:
            # Even with ample battery inventory, inverter AC output is limited.
            supply_limit = max(0., p['inverter_kw']*s.hours-s.solar_kw*s.hours)
            delta = -min(energy-lowest_allowed(energy, floor), p['discharge_kw']*s.hours/eta,
                         -surplus/eta, supply_limit/eta)
        f = flow(s, delta, p, optimise_solar=False)
        if f is None:
            raise ValueError('baseline_exceeds_physical_envelope')
        energy += delta
        rows.append(dict(start=s.start,end=s.end,energy_kwh=energy,**f))
    return rows


def peak_reserve(slots, p, stress=None):
    """DC kWh to keep above the floor at the end of each slot, for selling.

    While the buy price stays at or above peak_reserve_buy, keep enough to run
    the house from the battery until that run of slots ends, using the stress
    (p90 load, p10 solar) forecast. It limits only discharging to the grid, so
    a spike late in the peak never meets an empty battery. EV charging is
    left out: it is deferrable. 15 Dec 2026: the plan sold down to ~9 kWh by
    20:00 on a hot night with nothing held back for a late spike."""
    price = float(p.get('peak_reserve_buy', math.inf))
    eta = math.sqrt(p['round_trip_efficiency'])
    src = stress or slots
    need = []
    for s in slots:
        t = next((x for x in src if x.start <= s.start + 1e-6 < x.end), s)
        need.append(max(0., t.load_kw - t.solar_kw)*s.hours/eta)
    out, r = [0.]*len(slots), 0.
    for k in range(len(slots)-1, -1, -1):
        out[k] = r
        r = need[k] + r if slots[k].buy >= price else 0.
    return out


def optimise(slots, initial, floor, ceiling, p, prev_advice=None, reserve=None):
    validate(p, slots, initial, floor, ceiling)
    reference = baseline(slots, initial, floor, ceiling, p)
    terminal = reference[-1]['energy_kwh']
    step = p['energy_step_kwh']
    values = [floor+i*step for i in range(int((ceiling-floor)/step)+1)]
    # Recovery grid below the floor; empty (unchanged node set) when the start
    # is at or above the floor.
    values += [floor-i*step for i in range(1, int((floor-initial)/step)+1)]
    # Exact baseline trajectory guarantees an admissible equal-service path.
    nodes = sorted(set(values + [floor,ceiling,initial,terminal] +
                       [x['energy_kwh'] for x in reference]))
    start_index = nodes.index(initial)
    costs = {start_index: (0.,0.)}
    parents = []
    eta = math.sqrt(p['round_trip_efficiency'])
    # Battery wear: AUD per kWh of stored-energy movement (charge or discharge).
    wear = float(p.get('wear_cost_per_kwh', 0.0))
    for k, s in enumerate(slots):
        keep = floor + reserve[k] if reserve else None
        next_costs, back = {}, {}
        for i, (cost, throughput) in costs.items():
            energy = nodes[i]
            lower = max(lowest_allowed(energy, floor), energy-p['discharge_kw']*s.hours/eta)
            upper = min(ceiling, energy+p['charge_kw']*s.hours*eta)
            for j in range(bisect_left(nodes, lower-1e-9), bisect_right(nodes, upper+1e-9)):
                delta = nodes[j]-energy
                f = flow(s, delta, p)
                if f is None:
                    continue
                # Peak reserve: no selling from the battery below it. Self
                # use is never limited, so the baseline path stays admissible.
                if (keep is not None and delta < 0 and f['export_kwh'] > 1e-9
                        and nodes[j] < keep - 1e-9):
                    continue
                score = (cost+f['cost']+wear*abs(delta), throughput+abs(delta))
                old = next_costs.get(j)
                if old is None or score[0] < old[0]-1e-10 or (
                        abs(score[0]-old[0]) <= 1e-10 and score[1] < old[1]):
                    next_costs[j], back[j] = score, i
        if not next_costs:
            raise ValueError('no_feasible_dispatch')
        costs = next_costs
        parents.append(back)
    j = nodes.index(terminal)
    if j not in costs:
        raise ValueError('terminal_inventory_unreachable')
    result = []
    for k in range(len(slots)-1,-1,-1):
        i = parents[k][j]
        f = flow(slots[k], nodes[j]-nodes[i], p)
        result.append(dict(start=slots[k].start,end=slots[k].end,energy_kwh=nodes[j],**f))
        j = i
    result.reverse()
    bc = sum(x['cost'] for x in reference)
    oc = sum(x['cost'] for x in result)
    def moved(sched, start):
        total, prev = 0.0, start
        for x in sched:
            total += abs(x['energy_kwh']-prev); prev = x['energy_kwh']
        return total
    bw, ow = wear*moved(reference, initial), wear*moved(result, initial)
    if oc+ow > bc+bw+1e-7:
        raise ValueError('optimiser_worse_than_included_baseline')
    advice, advisory_kw = advise(result, slots, p, prev_advice)
    below = initial < floor - 1e-9
    recovered = next((x['end'] for x in result if x['energy_kwh'] >= floor - 1e-9), None)
    return dict(baseline_cost_aud=bc,optimised_cost_aud=oc,
                conditional_benefit_aud=bc-oc,wear_cost_aud=ow,initial_kwh=initial,
                start_below_reserve=below,
                reserve_recovered_ts=(recovered if below else None),
                terminal_kwh=terminal,floor_kwh=floor,ceiling_kwh=ceiling,
                advisory_mode=advice,advisory_battery_kw=advisory_kw,
                ev_service_kwh=sum(s.ev_kw*s.hours for s in slots),
                schedule=result,baseline_schedule=reference,state_count=len(nodes))


def _force(result, slots, window_s, min_kw, min_kwh, tol):
    """Force mode the first window_s of the plan calls for, or 'Self Use'."""
    n, covered = 0, 0.0
    for x in result:
        n += 1; covered += x['end']-x['start']
        if covered >= window_s - 1e-6:
            break
    first = result[:n]
    hours = covered/3600
    grid_charge = [min(max(x['battery_ac_kwh'], 0.), x['import_kwh']) for x in first]
    grid_discharge = [min(max(-x['battery_ac_kwh'], 0.), x['export_kwh']) for x in first]
    # Acting now for a move the plan makes later in the window is only right if
    # now is no worse a price than the slots where the plan acts.
    charge_buy = [slots[k].buy for k in range(n) if grid_charge[k] > .001]
    discharge_sell = [slots[k].sell for k in range(n) if grid_discharge[k] > .001]
    charge, discharge = sum(grid_charge), sum(grid_discharge)
    if (charge_buy and charge/hours >= min_kw and charge >= min_kwh
            and slots[0].buy <= max(charge_buy)+tol):
        return 'Force Charge'
    if (discharge_sell and discharge/hours >= min_kw and discharge >= min_kwh
            and slots[0].sell >= min(discharge_sell)-tol):
        return 'Force Discharge'
    return 'Self Use'


def advise(result, slots, p, prev=None):
    """Inverter mode advice from the start of a plan. Pure; see comments.

    prev is (mode, since_ts) of the advice last published, or None."""
    # Advice is a mode the inverter holds for minutes, so decide it from a
    # window of the plan (advice_window_s), not the first slot alone: that slot
    # runs only to the next price boundary and can be seconds long.
    # Only grid-to-battery charging (battery-to-grid discharging) counts. Counting
    # any import while the battery trickle-charges from PV made Force Charge out
    # of load noise (0.1.4/0.1.5).
    # Entering Force also needs advice_min_kwh in the window: the optimiser moves
    # energy in energy_step_kwh (0.25) steps, and one step that it shifts between
    # "now" and a moment later on a sub-cent price difference averaged 1.5 kW over
    # 600 s. That flipped the advice ~47 times a day under 0.1.6 (9 Dec).
    advice = _force(result, slots, float(p.get('advice_window_s', 600)),
                    float(p.get('advice_min_kw', 1.0)), float(p.get('advice_min_kwh', 0.)),
                    float(p.get('advice_price_tolerance', 0.02)))
    # Hysteresis: once in a Force mode, stay while the plan still does that over
    # a longer window (looser power and price band), and for at least
    # advice_min_hold_s. Entering a Force mode is never delayed.
    # The minimum hold still needs the plan to make that move somewhere in the
    # hold window at a price within the band, so a price spike ends it at once.
    if prev and prev[0] in ('Force Charge', 'Force Discharge') and advice == 'Self Use':
        young = slots[0].start - prev[1] < float(p.get('advice_min_hold_s', 0))
        if _force(result, slots, float(p.get('advice_hold_window_s', 3600)),
                  0. if young else float(p.get('advice_hold_min_kw', 0.5)), 0.,
                  float(p.get('advice_hold_price_tolerance', 0.04))) == prev[0]:
            advice = prev[0]
    n, covered = 0, 0.0
    for x in result:
        n += 1; covered += x['end']-x['start']
        if covered >= float(p.get('advice_window_s', 600)) - 1e-6:
            break
    bat = sum(x['battery_ac_kwh'] for x in result[:n])
    return advice, bat/(covered/3600)


def ev_advice(soc, target, plugged, home, laundry, max_amps, surplus_kw,
              buy, battery_pct, mode, p):
    """Independent mirror of the retained policy; output is advisory only."""
    if not p['ev_enabled'] or not plugged or not home or soc is None or soc >= target:
        return 0.
    if laundry not in ('Idle','Active') or not math.isfinite(max_amps) or max_amps <= 0:
        return 0.
    cap = min(max_amps,p['ev_low_amps']) if laundry == 'Active' else max_amps
    if soc <= p['ev_reserve_pct'] or p['ev_trip']:
        return cap
    if surplus_kw is None or battery_pct is None:
        return 0.
    if ((mode == 'Force Charge' and buy <= p['ev_charge_mode_price']) or
            battery_pct >= p['ev_spill_pct'] or buy <= p['ev_cheap_price']):
        return cap
    return min(cap,max(0,math.floor(surplus_kw*1000/p['ev_volts'])))


def add_ev_envelope(slots, ev, battery_pct, p):
    """Fixed conservative service envelope, identical for both compared plans."""
    if not ev['known']:
        raise ValueError('ev_source_unknown')
    remaining = max(0.,(p['ev_target_pct']-ev['soc'])/100*p['ev_capacity_kwh']/p['ev_efficiency'])
    rows = []
    for s in slots:
        # Budget the current policy's possible grid-protect branch as well as
        # cheap/PV branches; do not pretend future actual EV draw is known.
        mode = 'Force Charge' if s.buy <= p['ev_charge_mode_price'] else 'Self Use'
        amps = ev_advice(ev['soc'],p['ev_target_pct'],ev['plugged'],ev['home'],
                         ev['laundry'],ev['max_amps'],max(0.,s.solar_kw-s.load_kw),
                         s.buy,battery_pct,mode,p)
        kw = min(amps*p['ev_volts']/1000, remaining/s.hours)
        remaining -= kw*s.hours
        rows.append(replace(s,ev_kw=kw))
    return rows
