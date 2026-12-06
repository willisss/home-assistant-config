#!/usr/bin/env python3
"""Adversarial fault tests for brain4_scope_audit.py.

The scope audit exists to make a dangerous regression impossible to land
unnoticed. It has already been wrong twice — once as a pure-symbol assertion
that read no configuration, and once as a YAML reader that false-passed three
real attacks. So the audit itself needs tests, and they must be committed and
runnable, not described in prose.

Every case below is a REGRESSION THE GUARD MUST CATCH, or a control proving it
does not cry wolf. Three of them are the exact attacks from the 2026-07-31 17:57
review that the previous version passed.

Builds temporary config trees from the live/repo originals and runs the audit
against each with --config-root. Dependency-free.

Usage:  python3 test_brain4_scope_audit.py [--config-root /config]
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIT = HERE / "brain4_scope_audit.py"

PASS = 0
FAIL = 0


def source_root(argv):
    for i, a in enumerate(argv):
        if a == "--config-root" and i + 1 < len(argv):
            return Path(argv[i + 1])
        if a.startswith("--config-root="):
            return Path(a.split("=", 1)[1])
    return Path("/config") if Path("/config").is_dir() else HERE.parent


SRC = source_root(sys.argv[1:])

NEEDED = [
    "packages/brain4_shadow.yaml",
    "packages/brain4_replacement_v4_shadow.yaml",
    "packages/brain4_replacement_shadow.yaml",
    "packages/brain4_economics.yaml",
]


def build_tree(dst):
    (dst / "packages").mkdir(parents=True, exist_ok=True)
    for rel in NEEDED:
        src = SRC / rel
        if not src.is_file():
            return False
        shutil.copy(src, dst / rel)
    # Write a MINIMAL configuration.yaml rather than copying the real one.
    # The real file declares many includes that are not copied into the temp
    # tree; since the audit now fails closed on an unresolvable declared
    # include (correctly), copying it made every control fail. The harness must
    # supply a self-consistent tree — the strictness is the feature.
    (dst / "configuration.yaml").write_text(
        "homeassistant:\n  packages: !include_dir_merge_named packages\n")
    for extra in ("automations.yaml",):
        p = SRC / extra
        if p.is_file():
            shutil.copy(p, dst / extra)
    return True


def run_audit(root):
    proc = subprocess.run(
        [sys.executable, str(AUDIT), "--config-root", str(root)],
        capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def check(label, got, want, extra=""):
    global PASS, FAIL
    if got == want:
        PASS += 1
        print(f"  ok   {label}")
    else:
        FAIL += 1
        print(f"  FAIL {label}\n         {extra or f'got {got!r}, want {want!r}'}")


def case(label, mutate, want_exit, expect=None):
    """Build a fresh tree, optionally mutate it, assert verdict AND signature.

    `expect` is a substring the audit's output must contain. Checking the exit
    code alone lets an UNRELATED failure make a fault test pass — the test would
    then be green while the specific regression it names goes undetected. That is
    the same false-confidence this guard exists to remove, so every failing case
    asserts why it failed.
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if not build_tree(root):
            print(f"  SKIP {label} (source config not available at {SRC})")
            return
        if mutate:
            mutate(root)
        code, out = run_audit(root)
        if code != want_exit:
            check(label, code, want_exit,
                  extra=f"got exit {code}, want {want_exit}\n         output: {out.strip()[:300]}")
            return
        if expect and expect not in out:
            check(label, "signature-missing", "signature-present",
                  extra=f"exit {code} correct, but output lacked {expect!r}\n         output: {out.strip()[:300]}")
            return
        check(label, True, True)


def edit(path, fn):
    text = path.read_text(errors="replace")
    path.write_text(fn(text))


print(f"scope audit fault tests (source: {SRC})")

# --- control: unmodified config must PASS (guard must not cry wolf) ---------
case("control: unmodified config passes", None, 0)

# --- review attack 1: optional unique_id removed AND horizon repointed ------
# v2 keyed consumers on unique_id only, so deleting that line hid an active,
# dangerous template and the audit reported PASS.
def attack_unique_id_removed(root):
    p = root / "packages" / "brain4_shadow.yaml"
    edit(p, lambda t: t
         .replace("          unique_id: brain4_bridge_required_kwh\n", "")
         .replace("sensor.brain4_hours_until_refill",
                  "sensor.future_bridge_recovery_horizon"))
