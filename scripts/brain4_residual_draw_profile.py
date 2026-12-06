#!/usr/bin/env python3
"""
Brain4 residual-draw profile (Task 486). Version 2, 2026-11-16.

For each of the last N nights (default 10, keep the 7 most recent usable) and for
each half-hour clock time 16:00..23:30, estimate the energy the house needs from
the battery between that clock time and dawn (the first minute from 05:00 when
PV covers the house load, at the latest 06:30):

    load_draw(t) = sum over minutes of max(house_load - pv - ev_charging, 0)
    soc_draw(t)  = SoC(t) - min SoC(t .. dawn)  [% -> kWh]
                   - grid export while the inverter was in Force Discharge
    draw(t)      = max(load_draw, soc_draw)   (soc_draw only when valid)

soc_draw is invalid for a slot when a Force Charge falls between t and dawn, or
the car took more than 0.5 kWh in that span. load_draw is always available: the
inverter load reading keeps measuring the house when the grid supplies it, so it
is not affected by sales, Force Charges or the battery reaching its floor.

Version 1 excluded every night with a Force Charge or an evening sale. After the
sell-floor cutover most evenings will contain a sale, so that rule would starve
the profile of nights and drop the floor back to the live overnight model, which
under-read 12-14 Nov by 4-5 kWh. Version 2 keeps those nights and measures them
net of the sale. A night is excluded only when its load or SoC history is sparse.

Prints one JSON object for a command_line sensor:

  {"state": <usable nights (int, always numeric)>,
   "median_now": .., "p75_now": .., "n_now": .., "slot": "HH:MM",
   "profile": {"17:00": {"median": .., "p75": .., "n": ..}, ...},
   "night_detail": {"YYYY-MM-DD": {"load_17": .., "soc_17": .., "used_17": ..}},
   "nights_used": [...], "nights_excluded": {...}, "method": "v2", "computed_at": ..}

Runs inside the HA core container (command_line sensor). Reads recorder_db_url from
/config/secrets.yaml the same way amber_forecast_archive.py does. No HA API calls.
Errors print {"state": 0, "error": ...} with exit 0, so the reserve template falls
back to the live overnight model. The state is always numeric because Home
Assistant refuses to add a sensor whose first state is non-numeric.
"""
import sys, json, datetime as dt, re, statistics as st, bisect

SECRETS = "/config/secrets.yaml"
SOC = "sensor.brain4_fast_soc_pct"
MODE = "select.fox_work_mode"
EXPORT = "sensor.grid_export_power_kw"
LOAD = "sensor.fox_load_power"          # house load; still reads when grid-supplied
PV = "sensor.pv_power_fox"
EV = "sensor.eva_teslamate_charger_power"
CAP_ENTITY = "input_number.brain4_battery_capacity_kwh"
EVENING_START = 16
DAWN_SEARCH_FROM, DAWN_LATEST = (5, 0), (6, 30)
LOOKBACK_NIGHTS, KEEP_NIGHTS = 10, 7
EV_SOC_INVALID_KWH = 0.5
MIN_LOAD_SAMPLES, MIN_SOC_SAMPLES = 100, 20


def db_conn():
    import yaml, MySQLdb
    from urllib.parse import urlparse, unquote
    url = yaml.safe_load(open(SECRETS)).get("recorder_db_url")
    if not url:
        raise RuntimeError("no recorder_db_url in secrets.yaml")
    url = re.sub(r"^mysql\+[a-z]+://", "mysql://", url)
    p = urlparse(url)
    return MySQLdb.connect(host=p.hostname, port=p.port or 3306,
                           user=unquote(p.username or ""), passwd=unquote(p.password or ""),
                           db=(p.path or "/").lstrip("/"))


def history(cur, entity, t0, t1):
    """[(local naive datetime, state str)] for entity between t0 and t1, plus the
    last state before t0 so step functions start correctly."""
    cur.execute("""SELECT s.last_updated_ts, s.state
                   FROM states s JOIN states_meta sm ON sm.metadata_id=s.metadata_id
                   WHERE sm.entity_id=%s AND s.last_updated_ts BETWEEN %s AND %s
                     AND s.state NOT IN ('unknown','unavailable')
                   ORDER BY s.last_updated_ts""",
                (entity, t0.timestamp() - 3600, t1.timestamp()))
    return [(dt.datetime.fromtimestamp(r[0]), r[1]) for r in cur.fetchall()]


