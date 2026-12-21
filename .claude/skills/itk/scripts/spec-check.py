#!/usr/bin/env python3
"""spec-check: lint a spec and check traceability between it and the code (R12.1–R12.6).

    spec-check.py <slug> [--phase requirements|design|implementation] [--root DIR]

Prints ERROR / WARN lines (file:line [rule] message). Exit 1 if any ERROR.
Standard library only. Rules: reference/approvals.md and reference/parameters.md.
"""
import argparse
import ast
import builtins
import io
import re
import sys
import tokenize
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import speclib as L  # noqa: E402

DOMAIN_TERMS = ["connected", "connectivity", "skeleton", "branch point", "endpoint", "spur", "cycle",
                "foreground", "background", "object", "hole", "boundary", "label", "surface", "vessel"]
VAGUE = ["robust", "accurate", "appropriate", "reasonable", "small", "large", "fast", "good",
         "sufficient", "approximately"]
BASES = {"definition", "literature", "data-derived", "itk-default-accepted", "user-decision", "sensitivity-tested"}
DECIDED = re.compile(r"^(proposed|TBD-USER|user \d{4}-\d{2}-\d{2}|user \((requirements|design|implementation) \d{4}-\d{2}-\d{2}\))$")
LOCATOR = re.compile(r"§|\bpp?\.|\bsec\b|section|\bch\.|chapter|\beq\.|table|\bfig", re.I)
PLACEHOLDER = re.compile(r"^<.*>$")
PY_EXEMPT_RECEIVERS = {"plt", "ax", "axs", "axes", "fig", "itk_provenance"}
VENDORED = {"itk_provenance.py", "itk_speclib.py"}  # copied from the skill by init-project.sh (R15.10)
PY_EXEMPT_METHODS = {"mkdir", "savefig", "write_text"}
BUILTINS = set(dir(builtins))


class Report:
    def __init__(self, root: Path):
        self.root, self.items = root, []

    def add(self, level, path, line, rule, msg):
        rel = Path(path).resolve().relative_to(self.root.resolve()) if path else ""
        self.items.append((level, f"{rel}:{line}" if line else f"{rel}", rule, msg))

    def err(self, *a):
        self.add("ERROR", *a)

    def warn(self, *a):
        self.add("WARN", *a)

    @property
    def errors(self):
        return sum(1 for i in self.items if i[0] == "ERROR")

    def print(self):
        for level, loc, rule, msg in self.items:
            print(f"{level:5s} {loc} [{rule}] {msg}")
        w = len(self.items) - self.errors
        print(f"spec-check: {self.errors} error(s), {w} warning(s)")


def is_approved(spec_dir: Path, phase: str, text: str) -> bool:
    return L.phase_state(spec_dir, phase) == "approved" or L.frontmatter(text).get("status") == "approved"


def frontmatter_consistency(rep, spec_dir, phase, path, text):
    if L.frontmatter(text).get("status") == "approved" and L.phase_state(spec_dir, phase) != "approved":
        rep.warn(path, 1, "status", f"frontmatter says approved but the approval record says {L.phase_state(spec_dir, phase)}")


# ---------- requirements ----------
def check_requirements(rep, spec_dir):
    path = spec_dir / "requirements.md"
    text = L.read(path)
    if not text:
        rep.err(path, 0, "missing", "requirements.md not found")
        return set(), set()
    frontmatter_consistency(rep, spec_dir, "requirements", path, text)
    defs_body, defs_line = L.section(text, "Definitions")
    defined = {}
    for ln, cells in L.table_rows(defs_body, defs_line):
        m = re.fullmatch(r"D(\d+)", cells[0]) if cells else None
        if m:
            defined[f"D{m.group(1)}"] = ln
    r_ids = set()
    cited_d = set()
    for ln, rid, body in L.criteria(text):
        r_ids.add(rid)
        if "SHALL" not in body:
            rep.err(path, ln, "ears", f"{rid} is not in EARS form (no SHALL)")
        if re.match(r"IF\b", body) and "THEN" not in body:
            rep.err(path, ln, "ears", f"{rid} starts with IF but has no THEN")
        ds = {f"D{n}" for n in L.D_ID.findall(body)}
        cited_d |= ds
        for d in sorted(ds - set(defined)):
            rep.err(path, ln, "d-id", f"{rid} cites {d}, which is not in Definitions")
        low = body.lower()
        if not ds:
            used = [t for t in DOMAIN_TERMS if re.search(rf"\b{re.escape(t)}s?\b", low)]
            if used:
                rep.err(path, ln, "undefined-term", f"{rid} uses {', '.join(used)} without citing a D-id")
        if not re.search(r"\d", body):
            vague = [v for v in VAGUE if re.search(rf"\b{v}\b", low)]
            if vague:
                rep.warn(path, ln, "vague", f"{rid} uses {', '.join(vague)} with no number")
    for d, ln in defined.items():
        if d not in cited_d:
            rep.warn(path, ln, "d-unused", f"{d} is defined but no criterion cites it")
    common(rep, spec_dir, "requirements", path, text)
    return r_ids, set(defined)


