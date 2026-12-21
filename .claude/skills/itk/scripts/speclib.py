"""Shared helpers for spec-check, approve and gate-guard (standard library only).

Spec layout: <root>/specs/<slug>/{requirements,design,tasks}.md + approvals.json.
Approval validity is hash-based (reference/approvals.md); frontmatter `status` is informational.
"""
import ast
import hashlib
import json
import os
import re
from pathlib import Path

PHASES = ["requirements", "design", "implementation"]
PHASE_FILE = {"requirements": "requirements.md", "design": "design.md", "implementation": "tasks.md"}

R_ID = re.compile(r"\bR(\d+)\.(\d+)\b")
R_RANGE = re.compile(r"\bR(\d+)\.(\d+)\s*[–-]\s*R?(\d+)\.(\d+)\b")
D_ID = re.compile(r"\bD(\d+)\b")
P_ID = re.compile(r"\bP(\d+)\b")
V_ID = re.compile(r"\bV(\d+)\b")


# ---------- project ----------
def is_project(d: Path) -> bool:
    toml = d / "pixi.toml"
    if not (d / "specs").is_dir() or not toml.is_file():
        return False
    try:
        return "ITK_SKILL_DIR" in toml.read_text(errors="replace")
    except OSError:
        return False


def find_root(start) -> "Path | None":
    p = Path(start).resolve()
    if p.is_file() or not p.exists():
        p = p.parent
    for d in [p, *p.parents]:
        if is_project(d):
            return d
    return None


# ---------- documents ----------
def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frontmatter(text: str) -> dict:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip()
    return out


def set_frontmatter(text: str, key: str, value: str) -> str:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return text
    body = m.group(1)
    if re.search(rf"^{re.escape(key)}:.*$", body, re.M):
        body = re.sub(rf"^{re.escape(key)}:.*$", f"{key}: {value}", body, count=1, flags=re.M)
    else:
        body += f"\n{key}: {value}"
    return f"---\n{body}\n---\n" + text[m.end():]


def section(text: str, title_prefix: str) -> "tuple[str, int]":
    """Return (body, first_line_number) of the '## <title_prefix>…' section, or ('', 0)."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("## ") and line[3:].strip().lower().startswith(title_prefix.lower()):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("## "):
                j += 1
            return "\n".join(lines[i + 1:j]), i + 2
    return "", 0


def table_rows(body: str, first_line: int):
    """Yield (line_number, cells) for Markdown table data rows (header and separator skipped)."""
    header_seen = False
    for k, line in enumerate(body.splitlines()):
        s = line.strip()
        if not s.startswith("|"):
            header_seen = False
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if not header_seen:
            header_seen = True
            continue
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        yield first_line + k, cells


def expand_r_ids(text: str) -> set:
    ids = set()
    for a, b, c, d in R_RANGE.findall(text):
        if a == c:
            ids.update(f"R{a}.{n}" for n in range(int(b), int(d) + 1))
    ids.update(f"R{a}.{b}" for a, b in R_ID.findall(text))
    return ids


def criteria(text: str):
    """Yield (line_number, id, full_text) for '- **Rn.m** …' criteria incl. indented continuation lines."""
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"\s*- \*\*(R\d+\.\d+)\*\*\s*(.*)", lines[i])
        if m:
            start, buf = i, [m.group(2)]
            i += 1
            while i < len(lines) and lines[i].startswith((" ", "\t")) and not re.match(r"\s*- \*\*R\d+\.\d+\*\*", lines[i]):
                buf.append(lines[i].strip())
                i += 1
            yield start + 1, m.group(1), " ".join(buf)
        else:
            i += 1


# ---------- test plan (V-ids) ----------
def plan_rows(design_text: str):
    """Yield (line_number, cells) for '| V<n> | …' rows of the '## Test plan' table."""
    body, first = section(design_text, "Test plan")
    for ln, cells in table_rows(body, first):
        if cells and re.fullmatch(r"V\d+", cells[0]):
            yield ln, cells


def plan_v_ids(design_text: str) -> set:
    return {cells[0] for _, cells in plan_rows(design_text)}


def test_functions(root: Path):
    """Yield (file, lineno, name, segment_text) for pytest test_* functions under tests/.
    The segment is the function plus the 2 lines above it (where an ID comment usually sits)."""
    for f in sorted(Path(root).glob("tests/**/*.py")):
        src = read(f)
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        lines = src.splitlines()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                lo = max(0, node.lineno - 3)
                yield f, node.lineno, node.name, "\n".join(lines[lo:node.end_lineno or node.lineno])


def tests_v_ids(root: Path) -> set:
    ids = set()
    for _, _, _, seg in test_functions(root):
        ids |= {f"V{n}" for n in V_ID.findall(seg)}
    return ids


def unimplemented_v_ids(root: Path, slug: str) -> list:
    """V-ids in the spec's test plan that no pytest test cites yet (test-first gate, R14.9)."""
    planned = plan_v_ids(read(Path(root) / "specs" / slug / "design.md"))
    return sorted(planned - tests_v_ids(root), key=lambda v: int(v[1:]))


