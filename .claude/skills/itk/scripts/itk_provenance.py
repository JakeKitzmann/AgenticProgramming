"""Run provenance for ITK-skill scripts (R15, reference/provenance.md). Standard library + itk (optional).

    import itk_provenance
    run = itk_provenance.start(__file__, inputs=["data/ct.nrrd"])  # refuses without an approved design
    ...  f = itk.XImageFilter.New(image, Sigma=0.5); f.Update()     # P2
    run.check(f)                                                     # read back, compare, write JSON; exit 1 on mismatch

Writes scripts/<stem>_outputs/provenance.json. Copied into each project by init-project.sh;
do not edit the project copy (itk-doctor warns when it differs from the skill's).
"""
import datetime
import hashlib
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

try:
    import itk_speclib as L  # project copy
except ImportError:  # running from the skill (tests)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import speclib as L  # noqa: E402

SCHEMA = "itk-skill-provenance/1"
TRACKED = ("modules", "scripts", "tests", "specs")


def _refuse(msg: str):
    print(f"itk_provenance: refusing to run: {msg}", file=sys.stderr)
    sys.exit(2)


def _sha(path: Path) -> "str | None":
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _git(root: Path, *args) -> "str | None":
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def git_state(root: Path) -> dict:
    commit = _git(root, "rev-parse", "HEAD")
    if commit is None:
        return {"commit": None, "dirty": True, "dirty_files": [], "reason": "not a git repository, or no commit yet"}
    status = _git(root, "status", "--porcelain", "--untracked-files=all", "--", *TRACKED) or ""
    files = []
    for line in status.splitlines():
        path = line[3:].split(" -> ")[-1].strip().strip('"')
        if re.match(r"scripts/[^/]+_outputs/", path) or "__pycache__/" in path:
            continue  # a run's own outputs don't make the code dirty
        files.append(path)
    return {"commit": commit.strip(), "dirty": bool(files), "dirty_files": files}


def itk_state(root: Path) -> dict:
    toml = L.read(root / "pixi.toml")
    tag = re.search(r'^\s*ITK_GIT_TAG\s*=\s*"([^"]*)"', toml, re.M)
    sha = re.search(r'^\s*ITK_GIT_SHA\s*=\s*"([^"]*)"', toml, re.M)
    try:
        import itk
        runtime = str(itk.Version.GetITKVersion())
    except Exception:  # no itk, or the call moved (confirm on ITK 6.0, #16)
        runtime = None
    return {"pin_tag": tag and tag.group(1), "pin_sha": sha and sha.group(1), "runtime_version": runtime}


def image_info(path: Path) -> "dict | None":
    """Header-only metadata via ImageIO (no pixel read). None if itk is missing or can't read the file."""
    try:
        import itk
        mode = getattr(getattr(itk, "CommonEnums", None), "IOFileMode_ReadMode", None)
        if mode is None:
            mode = itk.ImageIOFactory.ReadMode
        io = itk.ImageIOFactory.CreateImageIO(str(path), mode)
        if io is None:
            return None
        io.SetFileName(str(path))
        io.ReadImageInformation()
        n = io.GetNumberOfDimensions()
        return {"size": [int(io.GetDimensions(i)) for i in range(n)],
                "spacing": [float(io.GetSpacing(i)) for i in range(n)],
                "origin": [float(io.GetOrigin(i)) for i in range(n)],
                "direction": [[float(v) for v in io.GetDirection(i)] for i in range(n)],
                "component": str(io.GetComponentTypeAsString(io.GetComponentType())),
                "pixel": str(io.GetPixelTypeAsString(io.GetPixelType()))}
    except Exception:
        return None


def find_spec(root: Path, rel_script: str):
    """The single spec whose design's Scripts table lists the script (R15.5)."""
    hits = [d for d in sorted((root / "specs").glob("*/")) if rel_script in L.script_paths(L.read(d / "design.md"))]
    if not hits:
        _refuse(f"{rel_script} is not listed in any design's '## Scripts' table, so there is no register to check it against.")
    if len(hits) > 1:
        _refuse(f"{rel_script} is listed by more than one design ({', '.join(d.name for d in hits)}).")
    return hits[0]


