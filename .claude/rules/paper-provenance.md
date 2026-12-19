---
paths:
  - "reports/paper/**"
  - "scripts/make_paper.jl"
  - "scripts/*paper*.py"
  - "scripts/plot_*.py"
  - "scripts/run_*.jl"
  - "src/util/RunProvenance.jl"
---

# Paper provenance

`reports/` was removed on 2026-12-19. What follows about `reports/paper/` applies once it is restored
(README.md, "Reproduce the paper") or a new paper starts there; scripts record provenance either way.

`/paper-check` is the read-only check.

- A script whose outputs reach the paper records its provenance: `start_provenance` first thing in
  `main` (git state, Julia version, `Manifest.toml`, thread counts and CPU, a SHA-256 for every
  input file) and
  `finish_provenance!` into `provenance.csv` at the end (`src/util/RunProvenance.jl`). Its plot
  script calls `write_plot_provenance` (`scripts/plot_provenance.py`). A figure copied into
  `reports/paper/figures/` gets an entry in `reports/paper/sources.toml`, and
  `python scripts/check_paper_provenance.py` checks the whole paper. Runs for the paper start from
  a clean tree. The paper never types a result: a cited number gets a `[[table]]` block in
  `reports/paper/sources.toml`, `python scripts/export_paper_numbers.py` writes it to `reports/paper/numbers/`, and
  `paper_plan.typ` reads it with `val` / `pct`. A number worked out from several rows (a range, a
  median, a largest gap) is a `[table.stats.<name>]` entry, read with `stat`, so the check covers it;
  the paper computes nothing itself. Every `[[item]]` and `[[table]]` names a `step` in the
  `[[step]]` graph of `sources.toml`, which `scripts/make_paper.jl` walks and the check enforces: a
  new figure or table, or a new run behind one, gets its step there with the exact command. After
  changing analysis code, `make_paper.jl` reports the steps it touches as CHANGED: rerun them with
  `--run --force <step>`, or, only once the diff is checked and cannot move the result, bump the
  step's `reviewed` commit.
