#!/usr/bin/env python3
"""
Brain4 overnight-load projection -> JSON on stdout (read by a command_line sensor).

WHY THIS EXISTS (2026-07-19; EV decontamination added 2026-07-23)
-----------------------------------------------------------------
`sensor.brain4_overnight_required_kwh` anchors its load term to
`sensor.house_overnight_energy_avg_7d_clamped`. That chain has two defects:

  (1) SAWTOOTH MEAN. house_overnight_energy_avg_7d is a `statistics` sensor with
      state_characteristic: mean over `sensor.house_energy_night` — a
      utility_meter that RESETS DAILY. Time-averaging a resetting counter yields
      roughly half the true nightly total. It is not an average of nightly
      energy; it is the mean height of a sawtooth.

  (2) WINDOW MISMATCH. That figure covers only the `night` TARIFF window (which
      excludes the evening peak), yet it is applied to `hours_until_dawn` — which
      at 17:45 spans the entire evening peak. The `night_frac` term is
      `min(hrs/10, 1)`, capped at 1, so it never scales UP for a horizon longer
      than 10 h.

Both defects push the SAME direction: overnight_required is understated, worst in
the early evening. Measured hour-of-day load runs ~0.4-0.6 kW after midnight but
well over 1 kW through the evening peak, so a single flat "overnight energy"
number cannot represent both.

WHAT THIS DOES
--------------
Builds an hour-of-day load profile from the recorder's long-term `statistics`
(hourly means of the native load register, which survive the 30-day states
purge) and integrates it forward across the ACTUAL horizon to dawn.

EV DECONTAMINATION (2026-07-23, supersedes the old KNOWN LIMITATION)
--------------------------------------------------------------------
The Tesla is house load, so nights the car charged sit inside this data — and
Brain4 adds EV demand separately, so consuming both would double-count. The old
header said "resolve before this feeds any decision"; this is that resolution:

  * Each hourly load sample is matched to the TeslaMate hourly current mean for
    the SAME hour (`sensor.eva_teslamate_charger_actual_current`, LTS from
    2026-07-17 19:00). A conservative LOWER-BOUND of EV draw is subtracted:

        ev_kw = hourly_mean_current_A x 0.190 kW/A

    0.190 kW/A sits below the minimum voltage observed during real charging
    (196 V across 246 active samples, 30 days) so it deliberately UNDER-removes.
    Residual EV contamination is accepted; over-subtraction (which would starve
    the overnight bridge) is not. Do NOT "improve" this historical model by
    substituting a voltage entity. `eva_teslamate_charger_voltage` was only
    exposed on 2026-07-24 and has no equivalent history for this join; Fleet's
    `eva_charger_voltage` is asynchronous and idles at 2 V, which silently guts
    the subtraction (measured: it removed only 2.5 of 8.8 kWh).

  * A load sample with NO matched EV row is EXCLUDED from the profile — never
    zero-filled. Missing telemetry is missing, not "no charging".

  * GATE: every one of the 24 hour-of-day buckets must hold >= MIN_MATCHED_DAYS
    (5) matched samples, else `ev_subtracted: false` and the profile falls back
    to the UNSUBTRACTED all-samples build (the pre-2026-07-23 behaviour) so the
    shadow stays observable. Any live consumer must require
    `ev_subtracted == true` before trusting the figure for cutover.

  * COMPARATOR (validation, emitted for the record): `ev_kwh_removed` over the
    matched samples must land in [0.65, 1.00] x the integrated TeslaMate POWER
    over the identical samples (`ev_removal_ratio`, `ratio_ok`). At freeze time
    the live window scored 7.598/8.788 = 0.865.

--as-of REPLAY MODE (2026-07-23)
--------------------------------
`--as-of "YYYY-MM-DD HH:MM:SS"` (DB-local AEST) replaces every use of NOW() —
the profile window, the EV join and the integration cursor — so historical
nights can actually be reproduced. Without it the engine always used DB NOW()
and could not replay. A replay is only EVIDENCE if its own window passes the
matched-days gate: windows ending before ~2026-07-22 cannot (TeslaMate history
is too short there) and must be flagged, not trusted.

SOURCE SENSOR (Phase A, 2026-07-20): `sensor.fox_load_power` — the native
inverter register (+87 W vs physical truth). NOT `fox_home_load_power`, a
template (`pv + grid + fox_invbatpower`) carrying the ~276 W phantom-discharge
bias, which made the first model over-project ~2x and "validate" circularly
against itself. ALWAYS validate against SoC drawdown or native energy meters.

TIME FRAME: all hour-of-day arithmetic is done in SQL in the DB's own frame. The
recorder server TZ is AEST (SYSTEM), so FROM_UNIXTIME() already returns local
time — never add CONVERT_TZ(+10). `now`/`as-of` are interpreted by the DB too,
so the profile and the cursor can never drift into different frames.
"""
import sys, json, re, argparse, statistics

