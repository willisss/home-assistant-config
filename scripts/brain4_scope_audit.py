#!/usr/bin/env python3
"""Brain4 Step 6a scope audit — configuration-aware, fail-closed.

INVARIANT DEFENDED (step6a design §13; fixture 2026-07-17 13:01):
`hours_until_refill` answers "when does cheap energy START" — correct for a
pricing window, WRONG as the bridge's survival horizon. Reusing it as the bridge
horizon collapsed bridge_required 79.5 -> 1.5 kWh and flipped SHORT -> SURPLUS,
cancelling a real recovery Force Charge at 50% SoC. So while Step 6a is
pricing-only:

  1. no Step 6a pricing output may be referenced outside its own packages;
  2. the bridge's horizon consumers must still read the v3 sensor;
  3. no bridge-chain sensor may reference a Step 6a output.

HISTORY — THIS GUARD HAS BEEN WRONG TWICE. Read before trusting it.

  v1 lived in the engine test suite: it asserted a Python symbol was absent and
  read zero YAML. It could not fail on any regression it named.

  v2 (this file's predecessor) inspected YAML but **false-passed three real
  attacks**, found by the 2026-07-31 17:57 review:
    * removing an optional `unique_id` from an active bridge template hid it
      from the parser entirely, and the audit reported success;
    * `scripts.yaml` — active via configuration.yaml — was never scanned;
    * an EMPTY config root reported "0 files inspected ... PASS".
  Worst of all it printed `len(CONSTANT)` as if it were a measurement:
  "2 direct horizon consumers still on ..." was literally the length of a tuple
  in this file. It could not report any other number, so it read as verification
  while verifying nothing.

DESIGN RULES THAT FOLLOW, and that any future edit must preserve:
  * FAIL CLOSED on a missing root, missing package dir, or missing required
    file — "I could not look" is never "it is fine";
  * REQUIRE that each expected consumer definition is actually FOUND; absence is
    a failure, not a silent skip;
  * only ever print OBSERVED counts, never the size of a constant;
  * never depend on optional `unique_id` alone — also match friendly `name:` and
    enforce a whole-file reference floor;
  * scan every active control-capable surface derived from configuration.yaml,
    not a hardcoded pair.

Exit 0 = clean. Exit 1 = violation or unverifiable.
Fault tests: config/scripts/test_brain4_scope_audit.py
"""

import re
import sys
from pathlib import Path

BRIDGE_REFILL_SENSOR = "sensor.brain4_hours_until_refill"

STEP6A_ENTITIES = (
    "sensor.brain4_replacement_v4_shadow",
    "sensor.brain4_replacement_shadow",
    "sensor.brain4_replacement_shadow_age",
)

# Consumers that read the survival horizon DIRECTLY, matched by unique_id OR
# friendly name so deleting the optional unique_id cannot hide them.
# min_refs is a floor on direct references inside that definition, so repointing
# some-but-not-all references is still caught.
# Baseline observed live 2026-07-31: required 6, conservative_solar 1.
DIRECT_HORIZON_CONSUMERS = (
    {"uid": "brain4_bridge_required_kwh",
     "name": "Brain4 Bridge Required kWh", "min_refs": 6},
    {"uid": "brain4_conservative_solar_until_refill_kwh",
     "name": "Brain4 Conservative Solar Until Refill kWh", "min_refs": 1},
)

# Whole bridge/recovery chain: none may reference a Step 6a output.
# brain4_bridge_available_kwh composes usable_battery +
# conservative_solar_until_refill and never reads the horizon directly (verified
# count 0) — v2 of this audit false-POSITIVED on it by demanding a direct
# reference. It belongs here, not above.
BRIDGE_CHAIN = (
    {"uid": "brain4_bridge_required_kwh", "name": "Brain4 Bridge Required kWh"},
    {"uid": "brain4_conservative_solar_until_refill_kwh",
     "name": "Brain4 Conservative Solar Until Refill kWh"},
    {"uid": "brain4_bridge_available_kwh", "name": "Brain4 Bridge Available kWh"},
)

# The file that must contain the bridge definitions, and the minimum number of
# v3-horizon references expected anywhere in it. A whole-file floor catches a
# repoint even if block parsing fails for any reason.
BRIDGE_FILE = "brain4_shadow.yaml"
BRIDGE_FILE_MIN_HORIZON_REFS = 7

OWN_FILES = ("brain4_replacement_shadow.yaml", "brain4_replacement_v4_shadow.yaml")
ALLOWED_OBSERVERS = ("brain4_shadow_scorecard.yaml",)
CANDIDATE_FILE = "brain4_replacement_v4_shadow.yaml"

# Control-capable surfaces that must exist and be scanned if configuration.yaml
# includes them. Discovered dynamically as well; this is the fail-closed floor.
BASE_SURFACES = ("automations.yaml", "scripts.yaml", "scenes.yaml", "templates.yaml")


