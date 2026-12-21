# Independent conformance review

**The agent that wrote the code doesn't certify it.** Before the implementation gate, a fresh subagent with no implementation history checks the code against the approved spec. Its report is bound to the exact code it reviewed and shown to the researcher unedited.

## When
After every task in `tasks.md` is ticked (S9), and again after any code fix that a review asked for. Any edit to the code after a review makes it stale (`review-stale-code`). Re-run it.

## Procedure
1. **Bundle:** `python3 "$ITK_SKILL_DIR/scripts/review.py" bundle <slug>`. This writes `build/review/<slug>-bundle.md`, which holds:
   - the prompt below
   - the approved `requirements.md` and `design.md`
   - the spec-check report
   - the code diff since the design approval

   It never includes `tasks.md`, `approvals.json` or anything from the conversation.
2. **Review:** start an Agent (`subagent_type: general-purpose`) with exactly this prompt, adding nothing about the code:
   > You are an independent conformance reviewer. Read `<absolute path to the bundle>` in full and follow the instructions at its top. Use only that file. Return only the report.
3. **Save verbatim:** write the subagent's reply, unchanged, to `build/review/<slug>-report.md`.
4. **Record:** `python3 "$ITK_SKILL_DIR/scripts/review.py" record <slug> build/review/<slug>-report.md`. This writes `specs/<slug>/review.md`: a header with the review number, date, commit, spec hashes and code fingerprint, then the report byte-for-byte. A malformed report is refused; re-run the reviewer. Claude never writes `review.md` any other way (gate-guard rule i).
5. **Resolve:** for **each** finding, ask the researcher in its own question, never bundled into the gate:
   - *Fix the code*: fix it, then repeat from step 1. The re-review must no longer report the finding.
   - *Reopen the design*: the spec changes instead (`parameters.md` § Changes). That runs the design gate again, and then the review again.
   - *Dismiss*: only with the researcher's reason. Record it as `dismissed by user <date>: <reason>`.
6. **Deviations:** `tasks.md` `## Deviations` gets one row per finding, as `| Review | Finding | Category | Resolution |`. With no findings it says `None (review <n>)`.
7. **Gate:** `pixi run SpecCheck <slug>` must be clean with the review rules strict (`--phase implementation`). The gate message starts with `review.md` in full and the spec-check report, both **unedited**, then Claude's summary.

## Reviewer prompt
<!-- PROMPT START -->
# Instructions for the conformance reviewer

You are an **independent conformance reviewer** for a research image-analysis project. You did not write this code. Your only job is to say, precisely, where the code and tests differ from the approved specification below.

**Rules:**
- Use only this file. Do not open other files, run code, or search the web.
- The approved `requirements.md` and `design.md` are the authority. If code and spec disagree, the code is wrong unless the spec is self-contradictory. Report that too.
- Be concrete: quote the spec text, and give `file:line` from the diff. Don't suggest fixes, don't praise, don't summarise the code.
- If you can't judge something from this material, report it as `unverifiable`. Don't guess.

**Check, one by one:**
1. **Every R-id:** does the code do what it says, and nothing contrary to it? Is there a test (via its V-id) for it?
2. **Every P-id** in the Parameter register: the value (exact), the units (mm vs voxels), and where it's used. Every use in the code must carry its `// P<n>` / `# P<n>`, and every result-affecting number in the code must have a P-id.
3. **Every Composite filter row:** the internal filters and their order, the owned P-ids, and a `Get<Parameter>()` for each owned P-id (fixed ones reading the internal filter).
4. **Every V-id** in the Test plan: does the test's input, expected value and tolerance match the plan's exactly? Is the expected value independent of the code under test (a phantom or an external reference), not computed by it?
5. **Library use:** any call outside ITK must have approval A in the Library search table, and any hand-written algorithm must have approval B. No pixel loops or hand-written numerics in Python.
6. **Anything else** the code does that no requirement asks for.

**Output exactly this, and nothing else:**

```
## Findings
| ID | Category | Location | Spec (quoted) | Code does |
|---|---|---|---|---|
| F1 | <deviation / uncovered / weak-test / unapproved / unverifiable> | <file:line> | <R/P/V/D-id "quoted text"> | <what the code does instead> |

## Checked
- R1.1: ok / see F<n> / unverifiable
- P1: ok / see F<n>
- V1: ok / see F<n>
```

If there are no findings, the Findings section is the single line `No findings.` (and `## Checked` still lists every ID).

**Categories:**
- `deviation`: the code differs from the design, the register, the Composite filter table or the Test plan
- `uncovered`: behaviour that no requirement asks for
- `weak-test`: a test that doesn't check what its V-id says
- `unapproved`: a tier-2 call without approval A, or hand-coding without approval B
- `unverifiable`: can't be judged from this material
<!-- PROMPT END -->

## `review.md` and Deviations formats
- **`review.md` header**, written by the script: `review` (a number), `date`, `commit`, `requirements_sha256`, `design_sha256`, `code_fingerprint`.
- **The fingerprint** is a SHA-256 over the sorted paths and contents of `modules/`, `scripts/` and `tests/`, without `*_outputs/` or `__pycache__/`. Running a script doesn't change it.
- **Deviations resolutions:** `fixed` | `design reopened YYYY-MM-DD` | `dismissed by user YYYY-MM-DD: <reason>`. A `fixed` row for a finding the **current** review still reports is an error.

## spec-check rules
| Rule | Catches |
|---|---|
| `review-missing` | no `specs/<slug>/review.md` |
| `review-stale-spec` | requirements or design changed after the review |
| `review-stale-code` | code changed after the review |
| `deviations-missing` | no `## Deviations` section, or one with neither rows nor `None` |
| `deviation-unresolved` | a current finding without a valid resolution, a `fixed` one that's still reported, or a dismissal without a reason |

These are ERRORs with `--phase implementation` (which `pixi run Approve <slug> implementation` uses) and once every task is ticked. While tasks are still open they are WARNs.

## Limits
- **Same model family.** The reviewer is independent of the implementation history, but not of the model's blind spots. The researcher's own reading of `review.md` and the diff still matters.
- **Verbatim is a procedure, not a proof.** The fingerprint proves *which code* was reviewed. It doesn't prove the report wasn't changed before `record`.
- **The bundle is the reviewer's whole view by instruction only.** A subagent could still open other files.
- **Review adds to the tests (`testing.md`) and run provenance (`provenance.md`); it doesn't replace them.**
