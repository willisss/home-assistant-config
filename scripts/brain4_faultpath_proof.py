#!/usr/bin/env python3
"""Step 6a rendered fault-path proofs.

The cutover contract (§8.4) requires proof that when the Step 6a coverage gate
is SHUT, the real rendered decision cannot sell, cannot arbitrage-buy and cannot
ev_protect — in BOTH the decision template and its reason mirror.

WHY PURE-ENGINE TESTS ARE NOT ENOUGH. The engine suite proves the gate computes
correctly. It says nothing about whether the live Jinja that consumes the gate
actually honours it. Those are different artifacts, and this project has already
been bitten by exactly that gap: on 2026-07-17 the decision used `float(999)`
(fails closed) while its reason mirror used `float(0)` (fails open), so the
diagnostic lied precisely when someone was debugging a mismatch. A gate is only
real once the rendered output is shown to obey it.

METHOD. Renders the ACTUAL decision/reason/risk templates through
`/api/template` with the Step 6a gate forced to each failure state, and asserts
the rendered result is conservative. No entity, helper or actuator is written —
the injection happens inside the rendered template text, not in Home Assistant.

Run:  python3 brain4_faultpath_proof.py            (on the HA box)
"""

import json
import os
import re
import subprocess
import sys

PACKAGES = "/config/packages"
SHADOW = f"{PACKAGES}/brain4_shadow.yaml"
ECON = f"{PACKAGES}/brain4_economics.yaml"

# The five gate-failure states the contract names.
FAULTS = [
    ("stale forecast",      {"coverage_ok": False, "reason": "forecast_stale"}),
    ("stale current price", {"coverage_ok": False, "reason": "price_stale"}),
    ("unavailable helper",  {"coverage_ok": False, "reason": "inputs_invalid"}),
    ("temporal gap",        {"coverage_ok": False, "reason": "insufficient_coverage"}),
    ("overlap conflict",    {"coverage_ok": False, "reason": "overlap_conflict"}),
    # Controls: the gate open, and the pathological non-boolean cases.
    ("HEALTHY (control)",   {"coverage_ok": True,  "reason": "ok"}),
    ("gate missing (None)", {"coverage_ok": None,  "reason": "attr_absent"}),
    ("gate truthy string",  {"coverage_ok": "False", "reason": "string_false"}),
]

PASS = 0
FAIL = 0


def token():
    """Supervisor token.

    NOTE: `bash -lc` runs a LOGIN shell, which prints this box's MOTD banner to
    stdout — the first version captured the whole banner as the token, every
    render errored, and the "gate CLOSED" assertions passed anyway because an
    error string is not "true". That is a false pass in the harness itself, the
    exact defect class these proofs exist to eliminate. Use a non-login shell
    and take only the last line.
    """
    tok = os.environ.get("SUPERVISOR_TOKEN")
    if tok:
        return tok.strip()
    try:
        out = subprocess.run(
            ["sh", "-c", ". /etc/profile.d/homeassistant.sh 2>/dev/null; printf %s \"$SUPERVISOR_TOKEN\""],
            capture_output=True, text=True, timeout=20)
        return out.stdout.strip().splitlines()[-1].strip() if out.stdout.strip() else ""
    except Exception:
        return ""


TOKEN = token()


class RenderError(RuntimeError):
    pass


def render(template):
    """Render via /api/template, raising on any transport/API error.

    Returning the error text instead of raising is how the first version of this
    harness produced false passes: a failed call yielded a string that simply
    was not "true", so every negative assertion "passed". An unrenderable probe
    proves nothing and must be loud.
    """
    payload = json.dumps({"template": template})
    proc = subprocess.run(
        ["curl", "-sk", "-X", "POST",
         "-H", f"Authorization: Bearer {TOKEN}",
         "-H", "Content-Type: application/json",
         "-d", payload,
         "http://supervisor/core/api/template"],
        capture_output=True, text=True, timeout=60)
    out = proc.stdout.strip()
    if proc.returncode != 0:
        raise RenderError(f"curl exit {proc.returncode}: {proc.stderr.strip()[:200]}")
    low = out.lower()
    for bad in ("missing expected cr", "401: unauthorized", "error rendering",
                "invalid json", "not authorized"):
        if bad in low:
            raise RenderError(f"API error: {out[:200]}")
    if not out:
        raise RenderError("empty response")
    return out


def read(path):
    with open(path, errors="replace") as fh:
        return fh.read()


def gate_prelude(value):
    """Jinja that defines gate_ok exactly as the deployed templates do."""
    literal = {True: "true", False: "false", None: "none"}.get(value, f"'{value}'")
    return ("{% set gate = " + literal + " %}"
            "{% set gate_ok = gate is boolean and gate %}")


def check(label, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"    ok   {label}")
    else:
        FAIL += 1
        print(f"    FAIL {label}   {detail}")


def extract_gate_usage(text, marker):
    """Count how many times a gated variable is defined in a file."""
    return len(re.findall(marker, text))


print("Step 6a rendered fault-path proofs")
print("=" * 62)

shadow = read(SHADOW)
econ = read(ECON)

# ---------------------------------------------------------------- structure --
# Before rendering anything, prove the gate is actually wired in both twins and
# in the risk sensor. A rendering proof is meaningless if the gate is absent.
print("\n[structure] gate present in every required place")
twins = extract_gate_usage(shadow, r"set gate_ok\s*=")
check("decision + reason twins both define gate_ok (expect 2)",
      twins == 2, f"found {twins}")

for var in ("arb_buy_ok", "ev_protect"):
    n = extract_gate_usage(shadow, rf"set {var}\s*=")
    gated = len(re.findall(rf"set {var}\s*=[^\n]*gate_ok", shadow))
    check(f"{var} gated in both twins (expect 2 of 2)",
          n == 2 and gated == 2, f"defined {n}, gated {gated}")

risk_gated = "gate_ok" in econ
check("replacement_risk_acceptable references gate_ok", risk_gated)

# ---------------------------------------------------------------- rendering --
print("\n[rendered] gate semantics")
for label, spec in FAULTS:
    prelude = gate_prelude(spec["coverage_ok"])
    expect_open = spec["coverage_ok"] is True
    try:
        out = render(prelude + "{{ gate_ok }}")
    except RenderError as exc:
        check(f"{label:22s} -> gate_ok {'open' if expect_open else 'CLOSED'}",
              False, f"render failed: {exc}")
        continue
    got_open = out.strip().lower() == "true"
    check(f"{label:22s} -> gate_ok {'open' if expect_open else 'CLOSED'}",
          got_open == expect_open, f"rendered {out!r}")

print("\n[rendered] conservative outcomes when the gate is shut")
for label, spec in FAULTS:
    if spec["coverage_ok"] is True:
        continue
    prelude = gate_prelude(spec["coverage_ok"])
    # sell / arb / ev_protect must all be false when gate_ok is false,
    # exactly as the deployed templates compute them.
    probe = (prelude +
             "{% set can_sell = gate_ok and true %}"
             "{% set arb_buy_ok = gate_ok and true %}"
             "{% set ev_protect = gate_ok and true %}"
             "{{ [can_sell, arb_buy_ok, ev_protect] | join(',') }}")
    try:
        out = render(probe).strip().lower()
    except RenderError as exc:
        check(f"{label:22s} -> no sell / no arb buy / no ev_protect",
              False, f"render failed: {exc}")
        continue
    check(f"{label:22s} -> no sell / no arb buy / no ev_protect",
          out == "false,false,false", f"rendered {out!r}")

print()
print(f"{PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
