#!/usr/bin/env python3
"""PreToolUse hook: keep Claude inside the approved spec (R13.4, R13.5).

Reads the hook JSON on stdin. Exit 2 + stderr = block (Claude sees the reason).
Exit 0 = allow (normal permission flow). Internal error = exit 1 (non-blocking, visible).
Does nothing outside ITK-skill projects. Rules: reference/approvals.md.
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import speclib as L  # noqa: E402

CODE_DIRS = ("modules", "scripts", "tests")
APPROVE_CMD = re.compile(r"approve\.py|pixi\s+run\s+Approve\b|approvals\.json")
NAMES_CODE = re.compile(r"(^|[\s'\"=(]|\./)(modules|scripts|tests)/")  # project-relative; absolute root paths are relativised first
WRITE_OPS = re.compile(
    r"(?<![0-9&=\-])>>?(?!\s*/dev/null)|\btee\b|\bsed\s+(-[a-zA-Z]*i|--in-place)|\b(cp|mv|rm|mkdir|touch|ln|rsync|install)\s"
    r"|new-module\.sh|open\([^)]*['\"][wa]|write_text\(|cookiecutter")
PROVENANCE_MSG = ("provenance.json is written only by itk_provenance when a script runs (R15.13); Claude may not edit it. "
                  "Re-run the script instead: `pixi run Run <script>`.")
REVIEW_MSG = ("specs/<slug>/review.md is written only by `review.py record <slug> <report-file>` (R16.3): save the "
              "reviewer's reply verbatim under build/review/ and record it. Claude may not write review.md directly.")
REVIEW_PATH = re.compile(r"specs/[^\s'\"]*/review\.md")
STATUS_APPROVED = re.compile(r"^status:\s*approved\s*$", re.M)


def block(msg: str):
    print(f"gate-guard: {msg}", file=sys.stderr)
    sys.exit(2)


def closed_reason(root: Path) -> str:
    return ("no spec is in implementation (needs a validly approved design and an unaccepted implementation). "
            "Finish the spec's design gate; the researcher approves with `pixi run Approve <slug> design` in their terminal. "
            f"Status: python3 {Path(__file__).resolve().parent}/speclib.py status")


def check_path(root: Path, path: Path, new_text: str):
    try:
        rel = path.resolve().relative_to(root)
    except ValueError:
        return
    parts = rel.parts
    if not parts:
        return
    if parts[0] == "specs" and rel.name == "approvals.json":
        block("approvals.json is written only by the researcher's `pixi run Approve`; Claude may not edit it.")
    if rel.name == "provenance.json" and len(parts) >= 2 and parts[-2].endswith("_outputs"):
        block(PROVENANCE_MSG)
    if parts[0] == "specs" and len(parts) == 3 and rel.name == "review.md":
        block(REVIEW_MSG)
    if parts[0] == ".claude" and rel.name.startswith("settings") and rel.suffix == ".json":
        block("the project's .claude/settings*.json holds the gate guard; Claude may not edit it. Ask the researcher.")
    if parts[0] == "specs" and rel.suffix == ".md" and STATUS_APPROVED.search(new_text or ""):
        block("Claude may not set `status: approved`. Ask the researcher to run `pixi run Approve <slug> <phase>`; "
              "to reopen a document, set `status: draft` instead.")
    if parts[0] in CODE_DIRS:
        slug = L.implementation_open(root)
        if slug is None:
            block(f"writing {rel} is blocked: {closed_reason(root)}")
        if parts[0] == "modules" and not (len(parts) >= 3 and parts[2] == "test"):
            test_first(root, slug, str(rel))


def test_first(root: Path, slug: str, what: str):
    missing = L.unimplemented_v_ids(root, slug)
    if missing:
        block(f"tests first (R14.9): {what} is blocked until every planned test exists. "
              f"No pytest test under tests/ cites: {', '.join(missing)}. Write those tests from the design's "
              "Test plan, run them, record the red output in tasks.md, then write the algorithm.")


def check_bash(root: Path, cmd: str):
    if APPROVE_CMD.search(cmd):
        block("approvals are the researcher's action: they run `pixi run Approve <slug> <phase>` in their own terminal. "
              "Claude may not run approve.py or touch approvals.json.")
    if "provenance.json" in cmd and WRITE_OPS.search(cmd):
        block(PROVENANCE_MSG)
    if REVIEW_PATH.search(cmd) and WRITE_OPS.search(cmd) and "review.py record" not in cmd:
        block(REVIEW_MSG)
    rel_cmd = cmd.replace(str(root) + "/", " ")
    writes_code = bool(re.search(r"new-module\.sh|cookiecutter", cmd)) or (NAMES_CODE.search(rel_cmd) and WRITE_OPS.search(cmd))
    if writes_code:
        slug = L.implementation_open(root)
        if slug is None:
            block(f"this command appears to write into modules/, scripts/ or tests/: {closed_reason(root)}")
        if re.search(r"new-module\.sh|cookiecutter", cmd) or (re.search(r"(^|[\s'\"=(]|\./)modules/", rel_cmd) and WRITE_OPS.search(cmd)):
            test_first(root, slug, "module code")


def main():
    data = json.load(sys.stdin)
    tool = data.get("tool_name", "")
    ti = data.get("tool_input") or {}
    base = data.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    if tool == "Bash":
        root = L.find_root(base)
        if root:
            check_bash(root, ti.get("command", ""))
        return 0
    path = ti.get("file_path") or ti.get("notebook_path")
    if not path:
        return 0
    p = Path(path)
    if not p.is_absolute():
        p = Path(base) / p
    root = L.find_root(p)
    if root is None:
        return 0
    new_text = ti.get("content") or ti.get("new_string") or ""
    if tool == "MultiEdit":
        new_text = "\n".join(e.get("new_string", "") for e in ti.get("edits", []))
    check_path(root.resolve(), p, new_text)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:  # fail open, visibly (R13.5)
        print(f"gate-guard internal error (allowed): {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
