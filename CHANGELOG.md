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

What a generated project learned from Nebula's first month
(docs/plans/2026-11-02-carry-back-nebula.md); to be tagged `v0.2.0`.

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
