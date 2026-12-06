#!/usr/bin/env python3
"""
Brain4 ranked buy/sell window engine -> JSON on stdout (command_line sensor).

STATUS: SHADOW ONLY (2026-07-23, Step 4 of the reviewed cutover plan).
`sensor.brain4_ranked_shadow` feeds no live decision or actuator. It is observed
only by the unified scorecard and the EV-recovery comparison surface. The
incumbent ranked windows in
brain4_economics.yaml remain the live (never-asserting) implementation until
Step 6b activates this engine's buy side after a >=3-day soak + replay evidence.
The sell side is ADVISORY-ONLY until the separate Step 6c approval.

WHY AN ENGINE, NOT A TEMPLATE
-----------------------------
The incumbent template ranked windows have never asserted in 30 retained days,
for two structural reasons found 2026-07-23:
  (1) Amber's `nem_date` is the interval END, with REAL durations mixed 5/30
      minutes (`duration` key) — the template treated it as a start + 30 min.
  (2) The `forecasts` array EXCLUDES the current interval, so any
      timestamp-containment test against it can never match "now".
Beyond parsing, correct scheduling needs MEMORY: a stable day budget (top-N
half-hours re-ranked over a shrinking future erodes into far more than N), an
enter/exit hysteresis, and spent-minute accounting across restarts. Templates
cannot hold state; this engine persists it in /config/brain4_ranked_state.json.

SEMANTICS (frozen by five review rounds — see the plan file / session log)
--------------------------------------------------------------------------
* Candidates = the CURRENT interval (from the price sensor's own exact
  start_time/end_time/duration attributes — verified present live) merged with
  future forecast rows, all parsed on true boundaries; only intervals whose
  LOCAL (Brisbane, fixed +10) start date is TODAY compete for today's budget.
* Day-anchored minute budget  B = rank_slots x 30  per side per local day.
* spent_minutes: wall-clock minutes the latch was ON, accrued each evaluation
  from last_eval_ts — which deliberately INCLUDES restart downtime while the
  latch was on (the inverter holds its mode while HA is down; counting it is
  conservative against over-buying). Resets at the local day boundary.
* remaining = max(B - spent, 0).
* better_minutes (buy) = total duration of eligible candidates that are
  strictly cheaper, OR equal-priced with an earlier start, than the current
  interval. (Sell mirrors: dearer, or equal and earlier.)
* ENTER:  current eligible (price <= buy_limit / >= sell_soft) AND
          better_minutes < remaining.
* EXIT:   not eligible, OR better_minutes >= remaining + 30 (one-block
          hysteresis so slot-boundary churn cannot flap the window).
* rank = better_minutes // 30 + 1 while in-window, else 0.
* Overspend is bounded by construction at B + one hysteresis block (30 min);
  the replay harness asserts this against history.

FAIL-CLOSED RULES
-----------------
* Forecast attrs older than STALE_FORECAST_S, or missing/invalid inputs ->
  in_window false, reason says why.
* First run (no state file) = BOOTSTRAP: evaluate, persist, but force
  in_window false for that one run ("fail closed until first full evaluation").
* Corrupt state file -> set aside as .corrupt-<ts>, then behave as bootstrap
  with reason=corrupt_reset. Never silently overwrite evidence.
* State writes are atomic (tempfile + rename) under an fcntl lock; a dead
  engine cannot pin in_window true because the surface template independently
  requires generated_ts fresh AND now inside the reported current interval.

TIME FRAME: Brisbane has no DST; LOCAL_TZ is fixed +10, matching the recorder
server's AEST frame used everywhere else in this system.
"""
import sys, os, json, re, argparse, datetime, tempfile

LOCAL_TZ = datetime.timezone(datetime.timedelta(hours=10))
SECRETS = "/config/secrets.yaml"
STATE_FILE_DEFAULT = "/config/brain4_ranked_state.json"
STALE_FORECAST_S = 900
HYSTERESIS_MIN = 30
EXIT_PRICE_MARGIN = 0.02   # latch releases only past limit±margin (anti limit-hover churn)
MIN_HOLD_MIN = 20          # better-minutes exits wait this long after entry…
REENTRY_REFRACTORY_MIN = 20  # …and re-entry waits this long after any exit.
# Replay of 30 real days showed forecast REPRICING (not limit hover) swinging
# better_min across the exit threshold repeatedly — up to 24 transitions/day.
# A minutes-deadband cannot damp that (a 1c forecast move re-classifies hours
# of slots at once); time hysteresis can: min 40-min cycle bounds flips across
# even an all-day volatile tape (worst replay day: 16 flips at 15-min constants,
# under the <15/day ceiling at 20-min). Safety exits (price past margin, budget exhausted, stale) are
# NEVER delayed by the hold.
STATE_VERSION = 1

