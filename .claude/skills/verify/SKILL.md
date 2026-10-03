---
name: verify
description: Run this template repository's gate (the decision-log check and the cargo-generate test matrix) and report the evidence. Use before committing changes to this repository and whenever asked to verify, check or test the template.
---
This repository is a cargo-generate template, not a Rust project: its gate is the matrix, which generates projects from `template/` into a temporary directory and checks them. Run every command from the repository root.

1. Run `just check-decisions`.
2. Run `git status --porcelain -- template scripts test-matrix.sh`. If it lists nothing, run `just matrix` (render tier, under a minute). If it lists anything, run `just matrix-full` instead (several minutes on all cores): it also builds, tests and probes the generated projects. If the user may be running a game or a timed GPU job, ask before `just matrix-full`.
3. The matrix prints one line per row. If the output is long, redirect it once to `target/verify.log` and read that file rather than running the matrix again. To repeat one row, set `MATRIX_FILTER=<regex>`; to inspect its generated project, set `MATRIX_OUT` to a directory outside the repository, or run `just preview <name> -d key=value ...`.
4. A failing row is a template bug until shown otherwise. Fix `template/`, never the checks: do not weaken `scripts/` or `test-matrix.sh`, drop a row, or edit a decision's expectation to get green. If a check itself is wrong, stop and show the user why.
5. Report one line per command with its result, for example: `just check-decisions`: ok (2 warnings); `just matrix-full`: PASS, 57 rows in 260 s. Say which tier ran, and that `just matrix` alone builds nothing.