class Run:
    def __init__(self, script: str, inputs=()):
        self.script = Path(script).resolve()
        self.root = L.find_root(self.script)
        if self.root is None:
            _refuse(f"{self.script} is not inside an ITK-skill project (specs/ + pixi.toml with ITK_SKILL_DIR).")
        self.rel = self.script.relative_to(self.root).as_posix()
        self.spec_dir = find_spec(self.root, self.rel)
        state = L.phase_state(self.spec_dir, "design")
        if state != "approved":
            _refuse(f"specs/{self.spec_dir.name}/design.md is {state}: no approved register to compare against. "
                    f"The researcher approves with `pixi run Approve {self.spec_dir.name} design`.")
        rec = L.latest(L.load_approvals(self.spec_dir), "design") or {}
        design = L.read(self.spec_dir / "design.md")
        self.register = L.register_rows(design)
        self.composites = {c["class"]: c for c in L.composite_rows(design)}
        self.out = self.script.with_name(self.script.stem + "_outputs")
        self.record = {
            "schema": SCHEMA, "status": None, "script": self.rel,
            "time_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "python": platform.python_version(), "platform": platform.platform(),
            "git": git_state(self.root), "itk": itk_state(self.root),
            "environment": {n: _sha(self.root / n) for n in ("requirements.txt", "pixi.lock")},
            "spec": {"slug": self.spec_dir.name, "design_sha256": rec.get("sha256"),
                     "approved": rec.get("date"), "approver": rec.get("approver")},
            "inputs": [], "parameters": [], "mismatches": [],
        }
        for p in inputs:
            path = Path(p) if Path(p).is_absolute() else self.root / p
            if not path.is_file():
                path = Path.cwd() / p
            self.record["inputs"].append({"path": str(p), "sha256": _sha(path), "image": image_info(path) if path.is_file() else None})
        g = self.record["git"]
        if g["dirty"]:
            print(f"WARNING: results from uncommitted code: {', '.join(g['dirty_files']) or g.get('reason', 'unknown state')}")

    # ---- parameters ----
    def owned(self, cls: str) -> list:
        if cls in self.composites:
            return [p for p in self.composites[cls]["pids"] if p != "P0"]
        return [p for p, r in self.register.items() if p != "P0" and L.class_name(r["component"]) == cls]

    def _entry(self, pid: str, effective, source: str, component=None) -> dict:
        row = self.register.get(pid)
        e = {"id": pid, "component": component or (row or {}).get("component"), "parameter": (row or {}).get("parameter"),
             "register": (row or {}).get("value"), "effective": L.as_native(effective), "source": source}
        if row is None:
            e["result"], e["reason"] = "mismatch", "P-id not in the register"
        elif row["basis"] == "data-derived":
            e["result"] = "derived"
        else:
            e["result"] = "match" if L.values_equal(L.parse_value(row["value"]), effective) else "mismatch"
        return e

    def check(self, *filters, **script_values):
        """Read back every owned P-id from each filter (after Update()), compare, write provenance.json."""
        entries = []
        for f in filters:
            cls = str(f.GetNameOfClass())
            pids = self.owned(cls)
            if not pids:
                entries.append({"id": None, "component": cls, "parameter": None, "register": None, "effective": None,
                                "source": cls, "result": "mismatch", "reason": "unregistered component: no P-ids in the register or Composite filter table"})
            for pid in pids:
                getter = L.getter_name(self.register[pid]["parameter"]) if pid in self.register else None
                if getter is None or not hasattr(f, getter):
                    entries.append({"id": pid, "component": cls, "parameter": (self.register.get(pid) or {}).get("parameter"),
                                    "register": (self.register.get(pid) or {}).get("value"), "effective": None,
                                    "source": f"{cls}.{getter}", "result": "mismatch", "reason": f"no getter {getter}"})
                    continue
                entries.append(self._entry(pid, getattr(f, getter)(), f"{cls}.{getter}", cls))
        for pid, value in script_values.items():
            entries.append(self._entry(pid, value, "script"))
        rec = self.record
        rec["parameters"] = entries
        rec["mismatches"] = [e for e in entries if e["result"] == "mismatch"]
        rec["status"] = "mismatch" if rec["mismatches"] else "ok"
        self.out.mkdir(exist_ok=True)
        dest = self.out / "provenance.json"
        dest.write_text(json.dumps(rec, indent=2) + "\n")
        self._print_block(dest)
        if rec["mismatches"]:
            for e in rec["mismatches"]:
                print(f"MISMATCH {e['id'] or '-'} {e['component']}.{e['parameter']}: register {e['register']!r}, "
                      f"effective {e['effective']!r}{' (' + e['reason'] + ')' if e.get('reason') else ''}", file=sys.stderr)
            print("itk_provenance: effective parameters differ from the approved register; stopping (R15.4).", file=sys.stderr)
            sys.exit(1)
        return rec

    def _print_block(self, dest: Path):
        r = self.record
        g, i, s = r["git"], r["itk"], r["spec"]
        commit = (g["commit"] or "none")[:12] + (" (DIRTY)" if g["dirty"] else " (clean)")
        print(f"provenance: specs/{s['slug']} design {(s['design_sha256'] or '?')[:12]} (approved {s['approved']}) · "
              f"commit {commit} · ITK {i['runtime_version']} (pin {i['pin_tag']} {(i['pin_sha'] or '?')[:12]})")
        for inp in r["inputs"]:
            print(f"inputs: {inp['path']} {(inp['sha256'] or 'MISSING')[:12]}")
        n = {k: sum(1 for e in r["parameters"] if e["result"] == k) for k in ("match", "derived", "mismatch")}
        print(f"parameters: {n['match']} match, {n['derived']} derived, {n['mismatch']} mismatch → "
              f"{dest.relative_to(self.root).as_posix()}")


def start(script: str, inputs=()) -> Run:
    return Run(script, inputs)