KNOB_DEFAULTS = {  # match the incumbent templates' defaults
    "buy_limit": 0.20, "rank_buy_slots": 6,
    "sell_soft_limit": 0.15, "rank_sell_slots": 6,
}

# ─────────────────────────── pure core (unit-tested) ───────────────────────────

def parse_iso(ts):
    if not ts:
        return None
    try:
        d = datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def parse_interval(row):
    """Amber row (forecast or current-price attrs) -> interval dict or None.
    True boundaries preferred; nem_date is an interval END (fallback only)."""
    dur = row.get("duration")
    try:
        dur = int(dur) if dur is not None else None
    except (TypeError, ValueError):
        dur = None
    start = parse_iso(row.get("start_time"))
    end = parse_iso(row.get("end_time"))
    nem_end = parse_iso(row.get("nem_date"))
    if dur is None:
        dur = 30
    if end is None:
        end = nem_end
    if start is None and end is not None:
        start = end - datetime.timedelta(minutes=dur)
    if start is None or end is None:
        return None
    # Amber starts land at :00:01 — normalise to the true boundary so duration
    # arithmetic and containment don't wobble by a second.
    if start.second == 1:
        start = start.replace(second=0)
    try:
        price = float(row["per_kwh"])
    except (KeyError, TypeError, ValueError):
        return None
    return {"start": start, "end": end, "dur": max(int(round((end - start).total_seconds() / 60)), 1),
            "price": price}


def local_day(dt):
    return dt.astimezone(LOCAL_TZ).date().isoformat()


