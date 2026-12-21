#!/usr/bin/env python3
"""Independent conformance review: build the reviewer's bundle, record its report (R16, reference/review.md).

    review.py bundle <slug> [--root DIR]               → build/review/<slug>-bundle.md (prints the path)
    review.py record <slug> <report-file> [--root DIR] → specs/<slug>/review.md (header + report verbatim)

Standard library only.
"""
import argparse
import contextlib
import datetime
import importlib.util
import io
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import speclib as L  # noqa: E402

_spec = importlib.util.spec_from_file_location("spec_check", HERE / "spec-check.py")
spec_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(spec_check)

PROMPT_FILE = HERE.parent / "reference" / "review.md"
VENDORED = {"scripts/itk_provenance.py", "scripts/itk_speclib.py"}  # skill-provided copies (R15.10)


def fail(msg: str) -> int:
    print(f"✗ {msg}", file=sys.stderr)
    return 1


def git(root: Path, *args) -> "str | None":
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def prompt() -> str:
    m = re.search(r"<!-- PROMPT START -->\n(.*?)<!-- PROMPT END -->", L.read(PROMPT_FILE), re.S)
    if not m:
        raise SystemExit(f"reviewer prompt markers not found in {PROMPT_FILE}")
    return m.group(1).strip() + "\n"


def code_diff(root: Path, base: "str | None") -> str:
    """Diff of modules/ scripts/ tests/ since `base`, plus untracked files in full; all files if no usable base."""
    parts = []
    diff = git(root, "diff", base, "--", *L.CODE_DIRS) if base else None
    untracked = git(root, "ls-files", "--others", "--exclude-standard", "--", *L.CODE_DIRS) if diff is not None else None
    if diff is None or untracked is None:
        parts.append("(No git base available: every code file is given in full.)\n")
        files = L.code_files(root)
    else:
        parts.append(f"### git diff {base[:12]} (design approval) -- {' '.join(L.CODE_DIRS)}\n```diff\n{diff}```\n")
        files = sorted(f for f in untracked.splitlines() if f in set(L.code_files(root)))
        if files:
            parts.append("### Untracked files (full text)\n")
    for rel in files:
        if rel in VENDORED:
            continue
        parts.append(f"#### {rel}\n```\n{L.read(root / rel)}\n```\n")
    if any(f in VENDORED for f in files) or any((root / v).exists() for v in VENDORED):
        parts.append("(Skill-provided copies scripts/itk_provenance.py and scripts/itk_speclib.py are omitted.)\n")
    return "\n".join(parts)


def bundle(slug: str, root: Path) -> int:
    spec_dir = root / "specs" / slug
    if L.phase_state(spec_dir, "design") != "approved":
        return fail(f"specs/{slug}/design.md is {L.phase_state(spec_dir, 'design')}: the review checks code against an APPROVED design.")
    rec = L.latest(L.load_approvals(spec_dir), "design") or {}
    rep = spec_check.run(slug, root, "implementation", review="off")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rep.print()
    out = root / "build" / "review" / f"{slug}-bundle.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join([
        prompt(),
        "---\n# Approved requirements.md\n", L.read(spec_dir / "requirements.md"),
        "---\n# Approved design.md\n", L.read(spec_dir / "design.md"),
        "---\n# spec-check report (implementation phase)\n```\n" + buf.getvalue() + "```\n",
        "---\n# Code\n", code_diff(root, rec.get("git_head")),
    ])
    out.write_text(text, encoding="utf-8")
    print(out)
    return 0


def record(slug: str, root: Path, report: str, today=None) -> int:
    spec_dir = root / "specs" / slug
    findings = L.review_findings(report)
    if findings is None:
        return fail("malformed report: it needs a '## Findings' section with a findings table or the line 'No findings.' "
                    "Re-run the reviewer (reference/review.md); don't edit its report.")
    bad = sorted({c for _, c in findings if c not in L.REVIEW_CATEGORIES})
    if bad:
        return fail(f"malformed report: unknown categories {bad}; allowed: {sorted(L.REVIEW_CATEGORIES)}")
    dest = spec_dir / "review.md"
    prev = L.frontmatter(L.read(dest)).get("review", "0")
    n = int(prev) + 1 if prev.isdigit() else 1
    commit = (git(root, "rev-parse", "HEAD") or "").strip() or "null"
    header = "\n".join([
        "---", f"review: {n}", f"date: {today or datetime.date.today().isoformat()}", f"commit: {commit}",
        f"requirements_sha256: {L.sha256(spec_dir / 'requirements.md')}",
        f"design_sha256: {L.sha256(spec_dir / 'design.md')}",
        f"code_fingerprint: {L.code_fingerprint(root)}", "---", "",
    ])
    dest.write_text(header + report, encoding="utf-8")
    print(f"✓ review {n} recorded in specs/{slug}/review.md: {len(findings)} finding(s)")
    if findings:
        print("  Ask the researcher about each finding (fix / reopen design / dismiss with reason), then fill tasks.md ## Deviations.")
    else:
        print(f"  tasks.md ## Deviations: `None (review {n})`.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("bundle")
    b.add_argument("slug")
    b.add_argument("--root", default=".")
    r = sub.add_parser("record")
    r.add_argument("slug")
    r.add_argument("report")
    r.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    if not (root / "specs" / a.slug).is_dir():
        return fail(f"specs/{a.slug} not found under {root}")
    if a.cmd == "bundle":
        return bundle(a.slug, root)
    return record(a.slug, root, Path(a.report).read_text(encoding="utf-8"))


if __name__ == "__main__":
    sys.exit(main())