# ---------- register, composites, scripts (run provenance, R15) ----------
def class_name(cell: str) -> str:
    """`itk::VesselMaskImageFilter<TIn, TOut>` → `VesselMaskImageFilter`."""
    s = cell.strip().strip("`").strip()
    s = s.split("<", 1)[0].strip()
    return s.rsplit("::", 1)[-1]


def register_rows(design_text: str) -> dict:
    """{P-id: {component, parameter, value, units, basis, justification, decided, line}} (struck rows skipped)."""
    body, first = section(design_text, "Parameter register")
    out = {}
    for ln, cells in table_rows(body, first):
        if len(cells) == 8 and re.fullmatch(r"P\d+", cells[0]):
            keys = ("component", "parameter", "value", "units", "basis", "justification", "decided")
            row = dict(zip(keys, cells[1:]))
            row["basis"] = row["basis"].strip("`")
            row["line"] = ln
            out.setdefault(cells[0], row)
    return out


def composite_rows(design_text: str) -> list:
    """[{class, module, pids, line}] from the '## Composite filter(s)' table (Exposed + Fixed internal P-ids)."""
    body, first = section(design_text, "Composite filter")
    out = []
    for ln, cells in table_rows(body, first):
        if len(cells) < 5 or not cells[0].strip("` ") or cells[0].startswith("<"):
            continue
        pids = [f"P{n}" for n in P_ID.findall(cells[3] + " " + cells[4])]
        module = cells[1].strip("` ").rstrip("/")
        out.append({"class": class_name(cells[0]), "module": module, "pids": pids, "line": ln})
    return out


def script_paths(design_text: str) -> list:
    """`scripts/<x>.py` paths named in the design's '## Scripts' table."""
    body, _ = section(design_text, "Scripts")
    return sorted(set(re.findall(r"scripts/[\w\-]+\.py", body)))


def getter_name(parameter: str) -> str:
    """Register Parameter cell → composite getter (R15.2): `Labeler.FullyConnected` → `GetLabelerFullyConnected`."""
    return "Get" + re.sub(r"[^0-9A-Za-z]", "", parameter.strip("`"))


_NUM = re.compile(r"[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?")


def parse_value(cell: str):
    """Register Value cell → bool | int | float | list | str (backticks and a trailing '(default)' removed)."""
    s = cell.strip().replace("`", "")
    s = re.sub(r"\s*\(default\)\s*$", "", s).strip()
    if s.lower() in ("true", "false"):
        return s.lower() == "true"
    if _NUM.fullmatch(s):
        return float(s) if re.search(r"[.eE]", s) else int(s)
    if len(s) >= 2 and s[0] + s[-1] in ("[]", "()"):
        return [parse_value(x) for x in s[1:-1].split(",") if x.strip()]
    return s


def _f32(x: float) -> float:
    import struct
    return struct.unpack("f", struct.pack("f", x))[0]


def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def as_native(x):
    """Effective value → JSON-native (ITK arrays → lists, enums → names)."""
    if isinstance(x, (bool, int, float, str)) or x is None:
        return x
    if hasattr(x, "name") and isinstance(getattr(x, "name"), str):
        return x.name
    try:
        return [as_native(v) for v in x]
    except TypeError:
        pass
    for conv in (float, str):
        try:
            return conv(x)
        except (TypeError, ValueError):
            continue
    return repr(x)


def values_equal(register, effective) -> bool:
    """R15.3. No tolerance: float64 equality, or float32 equality (a `float` member holding the decimal)."""
    e = as_native(effective)
    if isinstance(register, bool) or isinstance(e, bool):
        return isinstance(register, bool) and isinstance(e, bool) and register is e
    if isinstance(register, list):
        return isinstance(e, list) and len(e) == len(register) and all(values_equal(r, v) for r, v in zip(register, e))
    if isinstance(e, list):  # scalar register vs ITK's broadcast array
        return len(e) > 0 and all(values_equal(register, v) for v in e)
    if _is_num(register):
        if not _is_num(e):
            return False
        r, v = float(register), float(e)
        return r == v or _f32(r) == _f32(v)
    return str(register) == str(e)


# ---------- conformance review (R16) ----------
CODE_DIRS = ("modules", "scripts", "tests")
REVIEW_CATEGORIES = {"deviation", "uncovered", "weak-test", "unapproved", "unverifiable"}
RESOLUTION = re.compile(r"^(fixed|design reopened \d{4}-\d{2}-\d{2}|dismissed by user \d{4}-\d{2}-\d{2}:\s*\S.*)$")