def strip_comments(text):
    out = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        out.append(re.sub(r"\s+#.*$", "", line))
    return "\n".join(out)


def definition_blocks(text):
    """Blocks keyed by BOTH unique_id and friendly name.

    v2 keyed on unique_id alone. Home Assistant does not require one, so
    deleting that single line made an active, dangerous template invisible and
    the audit reported PASS. Any key that identifies a block is now recorded.
    """
    blocks = {}
    keys = []
    buf = []

    def flush():
        if keys and buf:
            body = "\n".join(buf)
            for key in keys:
                blocks.setdefault(key, "")
                blocks[key] += "\n" + body

    for line in text.splitlines():
        uid = re.search(r"unique_id:\s*([A-Za-z0-9_]+)", line)
        nm = re.search(r"-?\s*name:\s*[\"']?([^\"'\n]+?)[\"']?\s*$", line)
        if nm and re.match(r"\s*-?\s*name:", line):
            flush()
            keys = [nm.group(1).strip()]
            buf = [line]
            continue
        if uid:
            if keys:
                keys.append(uid.group(1))
            else:
                flush()
                keys = [uid.group(1)]
                buf = []
        if keys:
            buf.append(line)
    flush()
    return blocks


def find_block(blocks, spec):
    for key in (spec.get("uid"), spec.get("name")):
        if key and key in blocks:
            return blocks[key]
    return None


INCLUDE_RE = re.compile(r"""!include(_dir_\w+)?\s+["']?([\w./-]+)["']?""")


def discover_surfaces(config_root, failures):
    """Resolve the ACTIVE include graph recursively, fail-closed.

    Three defects fixed here, each reproduced before fixing:

    * v3 followed includes found in root `configuration.yaml` only, never
      includes found INSIDE an included file. A nested fragment
      (`configuration.yaml` -> `review_parent.yaml` -> `fragments/x.yaml`)
      containing a live reference to a Step 6a entity produced
      "47 surfaces ... PASS". Discovery is now a worklist over the whole graph.
    * a declared include that cannot be resolved was tolerated. An active
      surface that cannot be inspected is UNVERIFIABLE, and unverifiable must
      block a promotion invariant — "I could not look" is never "it is fine".
    * no cycle detection and no root confinement. A self-referential include
      would spin, and `!include ../../etc/x.yaml` would wander outside the
      config tree.
    """
    root = config_root.resolve()
    found = []
    seen = set()
    queue = []

    def add(path, declared_by=None):
        """Queue a path for scanning; returns False if it must fail closed."""
        try:
            resolved = path.resolve()
        except OSError:
            failures.append(f"unresolvable include target '{path}' declared by "
                            f"{declared_by or 'root'} — cannot verify, failing closed")
            return False
        # root confinement
        if root not in resolved.parents and resolved != root:
            failures.append(f"include target escapes the config root: {resolved} "
                            f"(declared by {declared_by or 'root'})")
            return False
        if resolved in seen:          # cycle / duplicate
            return True
        seen.add(resolved)
        if resolved.is_dir():
            for child in sorted(resolved.rglob("*.yaml")):
                add(child, declared_by)
            return True
        if not resolved.is_file():
            failures.append(f"declared include target does not exist: {path} "
                            f"(declared by {declared_by or 'root'}) — active "
                            f"surface is unverifiable, failing closed")
            return False
        found.append(resolved)
        queue.append(resolved)
        return True

    packages = config_root / "packages"
    if not packages.is_dir():
        failures.append(f"package directory missing: {packages} — cannot verify scope")
    else:
        pkg_files = [p for p in sorted(packages.glob("*.yaml"))
                     if ".bak_" not in p.name and ".pre_" not in p.name]
        if not pkg_files:
            failures.append(f"no package files found in {packages} — cannot verify scope")
        for p in pkg_files:
            add(p)

    cfg = config_root / "configuration.yaml"
    if cfg.is_file():
        add(cfg)

    for name in BASE_SURFACES:
        p = config_root / name
        if p.exists():
            add(p)

    # worklist: follow includes declared inside every discovered file
    while queue:
        current = queue.pop()
        try:
            text = current.read_text(errors="replace")
        except OSError as exc:
            failures.append(f"unreadable: {current} ({exc})")
            continue
        for match in INCLUDE_RE.finditer(text):
            target = match.group(2).strip()
            add((current.parent / target) if not target.startswith("/")
                else Path(target), declared_by=current.name)

    return found


def rel_key(path, root):
    """Root-relative key. Basenames alone would let an included file with a
    colliding name inherit OWN_FILES privileges or overwrite the bridge text."""
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except (ValueError, OSError):
        return str(path)