def latest_float(cur, entity, default):
    cur.execute("""SELECT s.state FROM states s JOIN states_meta sm ON sm.metadata_id=s.metadata_id
                   WHERE sm.entity_id=%s AND s.state NOT IN ('unknown','unavailable')
                   ORDER BY s.last_updated_ts DESC LIMIT 1""", (entity,))
    r = cur.fetchone()
    try:
        return float(r[0]) if r else default
    except (TypeError, ValueError):
        return default


def _floats(rows):
    out = []
    for t, v in rows:
        try:
            out.append((t, float(v)))
        except (TypeError, ValueError):
            pass
    return out


class Step:
    """Step-function view of a sampled series (value holds until the next sample)."""
    def __init__(self, rows, default=0.0):
        self.t = [r[0] for r in rows]
        self.v = [r[1] for r in rows]
        self.default = default

    def at(self, t):
        i = bisect.bisect_right(self.t, t) - 1
        return self.v[i] if i >= 0 else self.default


def night_draws(d, series, cap):
    """Per-slot draw for one night. series: dict of raw history rows for this night.
    Returns (draws{slot: kWh}, detail, excluded_reason|None). Pure, testable."""
    t0 = dt.datetime.combine(d, dt.time(EVENING_START, 0))
    nd = d + dt.timedelta(days=1)
    t_end = dt.datetime.combine(nd, dt.time(*DAWN_LATEST))
    load_rows = [r for r in _floats(series["load"]) if r[0] >= t0 - dt.timedelta(minutes=10)]
    soc_rows = _floats(series["soc"])
    if sum(1 for t, _ in load_rows if t >= t0) < MIN_LOAD_SAMPLES:
        return {}, {}, "sparse_load_history"
    load, pv = Step(load_rows), Step(_floats(series["pv"]))
    ev, exp_ = Step(_floats(series["ev"])), Step(_floats(series["export"]))
    mode = Step(series["mode"], default="")
    soc = Step(soc_rows, default=None)
    soc_ok_night = sum(1 for t, _ in soc_rows if t >= t0) >= MIN_SOC_SAMPLES

    # minute grid 16:00 .. 06:30
    minutes, t = [], t0
    while t < t_end:
        minutes.append(t)
        t += dt.timedelta(minutes=1)
    n = len(minutes)
    resid, evk, fdx, fc, socv = [0.0] * n, [0.0] * n, [0.0] * n, [False] * n, [None] * n
    dawn_i = n
    search_from = dt.datetime.combine(nd, dt.time(*DAWN_SEARCH_FROM))
    for i, m in enumerate(minutes):
        L, P, E = load.at(m), pv.at(m), max(ev.at(m), 0.0)
        house = max(L - E, 0.0)
        resid[i] = max(house - P, 0.0) / 60
        evk[i] = E / 60
        md = mode.at(m)
        fc[i] = md == "Force Charge"
        fdx[i] = max(exp_.at(m), 0.0) / 60 if md == "Force Discharge" else 0.0
        socv[i] = soc.at(m)
        if dawn_i == n and m >= search_from and P >= house and P > 0.05:
            dawn_i = i
    # suffix sums up to dawn
    def suffix(a):
        s, out = 0.0, [0.0] * (n + 1)
        for i in range(dawn_i - 1, -1, -1):
            s += a[i]
            out[i] = s
        return out
    S_resid, S_ev, S_fdx = suffix(resid), suffix(evk), suffix(fdx)
    fc_after = [False] * (n + 1)
    for i in range(dawn_i - 1, -1, -1):
        fc_after[i] = fc_after[i + 1] or fc[i]
    min_after = [None] * (n + 1)
    for i in range(dawn_i - 1, -1, -1):
        v = socv[i]
        min_after[i] = v if min_after[i + 1] is None else (min_after[i + 1] if v is None else min(v, min_after[i + 1]))

    draws, detail = {}, {}
    for h in range(EVENING_START, 24):
        for mm in (0, 30):
            slot = f"{h:02d}:{mm:02d}"
            i = (h - EVENING_START) * 60 + mm
            if i >= dawn_i:
                continue
            load_draw = S_resid[i]
            soc_draw = None
            if soc_ok_night and socv[i] is not None and min_after[i] is not None \
                    and not fc_after[i] and S_ev[i] <= EV_SOC_INVALID_KWH:
                soc_draw = max(0.0, (socv[i] - min_after[i]) / 100 * cap - S_fdx[i])
            draws[slot] = max(load_draw, soc_draw if soc_draw is not None else 0.0)
            if slot in ("17:00", "19:00", "21:00"):
                hh = slot[:2]
                detail[f"load_{hh}"] = round(load_draw, 2)
                detail[f"soc_{hh}"] = round(soc_draw, 2) if soc_draw is not None else None
                detail[f"used_{hh}"] = round(draws[slot], 2)
    detail["dawn"] = minutes[dawn_i].strftime("%H:%M") if dawn_i < n else "06:30"
    detail["sold_kwh"] = round(S_fdx[0], 2)
    return draws, detail, None


