#!/usr/bin/env python3
"""Brain4.1 tranche (parcel) cost-basis engine.

Shadow deployment (Phase 1, 2026-07-15): this computes a per-parcel ledger in
parallel with the existing blended cost basis. It does NOT feed the decision
layer yet — the sell bar still uses the blended basis until the shadow period
completes. See docs/brain_v4/brain4.1-tranche-cost-basis-design.md.

State lives in a JSON ledger file the engine fully owns; a summary JSON is
written each tick for a Home Assistant command_line sensor to read. All list
logic (append / consume-by-policy / merge / reconcile) is here in tested
Python rather than Jinja.

Sign convention and inputs mirror the live cost-basis automation
(brain4_economics.yaml): magnitude from SoC*capacity (the 2026-07-15
counter-mismatch fix), marginal charge cost = grid_share*import +
solar_share*forgone_feed_in.
"""

import argparse
import json
import os
import sys
import time

# Defaults (overridable via CLI); mirror the live HA input_numbers.
DEF_RTE = 0.88
DEF_FRICTION = 0.03
DEF_SPREAD = 0.03
DEF_ANCHOR_CAP = 0.08

MERGE_EPS = 0.005      # merge tranches whose cost is within 0.5c
MAX_TRANCHES = 20
DRIFT_THRESHOLD = 3.0  # kWh; scale-reconcile beyond this
MIN_DELTA = 0.05       # kWh; ignore sub-noise ticks
MAX_DELTA = 5.0        # kWh; ignore implausible single-tick jumps

# Plausibility floor on the ABSOLUTE SoC reading (2026-07-17).
# The FoxESS Fox floor keeps the battery well above this (min_soc 7-10% of
# ~40 kWh = 2.8-4 kWh), so anything below this is not a real battery state —
# it means the source sensor is unavailable and HA templating coerced it to 0.
# On 2026-07-17 the inverter's RS485 link dropped for ~24 min; fox_battery_soc
# went `unavailable` -> soc_kwh arrived as 0.0. MAX_DELTA correctly ignored the
# resulting -21 kWh delta, but nothing guarded the ABSOLUTE value, so
# reconcile() faithfully scaled every tranche to zero and the ledger was
# destroyed and re-seeded. Guard the absolute reading, not just the delta.
MIN_VALID_SOC_KWH = 1.0

SELL_MODES = {"Force Discharge", "Feed-in First"}


# ---- derived quantities -------------------------------------------------

def total_kwh(tranches):
    return round(sum(t["kwh"] for t in tranches), 6)


def blended_basis(tranches):
    tk = sum(t["kwh"] for t in tranches)
    if tk <= 0:
        return 0.0
    return sum(t["kwh"] * t["cost"] for t in tranches) / tk


def cheapest_cost(tranches):
    live = [t["cost"] for t in tranches if t["kwh"] > 1e-9]
    return min(live) if live else 0.0


def dearest_cost(tranches):
    live = [t["cost"] for t in tranches if t["kwh"] > 1e-9]
    return max(live) if live else 0.0


def sellable_kwh(tranches, export_price, rte, friction, spread):
    """kWh whose per-parcel cost clears the profitable-sell bar at export_price.

    A parcel at cost C is profitable at export P iff P >= C/rte + friction +
    spread  <=>  C <= (P - friction - spread) * rte.
    """
    ceiling = (export_price - friction - spread) * rte
    return round(sum(t["kwh"] for t in tranches if t["cost"] <= ceiling), 6)


# ---- mutations ----------------------------------------------------------

def append_charge(tranches, kwh, cost, ts):
    if kwh > 1e-9:
        tranches.append({"kwh": round(kwh, 6), "cost": round(cost, 6),
                         "born": int(ts)})


def consume(tranches, amount, cheapest_first):
    """Remove `amount` kWh, cheapest-first (sell) or dearest-first (self-use).

    Returns kWh that could not be satisfied (0 in the normal case).
    """
    if amount <= 0:
        return 0.0
    order = sorted(tranches, key=lambda t: t["cost"], reverse=not cheapest_first)
    remaining = amount
    for t in order:
        if remaining <= 1e-9:
            break
        take = min(t["kwh"], remaining)
        t["kwh"] = round(t["kwh"] - take, 6)
        remaining -= take
    tranches[:] = [t for t in tranches if t["kwh"] > 1e-9]
    return round(max(remaining, 0.0), 6)


def merge(tranches, eps=MERGE_EPS, max_count=MAX_TRANCHES):
    """Collapse near-equal-cost parcels, then bound the count."""
    if not tranches:
        return
    # Pass 1: merge consecutive (by cost) parcels within eps.
    tranches.sort(key=lambda t: t["cost"])
    merged = [dict(tranches[0])]
    for t in tranches[1:]:
        last = merged[-1]
        if abs(t["cost"] - last["cost"]) <= eps:
            new_kwh = last["kwh"] + t["kwh"]
            last["cost"] = ((last["kwh"] * last["cost"] + t["kwh"] * t["cost"])
                            / new_kwh) if new_kwh > 0 else last["cost"]
            last["kwh"] = new_kwh
            last["born"] = min(last["born"], t["born"])
        else:
            merged.append(dict(t))
    # Pass 2: if still over the cap, merge the closest-cost neighbours.
    while len(merged) > max_count:
        gaps = [(merged[i + 1]["cost"] - merged[i]["cost"], i)
                for i in range(len(merged) - 1)]
        _, i = min(gaps)
        a, b = merged[i], merged[i + 1]
        nk = a["kwh"] + b["kwh"]
        a["cost"] = (a["kwh"] * a["cost"] + b["kwh"] * b["cost"]) / nk if nk > 0 else a["cost"]
        a["kwh"] = nk
        a["born"] = min(a["born"], b["born"])
        del merged[i + 1]
    for t in merged:
        t["kwh"] = round(t["kwh"], 6)
        t["cost"] = round(t["cost"], 6)
    tranches[:] = merged


