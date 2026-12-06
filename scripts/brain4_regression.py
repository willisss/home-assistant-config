#!/usr/bin/env python3
"""Brain4 Step 6a regression entry point — runs every guard in one command.

The 2026-07-31 17:57 review noted that the scope audit was not part of any
normal regression run, so "we fault-tested it" was a claim about a past session
rather than something a future change would trip over. This is that entry point.

  python3 config/scripts/brain4_regression.py [--config-root /config]

Runs, and requires all to pass:
  1. engine + surface oracle tests   (test_brain4_replacement_engine.py)
  2. scope audit against live config (brain4_scope_audit.py)
  3. adversarial scope fault tests   (test_brain4_scope_audit.py)
  4. documentation contract audit    (brain4_documentation_audit.py, if present)

Exit 0 only if every stage passes.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def config_root(argv):
    for i, a in enumerate(argv):
        if a == "--config-root" and i + 1 < len(argv):
            return argv[i + 1]
        if a.startswith("--config-root="):
            return a.split("=", 1)[1]
    return "/config" if Path("/config").is_dir() else str(HERE.parent)


def main():
    root = config_root(sys.argv[1:])
    stages = [
        ("engine + surface tests", [sys.executable, str(HERE / "test_brain4_replacement_engine.py")]),
        ("scope audit (live config)", [sys.executable, str(HERE / "brain4_scope_audit.py"), "--config-root", root]),
        ("scope audit fault tests", [sys.executable, str(HERE / "test_brain4_scope_audit.py"), "--config-root", root]),
    ]
    doc_audit = HERE / "brain4_documentation_audit.py"
    if doc_audit.is_file():
        stages.append(("documentation audit", [sys.executable, str(doc_audit)]))

    results = []
    for label, cmd in stages:
        if not Path(cmd[1]).is_file():
            print(f"FAIL {label}: missing {cmd[1]}")
            results.append((label, 1, "missing"))
            continue
        proc = subprocess.run(cmd, capture_output=True, text=True)
        tail = [l for l in (proc.stdout + proc.stderr).strip().splitlines() if l.strip()]
        summary = tail[-1] if tail else "(no output)"
        results.append((label, proc.returncode, summary))

    print("=" * 66)
    print("Brain4 Step 6a regression")
    print(f"  config root: {root}")
    print("=" * 66)
    failed = 0
    for label, code, summary in results:
        mark = "PASS" if code == 0 else "FAIL"
        if code != 0:
            failed += 1
        print(f"  [{mark}] {label:32s} {summary}")
    print("=" * 66)
    if failed:
        print(f"{failed} stage(s) FAILED")
        return 1
    print("ALL STAGES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
