# rust-template (maintainers)
<!-- Instructions for agents and people who maintain this template repository. Decision IDs:
D-CG-01, D-CG-08, D-CG-09, D-CG-16, D-CG-20, D-DL-03, D-DL-04, D-WF-14. The generated projects'
own instructions are template/AGENTS.md.liquid; nothing in this file reaches them. -->

This repository is a cargo-generate template. `template/` is the payload that becomes a new project.
Everything else (this file, README.md, docs/, scripts/, test-matrix.sh, the justfile, .github/) maintains
it and never reaches a generated project. The root has no Cargo.toml on purpose: a root workspace
breaks generation inside the repository and leaks RUSTUP_TOOLCHAIN into the matrix.

## Commands
Run from the repository root, in PowerShell or Git Bash (the justfile calls Git Bash itself).
- `just matrix`: generate every matrix row and run the static checks (about a minute).
- `just matrix-full`: also build, lint, test and probe the generated projects (several minutes, all
  cores). The gate for any change under `template/`, `scripts/` or `test-matrix.sh`.
- `just check-decisions`: the decision index, records and IDs agree with the template.
- `just preview <name> -d key=value ...`: generate one project into `preview/<name>` to inspect it.
- One row: `MATRIX_FILTER=<regex> just matrix-full`. Keep its projects: `MATRIX_OUT=<dir outside the
  repo>`. Other switches are documented at the top of test-matrix.sh.
- Never `cargo generate` into the repository except `preview/`, and never run cargo in `template/`.
  Local runs use `-d rust_toolchain=stable` and `RUSTUP_AUTO_INSTALL=0` (the matrix does this), so
  the pinned toolchain is never downloaded unasked.

## Changing template/
- Any file that Claude Code, cargo, rustup or just discovers by name (AGENTS.md, CLAUDE.md, SKILL.md,
  settings.json, Cargo.toml, Cargo.lock, rust-toolchain.toml, justfile) keeps a `.liquid` suffix, so
  it stays inert here. cargo-generate strips the suffix.
- Only files in `include` (template/cargo-generate.toml) go through Liquid; every other file is
  copied byte for byte. In a rendered file, wrap GitHub `${{ }}` and just `{{ }}` in `{% raw %}`.
- Generated output is fmt-clean and lint-clean for any project name: the crate name appears only in
  `use` lines and in backticks in docs.
- A new option touches, in one change: cargo-generate.toml (string choices, default first; advanced
  options default to "preset"), the preset table and `allowed` map in pre.rhai, file removal in
  post.rhai (never `[conditional]` for an advanced option), PRESET_DEFAULTS and the option lists in
  scripts/matrix_rows.py, the expectations in scripts/check_project.py, and the decision log.
- Every config line that carries a decision gets its ID at the point of use (`# D-XX-NN`; inside an
  HTML comment in Markdown). JSON and skills are listed in the index's Files column instead.
  docs/maintaining.md specifies the README index and record formats.
- The AGENTS.md a project gets stays within 120 lines in every combination; the matrix enforces it.

## Rules
- The matrix and the checks are the gate. A failing row is a template bug until shown otherwise:
  fix `template/`, never weaken a check, drop a row or edit an expectation to get green. If a check
  is wrong, stop and show the user why.
- The specification behind every decision is the decision log (README.md index and
  docs/decisions/). Follow it; disagree once with evidence, then follow it or propose a superseding
  record.
- Never install tools or toolchains (`cargo install`, `rustup toolchain install`) without asking.
- Edit with small exact edits on freshly read text, never through the shell (sed, scripts,
  heredocs, redirection). Hook scripts written through a heredoc lost their backslashes once.
- Windows: `bash` on PowerShell's PATH is WSL; use `C:/Program Files/Git/bin/bash.exe`. Detect CR
  with Python, not MSYS grep. Keep generated paths short: Windows linking fails past 260 characters.
- Commit only when the user asks; never push. A release follows the checklist in docs/maintaining.md.

## Where to look
- README.md: options, generated trees and, last, the decision index (longer than one read; read
  it one area table at a time).
- docs/decisions/: one record per decision, by area.
- docs/maintaining.md: matrix details, decision-log formats, release checklist, adherence protocol.
- docs/adherence-log.md: results of the adherence protocol.
- docs/personal-setup.md: the developer's user-level Claude Code principles and what stays out of them.