def reconcile(tranches, target_kwh, threshold=DRIFT_THRESHOLD):
    """Scale the ledger to the SoC-derived magnitude if drift exceeds threshold.

    Returns True if a seed is required (ledger empty but battery isn't).
    """
    tk = total_kwh(tranches)
    if target_kwh > 0.5 and tk <= 1e-6:
        return True  # caller must seed
    if tk > 1e-6 and abs(tk - target_kwh) > threshold:
        scale = target_kwh / tk
        for t in tranches:
            t["kwh"] = round(t["kwh"] * scale, 6)
        tranches[:] = [t for t in tranches if t["kwh"] > 1e-9]
    return False


def seed(tranches, soc_kwh, seed_basis, ts):
    tranches[:] = []
    basis = seed_basis if seed_basis and seed_basis > 0 else DEF_ANCHOR_CAP
    if soc_kwh > 1e-6:
        tranches.append({"kwh": round(soc_kwh, 6), "cost": round(basis, 6),
                         "born": int(ts)})


# ---- tick orchestration -------------------------------------------------

def apply_tick(state, soc_kwh, import_price, export_price, grid_share, mode,
               seed_basis, ts, force_reset=False):
    tranches = state.setdefault("tranches", [])
    last = state.get("last_soc_kwh")

    # Guard the ABSOLUTE reading: an unavailable source sensor arrives as 0.0.
    # Skip the tick entirely — do not consume, do not reconcile, and do not
    # advance last_soc_kwh (so the next valid tick computes its delta against
    # the last GOOD reading rather than against a bogus zero).
    if soc_kwh < MIN_VALID_SOC_KWH:
        state["last_skipped"] = int(ts)
        state["last_skip_reason"] = "invalid_soc_kwh=%.3f" % soc_kwh
        return state

    if force_reset or last is None:
        seed(tranches, soc_kwh, seed_basis, ts)
    else:
        delta = soc_kwh - last
        if abs(delta) <= MAX_DELTA:  # ignore implausible jumps
            if delta > MIN_DELTA:
                gs = min(max(grid_share, 0.0), 1.0)
                marginal = gs * import_price + (1.0 - gs) * export_price
                append_charge(tranches, delta, marginal, ts)
            elif delta < -MIN_DELTA:
                consume(tranches, -delta, cheapest_first=(mode in SELL_MODES))
        if reconcile(tranches, soc_kwh):
            seed(tranches, soc_kwh, seed_basis, ts)

    merge(tranches)
    state["last_soc_kwh"] = round(soc_kwh, 6)
    state["last_update"] = int(ts)
    return state


def summarize(state, export_price, rte, friction, spread):
    tr = state.get("tranches", [])
    return {
        "blended_basis": round(blended_basis(tr), 5),
        "cheapest_cost": round(cheapest_cost(tr), 5),
        "dearest_cost": round(dearest_cost(tr), 5),
        "total_kwh": total_kwh(tr),
        "tranche_count": len(tr),
        "sellable_kwh_now": sellable_kwh(tr, export_price, rte, friction, spread),
        "last_update": state.get("last_update", 0),
    }


# ---- I/O ----------------------------------------------------------------

def load_state(path):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"tranches": [], "last_soc_kwh": None, "last_update": 0}


def write_atomic(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    os.replace(tmp, path)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--soc-kwh", type=float, required=True)
    p.add_argument("--import-price", type=float, default=0.0)
    p.add_argument("--export-price", type=float, default=0.0)
    p.add_argument("--grid-share", type=float, default=0.0)
    p.add_argument("--mode", default="Self Use")
    p.add_argument("--seed-basis", type=float, default=DEF_ANCHOR_CAP)
    p.add_argument("--rte", type=float, default=DEF_RTE)
    p.add_argument("--friction", type=float, default=DEF_FRICTION)
    p.add_argument("--spread", type=float, default=DEF_SPREAD)
    p.add_argument("--ledger", default="/config/brain4_ledger.json")
    p.add_argument("--summary", default="/config/brain4_ledger_summary.json")
    p.add_argument("--reset", action="store_true")
    args = p.parse_args(argv)

    ts = time.time()
    state = load_state(args.ledger)
    apply_tick(state, args.soc_kwh, args.import_price, args.export_price,
               args.grid_share, args.mode, args.seed_basis, ts,
               force_reset=args.reset)
    write_atomic(args.ledger, state)
    summary = summarize(state, args.export_price, args.rte, args.friction,
                        args.spread)
    write_atomic(args.summary, summary)
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
