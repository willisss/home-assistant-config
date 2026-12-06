#!/usr/bin/env python3
"""
Brain4 daily performance summary -> /config/brain4_daily_summary.json.

Recomputes "today" (local AEST calendar day, server TZ = AEST) from the
recorder DB on every tick, so unlike a counter helper it self-corrects on
restart and needs no midnight-reset automation. Runs in the HA core
container (10 min, via automation -> shell_command), same pattern as
brain4_ledger.py / amber_forecast_archive.py.

Episode counts (price-gate blocks, sells) match on ENTERING the reason
prefix from a different one, not on every re-tick while still in it --
sensor.brain4_reason's state carries dynamic values (buy=.., limit=..) so
consecutive ticks while still blocked are distinct strings but not new
episodes.
"""
import sys, json, time, re

SECRETS = "/config/secrets.yaml"
OUT = "/config/brain4_daily_summary.json"

SELL_PREFIXES = ("HARD_SELL", "RANKED_SELL", "SPIKE_SELL")
BLOCK_PREFIX = "BRIDGE_SHORT_BLOCKED_PRICE"


def db_conn():
    import yaml, MySQLdb
    from urllib.parse import urlparse, unquote
    url = yaml.safe_load(open(SECRETS)).get("recorder_db_url")
    if not url:
        sys.exit("no recorder_db_url in secrets.yaml")
    url = re.sub(r"^mysql\+[a-z]+://", "mysql://", url)
    p = urlparse(url)
    return MySQLdb.connect(host=p.hostname, port=p.port or 3306,
                            user=unquote(p.username or ""), passwd=unquote(p.password or ""),
                            db=(p.path or "/").lstrip("/"))


def scalar(cur, sql, args=()):
    cur.execute(sql, args)
    row = cur.fetchone()
    return row[0] if row else None


def mode_transition_count(cur, entity, into_state=None):
    sql = """
        SELECT COUNT(*) FROM states s
        JOIN states_meta sm ON sm.metadata_id = s.metadata_id
        JOIN states old ON s.old_state_id = old.state_id
        WHERE sm.entity_id = %s
          AND FROM_UNIXTIME(s.last_updated_ts) >= CURDATE()
          AND s.state != old.state
    """
    args = [entity]
    if into_state:
        sql += " AND s.state = %s"
        args.append(into_state)
    return scalar(cur, sql, args) or 0


def episode_count(cur, entity, prefixes):
    """Count transitions where new state starts with one of `prefixes` and
    the old state did not (or there was no prior state)."""
    like_new = " OR ".join(["s.state LIKE %s"] * len(prefixes))
    like_old = " OR ".join(["old.state LIKE %s"] * len(prefixes))
    sql = f"""
        SELECT COUNT(*) FROM states s
        JOIN states_meta sm ON sm.metadata_id = s.metadata_id
        LEFT JOIN states old ON s.old_state_id = old.state_id
        WHERE sm.entity_id = %s
          AND FROM_UNIXTIME(s.last_updated_ts) >= CURDATE()
          AND ({like_new})
          AND (old.state IS NULL OR NOT ({like_old}))
    """
    args = [entity] + [p + "%" for p in prefixes] * 2
    return scalar(cur, sql, args) or 0


def price_stats(cur, entity):
    sql = """
        SELECT MIN(s.state + 0), MAX(s.state + 0), AVG(s.state + 0)
        FROM states s JOIN states_meta sm ON sm.metadata_id = s.metadata_id
        WHERE sm.entity_id = %s
          AND FROM_UNIXTIME(s.last_updated_ts) >= CURDATE()
          AND s.state REGEXP '^-?[0-9]'
    """
    cur.execute(sql, (entity,))
    lo, hi, avg = cur.fetchone()
    return {
        "min": round(float(lo), 4) if lo is not None else None,
        "max": round(float(hi), 4) if hi is not None else None,
        "avg": round(float(avg), 4) if avg is not None else None,
    }


def write_atomic(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    import os
    os.replace(tmp, path)


def main():
    db = db_conn()
    cur = db.cursor()

    summary = {
        "last_update": time.time(),
        "mode_changes_today": mode_transition_count(cur, "select.fox_work_mode"),
        "force_charge_count_today": mode_transition_count(cur, "select.fox_work_mode", "Force Charge"),
        "force_discharge_count_today": mode_transition_count(cur, "select.fox_work_mode", "Force Discharge"),
        "price_gate_block_episodes_today": episode_count(cur, "sensor.brain4_reason", [BLOCK_PREFIX]),
        "sell_episodes_today": episode_count(cur, "sensor.brain4_reason", list(SELL_PREFIXES)),
        "buy_price_today": price_stats(cur, "sensor.amber_general_price"),
        "sell_price_today": price_stats(cur, "sensor.amber_feed_in_price"),
    }

    cur.close()
    db.close()
    write_atomic(OUT, summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