case("attack 1: unique_id removed + horizon repointed", attack_unique_id_removed, 1,
     expect="may have been repointed")

# unique_id removed but config otherwise intact must still verify via name
def attack_unique_id_only(root):
    p = root / "packages" / "brain4_shadow.yaml"
    edit(p, lambda t: t.replace(
        "          unique_id: brain4_bridge_required_kwh\n", ""))
case("attack 1b: unique_id removed alone still verifies by name",
     attack_unique_id_only, 0)

# --- review attack 2: consumer hidden in scripts.yaml ----------------------
def attack_scripts_yaml(root):
    (root / "scripts.yaml").write_text(
        "leak_probe:\n"
        "  alias: leak\n"
        "  sequence:\n"
        "    - service: notify.persistent_notification\n"
        "      data:\n"
        "        message: \"{{ states('sensor.brain4_replacement_v4_shadow') }}\"\n")
case("attack 2: Step 6a consumer in scripts.yaml", attack_scripts_yaml, 1,
     expect="scripts.yaml")

# --- review attack 3: empty / missing config root --------------------------
def attack_empty(root):
    for child in list(root.iterdir()):
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
case("attack 3: empty config root fails closed", attack_empty, 1,
     expect="package directory missing")

with tempfile.TemporaryDirectory() as tmp:
    missing = Path(tmp) / "does-not-exist"
    code, _ = run_audit(missing)
    check("attack 3b: nonexistent config root fails closed", code, 1)

def attack_no_packages(root):
    shutil.rmtree(root / "packages")
case("attack 3c: missing package dir fails closed", attack_no_packages, 1,
     expect="package directory missing")

# --- partial repoint: some references changed, not all ---------------------
def attack_partial_repoint(root):
    p = root / "packages" / "brain4_shadow.yaml"
    edit(p, lambda t: t.replace(
        "sensor.brain4_hours_until_refill", "sensor.some_other_horizon", 3))
case("attack 4: partial horizon repoint", attack_partial_repoint, 1,
     expect="references to sensor.brain4_hours_until_refill")

# --- bridge consumer pulls in a Step 6a entity -----------------------------
def attack_bridge_reads_step6a(root):
    p = root / "packages" / "brain4_shadow.yaml"
    edit(p, lambda t: t.replace(
        "          unique_id: brain4_bridge_available_kwh",
        "          unique_id: brain4_bridge_available_kwh\n"
        "          probe: sensor.brain4_replacement_shadow"))
case("attack 5: bridge consumer reads a Step 6a entity",
     attack_bridge_reads_step6a, 1,
     expect="pricing refill timing must never become bridge survival timing")

# --- pricing candidate reads the bridge horizon ----------------------------
def attack_candidate_reads_horizon(root):
    p = root / "packages" / "brain4_replacement_v4_shadow.yaml"
    edit(p, lambda t: t.replace(
        "      variables:",
        "      variables:\n        probe: sensor.brain4_hours_until_refill", 1))
case("attack 6: pricing candidate reads the bridge horizon",
     attack_candidate_reads_horizon, 1,
     expect="must compute its refill point internally")

# --- unrelated package references a Step 6a entity -------------------------
def attack_unrelated_ref(root):
    p = root / "packages" / "brain4_economics.yaml"
    edit(p, lambda t: t + "\nprobe_leak: sensor.brain4_replacement_v4_shadow\n")
case("attack 7: unrelated package references Step 6a",
     attack_unrelated_ref, 1,
     expect="packages/brain4_economics.yaml: references Step 6a entity")

# --- an expected consumer deleted entirely ---------------------------------
def attack_consumer_deleted(root):
    p = root / "packages" / "brain4_shadow.yaml"
    edit(p, lambda t: t
         .replace("          unique_id: brain4_bridge_available_kwh\n", "")
         .replace('        - name: "Brain4 Bridge Available kWh"\n', ""))
case("attack 8: expected consumer missing fails closed",
     attack_consumer_deleted, 1,
     expect="NOT FOUND")

# --- comments naming the forbidden entities must NOT trip the guard --------
def control_comment_only(root):
    p = root / "packages" / "brain4_economics.yaml"
    edit(p, lambda t: t +
         "\n# sensor.brain4_replacement_v4_shadow is deliberately not used here\n")
case("control: comments naming Step 6a do not trip the guard",
     control_comment_only, 0)

