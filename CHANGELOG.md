# Changelog

All notable changes to the template are recorded here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and releases are tagged `vX.Y.Z`
following [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).
<!-- D-CG-18: a release bumps template_version in template/pre.rhai, moves the Unreleased entries
under a new version heading with the release date, and is tagged vX.Y.Z (docs/maintaining.md,
"Release checklist"). Generated projects record the version in their ADR 0001. -->

A template version changes major when a project generated from it would need a manual change to
keep building or keep its options meaning the same; minor when it adds an option, a file or a rule;
patch when it fixes one.

## [Unreleased]

## [0.2.0] - 2026-11-02

What a generated project learned from Nebula's first month
(docs/plans/done/2026-11-02-carry-back-nebula.md).

### Added

- The error crates from the start: `thiserror` in every kind and `anyhow` in app and bevy, at
  the root of a workspace and inherited by the member (D-TL-38).
- A Tests section in AGENTS.md, and the Rust, Bevy and experiment rules Nebula's audit found
  missing: assertions that can fail, one `#[test]` per expensive fixture under nextest, runs sized
  to their check, no sleeping tests, one home for each value, types that say what they hold,
  fixed-width types across the wire, saves and the GPU, one copy of a helper, functions over 100
  lines named in the report, the environment read in one `Result` function, `tracing` over
  `eprintln!`, comments that cite ADRs and never plan steps, `Single` over `iter().next()`,
  ordering against exported `SystemSet`s, no `assert!` in `Plugin::build`, Bevy 0.19's
  resource-as-component trap, and experiments reverted by commit. docs/dev/rust-conventions.md
  holds the detail (D-TL-37, D-MO-14, D-WF-18). The AGENTS.md budget is 150 rendered lines.
- Issues as the store for loose ends when the project is on GitHub (`ci != none`):
  `.github/ISSUE_TEMPLATE/finding.md`, step 11 opens one per follow-up, plans name the issues
  they take up, commits carry `Fixes #N`, and issue work needs no go-ahead (D-WF-19).
- The verify skill names two false alarms, the `target/` race with rust-analyzer and a stale
  incremental cache's `.llvm.<number>` link errors; CLAUDE.md says to commit from Bash with
  `git commit -q -F -` and a heredoc, since PowerShell splits a quoted message.
- nextest writes each test's wall time to `target/nextest/default/junit.xml` on every run.
- The README recommends `layout = workspace` for a Bevy game, gains an "Adopting the template in
  an existing repository" subsection, and its quick start, the favorite and ADR 0001's record
  links name the hosted repository, `https://github.com/paul-s-cameron/rust-template`
  (`TEMPLATE_REPO` in pre.rhai; the links are version-exact). docs/adherence-log.md records
  Nebula's month as the first live observation.

### Changed

- `just verify` runs the tests last (`fmt-check lint doc deny test`), so a format, lint, doc or
  policy failure shows within a minute (D-TL-14).
- A plan of several steps runs `just verify` once, at its last step; the steps before it run the
  narrow checks AGENTS.md step 8 names (D-WF-02, D-WF-03, D-WF-05).
- Every binary the template writes is declared `test = false`, and the nextest lines pass
  `--tests`, so `just test` links only the targets that hold tests (D-TL-36).
- A Bevy project's dependencies carry line tables only (`debug = "line-tables-only"`), which cut
  Nebula's test-build debug files from 29 GB to 5 GB and its link-time memory peak from +40 GB
  to +5 GB (D-TL-28).

### Removed

- The rendered `Cargo.lock` of app and lib: with dependencies in every kind no rendered lock is
  exact, so the first cargo command writes it and the first commit holds it, as it already did for
  bevy (D-CG-11 superseded by D-TL-38; D-TL-15 revised).
- What a month of use never touched (docs/plans/done/2026-11-02-prune-the-payload.md): the
  opt-in pre-commit hook, its `install-hooks` recipe and `--chmod` step (D-TL-30 withdrawn); the
  verify skill's step that pointed at a `run-*` skill generator; the `/feature` skill and
  workflow.md's "Sessions" section (D-CC-06, D-WF-15 withdrawn); the `commit_style` option, so
  every project uses the plain message style and a project adopting release tooling writes the
  Conventional Commits rules into its own workflow.md (D-WF-11); `branch_model = dev` (D-WF-12);
  `license = Prosperity-3.0.0`, the one value that needed `license-file` (D-TL-32); and
  `stop_hook = check` with its `stop-check.sh` script (D-CC-08). The dropped values abort
  generation naming the value, so a saved `[values]` block that uses one fails loudly; the
  payload went from 36 files to 32 and `customize` asks eight options instead of nine.

## [0.1.0] - 2026-10-05

The first release: commit a124d46, the state Nebula adopted on 2026-10-03 and the one its
ADR 0001 names, with the experiment branches and branch rules it carried back on 2026-10-05.

### Added

- Prompts: `kind` (app, lib, bevy), `layout` (single, workspace), `module_style` (self_named,
  mod_rs) and `customize`, which reveals nine advanced options: `lint_profile`, `unsafe_policy`,
  `license`, `commit_policy`, `commit_style`, `branch_model`, `ci`, `stop_hook` and
  `rust_toolchain`. Their defaults come from one preset table per kind.
- Agent instructions for generated projects: AGENTS.md (task tiers T0-T3, the eleven steps,
  conduct rules, Rust judgement calls), CLAUDE.md importing it, docs/dev/workflow.md and
  docs/dev/rust-conventions.md, the `verify` and `feature` skills, and a permission set in
  .claude/settings.json.
- A definition of done in one recipe, `just verify` (format check, Clippy with warnings denied,
  nextest plus doctests, rustdoc with warnings denied, cargo-deny), which CI runs on every branch.
- Lint profiles in the manifest, the rust-toolchain.toml pin, cargo-deny, nextest and rustfmt
  configuration, LF line endings, an opt-in pre-commit format check, Dependabot, and an ADR 0001
  recording every option value.
- The Bevy kind: the bevy dependency, a `dev` feature for dynamic linking, Bevy build profiles,
  the measured lint delta, the CI system libraries, and an AGENTS.md line to check the profile
  overrides after `cargo remove`, which deletes the `wgpu-types` one.
- Experiment branches for `branch_model = trunk`: work that may be dropped goes on an
  `exp/<slug>` branch that its approved plan names, and step 2 puts the agent on the task's branch.
- Ask rules for `git switch` with `-f`, `--force`, `--discard-changes` or a `-C` after another
  argument, and `git checkout` with `-f` or `--force`, which the branch allow rules would
  otherwise pass.
- rust-conventions: a separate Clippy line for a crate that must build on its own, and the
  settings rule in the single-to-workspace recipe; `.gitignore`: the scheduled-task files.
- Validation at generation: names that are not valid crate names, and toolchain pins or
  `rust_version` values below the edition-2024 or Bevy floor, abort with a message that names
  them.
- Maintainer tooling: the test matrix (`just matrix`, `just matrix-full`) with its row generator,
  static checker, value-source row and ADR 0001 replay, `just check-decisions`, template CI on
  Linux and Windows at the oldest and newest supported cargo-generate, a maintainer `verify`
  skill, and docs/maintaining.md with the release checklist and the adherence protocol.