SECRETS = "/config/secrets.yaml"
LOAD_SENSOR = "sensor.fox_load_power"
EV_CURRENT_SENSOR = "sensor.eva_teslamate_charger_actual_current"
EV_POWER_SENSOR = "sensor.eva_teslamate_charger_power"
KW_PER_AMP = 0.190          # < 196 V observed minimum during active charging
MIN_MATCHED_DAYS = 5        # per hour-of-day bucket, else ev_subtracted: false
RATIO_LO, RATIO_HI = 0.65, 1.00
MAX_HOURS = 24.0


def db_conn():
    import yaml, MySQLdb
    from urllib.parse import urlparse, unquote
    url = yaml.safe_load(open(SECRETS)).get("recorder_db_url")
    if not url:
        raise RuntimeError("no recorder_db_url in secrets.yaml")
    url = re.sub(r"^mysql\+[a-z]+://", "mysql://", url)
    p = urlparse(url)
    return MySQLdb.connect(host=p.hostname, port=p.port or 3306,
                           user=unquote(p.username or ""),
                           passwd=unquote(p.password or ""),
                           db=(p.path or "/").lstrip("/"))


def fetch_samples(cur, days, as_of):
    """Rows of (date, hour, load_kw, ev_amps_or_None, ev_power_or_None) for the
    window [as_of - days, as_of). as_of None -> DB NOW()."""
    where_t = ("ss.start_ts >= UNIX_TIMESTAMP(%s) - %s * 86400 "
               "AND ss.start_ts < UNIX_TIMESTAMP(%s)") if as_of else \
              ("ss.start_ts >= UNIX_TIMESTAMP(NOW()) - %s * 86400 "
               "AND ss.start_ts < UNIX_TIMESTAMP(NOW())")
    params = ([as_of, days, as_of] if as_of else [days])
    cur.execute(
        """SELECT DATE(FROM_UNIXTIME(ss.start_ts)),
                  HOUR(FROM_UNIXTIME(ss.start_ts)),
                  ss.mean, ev.mean, evp.mean
           FROM statistics ss
           JOIN statistics_meta sm ON sm.id = ss.metadata_id
           LEFT JOIN (SELECT s.start_ts, s.mean
                        FROM statistics s
                        JOIN statistics_meta m ON m.id = s.metadata_id
                       WHERE m.statistic_id = %s) ev  ON ev.start_ts  = ss.start_ts
           LEFT JOIN (SELECT s.start_ts, s.mean
                        FROM statistics s
                        JOIN statistics_meta m ON m.id = s.metadata_id
                       WHERE m.statistic_id = %s) evp ON evp.start_ts = ss.start_ts
           WHERE sm.statistic_id = %s
             AND ss.mean IS NOT NULL
             AND """ + where_t,
        [EV_CURRENT_SENSOR, EV_POWER_SENSOR, LOAD_SENSOR] + params)
    return cur.fetchall()


def build_profiles(rows):
    """Return (subtracted_buckets, raw_buckets, stats) from the sample rows.

    subtracted: matched samples only, EV lower-bound removed, clamped >= 0.
    raw:        every sample, no subtraction (pre-2026-07-23 behaviour).
    """
    sub, raw = {}, {}
    matched = excluded = 0
    removed_kwh = comparator_kwh = 0.0
    matched_days = {h: set() for h in range(24)}
    for d, hod, load, ev_amps, ev_pow in rows:
        hod = int(hod); load = float(load)
        raw.setdefault(hod, []).append(load)
        if ev_amps is None:
            excluded += 1
            continue
        matched += 1
        matched_days[hod].add(str(d))
        ev_kw = max(float(ev_amps), 0.0) * KW_PER_AMP
        removed_kwh += ev_kw                       # x 1 h per sample
        comparator_kwh += max(float(ev_pow or 0.0), 0.0)
        sub.setdefault(hod, []).append(max(load - ev_kw, 0.0))
    stats = {
        "matched_samples": matched,
        "excluded_samples": excluded,
        "ev_coverage_pct": round(100.0 * matched / (matched + excluded), 1)
                           if (matched + excluded) else 0.0,
        "matched_days_min": min((len(v) for v in matched_days.values()), default=0),
        "ev_kwh_removed": round(removed_kwh, 3),
        "ev_comparator_kwh": round(comparator_kwh, 3),
    }
    return sub, raw, stats


def summarise(buckets):
    return {h: (statistics.median(v), sum(v) / len(v), len(v))
            for h, v in buckets.items() if v}


