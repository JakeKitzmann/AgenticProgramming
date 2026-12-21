#!/usr/bin/env bash
# pixi run Doctor — health check for an ITK-skill project. Exit 0 only if nothing FAILs.
#   1. SuperBuild ITK exists and matches the pinned tag/SHA            (R7.10)
#   2. `import itk` resolves to build/ITK-build, not PyPI ITK          (R7.10, R1.10)
#   3. no `itk`/`itk-*` distributions installed in the env             (finding 6)
#   4. requirements.txt matches the environment                         (R7.5)
#   5. (online) a v6.0.0 tag exists while the pin is still older        (R7.7, warning only)
#   6. diagrams: ARCHITECTURE.md covers every module; module READMEs have one (R9.6, warnings)
#   7. spec-check on every spec (R12.7)
#   8. gate-guard hook installed; stale approvals listed (R13.6)
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_common.sh"
SKILL_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fails=0
ok()   { printf '  ok    %s\n' "$*"; }
warn() { printf '  WARN  %s\n' "$*"; }
fail() { printf '  FAIL  %s\n' "$*"; fails=$((fails + 1)); }

echo "ITK skill doctor — $ROOT"

if need_itk 2>/tmp/itk-doctor.$$; then
  ok "SuperBuild ITK at $ITK_GIT_TAG ($ITK_GIT_SHA)"
  tagsha="$(git -C "$ITK_SRC" rev-parse "${ITK_GIT_TAG}^{commit}" 2>/dev/null || true)"
  [ "$tagsha" = "$ITK_GIT_SHA" ] || fail "tag $ITK_GIT_TAG resolves to '${tagsha:-nothing}', not the pinned SHA"
else
  fail "$(cat /tmp/itk-doctor.$$)"
fi
rm -f /tmp/itk-doctor.$$

itk_file="$(python -c 'import itk; print(itk.__file__)' 2>/dev/null || true)"
case "$itk_file" in
  "") fail "import itk failed (run 'pixi run SuperBuild', then 'pixi run Link')" ;;
  "$ITK_BUILD"/*) ok "import itk -> $itk_file" ;;
  *) fail "import itk -> $itk_file (not the SuperBuild ITK; remove PyPI itk or any [itk] extra)" ;;
esac

stray="$(python - <<'PY'
import importlib.metadata as md
names = sorted({d.metadata["Name"] for d in md.distributions() if d.metadata["Name"]})
print(" ".join(n for n in names if n.lower() == "itk" or n.lower().startswith(("itk-", "itk_"))))
PY
)"
if [ -n "$stray" ]; then fail "PyPI ITK packages installed: $stray"; else ok "no PyPI ITK packages"; fi

if python "$SKILL_SCRIPTS/freeze-requirements.py" --check >/tmp/itk-freeze.$$ 2>&1; then
  ok "requirements.txt is current"
else
  fail "requirements.txt is stale; regenerating (review and commit it):"
  sed 's/^/        /' /tmp/itk-freeze.$$
  python "$SKILL_SCRIPTS/freeze-requirements.py" >/dev/null
fi
rm -f /tmp/itk-freeze.$$

if [ "${ITK_GIT_TAG:-}" != "v6.0.0" ] && git ls-remote --exit-code --tags \
     https://github.com/InsightSoftwareConsortium/ITK.git refs/tags/v6.0.0 >/dev/null 2>&1; then
  warn "ITK v6.0.0 is tagged: move the pin in pixi.toml (ITK_GIT_TAG/ITK_GIT_SHA) and re-run SuperBuild"
fi

arch="$ROOT/ARCHITECTURE.md"
if [ ! -f "$arch" ] || ! grep -q '```mermaid' "$arch"; then
  warn "ARCHITECTURE.md missing or has no Mermaid diagram (reference/diagrams.md)"
else
  ok "ARCHITECTURE.md has a pipeline diagram"
fi
for dir in "$ROOT"/modules/*/; do
  [ -f "$dir/itk-module.cmake" ] || continue
  name="$(basename "$dir")"
  [ -f "$arch" ] && ! grep -q "$name" "$arch" && warn "module $name is not in ARCHITECTURE.md"
  grep -q '```mermaid' "$dir/README.md" 2>/dev/null || warn "modules/$name/README.md has no algorithm diagram"
done

for spec in "$ROOT"/specs/*/; do
  [ -d "$spec" ] || continue
  slug="$(basename "$spec")"
  if out="$(python3 "$SKILL_SCRIPTS/spec-check.py" "$slug" --root "$ROOT" 2>&1)"; then
    ok "spec-check $slug: $(echo "$out" | tail -1)"
  else
    fail "spec-check $slug: $(echo "$out" | tail -1) (pixi run SpecCheck $slug)"
  fi
done

if grep -qs gate-guard.py "$ROOT/.claude/settings.json"; then
  ok "gate-guard hook installed"
else
  fail "gate-guard hook missing from .claude/settings.json (templates/claude-settings.json)"
fi
for pair in "itk_provenance.py:itk_provenance.py" "speclib.py:itk_speclib.py"; do
  src="$SKILL_SCRIPTS/${pair%%:*}"; dst="$ROOT/scripts/${pair##*:}"
  if [ ! -f "$dst" ]; then
    warn "scripts/${pair##*:} missing: scripts can't record provenance (init-project.sh places it)"
  elif ! cmp -s "$src" "$dst"; then
    warn "scripts/${pair##*:} differs from the skill's ${pair%%:*}: re-copy it (reference/provenance.md)"
  else
    ok "scripts/${pair##*:} matches the skill"
  fi
done
stale="$(python3 "$SKILL_SCRIPTS/speclib.py" status "$ROOT" | grep STALE || true)"
[ -z "$stale" ] && ok "no stale approvals" || warn "stale approvals (re-approve or revert):"$'\n'"$stale"

[ "$fails" -eq 0 ] && echo "All checks passed." || echo "$fails check(s) failed."
exit $(( fails > 0 ))
