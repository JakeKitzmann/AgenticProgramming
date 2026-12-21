#!/usr/bin/env bash
# List specs under ./specs with each phase's state: approved / STALE (changed after approval) / draft.
# State comes from the hash-bound approval records (specs/<slug>/approvals.json), not frontmatter (R13.2).
set -euo pipefail
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/speclib.py" status "${1:-.}"
