#!/usr/bin/env python3
"""Audit the Brain4/EV documentation contract against active configuration.

This script is deliberately read-only unless ``--write`` is supplied.  It runs
both from the repository checkout and from Home Assistant's ``/config`` tree.

Checks:
* every active ``brain4_*`` mutable helper is present in the marked helper
  inventory, with no retired helper left in that active table;
* the generated exact-entity appendix in ``BRAIN4_INTERFACE.md`` matches the
  active Brain4/EV packages, supporting engines and selected EV automations;
* physical actuator entities retain their expected sole writer;
* the canonical repository docs and live-config mirror are byte-identical when
  both trees are available.

``--write`` refreshes only the generated entity-reference appendix.  It never
changes Home Assistant entities, automations, helpers, actuators or ``.storage``.
Curated descriptions still require human review.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path


ACTIVE_PACKAGES = (
    "brain4_apply.yaml",
    "brain4_economics.yaml",
    "brain4_insurance_decision_shadow.yaml",
    "brain4_ledger.yaml",
    "brain4_load_shadow.yaml",
    "brain4_ranked_shadow.yaml",
    "brain4_shadow.yaml",
    "brain4_shadow_scorecard.yaml",
    "brain4_solar_sufficiency_shadow.yaml",
    "brain4_statistical_shadows.yaml",
    "ev_charge_guard.yaml",
    "ev_modulation_shadow.yaml",
    "ev_reserve_recovery_shadow.yaml",
    "fox_corrected_counters.yaml",
    "foxess_export_curtailment.yaml",
)

ACTIVE_ENGINES = (
    "brain4_export_csv.py",
    "brain4_insurance_decision_shadow.py",
    "brain4_ledger.py",
    "brain4_load_distribution.py",
    "brain4_load_profile.py",
    "brain4_price_likelihood.py",
    "brain4_ranked_engine.py",
    "brain4_shadow_scorecard.py",
    "brain4_solar_forecast_archive.py",
    "brain4_solar_sufficiency_shadow.py",
    "ev_reserve_recovery_shadow.py",
)

EV_AUTOMATION_IDS = {
    "1778457788438",  # canonical expected-top-up -> compatibility register
    "1778615900001",  # restore EV smart-charging enable on HA startup
    "1778531474733",  # sole EV current writer
}

PARITY_FILES = (
    "START_HERE.md",
    "brain_v4/BRAIN4_INTERFACE.md",
    "brain_v4/CURRENT_STATE.md",
    "brain_v4/HELPER_INVENTORY.md",
    "brain_v4/OPERATING_RUNBOOK.md",
    "brain_v4/brain4.1-tranche-cost-basis-design.md",
    "brain_v4/ev-amperage-modulation-design.md",
    "brain_v4/ev-reserve-recovery-shadow-design.md",
    "brain_v4/ev-voltage-alert-observability.md",
    "brain_v4/insurance-decision-shadow-design.md",
    "brain_v4/shadow-scorecard-design.md",
    "brain_v4/solar-sufficiency-shadow-design.md",
    "brain_v4/statistical-shadow-design.md",
    # Added 2026-07-31 after the Step 6a re-review found canonical and mirror
    # copies of this design at 520 vs 381 lines — the live mirror was missing
    # the entire external-review response, and the audit passed anyway because
    # the file was outside the parity set. A doc the audit does not watch will
    # drift silently, which is exactly how the two trees diverged before.
    "brain_v4/step6a-replacement-minute-weighted-design.md",
    "brain_v4/pending-improvements-review-20260731.md",
    "brain_v4/pending-improvements-re-review-20260731.md",
    "brain_v4/step6a-retirement-decision-20260801.md",
    "brain_v4/bridge-day-term-clamp-design-20260801.md",
    "brain_v4/step6a-pricing-only-re-review-20260731.md",
    "brain_v4/step6a-pricing-only-scope-contract-re-review-20260731.md",
    "brain_v4/step6a-scope-audit-response-re-review-20260731.md",
    "brain_v4/step6a-final-promotion-review-20260801.md",
)

HELPER_DOMAINS = {
    "counter",
    "input_boolean",
    "input_datetime",
    "input_number",
    "input_select",
    "input_text",
}

ENTITY_DOMAINS = HELPER_DOMAINS | {
    "automation",
    "binary_sensor",
    "device_tracker",
    "number",
    "select",
    "sensor",
    "sun",
    "switch",
}

NON_ENTITY_IDS = {
    "counter.increment",
    "input_boolean.turn_off",
    "input_boolean.turn_on",
    "input_datetime.set_datetime",
    "input_number.set_value",
    "input_text.set_value",
    "number.set_value",
    "select.select_option",
    "sun.get",
}

CONFIG_FLOW_ENTITIES = {
    "sensor.eva_teslamate_charger_voltage",
    "sensor.ev_active_charger_voltage_shadow",
    "sensor.ev_circuit_voltage_drop_shadow",
    "binary_sensor.ev_low_supply_voltage_shadow",
    "binary_sensor.ev_circuit_voltage_drop_high_shadow",
    "binary_sensor.ev_voltage_sag_shadow",
}

PHYSICAL_WRITERS = {
    "select.fox_work_mode": {"packages/brain4_apply.yaml"},
    "number.fox_force_charge_power": {"packages/brain4_apply.yaml"},
    "number.fox_force_discharge_power": {"packages/brain4_apply.yaml"},
    "number.eva_charge_current": {"automations.yaml"},
    "number.eva_charge_limit": {"packages/ev_charge_guard.yaml"},
    "number.fox_export_power_limit": {"packages/foxess_export_curtailment.yaml"},
}

WRITE_ACTIONS = {
    "number.set_value",
    "select.select_option",
}

ENTITY_RE = re.compile(
    rf"\b(?:{'|'.join(sorted(ENTITY_DOMAINS))})\.[a-z0-9_]+\b"
)
HELPER_MARKER_START = "<!-- BEGIN ACTIVE BRAIN4 HELPERS -->"
HELPER_MARKER_END = "<!-- END ACTIVE BRAIN4 HELPERS -->"
ENTITY_MARKER_START = "<!-- BEGIN GENERATED ENTITY REFERENCES -->"
ENTITY_MARKER_END = "<!-- END GENERATED ENTITY REFERENCES -->"


def locate_roots() -> tuple[Path, Path | None]:
    script = Path(__file__).resolve()
    config_root = script.parent.parent
    if not (config_root / "packages").is_dir():
        raise RuntimeError(f"Cannot locate Home Assistant packages from {script}")

    candidate_repo = config_root.parent
    repo_root = (
        candidate_repo
        if (candidate_repo / "config").resolve() == config_root
        and (candidate_repo / "docs" / "brain_v4").is_dir()
        else None
    )
    return config_root, repo_root


def uncommented_yaml_text(path: Path) -> str:
    return "\n".join(
        line for line in path.read_text().splitlines()
        if not line.lstrip().startswith("#")
    )


def selected_automation_text(path: Path) -> str:
    blocks: list[str] = []
    current: list[str] = []
    current_id: str | None = None
    id_re = re.compile(r"^- id:\s*['\"]?([^'\"]+)['\"]?\s*$")

    for line in path.read_text().splitlines():
        match = id_re.match(line)
        if match:
            if current_id in EV_AUTOMATION_IDS:
                blocks.append("\n".join(current))
            current = [line]
            current_id = match.group(1)
        elif current:
            current.append(line)
    if current_id in EV_AUTOMATION_IDS:
        blocks.append("\n".join(current))
    return "\n".join(blocks)


def active_source_texts(config_root: Path) -> dict[str, str]:
    texts: dict[str, str] = {}
    for name in ACTIVE_PACKAGES:
        path = config_root / "packages" / name
        if not path.exists():
            raise RuntimeError(f"Missing active package: {path}")
        texts[f"packages/{name}"] = uncommented_yaml_text(path)

    for name in ACTIVE_ENGINES:
        path = config_root / "scripts" / name
        if not path.exists():
            raise RuntimeError(f"Missing active engine: {path}")
        texts[f"scripts/{name}"] = path.read_text()

    automations = config_root / "automations.yaml"
    texts["automations.yaml:selected_ev_blocks"] = selected_automation_text(automations)
    return texts


def discover_entity_references(config_root: Path) -> dict[str, set[str]]:
    by_domain: dict[str, set[str]] = defaultdict(set)
    for text in active_source_texts(config_root).values():
        for entity_id in ENTITY_RE.findall(text):
            if entity_id in NON_ENTITY_IDS:
                continue
            by_domain[entity_id.split(".", 1)[0]].add(entity_id)
    for entity_id in CONFIG_FLOW_ENTITIES:
        by_domain[entity_id.split(".", 1)[0]].add(entity_id)
    return by_domain


def render_entity_appendix(config_root: Path) -> str:
    by_domain = discover_entity_references(config_root)
    lines = [
        ENTITY_MARKER_START,
        "",
        "_Generated by `config/scripts/brain4_documentation_audit.py --write`.",
        "This is the exact entity-ID surface referenced by the active packages,",
        "supporting engines, selected EV automations, and documented config-flow",
        "voltage observers. Classification and failure semantics remain in the",
        "curated tables above._",
        "",
    ]
    total = 0
    for domain in sorted(by_domain):
        entities = sorted(by_domain[domain])
        total += len(entities)
        lines.append(f"### `{domain}` ({len(entities)})")
        lines.append("")
        lines.extend(f"- `{entity_id}`" for entity_id in entities)
        lines.append("")
    lines.extend((f"**Total exact entity IDs: {total}.**", "", ENTITY_MARKER_END))
    return "\n".join(lines)


def replace_marked_block(text: str, start: str, end: str, replacement: str) -> str:
    pattern = re.compile(
        rf"{re.escape(start)}.*?{re.escape(end)}",
        flags=re.DOTALL,
    )
    if not pattern.search(text):
        raise RuntimeError(f"Missing generated block markers: {start} / {end}")
    return pattern.sub(replacement, text, count=1)


def discover_brain4_helpers(config_root: Path) -> dict[str, str]:
    helpers: dict[str, str] = {}
    domain_re = re.compile(r"^  (" + "|".join(sorted(HELPER_DOMAINS)) + r"):\s*$")
    item_re = re.compile(r"^    (brain4_[a-z0-9_]+):\s*$")

    for path in sorted((config_root / "packages").glob("brain4*.yaml")):
        domain: str | None = None
        for line in path.read_text().splitlines():
            domain_match = domain_re.match(line)
            if domain_match:
                domain = domain_match.group(1)
                continue
            if line and not line.startswith(" "):
                domain = None
            item_match = item_re.match(line)
            if domain and item_match:
                entity_id = f"{domain}.{item_match.group(1)}"
                if entity_id in helpers:
                    raise RuntimeError(
                        f"Helper {entity_id} defined by both "
                        f"{helpers[entity_id]} and {path.name}"
                    )
                helpers[entity_id] = path.name
    return helpers


def marked_helper_entities(path: Path) -> set[str]:
    text = path.read_text()
    try:
        marked = text.split(HELPER_MARKER_START, 1)[1].split(
            HELPER_MARKER_END, 1
        )[0]
    except IndexError as exc:
        raise RuntimeError(f"Missing active-helper markers in {path}") from exc
    return {
        entity_id
        for entity_id in ENTITY_RE.findall(marked)
        if entity_id.split(".", 1)[0] in HELPER_DOMAINS
    }


def last_action_before(lines: list[str], index: int) -> str | None:
    action_re = re.compile(r"^\s*-\s*action:\s*([a-z0-9_]+\.[a-z0-9_]+)\s*$")
    for prior in range(index - 1, max(-1, index - 8), -1):
        match = action_re.match(lines[prior])
        if match:
            return match.group(1)
    return None


def discover_physical_writers(config_root: Path) -> dict[str, set[str]]:
    writers: dict[str, set[str]] = defaultdict(set)
    candidates = [config_root / "automations.yaml"]
    candidates.extend(sorted((config_root / "packages").glob("*.yaml")))

    for path in candidates:
        relative = path.relative_to(config_root).as_posix()
        lines = path.read_text().splitlines()
        for index, line in enumerate(lines):
            for entity_id in PHYSICAL_WRITERS:
                if entity_id not in line:
                    continue
                if last_action_before(lines, index) in WRITE_ACTIONS:
                    writers[entity_id].add(relative)
    return writers


def docs_roots(config_root: Path, repo_root: Path | None) -> list[Path]:
    roots = [config_root / "docs"]
    if repo_root:
        roots.insert(0, repo_root / "docs")
    return roots


def check(config_root: Path, repo_root: Path | None) -> list[str]:
    errors: list[str] = []
    active_helpers = set(discover_brain4_helpers(config_root))

    for docs_root in docs_roots(config_root, repo_root):
        inventory = docs_root / "brain_v4" / "HELPER_INVENTORY.md"
        documented = marked_helper_entities(inventory)
        missing = sorted(active_helpers - documented)
        extra = sorted(documented - active_helpers)
        if missing:
            errors.append(f"{inventory}: missing active helpers: {', '.join(missing)}")
        if extra:
            errors.append(f"{inventory}: retired/unknown helpers in active table: {', '.join(extra)}")

        interface = docs_root / "brain_v4" / "BRAIN4_INTERFACE.md"
        expected_block = render_entity_appendix(config_root)
        actual = interface.read_text()
        if expected_block not in actual:
            errors.append(
                f"{interface}: generated entity appendix is stale; run --write"
            )
        for entity_id in PHYSICAL_WRITERS:
            if f"`{entity_id}`" not in actual:
                errors.append(f"{interface}: missing physical output {entity_id}")
        for entity_id in CONFIG_FLOW_ENTITIES:
            if f"`{entity_id}`" not in actual:
                errors.append(f"{interface}: missing config-flow entity {entity_id}")

    actual_writers = discover_physical_writers(config_root)
    for entity_id, expected in PHYSICAL_WRITERS.items():
        actual = actual_writers.get(entity_id, set())
        if actual != expected:
            errors.append(
                f"{entity_id}: writer set {sorted(actual)} != expected {sorted(expected)}"
            )

    if repo_root:
        for relative in PARITY_FILES:
            canonical = repo_root / "docs" / relative
            mirror = config_root / "docs" / relative
            if not canonical.exists() or not mirror.exists():
                errors.append(f"Documentation parity file missing: {relative}")
            elif canonical.read_bytes() != mirror.read_bytes():
                errors.append(f"Documentation trees differ: {relative}")
    return errors


def write_generated_appendix(config_root: Path, repo_root: Path | None) -> None:
    replacement = render_entity_appendix(config_root)
    for docs_root in docs_roots(config_root, repo_root):
        path = docs_root / "brain_v4" / "BRAIN4_INTERFACE.md"
        text = path.read_text()
        updated = replace_marked_block(
            text, ENTITY_MARKER_START, ENTITY_MARKER_END, replacement
        )
        path.write_text(updated)
        print(f"updated {path}")


def print_summary(config_root: Path) -> None:
    helpers = discover_brain4_helpers(config_root)
    counts: dict[str, int] = defaultdict(int)
    for entity_id in helpers:
        counts[entity_id.split(".", 1)[0]] += 1
    count_text = ", ".join(f"{domain}={counts[domain]}" for domain in sorted(counts))
    references = discover_entity_references(config_root)
    reference_total = sum(len(items) for items in references.values())
    print(f"active brain4 helpers: {len(helpers)} ({count_text})")
    print(f"documented exact entity surface: {reference_total}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--write",
        action="store_true",
        help="refresh the generated entity-reference appendix before checking",
    )
    args = parser.parse_args()

    try:
        config_root, repo_root = locate_roots()
        if args.write:
            write_generated_appendix(config_root, repo_root)
        errors = check(config_root, repo_root)
        print_summary(config_root)
    except (OSError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print("PASS: Brain4 documentation contract matches active configuration")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