def common(rep, spec_dir, phase, path, text):
    for n, line in enumerate(text.splitlines(), 1):
        if "TBD-USER" in line and not line.lstrip().startswith(">"):
            rep.err(path, n, "tbd", "TBD-USER must be answered by the user before the gate")
    if is_approved(spec_dir, phase, text):
        for n, line in enumerate(text.splitlines(), 1):
            if "(proposed)" in line or re.search(r"\|\s*proposed\s*\|\s*$", line):
                rep.err(path, n, "proposed-after-approval", "approved document still contains a proposed marker")


# ---------- design ----------
def bib_keys(root: Path) -> set:
    return set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", L.read(root / "references.bib")))


def check_design(rep, spec_dir, r_ids, d_ids, root):
    path = spec_dir / "design.md"
    text = L.read(path)
    if not text:
        return set()
    frontmatter_consistency(rep, spec_dir, "design", path, text)
    body, first = L.section(text, "Parameter register")
    if not body:
        rep.err(path, 0, "register", "no '## Parameter register' section")
    keys = bib_keys(root)
    p_ids = set()
    for ln, cells in L.table_rows(body, first):
        if not cells or cells[0].startswith("~~"):
            continue
        if not re.fullmatch(r"P\d+", cells[0]):
            continue
        pid = cells[0]
        if len(cells) != 8:
            rep.err(path, ln, "register-row", f"{pid} has {len(cells)} columns, expected 8")
            continue
        if pid in p_ids:
            rep.err(path, ln, "register-dup", f"{pid} is used twice")
        p_ids.add(pid)
        _, comp, param, value, units, basis, just, decided = cells
        basis_v = basis.strip("`")
        for name, cell in (("component", comp), ("parameter", param), ("value", value), ("units", units), ("justification", just)):
            if not cell or PLACEHOLDER.match(cell):
                rep.err(path, ln, "register-empty", f"{pid} {name} is empty or a placeholder")
        if basis_v not in BASES:
            rep.err(path, ln, "register-basis", f"{pid} basis '{basis}' is not one of {sorted(BASES)}")
        if basis_v == "definition":
            ds = {f"D{n}" for n in L.D_ID.findall(just)}
            if not ds or ds - d_ids:
                rep.err(path, ln, "register-definition", f"{pid} basis definition needs an existing D-id (cites {sorted(ds) or 'none'})")
        if basis_v == "literature":
            cited = set(re.findall(r"\[([^\]\s]+)\]", just))
            if not cited:
                rep.err(path, ln, "register-literature", f"{pid} basis literature cites no [key]")
            for k in sorted(cited - keys):
                rep.err(path, ln, "register-literature", f"{pid} cites [{k}], which is not in references.bib")
            if not LOCATOR.search(just):
                rep.err(path, ln, "register-literature", f"{pid} gives no page/section for its citation")
        if not DECIDED.match(decided):
            rep.err(path, ln, "register-decided", f"{pid} 'decided by' is '{decided}'")
    check_plan(rep, path, text, r_ids, d_ids, keys)
    tr_body, _ = L.section(text, "Traceability")
    traced = L.expand_r_ids(tr_body)
    for rid in sorted(r_ids - traced, key=_rkey):
        rep.err(path, 0, "traceability", f"{rid} has no row in the Traceability table")
    common(rep, spec_dir, "design", path, text)
    return p_ids