def profile_from(nights):
    """nights: list of (date, draws{slot: kWh}, detail, excluded_reason|None), newest first."""
    slots = [f"{h:02d}:{m:02d}" for h in range(EVENING_START, 24) for m in (0, 30)]
    per_slot = {s: [] for s in slots}
    used, excluded, details = [], {}, {}
    for d, draws, detail, reason in nights:
        if reason:
            excluded[d.isoformat()] = reason
            continue
        if len(used) >= KEEP_NIGHTS:
            break
        used.append(d.isoformat())
        details[d.isoformat()] = detail
        for s in slots:
            if s in draws:
                per_slot[s].append(draws[s])
    prof = {}
    for s, vals in per_slot.items():
        if len(vals) >= 3:
            vals_s = sorted(vals)
            p75 = vals_s[min(len(vals_s) - 1, int(round(0.75 * (len(vals_s) - 1))))]
            prof[s] = {"median": round(st.median(vals_s), 2), "p75": round(p75, 2), "n": len(vals_s)}
    return prof, used, excluded, details


def collect(cur, now):
    cap = latest_float(cur, CAP_ENTITY, 40.32)
    nights = []
    today = now.date()
    for back in range(1, LOOKBACK_NIGHTS + 1):
        d = today - dt.timedelta(days=back)
        t0 = dt.datetime.combine(d, dt.time(EVENING_START, 0))
        t1 = dt.datetime.combine(d + dt.timedelta(days=1), dt.time(*DAWN_LATEST))
        if t1 > now:
            continue
        series = {k: history(cur, e, t0, t1) for k, e in
                  (("load", LOAD), ("pv", PV), ("ev", EV), ("export", EXPORT), ("mode", MODE), ("soc", SOC))}
        draws, detail, reason = night_draws(d, series, cap)
        nights.append((d, draws, detail, reason))
    return cap, nights


def main():
    now = dt.datetime.now()
    try:
        conn = db_conn()
        cur = conn.cursor()
        cap, nights = collect(cur, now)
        conn.close()
        prof, used, excluded, details = profile_from(nights)
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"state": 0, "error": str(e)[:200], "profile": {}}))
        return
    slot = f"{now.hour:02d}:{30 if now.minute >= 30 else 0:02d}"
    cur_slot = prof.get(slot)
    out = {
        "state": len(used),
        "median_now": cur_slot["median"] if cur_slot else None,
        "p75_now": cur_slot["p75"] if cur_slot else None,
        "n_now": cur_slot["n"] if cur_slot else 0,
        "slot": slot,
        "capacity_kwh": cap,
        "profile": prof,
        "night_detail": details,
        "nights_used": used,
        "nights_excluded": excluded,
        "method": "v2",
        "computed_at": now.isoformat(timespec="seconds"),
    }
    print(json.dumps(out))


if __name__ == "__main__":
    main()