def integrate(profile, start_pos, hours, idx):
    """Walk the profile forward from start_pos (hours since midnight) for `hours`."""
    if not profile:
        return None
    fallback = statistics.median([p[idx] for p in profile.values()])
    pos, remaining, total = start_pos, hours, 0.0
    guard = 0
    while remaining > 1e-9 and guard < 64:
        guard += 1
        h = int(pos) % 24
        frac_to_next = 1.0 - (pos - int(pos))
        if frac_to_next <= 1e-9:
            frac_to_next = 1.0
        step = min(frac_to_next, remaining)
        total += profile.get(h, (fallback, fallback, 0))[idx] * step
        pos += step
        remaining -= step
    return round(total, 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=float, required=True,
                    help="length of the NIGHT window to project across (hours)")
    # Phase 0 (2026-07-20): window passed explicitly; during the day it starts at
    # sunset (offset > 0), at night immediately (offset 0). Never derive it from
    # brain4_hours_until_dawn here — after sunrise that reads ~23.7 h.
    ap.add_argument("--start-offset-h", type=float, default=0.0,
                    help="hours from now until the night window opens (0 if already night)")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--as-of", default=None,
                    help="replay cursor 'YYYY-MM-DD HH:MM:SS' in DB-local AEST; "
                         "replaces NOW() everywhere (window, EV join, cursor)")
    args = ap.parse_args()

    out = {"method": "median-hour-of-day-ev-decontaminated",
           "source": LOAD_SENSOR, "ev_source": EV_CURRENT_SENSOR,
           "kw_per_amp": KW_PER_AMP, "days_requested": args.days}

    hours = args.hours
    off = args.start_offset_h
    if not (hours == hours) or hours <= 0:          # NaN or non-positive
        out.update(error="bad --hours: %r" % args.hours, projected_kwh=None)
        print(json.dumps(out)); return
    if not (off == off) or off < 0 or off > MAX_HOURS:
        out.update(error="bad --start-offset-h: %r" % args.start_offset_h,
                   projected_kwh=None)
        print(json.dumps(out)); return
    as_of = None
    if args.as_of:
        if not re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}(:\d{2})?$", args.as_of):
            out.update(error="bad --as-of: %r" % args.as_of, projected_kwh=None)
            print(json.dumps(out)); return
        as_of = args.as_of
        out["as_of"] = as_of
    out["hours_capped"] = hours > MAX_HOURS
    hours = min(hours, MAX_HOURS)
    out["hours"] = round(hours, 3)
    out["start_offset_h"] = round(off, 3)

    try:
        conn = db_conn()
        cur = conn.cursor()
        # Read the cursor position from the DB so it shares the DB's frame.
        if as_of:
            cur.execute("SELECT HOUR(%s), MINUTE(%s)", (as_of, as_of))
        else:
            cur.execute("SELECT HOUR(NOW()), MINUTE(NOW())")
        hh, mm = cur.fetchone()
        start_pos = (int(hh) + int(mm) / 60.0 + off) % 24.0
        rows = fetch_samples(cur, args.days, as_of)
        conn.close()
    except Exception as exc:                         # shadow: fail LOUD, not silent
        out.update(error="%s: %s" % (type(exc).__name__, exc), projected_kwh=None)
        print(json.dumps(out)); return

    sub_buckets, raw_buckets, evstats = build_profiles(rows)
    out.update(evstats)

    gate_ok = (evstats["matched_days_min"] >= MIN_MATCHED_DAYS
               and len(summarise(sub_buckets)) == 24)
    comp = evstats["ev_comparator_kwh"]
    if comp > 0.05:
        ratio = evstats["ev_kwh_removed"] / comp
        out["ev_removal_ratio"] = round(ratio, 3)
        out["ratio_ok"] = RATIO_LO <= ratio <= RATIO_HI
    else:                                            # nothing charged: vacuous pass
        out["ev_removal_ratio"] = None
        out["ratio_ok"] = True
    out["ev_subtracted"] = bool(gate_ok)
    out["min_matched_days_required"] = MIN_MATCHED_DAYS

    profile = summarise(sub_buckets if gate_ok else raw_buckets)
    if len(profile) < 12:
        out.update(error="insufficient profile coverage: %d hours" % len(profile),
                   projected_kwh=None, hours_covered=len(profile))
        print(json.dumps(out)); return

    out["start_hour"] = round(start_pos, 3)
    out["hours_covered"] = len(profile)
    out["samples_min"] = min(p[2] for p in profile.values())
    out["projected_kwh"] = integrate(profile, start_pos, hours, 0)
    out["projected_kwh_mean"] = integrate(profile, start_pos, hours, 1)
    out["profile_kw_median"] = {str(h): round(profile[h][0], 3)
                                for h in sorted(profile)}
    print(json.dumps(out))


if __name__ == "__main__":
    main()