TOL_BASES = {"analytic-bound", "convergence-study", "literature", "user-decision"}


def check_plan(rep, path, text, r_ids, d_ids, keys):
    body, _ = L.section(text, "Test plan")
    if not body:
        rep.err(path, 0, "plan", "no '## Test plan' section (reference/testing.md)")
        return
    seen, covered = set(), set()
    for ln, cells in L.plan_rows(text):
        vid = cells[0]
        if len(cells) != 7:
            rep.err(path, ln, "plan-row", f"{vid} has {len(cells)} columns, expected 7")
            continue
        if vid in seen:
            rep.err(path, ln, "plan-dup", f"{vid} is used twice")
        seen.add(vid)
        _, covers, inp, expected, tol, basis, just = cells
        for name, cell in (("covers", covers), ("input", inp), ("expected", expected), ("tolerance", tol), ("justification", just)):
            if not cell or PLACEHOLDER.match(cell):
                rep.err(path, ln, "plan-empty", f"{vid} {name} is empty or a placeholder")
        if not re.match(r"(analytic|reference):", expected):
            rep.err(path, ln, "plan-expected", f"{vid} Expected must start with 'analytic:' or 'reference:' (independent ground truth)")
        if tol != "exact" and not re.search(r"\d", tol):
            rep.err(path, ln, "plan-tolerance", f"{vid} tolerance must be 'exact' or a number with units")
        b = basis.strip("`")
        if b not in TOL_BASES:
            rep.err(path, ln, "plan-basis", f"{vid} tolerance basis '{basis}' is not one of {sorted(TOL_BASES)}")
        if b == "literature":
            cited = set(re.findall(r"\[([^\]\s]+)\]", just))
            if not cited or cited - keys or not LOCATOR.search(just):
                rep.err(path, ln, "plan-literature", f"{vid} literature basis needs a references.bib [key] and a page/section")
        rs = L.expand_r_ids(covers)
        ds = {f"D{n}" for n in L.D_ID.findall(covers)}
        for x in sorted(rs - r_ids, key=_rkey):
            rep.err(path, ln, "plan-covers", f"{vid} covers {x}, which does not exist")
        for x in sorted(ds - d_ids):
            rep.err(path, ln, "plan-covers", f"{vid} covers {x}, which is not in Definitions")
        if not rs:
            rep.err(path, ln, "plan-covers", f"{vid} covers no requirement ID")
        covered |= rs
    for rid in sorted(r_ids - covered, key=_rkey):
        rep.err(path, 0, "plan-coverage", f"{rid} has no V-id in the Test plan")


def _rkey(r):
    a, b = r[1:].split(".")
    return int(a), int(b)


# ---------- code ----------
CXX_PATTERNS = [re.compile(r"itkSet\w*Macro\s*\("), re.compile(r"\bm_\w+\s*\{\s*[^}\s][^}]*\}"),
                re.compile(r"->\s*Set(\w+)\s*\(")]
CXX_EXEMPT = re.compile(r"->\s*Set\w*Input\w*\s*\(|GraftOutput|//\s*wiring")


def project_scripts(root: Path) -> list:
    return [f for f in sorted(root.glob("scripts/*.py")) if f.name not in VENDORED]


def code_exists(root: Path) -> bool:
    return any(root.glob("modules/*/itk-module.cmake")) or bool(project_scripts(root))


def check_cxx(rep, root, used):
    for f in sorted(list(root.glob("modules/**/*.h")) + list(root.glob("modules/**/*.hxx"))):
        for n, line in enumerate(L.read(f).splitlines(), 1):
            if line.lstrip().startswith("//"):
                continue
            code = line.split("//", 1)[0]
            if any(p.search(code) for p in CXX_PATTERNS) and not CXX_EXEMPT.search(line):
                m = re.search(r"//\s*(P\d+)", line)
                if not m:
                    rep.err(f, n, "p-id-cxx", f"parameter use without a // P<n> comment: {line.strip()}")
                else:
                    used.setdefault(m.group(1), (f, n))
            for pid in re.findall(r"//.*?\b(P\d+)\b", line):
                used.setdefault(pid, (f, n))