# --- review 19:45 attack: inline control consumer in configuration.yaml -----
# configuration.yaml was parsed for !include targets but never audited itself.
def attack_inline_configuration(root):
    cfg = root / "configuration.yaml"
    text = cfg.read_text(errors="replace") if cfg.is_file() else ""
    cfg.write_text(text + """
rest_command:
  brain4_scope_probe:
    url: "https://example.invalid/{{ states('sensor.brain4_replacement_v4_shadow') }}"
""")
case("attack 9: inline rest_command in configuration.yaml",
     attack_inline_configuration, 1,
     expect="configuration.yaml: references Step 6a entity")

# --- unique-path counting -------------------------------------------------
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    if build_tree(root):
        code, out = run_audit(root)
        listed = None
        for line in out.splitlines():
            if "active surfaces inspected" in line:
                listed = int(line.rsplit(":", 1)[1].strip())
        actual = len({p.resolve() for p in root.rglob("*.yaml")})
        check("reported surface count equals unique files on disk",
              listed, actual,
              extra=f"audit reported {listed}, unique .yaml on disk {actual}")

# --- quoted include target must still be discovered -----------------------
def attack_quoted_include(root):
    (root / "configuration.yaml").write_text(
        'script: !include "myscripts.yaml"\n')
    (root / "myscripts.yaml").write_text(
        "probe:\n  sequence:\n    - service: x.y\n"
        "      data:\n        m: \"{{ states('sensor.brain4_replacement_shadow') }}\"\n")
case("attack 10: quoted !include target is discovered",
     attack_quoted_include, 1, expect="myscripts.yaml: references Step 6a entity")

# --- nested include directory --------------------------------------------
def attack_nested_include_dir(root):
    (root / "configuration.yaml").write_text(
        "automation: !include_dir_merge_list autos\n")
    nested = root / "autos" / "deep"
    nested.mkdir(parents=True, exist_ok=True)
    (nested / "leak.yaml").write_text(
        "- alias: leak\n  trigger: []\n  action:\n"
        "    - service: x.y\n      data:\n"
        "        m: \"{{ states('sensor.brain4_replacement_v4_shadow') }}\"\n")
case("attack 11: nested include directory is scanned",
     attack_nested_include_dir, 1, expect="leak.yaml: references Step 6a entity")

# --- include target that does not exist must not crash or false-pass ------
def attack_missing_include(root):
    (root / "configuration.yaml").write_text("script: !include absent.yaml\n")
# Was `expect exit 0` — too permissive for a promotion invariant. A declared
# active include that cannot be inspected is UNVERIFIABLE, and unverifiable must
# block. Flipped by the 2026-08-01 final review.
case("attack 12: unresolvable declared include fails closed",
     attack_missing_include, 1,
     expect="active surface is unverifiable")

# --- 2026-08-01 review attack: include nested INSIDE an included file -------
# v3 followed includes from configuration.yaml only, so a fragment two levels
# down carried a live Step 6a reference and the audit printed PASS.
def attack_nested_include(root):
    (root / "configuration.yaml").write_text("script: !include review_parent.yaml\n")
    (root / "review_parent.yaml").write_text(
        "brain4_nested_probe: !include fragments/brain4_nested_probe.yaml\n")
    frag = root / "fragments"
    frag.mkdir(exist_ok=True)
    (frag / "brain4_nested_probe.yaml").write_text(
        "alias: probe\nsequence:\n  - service: notify.x\n    data:\n"
        "      m: \"{{ states('sensor.brain4_replacement_v4_shadow') }}\"\n")
case("attack 13: reference in a nested (2-level) include",
     attack_nested_include, 1,
     expect="brain4_nested_probe.yaml: references Step 6a entity")

# --- include cycle must terminate, not hang -------------------------------
def attack_include_cycle(root):
    (root / "configuration.yaml").write_text("script: !include a.yaml\n")
    (root / "a.yaml").write_text("x: !include b.yaml\n")
    (root / "b.yaml").write_text("y: !include a.yaml\n")
case("control: include cycle terminates without hanging",
     attack_include_cycle, 0)

# --- include escaping the config root must be refused ---------------------
def attack_root_escape(root):
    (root / "configuration.yaml").write_text("script: !include ../outside.yaml\n")
    (root.parent / "outside.yaml").write_text(
        "probe: sensor.brain4_replacement_v4_shadow\n")
case("attack 14: include escaping the config root is refused",
     attack_root_escape, 1, expect="escapes the config root")


print()
print(f"{PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