def evaluate_side(side_prev, current, candidates, limit, budget_min, eligible_fn, better_fn,
                  exit_ok_fn=None, now_ts=None):
    """One side (buy or sell). side_prev: {'latched': bool, 'spent_min': float}.
    candidates EXCLUDE the current interval. Returns (new_side, result).

    exit_ok_fn is the WIDER eligibility used only to release a latch: replay of
    30 real days showed price hovering at the limit flips plain eligibility
    every 5-min repricing (up to 24 transitions/day), so entry is strict but
    exit tolerates EXIT_PRICE_MARGIN beyond the limit."""
    cur_ok = current is not None and eligible_fn(current["price"], limit)
    cur_exit_ok = current is not None and (exit_ok_fn or eligible_fn)(current["price"], limit)
    better = 0
    for c in candidates:
        if not eligible_fn(c["price"], limit):
            continue
        if current is not None and better_fn(c, current):
            better += c["dur"]
    spent = side_prev.get("spent_min", 0.0)
    remaining = max(budget_min - spent, 0.0)
    latched = bool(side_prev.get("latched", False))
    was_latched = latched
    since = side_prev.get("since_ts")
    held_min = 1e9 if (since is None or now_ts is None) else max((now_ts - float(since)) / 60.0, 0.0)
    # Hard stop at B, not B+30: the same replay showed restart gaps while
    # latched overshooting a B+30 stop to 235 min. Stopping at B keeps the
    # true asserted bound at B + (one evaluation gap), inside the reviewed
    # B+30 allowance instead of consuming it as an extra grant.
    budget_exhausted = spent >= budget_min
    if latched:
        safety_exit = (not cur_exit_ok) or budget_exhausted
        threshold_exit = better >= remaining + HYSTERESIS_MIN
        if safety_exit or (threshold_exit and held_min >= MIN_HOLD_MIN):
            latched = False
    else:
        if (cur_ok and better < remaining and not budget_exhausted
                and held_min >= REENTRY_REFRACTORY_MIN):
            latched = True
    result = {
        "budget_exhausted": budget_exhausted,
        "in_window": latched,
        "eligible": cur_ok,
        "price": None if current is None else current["price"],
        "limit": limit,
        "budget_min": budget_min,
        "spent_min": round(spent, 1),
        "remaining_min": round(remaining, 1),
        "better_min": better,
        "rank": (better // 30) + 1 if latched else 0,
    }
    new_since = (now_ts if (latched != was_latched and now_ts is not None)
                 else side_prev.get("since_ts"))
    return {"latched": latched, "spent_min": spent, "since_ts": new_since}, result


def build_schedule(candidates, current, limit, remaining, eligible_fn, sort_key, cap=16):
    """Cheapest(-or-dearest)-first selection to fill `remaining` minutes, for
    display/consumers. Keeps the historic time/price contract, adds exact keys."""
    pool = [c for c in (candidates + ([current] if current else []))
            if eligible_fn(c["price"], limit)]
    pool.sort(key=sort_key)
    out, acc = [], 0.0
    for c in pool:
        if acc >= remaining or len(out) >= cap:
            break
        out.append({
            "time": c["start"].astimezone(LOCAL_TZ).isoformat(),
            "price": c["price"],
            "start_time": c["start"].isoformat(),
            "end_time": c["end"].isoformat(),
            "duration_min": c["dur"],
        })
        acc += c["dur"]
    return out


def evaluate(state, now_utc, cur_buy, cur_sell, fc_buy, fc_sell, knobs,
             forecast_age_s, bootstrap_reason=None):
    """Full evaluation. state is the persisted dict (validated); returns
    (new_state, output). Pure: no IO."""
    today = local_day(now_utc)
    now_ts = now_utc.timestamp()
    reason = []

    # day rollover: budget renews, spent resets; latches re-derived this eval
    if state.get("day") != today:
        if state.get("day") is not None:
            reason.append("day_rollover")
        state = {**state, "day": today,
                 "buy": {"latched": state.get("buy", {}).get("latched", False), "spent_min": 0.0},
                 "sell": {"latched": state.get("sell", {}).get("latched", False), "spent_min": 0.0}}

    # spent accrual since last evaluation (includes downtime while latched)
    last = state.get("last_eval_ts")
    if last:
        elapsed_min = max(0.0, min((now_ts - float(last)) / 60.0, 24 * 60.0))
        for side in ("buy", "sell"):
            if state.get(side, {}).get("latched"):
                state[side]["spent_min"] = state[side].get("spent_min", 0.0) + elapsed_min

    def in_today(iv):
        return local_day(iv["start"]) == today

    cand_buy = [iv for iv in fc_buy if in_today(iv)]
    cand_sell = [iv for iv in fc_sell if in_today(iv)]

    stale = forecast_age_s is None or forecast_age_s > STALE_FORECAST_S
    if stale:
        reason.append("stale_forecast")
    if cur_buy is None:
        reason.append("no_current_buy_interval")
    if cur_sell is None:
        reason.append("no_current_sell_interval")

    buy_budget = int(knobs["rank_buy_slots"]) * 30
    sell_budget = int(knobs["rank_sell_slots"]) * 30

    b_eligible = lambda p, lim: p <= lim
    s_eligible = lambda p, lim: p >= lim
    b_better = lambda c, cur: (c["price"] < cur["price"]
                               or (c["price"] == cur["price"] and c["start"] < cur["start"]))
    s_better = lambda c, cur: (c["price"] > cur["price"]
                               or (c["price"] == cur["price"] and c["start"] < cur["start"]))

    b_exit_ok = lambda p, lim: p <= lim + EXIT_PRICE_MARGIN
    s_exit_ok = lambda p, lim: p >= lim - EXIT_PRICE_MARGIN
    new_buy, res_buy = evaluate_side(state.get("buy", {}), cur_buy, cand_buy,
                                     knobs["buy_limit"], buy_budget, b_eligible, b_better,
                                     exit_ok_fn=b_exit_ok, now_ts=now_ts)
    new_sell, res_sell = evaluate_side(state.get("sell", {}), cur_sell, cand_sell,
                                       knobs["sell_soft_limit"], sell_budget, s_eligible, s_better,
                                       exit_ok_fn=s_exit_ok, now_ts=now_ts)

    fail_closed = bool(stale or bootstrap_reason)
    prev_latched = {"buy": bool(state.get("buy", {}).get("latched")),
                    "sell": bool(state.get("sell", {}).get("latched"))}
    def force_unlatch(side_dict, side_name):
        # Releasing an ESTABLISHED latch is a real transition -> arm the
        # refractory. Suppressing a brand-new entry (bootstrap/stale on the
        # same tick it would have entered) is not churn -> leave the clock
        # alone so the first real assertion isn't delayed 15 min.
        if side_dict["latched"] and prev_latched[side_name]:
            side_dict["since_ts"] = now_ts
        elif side_dict["latched"] and not prev_latched[side_name]:
            side_dict["since_ts"] = state.get(side_name, {}).get("since_ts")
        side_dict["latched"] = False
    if bootstrap_reason:
        reason.append(bootstrap_reason)
        force_unlatch(new_buy, "buy")
        force_unlatch(new_sell, "sell")
    if stale:
        force_unlatch(new_buy, "buy")
        force_unlatch(new_sell, "sell")
    if fail_closed:
        res_buy["in_window"] = False
        res_sell["in_window"] = False
        res_buy["rank"] = res_sell["rank"] = 0

    res_buy["schedule"] = build_schedule(cand_buy, cur_buy, knobs["buy_limit"],
                                         res_buy["remaining_min"], b_eligible,
                                         lambda c: (c["price"], c["start"]))
    res_sell["schedule"] = build_schedule(cand_sell, cur_sell, knobs["sell_soft_limit"],
                                          res_sell["remaining_min"], s_eligible,
                                          lambda c: (-c["price"], c["start"]))
    res_sell["advisory_only"] = True   # Step 6c approval required before any consumer

    new_state = {"version": STATE_VERSION, "day": today, "last_eval_ts": now_ts,
                 "buy": new_buy, "sell": new_sell}

    def cur_out(cur):
        if cur is None:
            return None
        return {"start_time": cur["start"].isoformat(), "end_time": cur["end"].isoformat(),
                "start_ts": cur["start"].timestamp(), "end_ts": cur["end"].timestamp(),
                "duration_min": cur["dur"], "price": cur["price"]}

    output = {
        "generated_at": now_utc.astimezone(LOCAL_TZ).isoformat(),
        "generated_ts": now_ts,
        "day": today,
        "status": "fail_closed" if fail_closed else "ok",
        "reason": ",".join(reason) if reason else "ok",
        "forecast_age_s": None if forecast_age_s is None else round(forecast_age_s, 1),
        "buy": res_buy,
        "sell": res_sell,
        "current_buy": cur_out(cur_buy),
        "current_sell": cur_out(cur_sell),
        "state_summary": "buy=%s sell=%s" % ("on" if res_buy["in_window"] else "off",
                                             "on" if res_sell["in_window"] else "off"),
    }
    return new_state, output


def validate_state(raw):
    """Return (state, bootstrap_reason). Distinguishes first-run bootstrap from
    corruption; caller sets corrupt files aside before calling with None."""
    if raw is None:
        return ({"version": STATE_VERSION, "day": None, "last_eval_ts": None,
                 "buy": {"latched": False, "spent_min": 0.0, "since_ts": None},
                 "sell": {"latched": False, "spent_min": 0.0, "since_ts": None}}, "bootstrap")
    try:
        assert isinstance(raw, dict) and raw.get("version") == STATE_VERSION
        for side in ("buy", "sell"):
            s = raw[side]
            assert isinstance(s["latched"], bool)
            float(s["spent_min"])
            if s.get("since_ts") is not None:
                float(s["since_ts"])
        if raw.get("last_eval_ts") is not None:
            float(raw["last_eval_ts"])
        return (raw, None)
    except (AssertionError, KeyError, TypeError, ValueError):
        return ({"version": STATE_VERSION, "day": None, "last_eval_ts": None,
                 "buy": {"latched": False, "spent_min": 0.0, "since_ts": None},
                 "sell": {"latched": False, "spent_min": 0.0, "since_ts": None}}, "corrupt_reset")


# ─────────────────────────────── live IO ───────────────────────────────

def load_state_file(path):
    """Returns (raw_or_None, set_aside_path_or_None)."""
    if not os.path.exists(path):
        return None, None
    try:
        with open(path) as fh:
            return json.load(fh), None
    except (json.JSONDecodeError, OSError):
        aside = "%s.corrupt-%d" % (path, int(datetime.datetime.now().timestamp()))
        try:
            os.rename(path, aside)
        except OSError:
            aside = None
        return "CORRUPT", aside


def save_state_atomic(path, state):
    import fcntl
    d = os.path.dirname(path) or "."
    lock_path = path + ".lock"
    with open(lock_path, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        fd, tmp = tempfile.mkstemp(dir=d, prefix=".ranked_state.")
        try:
            with os.fdopen(fd, "w") as fh:
                json.dump(state, fh)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
            fcntl.flock(lk, fcntl.LOCK_UN)


def db_conn():
    import yaml, MySQLdb
    from urllib.parse import urlparse, unquote
    url = yaml.safe_load(open(SECRETS)).get("recorder_db_url")
    if not url:
        raise RuntimeError("no recorder_db_url")
    url = re.sub(r"^mysql\+[a-z]+://", "mysql://", url)
    p = urlparse(url)
    return MySQLdb.connect(host=p.hostname, port=p.port or 3306,
                           user=unquote(p.username or ""), passwd=unquote(p.password or ""),
                           db=(p.path or "/").lstrip("/"))


def latest_attrs(cur, entity):
    cur.execute(
        """SELECT s.last_updated_ts, s.state, sa.shared_attrs
           FROM states s JOIN states_meta sm ON sm.metadata_id = s.metadata_id
           LEFT JOIN state_attributes sa ON sa.attributes_id = s.attributes_id
           WHERE sm.entity_id = %s AND s.state NOT IN ('unknown','unavailable','')
           ORDER BY s.last_updated_ts DESC LIMIT 1""", (entity,))
    r = cur.fetchone()
    if not r:
        return None, None, None
    ts, st, attrs = r
    try:
        attrs = json.loads(attrs) if attrs else {}
    except (TypeError, json.JSONDecodeError):
        attrs = {}
    return float(ts), st, attrs


def latest_float(cur, entity, default):
    ts, st, _ = latest_attrs(cur, entity)
    try:
        return float(st)
    except (TypeError, ValueError):
        return default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state-file", default=STATE_FILE_DEFAULT)
    args = ap.parse_args()

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    raw, aside = load_state_file(args.state_file)
    if raw == "CORRUPT":
        state, boot = validate_state(None)
        boot = "corrupt_reset"
    else:
        state, boot = validate_state(raw)

    try:
        conn = db_conn()
        cur = conn.cursor()
        fc_ts, _, fc_attrs = latest_attrs(cur, "sensor.amber_general_forecast")
        fs_ts, _, fs_attrs = latest_attrs(cur, "sensor.amber_feed_in_forecast")
        _, pb_state, pb_attrs = latest_attrs(cur, "sensor.amber_general_price")
        _, ps_state, ps_attrs = latest_attrs(cur, "sensor.amber_feed_in_price")
        knobs = {
            "buy_limit": latest_float(cur, "input_number.brain4_buy_limit",
                                      KNOB_DEFAULTS["buy_limit"]),
            "rank_buy_slots": latest_float(cur, "input_number.brain4_rank_buy_slots",
                                           KNOB_DEFAULTS["rank_buy_slots"]),
            "sell_soft_limit": latest_float(cur, "input_number.brain4_sell_soft_limit",
                                            KNOB_DEFAULTS["sell_soft_limit"]),
            "rank_sell_slots": latest_float(cur, "input_number.brain4_rank_sell_slots",
                                            KNOB_DEFAULTS["rank_sell_slots"]),
        }
        conn.close()
    except Exception as exc:
        out = {"generated_at": now_utc.astimezone(LOCAL_TZ).isoformat(),
               "generated_ts": now_utc.timestamp(), "status": "fail_closed",
               "reason": "db_error:%s" % type(exc).__name__,
               "buy": {"in_window": False}, "sell": {"in_window": False},
               "state_summary": "buy=off sell=off"}
        print(json.dumps(out))
        return

    def rows_to_intervals(attrs):
        out = []
        for r in (attrs or {}).get("forecasts", []) or []:
            iv = parse_interval(r)
            if iv:
                out.append(iv)
        return out

    def current_iv(state_val, attrs):
        row = dict(attrs or {})
        if "per_kwh" not in row:
            try:
                row["per_kwh"] = float(state_val)
            except (TypeError, ValueError):
                return None
        return parse_interval(row)

    forecast_age = None
    if fc_ts is not None:
        forecast_age = now_utc.timestamp() - fc_ts
    if fs_ts is not None:
        forecast_age = max(forecast_age or 0, now_utc.timestamp() - fs_ts)

    new_state, output = evaluate(
        state, now_utc,
        current_iv(pb_state, pb_attrs), current_iv(ps_state, ps_attrs),
        rows_to_intervals(fc_attrs), rows_to_intervals(fs_attrs),
        knobs, forecast_age, bootstrap_reason=boot)
    if aside:
        output["state_set_aside"] = aside

    try:
        save_state_atomic(args.state_file, new_state)
    except Exception as exc:
        output["status"] = "fail_closed"
        output["reason"] += ",state_write_failed:%s" % type(exc).__name__
        output["buy"]["in_window"] = False
        output["sell"]["in_window"] = False
    print(json.dumps(output))


if __name__ == "__main__":
    main()