def _comments(src: str) -> dict:
    out = {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT:
                out[tok.start[0]] = tok.string
    except (tokenize.TokenError, IndentationError):
        pass
    return out


def _call_exempt(call: ast.Call) -> bool:
    f = call.func
    if isinstance(f, ast.Name):
        return f.id in BUILTINS
    if isinstance(f, ast.Attribute):
        base = f.value
        while isinstance(base, (ast.Attribute, ast.Subscript, ast.Call)):
            base = base.func if isinstance(base, ast.Call) else base.value
        if isinstance(base, ast.Name) and base.id in PY_EXEMPT_RECEIVERS:
            return True
        return f.attr in PY_EXEMPT_METHODS
    return False


def check_python(rep, root, used):
    # tests/phantoms.py is the skill's ground-truth helper: its constants are phantom geometry, not pipeline parameters.
    files = [(f, False) for f in project_scripts(root)] + [(f, True) for f in sorted(root.glob("tests/**/*.py")) if f.name != "phantoms.py"]
    for f, is_test in files:
        src = L.read(f)
        try:
            tree = ast.parse(src)
        except SyntaxError as e:
            rep.err(f, e.lineno or 0, "syntax", str(e))
            continue
        comments = _comments(src)
        for ln, c in comments.items():
            for pid in re.findall(r"\b(P\d+)\b", c):
                used.setdefault(pid, (f, ln))
        marker = re.compile(r"#.*\b(P\d+|display" + (r"|V\d+|R\d+\.\d+" if is_test else "") + r")\b")
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or _call_exempt(node):
                continue
            args = list(node.keywords) + [a for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, (int, float)) and not isinstance(a.value, bool)]
            for a in args:
                target = a.value if isinstance(a, ast.keyword) else a
                if isinstance(a, ast.keyword) and a.arg is None:
                    continue
                if isinstance(a, ast.keyword) and re.fullmatch(r"P\d+", a.arg):  # run.check(f, P7=seed): the keyword is the P-id
                    used.setdefault(a.arg, (f, target.lineno))
                    continue
                lines = set(range(target.lineno, (target.end_lineno or target.lineno) + 1)) | {node.end_lineno or node.lineno}
                if not any(marker.search(comments.get(x, "")) for x in lines):
                    what = f"{a.arg}=" if isinstance(a, ast.keyword) else f"literal {target.value!r}"
                    rep.err(f, target.lineno, "p-id-py", f"{what} without a # P<n> or # display comment")


# ---------- run provenance (R15.9) ----------
CXX_LITERAL = re.compile(r"(?<![\w.])(true|false|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)f?(?![\w.])")


def _py_line_literals(src: str) -> dict:
    """{line: [constant values]} for numeric/bool constants in Python source."""
    out, negated = {}, set()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out
    for node in ast.walk(tree):  # parents before children, so a negated constant is seen first as -x
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant) \
                and isinstance(node.operand.value, (int, float)) and not isinstance(node.operand.value, bool):
            out.setdefault(node.lineno, []).append(-node.operand.value)
            negated.add(id(node.operand))
        elif isinstance(node, ast.Constant) and id(node) not in negated and isinstance(node.value, (bool, int, float)):
            out.setdefault(node.lineno, []).append(node.value)
    return out


def check_values(rep, root, register):
    """p-value: a line citing P<n> whose literals don't include the register's literal value."""
    literal = {}
    for pid, row in register.items():
        v = L.parse_value(row["value"])
        if row["basis"] != "data-derived" and (isinstance(v, (bool, int, float)) or (isinstance(v, list) and v)):
            literal[pid] = v

    def judge(f, n, pids, found):
        if not found:
            return
        for pid in pids:
            if pid in literal:
                want = literal[pid]
                scalars = want if isinstance(want, list) else [want]
                if not all(any(L.values_equal(w, x) for x in found) for w in scalars):
                    rep.err(f, n, "p-value", f"{pid} is {register[pid]['value']} in the register, but this line has {found}")

    for f in sorted(list(root.glob("modules/**/*.h")) + list(root.glob("modules/**/*.hxx"))):
        for n, line in enumerate(L.read(f).splitlines(), 1):
            if line.lstrip().startswith("//") or "//" not in line:
                continue
            code, comment = line.split("//", 1)
            pids = re.findall(r"\b(P\d+)\b", comment)
            found = [m.group(1) == "true" if m.group(1) in ("true", "false") else L.parse_value(m.group(1))
                     for m in CXX_LITERAL.finditer(code)]
            judge(f, n, pids, found)
    pys = project_scripts(root) + [f for f in sorted(root.glob("tests/**/*.py")) if f.name != "phantoms.py"]
    for f in pys:
        src = L.read(f)
        lits = _py_line_literals(src)
        for n, c in _comments(src).items():
            judge(f, n, re.findall(r"\b(P\d+)\b", c), lits.get(n, []))