def code_files(root: Path) -> list:
    """Files under modules/, scripts/, tests/, excluding run outputs and bytecode (sorted, project-relative)."""
    out = []
    for d in CODE_DIRS:
        for f in (Path(root) / d).rglob("*"):
            rel = f.relative_to(root)
            if not f.is_file() or f.suffix == ".pyc" or any(p == "__pycache__" or p.endswith("_outputs") for p in rel.parts[:-1]):
                continue
            out.append(rel.as_posix())
    return sorted(out)


def code_fingerprint(root: Path) -> str:
    lines = [f"{rel}\t{sha256(Path(root) / rel)}" for rel in code_files(root)]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def review_findings(report: str) -> "list | None":
    """[(F-id, category)] from the report's '## Findings' table; [] for 'No findings.'; None if malformed."""
    body, first = section(report, "Findings")
    if not body.strip():
        return None
    rows = [(c[0], c[1].strip("` ")) for _, c in table_rows(body, first) if len(c) >= 2 and re.fullmatch(r"F\d+", c[0])]
    if not rows:
        return [] if re.search(r"^\s*No findings\.\s*$", body, re.M) else None
    return rows


def deviations(tasks_text: str) -> "dict | None":
    """{'rows': [{review, finding, category, resolution, line}], 'none': bool} or None if there's no section."""
    lines = tasks_text.splitlines()
    if not any(l.startswith("## ") and l[3:].strip().lower().startswith("deviations") for l in lines):
        return None
    body, first = section(tasks_text, "Deviations")
    rows = []
    for ln, c in table_rows(body, first):
        if len(c) >= 4 and re.fullmatch(r"\d+", c[0]) and re.fullmatch(r"F\d+", c[1]):
            rows.append({"review": int(c[0]), "finding": c[1], "category": c[2], "resolution": c[3], "line": ln})
    return {"rows": rows, "none": bool(re.search(r"^\s*None\b", body, re.M))}


def tasks_all_done(tasks_text: str) -> bool:
    return bool(re.search(r"^\s*- \[x\]", tasks_text, re.M | re.I)) and not re.search(r"^\s*- \[ \]", tasks_text, re.M)


# ---------- approvals ----------
def approvals_path(spec_dir: Path) -> Path:
    return spec_dir / "approvals.json"


def load_approvals(spec_dir: Path) -> list:
    p = approvals_path(spec_dir)
    if not p.is_file():
        return []
    return json.loads(p.read_text()).get("approvals", [])


def latest(records: list, phase: str):
    found = [r for r in records if r.get("phase") == phase]
    return found[-1] if found else None


def phase_state(spec_dir: Path, phase: str, _records=None) -> str:
    """'approved', 'STALE' or 'draft' (hash-based, chained to the previous phase)."""
    records = load_approvals(spec_dir) if _records is None else _records
    rec = latest(records, phase)
    if rec is None:
        return "draft"
    f = spec_dir / PHASE_FILE[phase]
    if not f.is_file() or sha256(f) != rec.get("sha256"):
        return "STALE"
    idx = PHASES.index(phase)
    if idx > 0:
        prev = PHASES[idx - 1]
        prev_rec = latest(records, prev)
        if phase_state(spec_dir, prev, records) != "approved" or prev_rec is None:
            return "STALE"
        if (rec.get("based_on") or {}).get("sha256") != prev_rec.get("sha256"):
            return "STALE"
    return "approved"


def states(spec_dir: Path) -> dict:
    records = load_approvals(spec_dir)
    return {ph: phase_state(spec_dir, ph, records) for ph in PHASES}


def implementation_open(root: Path) -> "str | None":
    """Slug of a spec whose design is validly approved and implementation not yet accepted."""
    specs = root / "specs"
    if not specs.is_dir():
        return None
    for d in sorted(specs.iterdir()):
        if d.is_dir():
            st = states(d)
            if st["design"] == "approved" and st["implementation"] != "approved":
                return d.name
    return None


if __name__ == "__main__":  # `python3 speclib.py status [root]`: hash-based status table
    import sys
    root = Path(sys.argv[2] if len(sys.argv) > 2 else os.getcwd())
    specs = root / "specs"
    if not specs.is_dir():
        print("No specs/ directory here.")
        sys.exit(0)
    dirs = [d for d in sorted(specs.iterdir()) if d.is_dir()]
    if not dirs:
        print("No specs yet.")
    for d in dirs:
        st = states(d)
        nxt = next((ph for ph in PHASES if st[ph] != "approved"), None)
        cells = "  ".join(f"{ph}={st[ph]}" for ph in PHASES)
        print(f"{d.name:30s} {cells}   → {'done' if nxt is None else nxt}")
