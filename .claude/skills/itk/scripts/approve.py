#!/usr/bin/env python3
"""Approve a spec phase. Run by the RESEARCHER, never by Claude (R13.1).

    pixi run Approve <slug> <requirements|design|implementation>
    (or: python3 approve.py <slug> <phase> [--root DIR])

Refuses unless the previous phase is validly approved and spec-check reports no ERROR.
Converts proposed markers, sets the frontmatter, hashes the file, and appends a record to
specs/<slug>/approvals.json. Editing the file afterwards makes the approval STALE.
"""
import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import speclib as L  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("spec_check", Path(__file__).resolve().parent / "spec-check.py")
spec_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(spec_check)


def git(root: Path, *args) -> "str | None":
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10)
        return (out.stdout.strip() or None) if out.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def proposed_lines(text: str):
    for n, line in enumerate(text.splitlines(), 1):
        if "(proposed)" in line or re.search(r"\|\s*proposed\s*\|\s*$", line):
            yield n, line.strip()


def convert(text: str, phase: str, date: str) -> str:
    text = text.replace("(proposed)", "user")
    text = re.sub(r"\|\s*proposed\s*\|\s*$", f"| user ({phase} {date}) |", text, flags=re.M)
    text = L.set_frontmatter(text, "status", "approved")
    return L.set_frontmatter(text, "approved", date)


def main(argv=None, today=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("slug")
    ap.add_argument("phase", choices=L.PHASES)
    ap.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    spec_dir = root / "specs" / a.slug
    f = spec_dir / L.PHASE_FILE[a.phase]
    if not f.is_file():
        print(f"✗ {f.relative_to(root)} not found")
        return 2
    records = L.load_approvals(spec_dir)
    idx = L.PHASES.index(a.phase)
    prev_rec = None
    if idx > 0:
        prev = L.PHASES[idx - 1]
        if L.phase_state(spec_dir, prev, records) != "approved":
            print(f"✗ {prev} is {L.phase_state(spec_dir, prev, records)}: approve it first (pixi run Approve {a.slug} {prev})")
            return 1
        prev_rec = L.latest(records, prev)
    if L.phase_state(spec_dir, a.phase, records) == "approved":
        print(f"✓ {a.phase} is already approved and unchanged; nothing to do")
        return 0

    rep = spec_check.run(a.slug, root, a.phase)
    if rep.errors:
        rep.print()
        print(f"✗ refused: spec-check reports {rep.errors} error(s) for {a.phase}")
        return 1

    date = today or datetime.date.today().isoformat()
    text = L.read(f)
    props = list(proposed_lines(text))
    if props:
        print(f"Approving accepts these {len(props)} proposal(s):")
        for n, line in props:
            print(f"  {f.name}:{n}  {line}")
    f.write_text(convert(text, a.phase, date), encoding="utf-8")

    rec = {
        "phase": a.phase,
        "file": f.name,
        "sha256": L.sha256(f),
        "approver": git(root, "config", "user.name") or "unknown",
        "date": date,
        "git_head": git(root, "rev-parse", "HEAD"),
        "based_on": {"phase": prev_rec["phase"], "sha256": prev_rec["sha256"]} if prev_rec else None,
    }
    records.append(rec)
    L.approvals_path(spec_dir).write_text(json.dumps({"approvals": records}, indent=2) + "\n", encoding="utf-8")
    print(f"✓ {a.slug} {a.phase} approved by {rec['approver']} on {date} (sha256 {rec['sha256'][:12]}…)")
    print(f"  Recorded in {L.approvals_path(spec_dir).relative_to(root)}. Commit it with the document.")
    later = L.PHASES[idx + 1:]
    stale = [ph for ph in later if L.latest(records, ph) and L.phase_state(spec_dir, ph) != "approved"]
    if stale:
        print(f"  Now STALE (must be re-approved): {', '.join(stale)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