def main():
    argv = sys.argv[1:]
    root = None
    for i, arg in enumerate(argv):
        if arg == "--config-root" and i + 1 < len(argv):
            root = Path(argv[i + 1])
        elif arg.startswith("--config-root="):
            root = Path(arg.split("=", 1)[1])
    if root is None:
        root = Path("/config") if Path("/config").is_dir() else Path(__file__).resolve().parents[1]

    failures = []
    observed = {"files": 0, "direct_ok": 0, "chain_ok": 0, "horizon_refs": 0}

    print("Brain4 Step 6a scope audit")
    print(f"  config root: {root}")

    if not root.is_dir():
        print(f"FAIL: config root does not exist: {root}")
        print("\n1 violation(s) — cannot verify, failing closed")
        return 1

    files = discover_surfaces(root, failures)
    observed["files"] = len(files)

    bridge_text = None
    for path in files:
        try:
            raw = path.read_text(errors="replace")
        except OSError as exc:
            failures.append(f"unreadable: {path} ({exc})")
            continue
        body = strip_comments(raw)
        rel = rel_key(path, root)
        name = path.name

        if rel == f"packages/{BRIDGE_FILE}":
            bridge_text = body

        own = rel in [f"packages/{f}" for f in OWN_FILES]
        observer = rel in [f"packages/{f}" for f in ALLOWED_OBSERVERS]
        if not own and not observer:
            for entity in STEP6A_ENTITIES:
                if entity in body:
                    failures.append(
                        f"{rel}: references Step 6a entity '{entity}' — Step 6a "
                        f"is shadow-only and pricing-scoped")

        if rel == f"packages/{CANDIDATE_FILE}" and BRIDGE_REFILL_SENSOR in body:
            failures.append(
                f"{rel}: pricing candidate reads {BRIDGE_REFILL_SENSOR} — it "
                f"must compute its refill point internally")

    # The bridge file must exist and be parseable, or we cannot verify anything.
    if bridge_text is None:
        failures.append(
            f"required file not found among active surfaces: {BRIDGE_FILE} — "
            f"cannot verify the bridge horizon, failing closed")
    else:
        refs = bridge_text.count(BRIDGE_REFILL_SENSOR)
        observed["horizon_refs"] = refs
        if refs < BRIDGE_FILE_MIN_HORIZON_REFS:
            failures.append(
                f"{BRIDGE_FILE}: only {refs} references to {BRIDGE_REFILL_SENSOR} "
                f"(expected >= {BRIDGE_FILE_MIN_HORIZON_REFS}) — the bridge "
                f"horizon may have been repointed")

        blocks = definition_blocks(bridge_text)

        for spec in DIRECT_HORIZON_CONSUMERS:
            block = find_block(blocks, spec)
            if block is None:
                failures.append(
                    f"{BRIDGE_FILE}: expected horizon consumer "
                    f"'{spec['uid']}' / '{spec['name']}' NOT FOUND — absence is "
                    f"a failure, not a pass")
                continue
            count = block.count(BRIDGE_REFILL_SENSOR)
            if count < spec["min_refs"]:
                failures.append(
                    f"{BRIDGE_FILE}: '{spec['uid']}' has {count} references to "
                    f"{BRIDGE_REFILL_SENSOR} (expected >= {spec['min_refs']}) — "
                    f"horizon may have been repointed")
            else:
                observed["direct_ok"] += 1

        for spec in BRIDGE_CHAIN:
            block = find_block(blocks, spec)
            if block is None:
                failures.append(
                    f"{BRIDGE_FILE}: expected bridge-chain sensor "
                    f"'{spec['uid']}' / '{spec['name']}' NOT FOUND — absence is "
                    f"a failure, not a pass")
                continue
            hit = [e for e in STEP6A_ENTITIES if e in block]
            if hit:
                failures.append(
                    f"{BRIDGE_FILE}: bridge consumer '{spec['uid']}' reads Step 6a "
                    f"entity '{hit[0]}' — pricing refill timing must never become "
                    f"bridge survival timing")
            else:
                observed["chain_ok"] += 1

    # Report only what was actually measured.
    print(f"  active surfaces inspected (unique resolved paths): {observed['files']}")
    print(f"  {BRIDGE_FILE} references to {BRIDGE_REFILL_SENSOR}: "
          f"{observed['horizon_refs']}")
    print(f"  direct horizon consumers verified: {observed['direct_ok']} "
          f"of {len(DIRECT_HORIZON_CONSUMERS)} expected")
    print(f"  bridge-chain sensors verified free of Step 6a: "
          f"{observed['chain_ok']} of {len(BRIDGE_CHAIN)} expected")

    if failures:
        for line in failures:
            print(f"FAIL: {line}")
        print(f"\n{len(failures)} violation(s)")
        return 1

    print("PASS: Step 6a scope invariant holds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
