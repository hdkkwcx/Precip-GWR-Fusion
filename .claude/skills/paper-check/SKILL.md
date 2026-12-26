---
name: paper-check
description: Check, without changing anything, that the paper is consistent and up to date - every figure and cited number traced to committed code, every make_paper.jl step reusable, and paper_plan.typ compiling cleanly. Use when the user asks to check the paper, after editing anything under reports/paper/, or after analysis code changed.
---

# Paper check

Read-only. Run from the repository root and report; never edit, commit or rerun anything here.

If `reports/paper/sources.toml` does not exist, stop and say so (an empty `reports/paper/` can be left by
`export_paper_numbers.py`): the user removed the paper on 2026-12-19, and README.md
("Reproduce the paper") has the steps to restore it. Do not restore it from this skill.

1. **Provenance.** `"${MIXEDGWR_PYTHON:-python3.13}" scripts/check_paper_provenance.py`
   It must end with `Every entry traces to committed code.` Report every `FAIL` line as it is.
   (The script needs Python 3.11 or later, for `tomllib`.)

2. **Steps.** `julia --project=. scripts/make_paper.jl` (the default is a dry run).
   Every analysis and figure step should be `REUSE`; data steps `OK` or `ABSENT`. For any other:
   - `CHANGED`: quote the files it lists. The fix is the user's call: review the diff
     (`git diff <commit> -- <files>`), then either rerun the step (`--run --force <step>`) or bump
     the step's `reviewed` commit in `reports/paper/sources.toml` if the change cannot move the result.
   - `STALE` / `MISSING`: quote the reason and the command the dry run prints.
   Never pass `--run` yourself: it reruns analyses (the benchmark alone takes about 2 h) and
   needs the user's go-ahead.

3. **Compile.** `typst compile reports/paper/paper_plan.typ "${TMPDIR:-/tmp}/paper_plan.pdf"` must finish
   with no warning or error. Keep the output path: without it, typst writes the PDF into `reports/paper/`.
   To read the text, `pdftotext "${TMPDIR:-/tmp}/paper_plan.pdf" -`.

Report a short table: provenance (OK or the failures), steps (counts by status and any non-OK
step), compile (clean or the messages). If everything passes, say so in one line.