def check_provenance(rep, root, design_path, design_text, register):
    for rel in L.script_paths(design_text):
        f = root / rel
        if not f.is_file():
            continue
        try:
            tree = ast.parse(L.read(f))
        except SyntaxError:
            continue
        calls = {(n.func.value.id if isinstance(n.func.value, ast.Name) else "", n.func.attr)
                 for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        if ("itk_provenance", "start") not in calls or not any(a == "check" for _, a in calls):
            rep.err(f, 1, "provenance-missing", f"{rel} is in the Scripts table but doesn't call itk_provenance.start(...) and run.check(...) (R15.1)")
    for comp in L.composite_rows(design_text):
        mod = root / comp["module"]
        if not comp["module"].startswith("modules/") or not mod.is_dir():
            continue
        headers = "\n".join(L.read(h) for h in sorted(mod.glob("**/*.h")))
        for pid in comp["pids"]:
            if pid == "P0" or pid not in register:
                continue
            g = L.getter_name(register[pid]["parameter"])
            name = g[3:]
            if not (re.search(rf"itkGet\w*Macro\(\s*{name}\b", headers) or re.search(rf"\b{g}\s*\(", headers)):
                rep.err(design_path, comp["line"], "getter-missing",
                        f"{comp['class']} owns {pid} ({register[pid]['parameter']}) but {comp['module']} declares no {g}() (R15.2)")


def check_tests(rep, root, r_ids, have_code, plan):
    """plan: {V-id: set(R-ids)} from the design's Test plan, or {} when there is none (legacy R-id mode)."""
    cited_r, cited_v = set(), set()
    for f, ln, name, seg in L.test_functions(root):
        rs = L.expand_r_ids(seg)
        vs = {f"V{n}" for n in L.V_ID.findall(seg)}
        if plan:
            if not vs:
                rep.err(f, ln, "test-v-id", f"{name} cites no V-id from the Test plan")
            for v in sorted(vs - set(plan), key=lambda x: int(x[1:])):
                rep.err(f, ln, "test-v-id", f"{name} cites {v}, which is not in the Test plan")
            for v in vs & set(plan):
                cited_r |= plan[v]
        else:
            if not rs:
                rep.err(f, ln, "test-r-id", f"{name} cites no requirement ID")
            cited_r |= rs
        for rid in sorted(rs - r_ids, key=_rkey):
            rep.err(f, ln, "test-r-id", f"{name} cites {rid}, which does not exist")
        cited_v |= vs
    for f in sorted(root.glob("modules/*/test/*.cxx")):
        text = L.read(f)
        ids = L.expand_r_ids(text)
        vs = {f"V{n}" for n in L.V_ID.findall(text)}
        if not ids and not (vs & set(plan)):
            rep.err(f, 1, "test-r-id", "C++ test file cites no V-id or requirement ID")
        for rid in sorted(ids - r_ids, key=_rkey):
            rep.err(f, 1, "test-r-id", f"cites {rid}, which does not exist")
        cited_r |= ids | {r for v in vs & set(plan) for r in plan[v]}
        cited_v |= vs
    if have_code:
        for v in sorted(set(plan) - cited_v, key=lambda x: int(x[1:])):
            rep.err(None, 0, "v-unimplemented", f"{v} has no test implementing it")
        for rid in sorted(r_ids - cited_r, key=_rkey):
            rep.warn(None, 0, "untested", f"{rid} has no test citing it")


# ---------- conformance review (R16.7) ----------
def check_review(rep, root, spec_dir, strict):
    tasks_path = spec_dir / "tasks.md"
    emit = rep.err if strict else (lambda path, line, rule, msg: rep.warn(path, line, rule, msg + " (review pending: tasks still open)"))
    review_path = spec_dir / "review.md"
    review = L.read(review_path)
    findings = []
    n = None
    if not review:
        emit(review_path, 0, "review-missing", "no review.md: run the independent conformance review (reference/review.md)")
    else:
        h = L.frontmatter(review)
        n = int(h["review"]) if h.get("review", "").isdigit() else None
        for name in ("requirements", "design"):
            f = spec_dir / f"{name}.md"
            if h.get(f"{name}_sha256") != (L.sha256(f) if f.is_file() else None):
                emit(review_path, 1, "review-stale-spec", f"{name}.md changed after review {n}: run the review again")
        if h.get("code_fingerprint") != L.code_fingerprint(root):
            emit(review_path, 1, "review-stale-code", f"code changed after review {n}: run the review again")
        findings = L.review_findings(review) or []
    dev = L.deviations(L.read(tasks_path))
    if dev is None or (not dev["rows"] and not dev["none"]):
        emit(tasks_path, 0, "deviations-missing", "tasks.md needs a '## Deviations' section: a row per finding, or 'None (review <n>)'")
        return
    for r in dev["rows"]:
        if not L.RESOLUTION.match(r["resolution"].strip()):
            emit(tasks_path, r["line"], "deviation-unresolved",
                 f"review {r['review']} {r['finding']}: resolution '{r['resolution']}' is not fixed / design reopened <date> / dismissed by user <date>: <reason>")
    current = {(r["finding"]): r for r in dev["rows"] if r["review"] == n}
    for fid, cat in findings:
        r = current.get(fid)
        if r is None:
            emit(review_path, 0, "deviation-unresolved", f"review {n} {fid} ({cat}) has no row in tasks.md ## Deviations")
        elif r["resolution"].strip() == "fixed":
            emit(tasks_path, r["line"], "deviation-unresolved", f"review {n} {fid} is marked fixed, but review {n} still reports it: run the review again")


def run(slug: str, root: Path, phase: "str | None" = None, review: "str | None" = None) -> Report:
    """review: None = auto (strict for --phase implementation or when every task is ticked, else WARN); 'off' = skip."""
    rep = Report(root)
    spec_dir = root / "specs" / slug
    if not spec_dir.is_dir():
        rep.err(None, 0, "missing", f"specs/{slug} not found")
        return rep
    upto = L.PHASES.index(phase) if phase else 2
    r_ids, d_ids = check_requirements(rep, spec_dir)
    if upto >= 1:
        p_ids = check_design(rep, spec_dir, r_ids, d_ids, root)
        design_text = L.read(spec_dir / "design.md")
        have_code = code_exists(root)
        if design_text and upto >= 2:
            used = {}
            check_cxx(rep, root, used)
            check_python(rep, root, used)
            plan = {c[0]: L.expand_r_ids(c[1]) for _, c in L.plan_rows(design_text) if len(c) == 7}
            check_tests(rep, root, r_ids, have_code, plan)
            register = L.register_rows(design_text)
            check_values(rep, root, register)
            check_provenance(rep, root, spec_dir / "design.md", design_text, register)
            tasks_text = L.read(spec_dir / "tasks.md")
            accepted = L.phase_state(spec_dir, "implementation") == "approved"
            if review != "off" and tasks_text and not accepted:  # an accepted spec's review was checked at acceptance
                strict = phase == "implementation" or L.tasks_all_done(tasks_text)
                check_review(rep, root, spec_dir, strict)
            for pid in sorted(set(used) - p_ids, key=lambda x: int(x[1:])):
                f, n = used[pid]
                rep.err(f, n, "p-id-unknown", f"{pid} is cited in code but not in the register")
            if have_code:
                for pid in sorted(p_ids - set(used) - {"P0"}, key=lambda x: int(x[1:])):
                    rep.warn(spec_dir / "design.md", 0, "p-id-unused", f"{pid} is in the register but no code cites it")
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("slug")
    ap.add_argument("--phase", choices=L.PHASES)
    ap.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    rep = run(a.slug, Path(a.root), a.phase)
    rep.print()
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
