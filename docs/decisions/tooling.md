# Tooling decisions (TL)

This area covers the Rust tooling and repository hygiene of a generated project: the toolchain
pin and `rust-version`, the lint tables, Clippy and rustfmt configuration, the `just` recipes and
the `just verify` gate, tests, the lockfile, cargo-deny, the GitHub Actions workflow and
Dependabot, the git files, licences, and what the Bevy kind adds. Each record describes what the
template does now. Where the implementation departs from the original design on purpose, the
record says "Differs from the design".

How to read the Why fields: a link is a primary source. "Verified locally" means checked on the
maintainer's Windows machine while the template was designed or built (Rust 1.96, just 1.58,
cargo-nextest 0.9.137, cargo-deny 0.19.8, cargo-generate 0.23.7). "Measured" means counted on the
developer's own code: bevy_galaxy (Bevy 0.18, about 18 kLOC), fathom_core (a no_std library in
the rover repository) and rover itself. "Own repositories" means observed in the developer's other
repositories (odyssers, do_something, video_tool, svp_adjust and others) while the template was
designed. "Dated" marks facts about Rust 1.97 to 1.100 taken from release posts and changelogs,
true on 2026-10-03; nothing in the template depends on 1.100. Unmarked statements are judgement.
In Implemented in, paths starting with `template/` are payload files, and `.claude/settings.json`
means the generated project's settings (rendered from `template/.claude/settings.json.liquid`);
the other paths are files of this repository.

## D-TL-01 Toolchain pin
- **Decision:** `rust-toolchain.toml` pins one exact stable release with `profile = "minimal"` and
  the components rustfmt, clippy and rust-analyzer. `just setup` and CI install it with
  `rustup toolchain install`; Dependabot proposes the bumps.
- **Default / option:** `rust_toolchain` = `1.99.0` in every kind's preset (the newest stable while
  v0.1.0 was prepared; Rust 1.99.0 was released on 2026-10-01). Free text: `stable`, `beta`,
  `nightly`, `nightly-YYYY-MM-DD` or `x.y[.z]`. cargo-generate's regex checks a declared value;
  pre.rhai applies the same rule to an undeclared one (`customize = false`), takes a TOML boolean
  from a values file as a string so the message names it, and aborts on a numeric pin older than
  the floor: 1.85 (edition 2024), or for bevy `BEVY_RUST_VERSION`. A dated nightly is not compared
  with the floor, because pre.rhai has no table from dates to versions.
- **Why:** Local builds, CI and rust-analyzer use one compiler, so new Clippy lints arrive as a
  reviewed pin bump instead of a red main branch on their release day. The file and its keys are
  rustup's ([overrides](https://rust-lang.github.io/rustup/overrides.html)). The rust-analyzer
  proxy follows the file (verified locally) and the Claude Code LSP plugin runs that proxy, hence
  the component. Dependabot's `rust-toolchain` ecosystem updates exact and dated pins
  ([GitHub changelog](https://github.blog/changelog/2025-08-19-dependabot-now-supports-rust-toolchain-updates/)).
  Large Rust applications pin exactly too (uv, ruff and oxc pin 1.99.0). Cost: a machine without
  the pinned release downloads it on first use, unless `RUSTUP_AUTO_INSTALL=0`.
- **Alternatives:** Floating `stable` as the default: lints change without notice (it remains a
  value). No toolchain file. "Libraries never pin": the pin governs only the project's own
  development, and the MSRV job (D-TL-02) covers users. A fixed choice list including `esp`: free
  text covers stable and nightly, and `esp` belongs to the embedded edits (D-TL-34).
- **Implemented in:** `template/rust-toolchain.toml.liquid`; the preset table and `is_toolchain`
  in `template/pre.rhai`; the placeholder and regex in `template/cargo-generate.toml`; the `setup`
  recipe in `template/justfile.liquid`; the install steps in
  `template/.github/workflows/ci.yml.liquid`; the `rust-toolchain` entry in
  `template/.github/dependabot.yml`.
- **Enforced by:** rustup, which selects the pin for every cargo command in the project.
  `scripts/check_project.py` on every matrix row: channel equals the option, profile minimal,
  exactly the three components, no other keys. Abort row `x03` rejects an invalid channel, and
  rows `x04` (app, 1.84) and `x05` (bevy, 1.94.1) a pin below the floor.
  `.claude/settings.json` asks before `Edit(rust-toolchain.toml)`.
- **Revisit when:** Every template release (docs/maintaining.md, release checklist step 1, sets
  the newest stable in pre.rhai and `PRESET_DEFAULTS`), or when rustup changes how it installs a
  pinned toolchain.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: pins below the floor abort.

## D-TL-02 Minimum supported Rust version
- **Decision:** `rust-version` is the pinned toolchain's major.minor for app and bevy, and `1.85`
  (the edition-2024 floor) for lib. A lib project's CI has an `msrv` job running
  `cargo +1.85 check --workspace --all-targets --locked`. clippy.toml has no `msrv` key.
  Differs from the design: for a channel pin (`stable`, `beta`, `nightly`), which has no number,
  app falls back to 1.85 as designed, but bevy falls back to 1.95, the `rust-version` of Bevy
  0.19.1 (`BEVY_RUST_VERSION`). The design gave 1.85, below what Bevy needs; Cargo then printed
  notes such as "wgpu-types requires Rust 1.87".
- **Default / option:** Derived by pre.rhai, never prompted: `rust_version` and `msrv_job` (`on`
  for lib, `off` otherwise). A value supplied by `--define` or a favorite overrides them; pre.rhai
  rejects a `rust_version` that is not `x.y[.z]`, one below the floor (1.85, or for bevy
  `BEVY_RUST_VERSION`; a lower value is also a Cargo error with edition 2024), and a numeric pin
  older than `rust_version`. The msrv job exists only when `ci` is not `none`. For app and bevy the
  value is set once, at generation: a toolchain bump to a numbered pin, by Dependabot or by hand,
  raises it to the new pin's major.minor in the same change, as the comments in Cargo.toml and
  rust-toolchain.toml and workflow.md section 7 say; a library keeps its MSRV.
- **Why:** With resolver 3, Cargo prefers dependency versions whose `rust-version` fits the
  package's own ([resolver](https://doc.rust-lang.org/cargo/reference/resolver.html),
  [rust-version](https://doc.rust-lang.org/cargo/reference/rust-version.html)). A low value helps
  a library's users but only makes an application or game choose older dependencies, since nobody
  builds those with an older compiler. Clippy reads `rust-version` when clippy.toml sets no
  `msrv` ([Clippy README](https://github.com/rust-lang/rust-clippy/blob/master/README.md)), so a
  second copy would only drift. Dependabot's rust-toolchain updater changes only
  `rust-toolchain.toml` ([dependabot-core](https://github.com/dependabot/dependabot-core/blob/main/rust_toolchain/lib/dependabot/rust_toolchain/file_updater.rb)),
  so an app's `rust-version` fell behind the pin after the first bump and Clippy kept lints for
  the newer compiler off (verified locally: `manual_is_multiple_of` fired with `rust-version =
  "1.96"` and not with `"1.85"`); hence the instruction to raise it with each bump. A pin or
  `rust_version` below the floor generated without error and then failed every cargo command
  ("rust-version 1.80 is incompatible with the version (1.85.0) required by the specified edition"),
  or for bevy pinned a compiler too old for Bevy 0.19 (verified locally).
- **Alternatives:** One rule for every kind. An `msrv` key in clippy.toml (two sources of truth).
  An MSRV job for apps and games: they are built only with the pin (`-d msrv_job=on` still adds
  one). A gate step that fails when the pin's major.minor and `rust-version` differ (not shipped;
  more recipe code than a comment where the bump happens).
- **Implemented in:** step 3 and `BEVY_RUST_VERSION` in `template/pre.rhai`; `rust-version` and
  its comments in `template/Cargo.toml.liquid` (members inherit it); the comment in
  `template/rust-toolchain.toml.liquid` (app and bevy); the rust-toolchain entry's comment in
  `template/.github/dependabot.yml`; section 7 of `template/docs/dev/workflow.md.liquid`; the
  `msrv` job in `template/.github/workflows/ci.yml.liquid`; the comment in `template/clippy.toml`;
  the derived rows of `template/docs/decisions/0001-template-baseline.md.liquid`; the oracle
  `rust_version()` in `scripts/matrix_rows.py`.
- **Enforced by:** `scripts/check_project.py` on every row: `rust-version` equals the oracle's
  value; the msrv job exists exactly when `msrv_job = on` and uses `+<rust_version>`; clippy.toml
  has no `msrv`. Edge rows `e06` (pin `1.97`) and `e07` (bevy with a nightly pin) exercise the
  derivation; abort rows `x04` to `x06` the floor. The generated msrv job enforces the floor in CI;
  it has not run yet (Rust 1.85 is not installed locally, and nothing has been pushed). Raising
  `rust-version` with a bump is instruction only.
- **Revisit when:** A new edition raises the lib floor; every Bevy minor bump (release checklist
  step 3 updates `BEVY_RUST_VERSION` in pre.rhai and matrix_rows.py).
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the floor check, and app and bevy raise `rust-version` with each numbered pin bump.

## D-TL-03 Edition 2024 and resolver 3
- **Decision:** Every manifest uses `edition = "2024"`. The workspace layout's virtual root writes
  `resolver = "3"` explicitly.
- **Default / option:** No option.
- **Why:** A virtual workspace has no `package.edition` to infer the resolver from, so the field
  must be set ([workspaces](https://doc.rust-lang.org/cargo/reference/workspaces.html)); without
  it, a workspace of edition-2024 members fell back to resolver 1 (verified locally). Resolver 3
  is edition 2024's default and brings the `rust-version`-aware fallback that D-TL-02 relies on
  ([resolver](https://doc.rust-lang.org/cargo/reference/resolver.html)).
- **Alternatives:** `resolver = "2"`, which many exemplar workspaces still write and which ignores
  `rust-version` by default. Leaving the line out.
- **Implemented in:** `template/Cargo.toml.liquid` (`edition`, and `resolver` in the workspace
  branch); `edition.workspace = true` in `template/crates/{{project-name}}/Cargo.toml.liquid`.
- **Enforced by:** `scripts/check_project.py`: edition 2024 on every row, `resolver = "3"` on
  workspace rows.
- **Revisit when:** The next Rust edition is released.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-04 Lints in the manifest at warn
- **Decision:** Lint levels live in `[lints]` (single layout) or `[workspace.lints]` (workspace
  layout), at `warn`. Source never carries `#![deny(warnings)]`. Lint groups use
  `priority = -1`. Workspace members carry only `[lints] workspace = true`. A per-crate delta is a
  crate-root `#![expect(..., reason = "...")]` or `#![deny(...)]`, repeated in that crate's
  examples, tests and benches, which are separate crate roots. A suppression at a site is
  `#[expect(lint, reason = "...")]`, never `#[allow]`.
- **Default / option:** No option.
- **Why:** Warnings are denied only at the gate (D-TL-12), so an exploratory build or a toolchain
  bump never stops on a warning; `#![deny(warnings)]` in source "opts out of Rust's famed
  stability" because every new lint can break the build
  ([Rust design patterns](https://rust-unofficial.github.io/patterns/anti_patterns/deny-warnings.html)).
  Clippy's `lint_groups_priority` rejects a group at the same priority as one of its lints, and
  Cargo rejects member lint tables next to `workspace = true` (both verified locally;
  [cargo#13157](https://github.com/rust-lang/cargo/issues/13157), still open). The developer's
  rover sets `clippy::all = "deny"` in its manifest; that blocks exploratory builds, so it is not
  the default, but a safety-critical crate may still deny named lints at its crate root.
- **Alternatives:** `#![deny(warnings)]` in source. Deny levels in the manifest (rover). Member
  lint tables (Cargo errors).
- **Implemented in:** the `[lints]` tables and their comments in `template/Cargo.toml.liquid`;
  `[lints] workspace = true` in `template/crates/{{project-name}}/Cargo.toml.liquid`; the
  workspace line of the Rust section in `template/AGENTS.md.liquid`; the Crates section of
  `template/docs/dev/rust-conventions.md`; the `lint` recipe comment in `template/justfile.liquid`.
- **Enforced by:** `scripts/check_project.py`: the manifest has exactly the `rust` and `clippy`
  lint tables, and a member's `[lints]` is exactly `workspace = true`. `just lint` denies warnings,
  and the matrix's dead-code probe must fail it. `allow_attributes` and
  `allow_attributes_without_reason` (D-TL-05) turn a bare `#[allow]` into a gate failure. Nothing
  scans source for `#![deny(warnings)]`.
- **Revisit when:** Cargo lets members extend inherited lints (cargo#13157).
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-05 Lint tables and lint profile
- **Decision:** The manifest's lint tables are fixed per option combination. Rust lints:
  `unsafe_code` (D-TL-10), `missing_docs` (lib only), `missing_debug_implementations`,
  `unreachable_pub`, `unused_qualifications`, `unused_lifetimes`, `redundant_lifetimes`, and the
  `rust_2018_idioms` group. Clippy, `strict`: the `pedantic` group with `must_use_candidate`,
  `similar_names` and `too_many_lines` allowed, plus `missing_errors_doc` and
  `missing_panics_doc` allowed for app and bevy. Clippy, `standard`: no pedantic;
  `wildcard_imports` and `enum_glob_use`. Both profiles: `dbg_macro`, `todo`, `unimplemented`,
  `unwrap_used`, `print_stdout`, `print_stderr`, `exit`, `allow_attributes`,
  `allow_attributes_without_reason`, `undocumented_unsafe_blocks`, `unused_result_ok`, and the
  module-style lint (D-MO-01). Bevy's additions are D-TL-06.
- **Default / option:** `lint_profile` = `strict` | `standard`; preset `strict` for app and lib,
  `standard` for bevy. The derived `missing_docs` is `warn` for lib and `allow` (line omitted)
  otherwise.
- **Why:** Pedantic is cheapest on day one, before there is code to retrofit, and agents fix its
  findings cheaply. Measured: on fathom_core about 85% of strict's findings were real; rover
  turned pedantic down only for the retrofit cost (about 258 hits on existing code), and two other
  repositories of the developer's adopted it (own repositories). On bevy_galaxy strict as first specified gave 86
  hits per kLOC, mostly ECS and numeric noise, hence `standard` for Bevy. Each restriction lint
  targets a known agent failure: leftovers (`dbg_macro`, `todo`, `unimplemented`), panics in
  library code, printing instead of logging, silent suppressions, undocumented `unsafe`, discarded
  errors (`unused_result_ok`). An application's library is internal API, so its error and panic
  doc sections are optional. The tables gave zero warnings on a fresh library and binary
  (verified locally). Lint reference: [Clippy lints](https://doc.rust-lang.org/clippy/lints.html).
- **Alternatives:** Whole restriction or nursery groups, or `clippy::cargo` (noise and churn).
  `unused_crate_dependencies` (false positives per target). `module_name_repetitions` (moved to
  restriction, so allowing it under pedantic does nothing). `redundant_pub_crate` (contradicts
  `unreachable_pub`). `arbitrary_source_item_ordering` (breaks top-down reading order). A curated
  list without pedantic as the app and lib default (kept as `standard`). `expect_used` and
  `let_underscore_must_use`: D-TL-07.
- **Implemented in:** `template/Cargo.toml.liquid`; the presets in `template/pre.rhai`; the
  placeholder in `template/cargo-generate.toml`; the "lints off on purpose" line in
  `template/docs/dev/rust-conventions.md`; the rows of
  `template/docs/decisions/0001-template-baseline.md.liquid`.
- **Enforced by:** `scripts/check_project.py` compares the rendered tables with
  `expected_lints()` exactly, on every matrix row. `just lint` denies the warnings on build rows.
  Changing the tables is an ask-first edit in AGENTS.md's Boundaries (instruction; settings.json
  has no rule for Cargo.toml).
- **Revisit when:** Every toolchain bump: an unknown-lint or renamed-lint warning means the tables
  and `expected_lints` need the new name (release checklist step 2). Also when `strict` proves
  noisy on a new kind of code.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-06 Bevy lint delta
- **Decision:** A Bevy project also allows `elided_lifetimes_in_paths` (`rust_2018_idioms` stays
  on) and Clippy's `too_many_arguments` and `type_complexity`. With `lint_profile = strict` it
  also allows `needless_pass_by_value`, `cast_precision_loss`, `cast_possible_truncation`,
  `cast_sign_loss` and `cast_possible_wrap`, and a manifest comment says to re-enable the casts
  per module where conversions matter (save formats, networking).
- **Default / option:** Applies with `kind = bevy`; the cast and pass-by-value allowances only
  with `lint_profile = strict`.
- **Why:** Measured on bevy_galaxy: 297 of 303 `elided_lifetimes_in_paths` hits were system
  parameters, 98 of 101 `needless_pass_by_value` hits were `Res` or `Query` arguments, and 526
  cast hits came from numeric and graphics code, about 1 in 9 sampled being real. With the delta,
  `standard` falls from 40 to 23 hits per kLOC and `strict` from 81 to 29. Bevy itself allows the
  two Clippy lints ([Bevy Cargo.toml](https://github.com/bevyengine/bevy/blob/main/Cargo.toml),
  [bevy#17249](https://github.com/bevyengine/bevy/pull/17249)), and so does bevy_new_2d
  ([Cargo.toml](https://github.com/TheBevyFlock/bevy_new_2d/blob/main/Cargo.toml)).
- **Alternatives:** No delta (42% of `standard`'s hits on bevy_galaxy were ECS noise). Turning
  `rust_2018_idioms` off as a whole. Keeping the cast lints for game code.
- **Implemented in:** the `kind == "bevy"` blocks of `template/Cargo.toml.liquid`; the
  system-parameter line of the Bevy section in `template/AGENTS.md.liquid`.
- **Enforced by:** `scripts/check_project.py` (`expected_lints()` for bevy rows). The one Bevy row
  that `MATRIX_BEVY_BUILD=1` compiles, and template CI's weekly `bevy` job, run `just lint` on it.
- **Revisit when:** A Bevy minor changes system-parameter style, or `bevy_lint` supports the
  pinned Bevy release (D-TL-28).
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-07 Restriction lints kept and dropped
- **Decision:** `let_underscore_must_use` is not enabled and `expect_used` stays off. The rule
  instead: panics mean bugs, and an `expect` message states why failure is impossible.
- **Default / option:** No option.
- **Why:** Measured on bevy_galaxy: 81 of 85 `let_underscore_must_use` hits were a benign
  `let _ = write!(string, ...)`, and `_ = expr;` bypasses the lint; rustc's `unused_must_use`
  still catches a value dropped without any binding. Lints that are both noisy and bypassable
  teach an agent to bypass. An `expect` that names its precondition is the documented use
  ([Result::expect](https://doc.rust-lang.org/std/result/enum.Result.html#method.expect),
  [BurntSushi on unwrap](https://burntsushi.net/unwrap/)); whether a message is good is judgement,
  not mechanics.
- **Alternatives:** `expect_used = "warn"` and a ban on `expect`, both proposed during research.
- **Implemented in:** the restriction-lint comment in `template/Cargo.toml.liquid`; the Errors
  line of `template/AGENTS.md.liquid`; "Errors and panics" in
  `template/docs/dev/rust-conventions.md`.
- **Enforced by:** Instruction only, for the `expect` rule. `scripts/check_project.py`'s exact
  lint tables keep both lints out.
- **Revisit when:** Agents repeatedly write `expect` messages that state nothing (the adherence
  log), or Clippy gains a check of `expect` messages.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-08 Clippy configuration
- **Decision:** `clippy.toml` sets `allow-unwrap-in-tests`, `allow-expect-in-tests` and
  `allow-print-in-tests` to `true`, and shows a commented `disallowed-methods` example in which
  each entry has a `reason`. It sets neither `allow-dbg-in-tests` nor `msrv`.
- **Default / option:** No option.
- **Why:** In a test a panic is a failure with a message; measured on bevy_galaxy, 23 of 36
  `unwrap_used` hits were in tests. A `dbg!` left in a test is still debris. The allowances cover
  `#[test]` functions and `#[cfg(test)]` code only
  ([Clippy lint configuration](https://doc.rust-lang.org/clippy/lint_configuration.html)), so
  helpers in `tests/` follow D-TL-09. `disallowed-methods` is the cheapest home for a project
  rule, and Clippy prints its reason when it fires. `msrv` comes from `rust-version` (D-TL-02).
- **Alternatives:** Only the unwrap and expect allowances. `allow-dbg-in-tests`. An `msrv` key.
- **Implemented in:** `template/clippy.toml`; the `unwrap_used` comment in
  `template/Cargo.toml.liquid`; Tests in `template/docs/dev/rust-conventions.md`.
- **Enforced by:** `scripts/check_project.py`: the three keys are `true`, `msrv` and
  `allow-dbg-in-tests` are absent. `.claude/settings.json` asks before `Edit(clippy.toml)`.
- **Revisit when:** Clippy renames these options, or a project's own rules outgrow
  `disallowed-methods`.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-09 Printing binaries opt out at the crate root
- **Decision:** `print_stdout` and `print_stderr` warn everywhere; a binary that prints opts out
  at its crate root with `#![expect(clippy::print_stdout, reason = "...")]`, written over several
  lines. The app's `src/main.rs` carries it; the bevy `main.rs` does not. A helper in `tests/`
  outside `#[test]` functions that unwraps returns `Result` or carries a crate-root
  `#![expect(clippy::unwrap_used, reason = "...")]`.
- **Default / option:** No option.
- **Why:** Library code logs through `tracing`, and the binary is the one place that writes
  results (measured on bevy_galaxy: no print hits in the library, 35 in binaries and examples). An
  `#[expect]` whose lint never fires raises `unfulfilled_lint_expectations`, so the Bevy
  `main.rs`, which prints nothing, must not carry one (verified locally). On one line the
  attribute passed 100 columns and failed `cargo fmt --check` in the prototype (verified
  locally), hence the wrapping.
- **Alternatives:** Print lints for library crates only (the lint table would then differ per
  crate). Allowing printing workspace-wide.
- **Implemented in:** `template/src/main.rs.liquid`; the `print_stdout` comment in
  `template/Cargo.toml.liquid`; Tests in `template/docs/dev/rust-conventions.md`.
- **Enforced by:** `just lint` and `just fmt-check` on every build row, including the row with a
  56-character project name: an unneeded `expect`, an unmarked print or an over-long attribute
  fails the gate.
- **Revisit when:** The app's starter `main.rs` stops printing.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-10 Unsafe code policy
- **Decision:** `unsafe_code = "forbid"` by default. With `deny`, unsafe code is allowed through
  `#[expect(unsafe_code, reason = "...")]` on the smallest item plus a `// SAFETY:` comment on
  every block, and AGENTS.md requires the user's go-ahead first.
- **Default / option:** `unsafe_policy` = `forbid` | `deny`; preset `forbid` for every kind.
- **Why:** Most projects never need `unsafe`, and `forbid` gives the strongest guarantee at no
  cost: no inner attribute can lower it, so allowing unsafe later is a deliberate manifest edit.
  The developer's rover uses `deny` for exactly that reason, since firmware needs unsafe; five of
  the developer's repositories use `forbid` (own repositories). `deny` is the recommended value
  for FFI, embedded and firmware, where `undocumented_unsafe_blocks` (D-TL-05) makes the SAFETY
  comment mechanical.
- **Alternatives:** `deny` as the default (proposed during research). No `unsafe_code` lint.
- **Implemented in:** `template/Cargo.toml.liquid`; the placeholder in
  `template/cargo-generate.toml`; the presets in `template/pre.rhai`; the `unsafe` line of the
  Rust section in `template/AGENTS.md.liquid`; the row in
  `template/docs/decisions/0001-template-baseline.md.liquid`.
- **Enforced by:** rustc: `forbid` cannot be overridden in source. Clippy's
  `undocumented_unsafe_blocks` at the gate. `scripts/check_project.py`: the level equals the
  option, and the AGENTS.md rule with `SAFETY` appears exactly when `deny`.
- **Revisit when:** A project needs FFI or embedded code: switch to `deny` through an ADR.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-11 Rustfmt configuration
- **Decision:** `rustfmt.toml` holds only `style_edition = "2024"`. No unstable options, no
  `newline_style`. Vendored code uses `#[rustfmt::skip] mod vendored;`. Nightly import grouping is
  a post-generation edit that also moves `just fmt` and CI to `+nightly`.
- **Default / option:** No option.
- **Why:** Editors often run a bare `rustfmt`, which defaults to the 2015 style edition, while
  `cargo fmt` uses the manifest's edition; the key keeps both in agreement
  ([Edition Guide](https://doc.rust-lang.org/edition-guide/rust-2024/rustfmt-style-edition.html)).
  Unstable options, `required_version` and `ignore` among them
  ([Configurations.md](https://raw.githubusercontent.com/rust-lang/rustfmt/master/Configurations.md)),
  print a warning and are ignored on stable; rover's dumped configuration printed 51 warnings
  (verified locally). Line endings are `.gitattributes`' job (D-TL-20); `newline_style` would add
  a failure mode without changing what the repository stores.
- **Alternatives:** `newline_style = "Unix"`. A dumped full configuration (rover). Nightly-only
  import options by default.
- **Implemented in:** `template/rustfmt.toml`. The nightly import-grouping edit is in
  `docs/customising.md`, Lints and formatting > Nightly import grouping (D-DL-01).
- **Enforced by:** `scripts/check_project.py`: the file holds exactly that key. `just fmt-check`
  in `just verify`. `.claude/settings.json` asks before `Edit(rustfmt.toml)`.
- **Revisit when:** rustfmt stabilises import grouping, or a new style edition ships.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-12 Warnings denied at the gate
- **Decision:** `just lint` runs Clippy with `-- -D warnings`, and the justfile exports
  `RUSTDOCFLAGS := "-D warnings"`, so `just doc` fails on rustdoc warnings. The gate recipes
  `lint`, `test` and `doc` also set `CARGO_BUILD_WARNINGS=deny` through just's `[env]` attribute,
  as CI's `env` does; the exploratory `test-one` (and bevy's `dev`) do not. `RUSTFLAGS` is never
  used.
- **Default / option:** No option.
- **Why:** Cargo respects `build.warnings` (`CARGO_BUILD_WARNINGS`) only from 1.97
  ([config reference](https://doc.rust-lang.org/cargo/reference/config.html#buildwarnings);
  dated: [Rust 1.97.0, 2026-07-09](https://blog.rust-lang.org/2026/07/09/Rust-1.97.0/)), and
  Cargo 1.96 ignores it silently (verified locally), so it cannot be the only guard while a
  toolchain before 1.97 is in use; on those, `-D warnings` and `RUSTDOCFLAGS` still deny the
  usual warnings. Only rustdoc reads `RUSTDOCFLAGS`, so exporting it costs no rebuilds (verified
  locally), while a change of `RUSTFLAGS` rebuilds everything. `-D warnings` cannot deny a
  misspelled, renamed or removed lint name in Cargo's `[lints]` tables (`unknown_lints` and
  `renamed_and_removed_lints` ignore it), so such a name passed `just verify` locally and failed
  CI, where `build.warnings` catches it; it also denies warnings in the nextest and doctest
  builds, which matters for Bevy's split feature sets (verified locally, Rust 1.99). Deviation from
  the design: the design kept `build.warnings` in CI only. Setting it per gate recipe rather than
  exporting it globally keeps a red test with an unused stub runnable under `just test-one`, as
  D-TL-04 and test-first need (verified locally); a recipe's `[env]` applies when `verify` runs it
  as a dependency (just 1.47 or later).
- **Alternatives:** `CARGO_BUILD_WARNINGS` alone. `RUSTFLAGS="-D warnings"`. `#![deny(warnings)]`
  in source (D-TL-04). A global `export CARGO_BUILD_WARNINGS := "deny"` with `[env]` overrides on
  the exploratory recipes (needs just 1.51, and any recipe added later denies by default).
- **Implemented in:** the `RUSTDOCFLAGS` export, the `[env]` attributes on `lint`, `test` and
  `doc`, and the `lint` recipe in `template/justfile.liquid`; `env` in
  `template/.github/workflows/ci.yml.liquid`.
- **Enforced by:** `scripts/check_project.py`: `RUSTDOCFLAGS` evaluates to `-D warnings`, `lint`,
  `test` and `doc` carry the `[env]` attribute while `test-one` and `dev` do not, the justfile
  never mentions `RUSTFLAGS`, ci.yml sets `CARGO_BUILD_WARNINGS: deny`. On build rows the
  matrix's probes must fail the gate: dead code fails `just lint`, a misspelled lint name in the
  manifest fails `just lint` naming "unknown lint", a broken intra-doc link fails `just doc`; and a
  red test with a warning stub must still run under `just test-one`.
- **Revisit when:** The local toolchain and every supported floor are 1.97 or later: drop the
  `RUSTDOCFLAGS` export (release checklist step 2).
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the gate recipes set `CARGO_BUILD_WARNINGS=deny` locally too.

## D-TL-13 just as the task runner
- **Decision:** The justfile is the single entry point for people, agents and CI. On Windows it
  runs recipes in `powershell.exe -NoLogo -NoProfile -Command`. Recipes stay shell-neutral: one
  program per line, no `&&`, no `$VAR`. Recipes: `default` (the list), `verify`, `fmt`,
  `fmt-check`, `lint`, `test`, `test-one <filter>`, `doc`, `deny`, `audit`, `doctor`, `setup`,
  and `dev` for bevy. xtask is the upgrade path once automation outgrows
  one-liners; a recipe then calls `cargo xtask`. (`install-hooks` went with the hook in v0.2.0,
  D-TL-30.)
- **Default / option:** No option.
- **Why:** The same recipes behaved identically from PowerShell and Git Bash (verified locally);
  just's default `sh` is missing on Windows, and the `bash` on PowerShell's PATH can be WSL's
  launcher. One file is easy for agents to read, for permission rules to allow and for CI to call
  ([just](https://github.com/casey/just)). xtask in the single layout would force a `[workspace]`
  into the root manifest ([cargo-xtask](https://github.com/matklad/cargo-xtask)). The developer
  uses xtask in three repositories (own repositories); when asked, just was kept as the default.
- **Alternatives:** A `task_runner` option (two entry points to keep in sync with AGENTS.md, the
  skills, the permissions and CI). xtask as the default. A Makefile (no `make` on stock Windows).
  Cargo aliases (no multi-step recipes).
- **Implemented in:** `template/justfile.liquid`; Commands in `template/AGENTS.md.liquid`; the
  `just` allow rules in `.claude/settings.json` (payload `template/.claude/settings.json.liquid`).
  The xtask upgrade is in `docs/customising.md`, Structure > xtask (D-DL-01).
- **Enforced by:** `scripts/check_project.py`: every recipe exists (`just --summary`), the
  PowerShell shell line is present, every gate cargo command carries `--workspace`, and every
  `just <recipe>` named in a document, skill, permission rule or ci.yml exists.
  `.claude/settings.json` asks before `Edit(justfile)`.
- **Revisit when:** A project needs code generation, packaging or deployment that one-line
  recipes cannot express.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): no
  `install-hooks`.

## D-TL-14 The verify recipe
- **Decision:** The definition-of-done recipe is `just verify`, which runs `fmt-check`, `lint`,
  `doc`, `deny` and `test` in that order: the tests last, because they are the longest step by
  far, so a format, lint, doc or policy failure shows within a minute instead of after them.
  There is no `check` recipe.
- **Default / option:** No option.
- **Why:** "check" invites `cargo check`, which only proves the code compiles. `verify` matches
  the verify skill that Claude Code's built-in commit instructions run before committing, so the
  skill, the recipe and CI share one name. `ci` would suggest the recipe is for CI only. The
  tests ran third until v0.2.0: in Nebula they were 363 s of a 9-minute gate (68%), so a doc or
  licence failure surfaced after six minutes of tests (measured, its audit of 2026-10-30).
- **Alternatives:** `just ci`; `just check` (both proposed during research); the tests before the
  docs and the policy (the order of v0.1.0).
- **Implemented in:** `template/justfile.liquid` (`verify: fmt-check lint doc deny test`);
  Commands and step 8 in `template/AGENTS.md.liquid`; `.claude/skills/verify/SKILL.md` (payload
  `template/.claude/skills/verify/SKILL.md.liquid`), which runs `just fmt` and `just verify`; the
  `verify` job in `template/.github/workflows/ci.yml.liquid`; `template/README.md.liquid`.
- **Enforced by:** `scripts/check_project.py`: `verify` exists with exactly that dependency line,
  no `check` recipe exists, no permission rule names `just check`, the verify skill runs
  `just fmt` and `just verify`. CI runs `just verify` on every push.
- **Revisit when:** Claude Code renames or drops its verify skill convention.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): the tests run
  last.

## D-TL-15 Lockfile policy
- **Decision:** `Cargo.lock` is committed. The justfile passes `--locked` only when `CI` is set:
  `locked := if env("CI", "") != "" { "--locked" } else { "" }`. Locally cargo updates the lock as
  needed, and the change is committed with the work. No kind ships a `Cargo.lock`: every kind has
  dependencies (D-TL-38), and a rendered lock is exact only without them (D-CG-11, superseded),
  so the first cargo command writes it, and the generated README's first-commit steps run
  `just verify` before `git add`.
- **Default / option:** No option.
- **Why:** GitHub Actions sets `CI=true`, so CI still fails on a missing or stale lock, which is
  what `--locked` is for ("such as in CI pipelines",
  [cargo build](https://doc.rust-lang.org/cargo/commands/cargo-build.html)). Locally two verified
  traps disappear: `cargo new crates/<name>` leaving the lock stale, and the first build of a kind
  with dependencies. Committing the lock is Cargo's suggested starting point
  ([Rust blog, 2023](https://blog.rust-lang.org/2023/08/29/committing-lockfiles/)), and rover's
  rule is that the lockfile is part of the change.
- **Alternatives:** `--locked` everywhere (keeps both traps). A mandatory `just setup` step that
  writes the lock (forgettable). Running cargo from post.rhai (needs `--allow-commands`).
- **Implemented in:** the `locked` variable in `template/justfile.liquid`; no `Cargo.lock` in
  `template/cargo-generate.toml`'s `include`; Done means in `template/AGENTS.md.liquid`; First
  commit in `template/README.md.liquid` (every kind); the `Edit(Cargo.lock)` deny rule in
  `.claude/settings.json`.
- **Enforced by:** `test-matrix.sh`: build rows require a `Cargo.lock` after `just verify`; lock
  rows `l01` and `l02` write the lock with a local `just lint`, then check that `CI=true just lint`
  keeps it, fails with `--locked` once it is stale (a version bump; a new member) and that a local
  `just lint` updates it; resolve row `r01` checks that a bevy project's first cargo command
  writes it. `scripts/check_project.py`: `locked` evaluates per `CI`, and no project has a lock at
  generation. `.claude/settings.json` denies `Edit(Cargo.lock)`.
- **Revisit when:** Cargo changes how `--locked` behaves, or a kind becomes dependency-free again
  (a rendered lock is then exact for it, D-CG-11).
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): no kind ships a
  lock.

## D-TL-16 Test runner
- **Decision:** `just test` runs `cargo nextest run --workspace` and then
  `cargo test --doc --workspace`. `.config/nextest.toml` defines `[profile.ci]` with
  `fail-fast = false`, `failure-output = "immediate-final"` and
  `slow-timeout = { period = "60s", terminate-after = 5 }`, which ends a test still running after
  five minutes; CI selects it with `NEXTEST_PROFILE=ci`, and `[profile.default.junit]` with
  `path = "junit.xml"`, so every run writes each test's wall time to
  `target/nextest/default/junit.xml`. There is no `nextest-version` key. Every crate ships at
  least one real test.
- **Default / option:** No option. Switching to plain `cargo test` is a post-generation edit.
- **Why:** nextest runs every test in its own process and reports failures clearly; the developer
  already uses it (nnbuilder, odyssers). It does not run doctests
  ([nextest, running](https://nexte.st/docs/running/)), hence the second command. nextest exits
  with code 4 when no tests run (verified locally), so the starter code carries a unit test and an
  integration test. The `recommended` form of `nextest-version` printed a notice on every run
  with an older local nextest (verified locally). Profiles:
  [nextest configuration](https://nexte.st/docs/configuration/). Without `slow-timeout` a hung
  test held a CI runner until the job timeout, which app and lib jobs did not set (D-TL-24); with
  it nextest killed a looping test and failed the run (verified locally, nextest 0.9.137).
  Doctests and builds rely on the job timeout. The junit file is how Nebula found that 88% of
  its test time was one crate's 140 tests, each spinning up the same fixture (its audit of
  2026-10-30); a per-test time read from a file needs no log parsing
  ([nextest, JUnit support](https://nexte.st/docs/machine-readable/junit/)).
- **Alternatives:** Plain `cargo test` (less isolation). A `nextest-version` key. Per-test times
  parsed from the run's log.
- **Implemented in:** the `test` and `test-one` recipes in `template/justfile.liquid`;
  `template/.config/nextest.toml`; `env` in `template/.github/workflows/ci.yml.liquid`; the tests
  in `template/src/lib.rs.liquid` and `template/tests/it/main.rs.liquid`.
- **Enforced by:** `scripts/check_project.py`: the three profile keys, the junit path, no
  `nextest-version`, `NEXTEST_PROFILE: ci` in ci.yml. Build rows run `just verify`, which runs
  nextest and the doctests.
- **Revisit when:** nextest runs doctests.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the `slow-timeout`; revised 2026-11-02 (v0.2.0): the junit file.

## D-TL-17 Test layout
- **Decision:** Unit tests go inline in `#[cfg(test)] mod tests`; once they are half the file
  they move to a child `tests.rs`, in a commit of their own (D-MO-04). Integration tests are one
  binary, `tests/it/main.rs`, with one module per area. What a test asserts and how long it runs:
  D-TL-37.
- **Default / option:** No option.
- **Why:** Each `tests/*.rs` file is its own crate and link step; Cargo's own suite built 3x
  faster with 5x less disk after consolidating into one binary
  ([matklad](https://matklad.github.io/2021/02/27/delete-cargo-integration-tests.html);
  [Cargo targets](https://doc.rust-lang.org/cargo/reference/cargo-targets.html)). Editing tests in
  a child `tests.rs` leaves the non-test library build fresh (verified locally). rover mandates
  `tests/it`; std, rustc and rust-analyzer use `tests.rs` files widely.
- **Alternatives:** One integration binary per file. A separate tidy test binary (D-TL-35).
- **Implemented in:** `template/tests/it/main.rs.liquid`; the inline module in
  `template/src/lib.rs.liquid`; Tests in `template/docs/dev/rust-conventions.md`.
- **Enforced by:** Instruction only (rust-conventions.md). `scripts/check_project.py` checks only
  that `tests/it/main.rs` exists.
- **Revisit when:** Cargo makes separate integration-test binaries cheap.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): the move at
  half the file, and the pointer to D-TL-37.

## D-TL-18 cargo-deny policy
- **Decision:** A static `deny.toml`: `[graph] all-features = true`; advisories with
  `unmaintained = "workspace"` and `yanked = "deny"`; a licence allow-list with
  `confidence-threshold = 0.93`, private crates ignored and `unused-allowed-license = "allow"`;
  bans with `multiple-versions = "warn"`, `wildcards = "deny"` and `allow-wildcard-paths = true`;
  sources limited to crates.io. `just deny` runs `cargo deny check --hide-inclusion-graph bans
  licenses sources` and is part of `just verify`. `just audit` runs `cargo deny check advisories`
  and stays outside it; CI runs it in a separate job that is non-blocking on every push and pull
  request (`continue-on-error` on every event except `schedule`) and fails the weekly scheduled
  run. Both commands work on cargo-deny 0.19 and 0.20. Differs from the design: the allow-list
  also has `MIT-0` and `CC0-1.0`, which Bevy 0.19.1's tree needs (encase, hexf-parse); the list is
  static, so these entries apply to every kind. `just deny` hides inclusion graphs: Bevy 0.19.1's
  tree has 32 duplicate-version warnings, and with graphs a passing `just verify` ended in about
  11,600 lines (cargo-deny 0.19.8, verified locally). The weekly run is not continue-on-error: a
  job-level continue-on-error lets the run pass, and GitHub notifies only about failed runs, so
  the weekly job would never have alerted anyone.
- **Default / option:** No option. Allowed licences: MIT, Apache-2.0, Apache-2.0 WITH
  LLVM-exception, BSD-2-Clause, BSD-3-Clause, ISC, Unicode-3.0, Zlib, MIT-0, CC0-1.0.
- **Why:** A new RustSec advisory appears without any commit and would otherwise turn every
  unrelated build red; cargo-deny-action recommends the same `continue-on-error` for advisories
  ([cargo-deny-action](https://github.com/EmbarkStudios/cargo-deny-action)). The weekly run fails,
  and so notifies, on a new advisory: job-level `continue-on-error` lets a run pass when the job
  fails ([workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)),
  and GitHub's notifications report a run's status, for a scheduled workflow to whoever last
  edited the cron
  ([notifications](https://docs.github.com/en/actions/concepts/workflows-and-actions/notifications-for-workflow-runs)).
  `all-features` makes optional dependencies part of the check
  ([cargo-deny config](https://embarkstudios.github.io/cargo-deny/checks/cfg.html)). The licences
  are those that allow use in closed and open projects alike; each Bevy-driven entry names the
  crates that need it, from a survey of Bevy 0.19.1's tree with cargo-deny 0.19.8, all features
  and every platform (verified locally). cargo-deny 0.20.0 (PR#881) moved `--config` and
  `--metadata-path` to the root and removed `--disable-fetch` and `--exclude-dev` from `check`;
  the recipes use none of them, `--hide-inclusion-graph` is unchanged in 0.20.2, and `deny.toml`
  has no setting for it
  ([cargo-deny changelog](https://github.com/EmbarkStudios/cargo-deny/blob/main/CHANGELOG.md)).
  An agent that needs the graph of one crate runs `cargo tree -i <crate>`, which is allowed.
- **Alternatives:** cargo-audit (advisories only; cargo-deny covers four policies).
  cargo-deny-action (runs its own Docker image, Rust 1.85 by default, which may clash with the
  pin). Advisories inside `just verify` (a gate that turns red on its own). `-L error` or
  `-A duplicate` (silence the duplicate warnings, locally and in CI); `multiple-versions =
  "allow"`. A weekly run that is continue-on-error too (it can never alert).
- **Implemented in:** `template/deny.toml`; the `deny` and `audit` recipes in
  `template/justfile.liquid`; the `advisories` job and `schedule` in
  `template/.github/workflows/ci.yml.liquid`.
- **Enforced by:** `scripts/check_project.py`: every deny.toml key above; `--hide-inclusion-graph`
  in the justfile; `just audit`, `schedule:` and
  `continue-on-error: ${{ github.event_name != 'schedule' }}` in ci.yml, and no
  `continue-on-error: true`. Build rows run `just deny` through `just verify`, and report
  advisories without failing. Resolve row `r01` runs `cargo deny check bans licenses sources` on
  Bevy's real tree. `.claude/settings.json` asks before `Edit(deny.toml)`.
- **Revisit when:** Every Bevy minor bump (release checklist step 3: run cargo-deny on a bevy
  generation, add or drop licences with their crate comments), and every cargo-deny minor or
  major bump (step 5, which also runs `just deny` in a generated project); cargo-deny gains a
  config key for inclusion graphs or drops the flag.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: inclusion graphs hidden, and the weekly run can fail.

## D-TL-19 No unused-dependency tool
- **Decision:** The baseline has no unused-dependency check: no recipe, CI job or permission rule
  for cargo-machete or cargo-shear. Both are documented extras.
- **Default / option:** No option.
- **Why:** Cargo 1.100 (due 2026-11-12; dated, from the Cargo changelog) stabilises Cargo's own
  lints, including `unused_dependencies` and `missing_lints_inheritance`, which warn by default
  ([Cargo lints](https://doc.rust-lang.org/nightly/cargo/reference/lints.html)). Generated
  projects get them when the toolchain pin is bumped; the template depends on none of it. A tool
  missing from some machines breaks local and CI parity, and these tools report false positives.
- **Alternatives:** cargo-machete as a CI gate. Pre-allowing `cargo machete` in settings.json.
- **Implemented in:** Nothing ships. The extras are in `docs/customising.md`, CI extras > Unused
  dependencies: cargo-machete or cargo-shear (D-DL-01).
- **Enforced by:** `scripts/check_project.py` fails a settings.json that lists `cargo machete`.
- **Revisit when:** The pin reaches 1.100: review the new warnings, and consider a
  `[lints.cargo]` table once every supported toolchain is 1.100 or later (it warns before).
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-20 Git attributes
- **Decision:** `.gitattributes` holds `* text=auto eol=lf`, `*.rs diff=rust`,
  `*.cmd text eol=crlf` and `*.bat text eol=crlf`, one pattern per line. The template repository
  has the same rules at its root.
- **Default / option:** No option.
- **Why:** An `eol` attribute overrides `core.autocrlf`
  ([gitattributes](https://git-scm.com/docs/gitattributes)), which is `true` system-wide on the
  maintainer's machine; rover needed a CLAUDE.md note about CRLF, and nnbuilder lost a session to
  CRLF churn. gitattributes patterns have no `{a,b}` braces (verified locally). `cargo generate
  --git` (libgit2) checks files out in path order and reads attributes from the working tree, so
  payload files that sort before `template/.gitattributes` arrived with CRLF until the root copy
  existed (verified locally: 4 to 6 files before, none after).
- **Alternatives:** Relying on each user's `core.autocrlf`. Only the payload copy.
- **Implemented in:** `template/.gitattributes`; `/.gitattributes`.
- **Enforced by:** `scripts/check_project.py` on every row: the four lines are present, and no
  generated file contains a CR byte.
- **Revisit when:** cargo-generate stops checking out through libgit2, or a project adds files
  that need CRLF.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-21 EditorConfig
- **Decision:** `.editorconfig` with `root = true`; for every file UTF-8, LF, a final newline,
  trimmed trailing whitespace and 4-space indents; Markdown keeps trailing whitespace; YAML and
  JSON indent by 2.
- **Default / option:** No option.
- **Why:** It is cheap and editor-neutral ([EditorConfig](https://editorconfig.org/)), and with
  `.gitattributes` it keeps CRLF and stray whitespace out of diffs. About a third of the exemplar
  repositories surveyed ship one. Two trailing spaces are a line break in Markdown.
- **Alternatives:** No file. Per-editor settings such as `.vscode/`.
- **Implemented in:** `template/.editorconfig`.
- **Enforced by:** Editors that read EditorConfig; `scripts/check_project.py` checks only
  `root = true`.
- **Revisit when:** A project adds a file type that needs its own indent.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-22 Git ignore rules
- **Decision:** `.gitignore` holds `/target` and the personal Claude Code files (D-CC-13). It never
  ignores `Cargo.lock`. Editor and OS files belong in each user's global gitignore.
- **Default / option:** No option.
- **Why:** The lock is committed (D-TL-15;
  [Rust blog, 2023](https://blog.rust-lang.org/2023/08/29/committing-lockfiles/)). Editor and OS
  patterns differ per person, and git's `core.excludesFile` exists for them.
- **Alternatives:** A long generic ignore list. Ignoring `Cargo.lock`.
- **Implemented in:** `template/.gitignore`.
- **Enforced by:** `scripts/check_project.py`: `/target` and the Claude entries are present,
  `Cargo.lock` is not ignored.
- **Revisit when:** Build output lands outside `target/`.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-23 No Cargo config file
- **Decision:** No `.cargo/config.toml` is shipped. When a project needs one, the tracked file
  holds only project-intrinsic settings (aliases, an embedded target, a runner, `build-std`);
  machine-specific settings (linker choice, SDK paths, Bevy's fast-build file) go in
  `$CARGO_HOME/config.toml` or an untracked file.
- **Default / option:** No option.
- **Why:** The developer's repositories show both cases: osc-esp needs a tracked configuration for
  its target and runner, nnbuilder tracks an absolute MSVC path that breaks on other machines, and
  bevy_galaxy gitignores its fast-build file (own repositories). Cargo merges configuration from
  several levels ([Cargo config](https://doc.rust-lang.org/cargo/reference/config.html)), so
  machine settings can live outside the repository.
- **Alternatives:** Never a config file. Shipping an inactive copy of Bevy's fast-build
  configuration (a copy of an upstream file rots; `docs/customising.md` links to it instead).
- **Implemented in:** Nothing ships. Firmware keeps its vendor generator's tracked
  `.cargo/config.toml` (`docs/embedded.md`, cases 2 and 3; D-TL-34); the machine-level linker
  settings are in `docs/customising.md`, Platforms > Faster Bevy links on Windows (D-DL-01).
- **Enforced by:** `scripts/check_project.py` fails any generated `.cargo/config.toml`.
- **Revisit when:** A kind is added that needs a target or runner.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-24 CI workflow
- **Decision:** One workflow, `.github/workflows/ci.yml`, whose `verify` job runs `just verify`.
  Triggers: `push` to every branch, `pull_request`, `workflow_dispatch`, and a weekly `schedule`
  (`17 6 * * 1`) on which only the advisories job runs (D-TL-18). `permissions: contents: read`;
  one concurrency group per event and ref with `cancel-in-progress`; a `timeout-minutes` on every
  job (verify 30, msrv 20, advisories 10; 40 for verify and msrv when `kind = bevy`); every action
  pinned to a full commit SHA with a `# vX.Y.Z` comment; checkout with
  `persist-credentials: false`; no secrets. Steps: `rustup toolchain install`, Swatinem/rust-cache
  (saved only on the default branch), taiki-e/install-action with pinned tools, `just verify`.
  Env: `CARGO_TERM_COLOR`, `CARGO_BUILD_WARNINGS=deny`, `NEXTEST_PROFILE=ci`, `RUST_BACKTRACE=1`.
  lib adds the msrv job (D-TL-02); bevy adds D-TL-28's steps. Differs from the design in detail:
  the tool pins are the versions installed locally (just 1.58.0, cargo-nextest 0.9.137,
  cargo-deny 0.19.8), not the newest, for local and CI parity (D-TL-29); the cache is saved only
  when `github.ref` is the repository's default branch (`github.event.repository.default_branch`)
  rather than a hard-coded `main`, because the first branch depends on how the project was
  generated (D-CG-14): the template checkout's branch (`main`) through the favorite or
  `--git <repository>`, and git's `init.defaultBranch` with `--path <repository>/template`
  (`master` when unset, and on this machine); the event is part of the concurrency group, and
  every job has a timeout, where the design had only Bevy's. Pinned actions: actions/checkout
  v7.0.1, Swatinem/rust-cache v2.9.2, taiki-e/install-action v2.87.22.
- **Default / option:** `ci` = `linux` | `linux+windows` | `none`; preset `linux+windows` for lib,
  `linux` for app and bevy. `none` removes `.github/`: no workflow and no Dependabot.
- **Why:** One entry point keeps CI identical to a local run. A full SHA is "currently the only
  way to use an action as an immutable release"
  ([GitHub, secure use](https://docs.github.com/en/actions/reference/security/secure-use)).
  Persisted checkout credentials are a known leak path ([zizmor audits](https://docs.zizmor.sh/audits/):
  artipacked). Anyone who can open a pull request can read the default branch's caches, so no job
  that writes one holds a secret
  ([GitHub, dependency caching](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching));
  the Miri incident shows what leaks otherwise
  ([Rust blog, 2026-09-21](https://blog.rust-lang.org/2026/09/21/github-actions-leaking-secrets-when-miri-output-is-cached/)).
  Cache poisoning comes from low-trust triggers that run in the default branch's context
  (`pull_request_target`, `issue_comment`, `workflow_run`) and from release workflows that restore
  caches (zizmor: cache-poisoning); this workflow uses neither. `save-if` is not that defence:
  `pull_request` runs already write only to their merge ref, and a `pull_request_target` run
  would pass the check because its `github.ref` is the base branch. `save-if` limits storage:
  rust-cache saves whenever its key (toolchain, Cargo.lock and Cargo.toml hashes) misses, so
  without it every branch or pull request that changes dependencies would store its own copy,
  and past the repository limit (10 GB by default) GitHub evicts caches by last access, which can
  drop the default branch's cache. A scheduled run uses the default branch's ref
  ([events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)),
  so with a ref-only concurrency group the weekly run and a push to the default branch cancelled
  each other, and as the scheduled run skips `verify` and `msrv`, the pushed commit got no result;
  hence the event in the group. GitHub's default job timeout is 360 minutes
  ([workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)),
  so without `timeout-minutes` a hung app or lib job held a runner, a billed Windows one for lib,
  for up to six hours. Libraries serve every OS; the developer verifies applications locally on
  Windows, and hosted Windows minutes cost $0.010 against $0.006 for Linux on private repositories
  ([GitHub billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions);
  public repositories are free).
- **Alternatives:** Separate workflows per check (CI and local runs drift). Tag or branch action
  references (mutable). A toolchain action such as dtolnay/rust-toolchain (rust-toolchain.toml
  already drives rustup). Saving caches from every branch (each branch or pull request that
  changes dependencies stores a copy that can evict the default branch's cache; in exchange its
  later pushes would rebuild less). A concurrency group per ref only. Windows for every kind.
- **Implemented in:** `template/.github/workflows/ci.yml.liquid`; the `ci` presets in
  `template/pre.rhai`; the placeholder in `template/cargo-generate.toml`; step 3 of
  `template/post.rhai`; the row in `template/docs/decisions/0001-template-baseline.md.liquid`.
  The template's own `/.github/workflows/template-ci.yml` follows the same pinning, credential
  and permission rules.
- **Enforced by:** `scripts/check_project.py` on every row: each `uses:` is a 40-hex SHA with a
  version comment, each checkout has `persist-credentials: false`, top-level `contents: read`, no
  branch filter, the triggers and env entries, the concurrency group with the event, one
  `timeout-minutes` per job, `just verify`, no `secrets.` expression, `windows-latest` exactly for
  `linux+windows`, and with `ci = none` no `.github/` and no text that claims a workflow.
  `.claude/settings.json` asks before `Edit(.github/workflows/**)`. The generated workflow has not
  yet run on GitHub.
- **Revisit when:** Every release (release checklist steps 4 and 5: resolve SHAs with
  `gh api repos/<owner>/<repo>/commits/<tag>`, which also dereferences annotated tags, and bump the
  tool pins with the local installs and template-ci.yml's `TOOLS`), or when GitHub's pricing or
  the developer's platforms change.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the event in the concurrency group, job timeouts, and the corrected reason for
  `save-if`.

## D-TL-25 Dependabot
- **Decision:** Unless `ci = none`, `.github/dependabot.yml` covers the `cargo`, `github-actions`
  and `rust-toolchain` ecosystems: monthly, a `cooldown` of 7 days, one grouped pull request per
  ecosystem for cargo and actions (the toolchain has a single entry). A comment says the
  install-action tool versions are not covered.
- **Default / option:** No option of its own; `ci = none` removes it (D-TL-24).
- **Why:** It keeps the SHA pins with their version comments and the toolchain pin current
  ([Dependabot options](https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference)).
  Not taking releases on their first days is a supply-chain rule on general grounds; as an
  illustration, the compromised releases of arrayref and of two other crates by the same author
  were online 86 to 107 minutes before removal
  ([Rust blog, 2026-08-20](https://blog.rust-lang.org/2026/08/20/supply-chain-attack-on-arrayref/)).
  Monthly grouped pull requests keep the noise low.
- **Alternatives:** Renovate (needs an app install; a documented alternative). Weekly updates. No
  cooldown.
- **Implemented in:** `template/.github/dependabot.yml`; step 3 of `template/post.rhai`.
- **Enforced by:** `scripts/check_project.py`: the three ecosystems, `cooldown`, `monthly` and
  `groups`. Dependabot's behaviour itself is unverified until a generated project is pushed.
- **Revisit when:** Dependabot learns to bump install-action tool strings, or the cooldown delays
  a needed fix.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-26 CI extras are opt-in
- **Decision:** typos, zizmor, cargo-machete or cargo-shear, cargo-semver-checks, cargo-hack
  (feature powerset, minimal versions), coverage with cargo-llvm-cov, mutation testing, a macOS
  runner, release-plz, cargo-dist, trusted publishing, `bevy_lint` and a wasm32 check are
  documented extras. Each check extra (typos, zizmor, the unused-dependency tools, semver checks,
  cargo-hack, minimal versions, coverage, mutation testing, bevy_lint, the wasm32 check) adds a
  `just` recipe and the CI step that calls it, keeping local and CI runs equal; the macOS runner
  is a matrix entry, Renovate replaces dependabot.yml, and the release tools add their own
  workflow or run locally. The shipped workflows are written to pass zizmor's audits (pins,
  permissions, credentials).
- **Default / option:** No option.
- **Why:** These tools are not installed on every machine, so a default CI job would fail where
  `just verify` passes. Comparable templates keep such extras opt-in.
- **Alternatives:** typos as a default CI job (proposed during research).
- **Implemented in:** Nothing ships. The snippets are in `docs/customising.md`: CI extras, Releases
  (release-plz, cargo-dist, trusted publishing) and Platforms (bevy_lint, the wasm32 check)
  (D-DL-01).
- **Enforced by:** Instruction only. `scripts/check_project.py`'s exact recipe and permission
  sets keep the extras out of a generated project.
- **Revisit when:** A tool joins the developer's standard install, or two projects add the same
  extra.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-27 Build profiles
- **Decision:** app and lib use Cargo's default profiles; bevy's profiles are D-TL-28. Profile
  changes are post-generation edits: optimised dependencies in dev, `debug = "line-tables-only"`,
  release LTO with `codegen-units = 1`, `panic = "abort"` (applications only), a profiling
  profile.
- **Default / option:** No option.
- **Why:** The defaults are well understood, and every tweak trades compile time for speed, so it
  should follow a measurement
  ([Cargo profiles](https://doc.rust-lang.org/cargo/reference/profiles.html),
  [Rust Performance Book](https://nnethercote.github.io/perf-book/build-configuration.html)).
- **Alternatives:** Profile options in the template (five were proposed during research).
- **Implemented in:** `template/Cargo.toml.liquid` writes no `[profile]` for app and lib. The
  edits are in `docs/customising.md`, Profiles (D-DL-01).
- **Enforced by:** `scripts/check_project.py`: app and lib manifests have no `[profile]`.
- **Revisit when:** A measured need appears in a generated project.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-28 Bevy kind
- **Decision:** `kind = bevy` adds: `bevy = "0.19"`; `src/lib.rs` with
  `pub fn plugin(app: &mut App)` (a Startup system spawning `Camera2d`) and a headless unit test
  on `MinimalPlugins`; `src/main.rs` running `App::new().add_plugins((DefaultPlugins, plugin))`
  and returning `AppExit`; a headless smoke test in `tests/it`; a `dev` feature
  (`bevy/dynamic_linking`, `bevy/bevy_dev_tools`, `bevy/track_location`) outside `default`, run by
  `just dev`; profiles `dev` opt-level 1, dependencies opt-level 3 with
  `debug = "line-tables-only"`, `wgpu-types` without debug assertions, `release` with
  `codegen-units = 1` and thin LTO, and a `ci` profile (no
  optimisation, line tables only) that the justfile selects when `CI` is set (`--profile ci`,
  nextest `--cargo-profile ci`); an empty `test_features`; in CI the Linux system libraries
  (`runner.os == 'Linux'` only) and `timeout-minutes: 40` for verify and msrv, replacing the 30
  and 20 of the other kinds (D-TL-24); never `--features dev` in CI; the Bevy section of
  AGENTS.md, including a line to check `git diff Cargo.toml` after `cargo remove`, that a unique
  entity is a `Single` parameter or a resource and systems are ordered against exported
  `SystemSet`s, that `Plugin::build` and systems never `assert!` on configuration or I/O, and
  that Bevy 0.19 makes every resource a component, so one spawned on an entity is read by
  nothing; a `just dev`
  ask rule beside `cargo run`'s, because a rule matches the command Claude
  writes, not the `cargo run` the recipe runs (D-CC-02); no rendered `Cargo.lock` (D-TL-15).
  Lints: D-TL-06.
- **Default / option:** `kind` = `bevy`. The `kind` prompt itself is recorded under D-CG-04 and
  D-MO-09; this record covers what the `bevy` value adds.
- **Why:** Bevy is the developer's main framework (eight or more repositories; own repositories).
  Bevy's setup guide recommends the dev profile split and dynamic linking while developing
  ([Bevy setup](https://bevy.org/learn/quick-start/getting-started/setup/)); `wgpu-types` debug
  assertions cost heavily in debug builds
  ([bevy#14291](https://github.com/bevyengine/bevy/issues/14291)). `cargo remove` then deletes
  that override: its clean-up drops every `[profile.*.package.<name>]` table, glob keys such as
  `"*"` aside, whose name matches no direct dependency of a workspace member, and `wgpu-types` is
  a transitive one (`gc_workspace` in
  [cargo's remove command](https://github.com/rust-lang/cargo/blob/master/src/bin/cargo/commands/remove.rs),
  read on its master branch 2026-10-05); bevy_galaxy lost it that way when it removed `flate2`
  (observed 2026-10-04). A comment beside the table would go with it, hence the AGENTS.md line.
  nextest's own `--profile`
  selects a nextest profile, hence `--cargo-profile` (verified with `--help`). `dev` outside
  `default` means a plain `cargo build --release` never ships a binary that needs
  `libbevy_dylib`. With `dynamic_linking`, doctests need the toolchain's library directory on
  PATH, hence the empty `test_features`. The apt packages follow
  [Bevy's Linux dependencies](https://github.com/bevyengine/bevy/blob/main/docs/linux_dependencies.md).
  Verified locally from PowerShell, offline: a generated Bevy project passed `just fmt-check`,
  `just lint`, `just test` and `just doc`, and cargo-deny's bans, licences and sources; the game
  was never run. Dependencies with full debug info cost Nebula 29 GB of PDBs per test build
  (1.2-1.7 GB a binary) and a link phase that took committed memory from 21 to 61 GB with eight
  linkers at once on a 31 GB machine, which failed `just verify` with "The paging file is too
  small" (os error 1455); line tables gave 5.2 GB and a +5 GB peak, and panics through Bevy and
  wgpu still name the file and line (measured 2026-10-30, Nebula issue #142). The project's own
  crates keep full debug info, so a debugger shows their locals. The Bevy rules of v0.2.0 are
  Nebula's audit findings (2026-10-30): `iter().next()` on a query that holds one entity,
  systems ordered against another module's function made `pub(crate)` for `.after()`, asserts on
  configuration inside `Plugin::build`, and a resource type spawned on an entity that compiled
  and did nothing, since Bevy 0.19 makes every resource a component
  ([Bevy 0.19 migration guide](https://bevy.org/learn/migration-guides/0-18-to-0-19/)).
- **Alternatives:** bevy_new_2d's `dev_native` in `default` (relies on the Bevy CLI's release
  handling, which plain cargo ignores). A dynamic-linking sub-option. `bevy_lint` by default
  (dated, 2026-10-02: v0.6.0 supports Bevy 0.18 only, 0.19 works only from its main branch on a
  pinned nightly). Shipping Bevy's fast-build configuration (D-TL-23). A separate Bevy-library
  kind (lib plus the lint delta is a documented edit).
- **Implemented in:** `template/Cargo.toml.liquid`; `template/crates/{{project-name}}/Cargo.toml.liquid`;
  `template/src/lib.rs.liquid`; `template/src/main.rs.liquid`; `template/tests/it/main.rs.liquid`;
  `template/justfile.liquid`; `template/.github/workflows/ci.yml.liquid`; the licence entries in
  `template/deny.toml`; `BEVY_RUST_VERSION` in `template/pre.rhai`; the lock ignore in
  `template/cargo-generate.toml`; the Bevy section of `template/AGENTS.md.liquid`; the Bevy notes
  in `template/README.md.liquid`; `.claude/settings.json` (`cargo run` and `just dev` ask).
- **Enforced by:** `scripts/check_project.py`: the dependency, the `dev` feature's names and its
  absence from `default`, the exact profiles, the apt packages and the 40-minute timeout exactly
  for bevy, no `--features dev` in ci.yml, the justfile's profile variables with and without
  `CI`, the `just dev` ask pair, `cargo run` and `just dev` never allowed or denied, and the
  `cargo remove` line exactly for bevy. Resolve
  row `r01` (Bevy's tree resolves and passes cargo-deny); `MATRIX_BEVY_BUILD=1` compiles one Bevy
  row; template CI's weekly `bevy` job does the same on Ubuntu. Not launching the game rests on
  AGENTS.md and the `cargo run` and `just dev` ask rules; running the built binary directly is
  covered by AGENTS.md alone.
- **Revisit when:** Every Bevy minor (release checklist step 3; dated: Bevy 0.20.0-rc.2 was on
  crates.io on 2026-09-28), or when `bevy_lint` releases a version for the pinned Bevy.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the `just dev` ask rule; revised 2026-10-05: the `cargo remove` line; revised
  2026-11-02 (v0.2.0): line tables for dependencies, and the four Bevy rules in AGENTS.md (the
  resource-as-component note goes with the 0.19 pin).

## D-TL-29 Tool doctor and setup
- **Decision:** `just doctor` prints the versions of rustc, cargo, just, cargo-nextest and
  cargo-deny; a missing tool fails its line with cargo's "no such command". `just setup` runs
  `rustup toolchain install`, which installs the pinned channel and components. Installing the
  tools stays a README instruction, which names the versions the template was tested with:
  `cargo install --locked just@1.58.0 cargo-nextest@0.9.137 cargo-deny@0.19.8`. CI pins the same
  versions (D-TL-24).
- **Default / option:** No option.
- **Why:** Local and CI tool versions must match, or a check passes in one place and fails in the
  other (a reviewer finding). Downloading the pinned toolchain should be a deliberate step.
  `rustup toolchain install` without arguments installs the toolchain that rust-toolchain.toml
  names (verified locally, rustup 1.28.2). `cargo install` is an ask rule for agents, so a recipe
  that installs tools would prompt anyway. Deviation from the design: the design's unversioned
  `cargo install` gave a new machine the latest releases (cargo-deny 0.20 and newer nextest
  patches on 2026-10-03), while CI pinned older ones; installs are per machine and pins per
  project, so the README names the project's versions.
- **Alternatives:** A setup recipe that runs `cargo install`. No doctor recipe. An unversioned
  install line.
- **Implemented in:** the `doctor` and `setup` recipes in `template/justfile.liquid`; Getting
  started in `template/README.md.liquid` (the pinned install line, and with CI a sentence that
  ci.yml pins the same); the tool-pin comment in `template/.github/workflows/ci.yml.liquid`;
  `.claude/settings.json` (`just doctor` allowed, `cargo install` asks).
- **Enforced by:** `scripts/check_project.py`: both recipes exist, settings.json asks for
  `cargo install`, and on rows with CI the README's install line names the versions ci.yml pins.
  Parity with the maintainer's local installs is a release-checklist step (step 5).
- **Revisit when:** Cargo gains a project-level tool manifest, or the pinned tools fall far behind
  the latest releases.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the README installs the pinned versions.

## D-TL-30 No git hook
- **Decision:** No git hook ships. v0.1.0's opt-in `.githooks/pre-commit` (a `cargo fmt --all
  --check` turned on by `just install-hooks`), the recipe, the README's `git add --chmod=+x`
  step and the matrix's executable-bit and smoke checks are gone.
- **Default / option:** No option.
- **Why:** The hook guarded nothing: the verify skill formats before every commit that Claude
  Code's commit instructions send through it, and a docs- or tests-only commit touches no Rust.
  Nebula never ran `just install-hooks` in its first month (its `core.hooksPath` is unset), while
  every generated project paid for the file, the recipe, a README step that exists only because
  Git for Windows records mode 100644, and a matrix check for the bit [own repositories]. The
  v0.1.0 reasoning stands where a project does want one: Git for Windows runs hooks with its own
  `sh`, also from PowerShell (verified locally), and a fast hook survives where a slow one gets
  bypassed.
- **Alternatives:** cargo-husky (no release since 2020). The pre-commit framework (needs Python).
  lefthook (an extra binary). A hook running all of `just verify`. Keeping the opt-in hook (the
  v0.1.0 decision).
- **Implemented in:** Nothing ships. A project that wants the hook writes it in two lines and
  sets `core.hooksPath`.
- **Enforced by:** `scripts/check_project.py`: no `.githooks/` in a generated project.
- **Revisit when:** Claude Code's commit instructions stop running the verify skill, or a project
  with several committers asks for a shared hook.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): withdrawn, no
  hook ships.

## D-TL-31 No release tooling
- **Decision:** Every project ships `CHANGELOG.md` in Keep a Changelog 1.1.0 form with
  `## [Unreleased]`, and `publish = false`. release-plz, cargo-dist and crates.io trusted
  publishing are documented extras.
- **Default / option:** No option.
- **Why:** `publish = false` means nothing reaches crates.io by accident; publishing becomes a
  deliberate manifest edit. A changelog costs one line per user-visible change, which AGENTS.md
  step 11 asks for ([Keep a Changelog](https://keepachangelog.com/en/1.1.0/)). Release automation
  pays off only for projects that publish ([release-plz](https://release-plz.dev/docs)).
- **Alternatives:** release-plz or cargo-dist by default.
- **Implemented in:** `template/CHANGELOG.md`; `publish = false` in `template/Cargo.toml.liquid`
  (members inherit it); step 11 of `template/AGENTS.md.liquid`. The extras are in
  `docs/customising.md`, Releases (D-DL-01).
- **Enforced by:** `scripts/check_project.py`: `publish = false` and the `[Unreleased]` heading.
  `.claude/settings.json` asks before `cargo publish`, `cargo yank` and `cargo owner`.
- **Revisit when:** A project starts publishing crates or binaries.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-32 Licence from one value
- **Decision:** One value sets both the manifest's `license` field and the LICENSE files.
  `proprietary` writes neither. `MIT OR Apache-2.0` writes `license` plus LICENSE-MIT and
  LICENSE-APACHE; `MIT` and `Apache-2.0` write one file each. LICENSE-MIT is rendered: its
  copyright line gets the year and the name part of cargo-generate's `authors` (fallback: SPDX's
  `<copyright holders>`); LICENSE-APACHE is verbatim. v0.1.0's fifth value, `Prosperity-3.0.0`,
  is gone: it is not an SPDX identifier (absent from SPDX license-list-data 3.29.0; its spdx.org
  page returns 404; both checked 2026-10-03), so it needed `license-file = "LICENSE.md"`
  (members: `license-file.workspace = true`), a rename in `post.rhai`, a rendered contributor
  line and a README section telling the user to fill in `Source Code: $address`.
- **Default / option:** `license` = `proprietary` | `MIT OR Apache-2.0` | `MIT` | `Apache-2.0`;
  preset `proprietary` for app and bevy, `MIT OR Apache-2.0` for lib.
- **Why:** Three of the developer's repositories have a manifest licence that disagrees with
  their files (own repositories). A template that silently gives a private application MIT is a
  reported complaint ([ratatui/templates#118](https://github.com/ratatui/templates/issues/118)). Libraries follow the
  ecosystem's dual licence ([API guidelines](https://rust-lang.github.io/api-guidelines/necessities.html)).
  Cargo's `license` takes SPDX expressions
  ([manifest](https://doc.rust-lang.org/cargo/reference/manifest.html#the-license-and-license-file-fields);
  [SPDX list](https://raw.githubusercontent.com/spdx/license-list-data/main/json/licenses.json)).
  cargo-deny ignores the project's own unpublished crates (D-TL-18). Prosperity went in v0.2.0
  because in a month of use nobody chose it (Nebula is `proprietary`) and it was the one value
  with a manifest key of its own, so every manifest, the README and the checker carried a branch
  for it; a project that wants a non-SPDX licence adds `license-file` by hand.
- **Alternatives:** `MIT OR Apache-2.0` for every kind. No licence handling. Keeping
  `Prosperity-3.0.0` through `license-file` (v0.1.0).
- **Implemented in:** `template/Cargo.toml.liquid`; `template/crates/{{project-name}}/Cargo.toml.liquid`;
  `template/LICENSE-MIT`, `template/LICENSE-APACHE`; step 3 of `template/post.rhai` (deletes
  them by value); the `include` list in `template/cargo-generate.toml`; the License section of
  `template/README.md.liquid`; `[licenses.private]` in `template/deny.toml`; the row in
  `template/docs/decisions/0001-template-baseline.md.liquid`.
- **Enforced by:** `scripts/check_project.py` on every row: the manifest's `license` per value
  (none for `proprietary`, never `license-file`), the member's inheritance, the right files
  present and the others absent, and no `LICENSE-PROSPERITY.md` or `LICENSE.md`. The pairwise rows
  cover every value in both layouts; the abort row `x08-dropped-license` requires
  `Prosperity-3.0.0` to abort naming the value.
- **Revisit when:** A licence value is added.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): Prosperity is
  gone.

## D-TL-33 No default-members
- **Decision:** The workspace root does not set `default-members`; a commented stanza explains
  when to set it (a heavy crate, such as a Bevy app or a simulator, beside light ones). Every
  recipe and CI job passes `--workspace`.
- **Default / option:** No option.
- **Why:** Unset, commands at a virtual root cover every member
  ([workspaces](https://doc.rust-lang.org/cargo/reference/workspaces.html)); set, it silently
  narrows a bare `cargo test`, and rust-analyzer checks the whole workspace anyway. The benefit is
  real only with a heavy member: a cold Clippy run took 126 s on bevy_galaxy against 17 s on
  fathom_core (measured).
- **Alternatives:** Setting `default-members` to the light crates.
- **Implemented in:** the commented stanza in `template/Cargo.toml.liquid`; `--workspace` in
  `template/justfile.liquid`.
- **Enforced by:** `scripts/check_project.py`: `default-members` is unset, the commented stanza is
  present, and every gate cargo command in the justfile carries `--workspace`.
- **Revisit when:** A workspace gains a crate whose build dominates everyday work.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-34 Embedded is not a kind
- **Decision:** There is no embedded kind and no `no_std` option. `docs/embedded.md` gives the
  exact edits, in order, for three cases. (1) A no_std library generated with `kind = lib` and
  `unsafe_policy = deny` (D-TL-10): the bare-metal target in `rust-toolchain.toml`'s `targets`;
  `std` and `alloc` features, `std` the default; `std_instead_of_core`, `std_instead_of_alloc`
  and `alloc_instead_of_core` at warn; `#![no_std]`, with `alloc` behind its feature; and a
  `lint-target` recipe in `verify` with one
  `cargo clippy --lib --target <triple> --no-default-features [--features alloc] -- -D warnings`
  line per configuration (`-p <crate>` in a workspace). (2) Firmware from a vendor generator
  (esp-generate, or knurling's app-template) with this template's agent files, justfile,
  settings, lint tables, Clippy, rustfmt and cargo-deny configuration and CI layered on. The
  vendor's files that know the chip stay: its tracked `.cargo/config.toml` (target and runner),
  `rust-toolchain.toml` (`esp` on Xtensa chips; app-template ships none, so the template's is
  copied with the target added), its profiles (esp-generate's are `opt-level = "s"`, and for
  release `lto = "fat"`, `codegen-units = 1`, `debug = 2`), `test = false` and `harness = false`,
  `build.rs` and the linker scripts. esp-generate's AGENTS.md becomes `docs/dev/esp.md`. The gate
  lints for the chip and builds the release firmware; `just flash` and `just test-device` are for
  the user. (3) Both in one workspace, with host tests and host lints through
  `--target host-tuple`. Never `--all-targets` on bare metal. Permissions for firmware:
  `cargo test`, `cargo nextest`, `just test` and `just test-one` leave `allow`; `cargo test`,
  `cargo nextest`, `cargo embed`, `cargo flash`, `cargo espflash`, `probe-rs`, `espflash`,
  `just flash` and `just test-device` (and app-template's `cargo rb` and `cargo rrb`) go in `ask`
  beside `cargo run`, and optionally `Edit(.cargo/**)`, because in auto mode a write to the
  protected `.cargo/` goes to the classifier (D-CC-02). Deviation from the design: the design had the README carry the edits,
  including a new `.cargo/config.toml` with build target, runner and `build-std`, and embedded
  profiles. The implementation keeps the generator's own files for these, because the generator
  writes them for the chip, and the snippets live in `docs/embedded.md` (D-DL-01).
- **Default / option:** No option.
- **Why:** Toolchains, runners and HAL features are vendor-specific, and the vendors maintain
  generators ([esp-generate](https://github.com/esp-rs/esp-generate),
  [knurling app-template](https://github.com/knurling-rs/app-template)). Measured on fathom_core:
  the no_std lints found nothing to fix, and rover's CI, which never ran Clippy on its no_std
  configuration, missed 9 lint failures there, hence one Clippy line per configuration. The
  evidence for a `no_std` option is a single crate.
- **Alternatives:** An `embedded` kind. A `no_std` boolean.
- **Implemented in:** `docs/embedded.md`, which the README's Embedded / no_std section summarises
  and links (D-DL-01); nothing in `template/`.
- **Enforced by:** Instruction only.
- **Revisit when:** A second embedded project starts from this template, or a vendor generator's
  agent files cover the workflow, lints and gate that this template adds. esp-generate v1.4.0's
  `agents` option already writes an AGENTS.md, which `docs/embedded.md` keeps as
  `docs/dev/esp.md`.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the record describes `docs/embedded.md`.

## D-TL-35 No tidy test
- **Decision:** The template ships no tidy test. A `tests/it/tidy.rs` module (module docs, FIXME
  markers, lints inheritance) is a documented extra.
- **Default / option:** No option.
- **Why:** Its checks are covered elsewhere: `missing_docs` and the module-style lints by rustc
  and Clippy; lints inheritance by `cargo new` writing `[lints] workspace = true` itself (verified
  locally) and AGENTS.md's new-crate line, and from Cargo 1.100 by `missing_lints_inheritance`
  (dated, D-TL-19). The tidy pattern
  ([matklad, Mechanical habits](https://matklad.github.io/2025/12/06/mechanical-habits.html)) pays
  off once a project has conventions of its own that no lint covers.
- **Alternatives:** A tidy test by default, as a separate binary or as a module of `tests/it`.
- **Implemented in:** Nothing ships. The new-crate line of `template/AGENTS.md.liquid` (workspace
  layout); the extra is in `docs/customising.md`, Tests > A tidy test (D-DL-01).
- **Enforced by:** Instruction only.
- **Revisit when:** A project accumulates conventions that no lint checks.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-TL-36 Fewer links in the test build
- **Decision:** Every binary target the template writes is declared with `test = false` (its
  `main.rs` holds no tests, D-MO-09), and `just test` and `just test-one` run
  `cargo nextest run --workspace --tests`, so the test recipes build and link only the targets
  that hold tests: each library and `tests/it`. Examples and binaries are still compiled and
  linted by `just lint`'s `--all-targets`. The doctests are unchanged.
- **Default / option:** No option.
- **Why:** A binary with no tests is still linked as a test harness, and so is every example,
  before a test runs. In Nebula that was five thin binaries and eight examples, each a Bevy-sized
  link, per test run; declaring the binaries `test = false` and passing `--tests` took the test
  binaries from 25 to 20 and, with D-TL-28's line tables, the test build after a leaf edit from
  94.5 s to 34.3 s (measured 2026-10-30). `--tests` is cargo's target selection
  ([cargo test](https://doc.rust-lang.org/cargo/commands/cargo-test.html#target-selection)),
  which nextest passes through.
- **Alternatives:** Merging the library's and `tests/it`'s test binaries (moves tests of private
  items out of their modules); leaving the binary a harness (it still links).
- **Implemented in:** `template/Cargo.toml.liquid` (`[[bin]]`, single layout);
  `template/crates/{{project-name}}/Cargo.toml.liquid` (workspace layout); the `test` and
  `test-one` recipes in `template/justfile.liquid`.
- **Enforced by:** `scripts/check_project.py`: the exact `[[bin]]` table for app and bevy and
  none for lib; every `cargo nextest run` line carries `--tests`. The full tier's `just test-one`
  stub probe shows the library's tests still run.
- **Revisit when:** A binary gains tests of its own (it then drops `test = false`), or nextest
  skips harness-less binaries by itself.
- **Status:** accepted, template v0.2.0, 2026-11-02.

## D-TL-37 What a test asserts and how long it runs
- **Decision:** An assertion must be able to fail when the code is wrong: never what a setup
  helper waited for, what a `const` equals, what the function was just called with, or what the
  language guarantees (IEEE arithmetic, derives, exhaustive matches, a pure function equalling
  itself); the expected value comes from an independent fact or route, never from the
  implementation's formula typed again. nextest runs every test in its own process, so an
  expensive fixture belongs to one `#[test]` that asserts everything the fixture supports, each
  assertion with its own message. A run is sized to its check: an invariant runs short, a
  mechanism a few time constants, a calibration the production run, and the test's comment cites
  the margin measured at that length. A headless test never sleeps, reads `Instant` or opens a
  socket; a performance figure is a benchmark or a report, not a test. Scratch directories live
  under `CARGO_TARGET_TMPDIR` (`std::env::temp_dir()` in unit tests, which lack it), carry the
  process id and are removed by a guard. The app a test analyses comes from the crate's own
  constructor, never assembled again in the test; scaffolding is defined once. Every test is
  reachable by `just test`: an example holds tests only with `test = true`, and a tuning report
  is a program's subcommand, never an `#[ignore]`d test. In a Bevy workspace, a crate whose
  tests depend on a dependency's feature names it in its own `[dev-dependencies]`, and
  `just test` runs that crate on its own as well.
- **Default / option:** No option. The Bevy line renders for `kind = bevy` with
  `layout = workspace`; the app line for `app` and `bevy`.
- **Why:** Nebula's audit of its 551 tests (2026-10-30) found each fault three or more times: 56
  tests each spun up the same 25-year climate fixture, because a `OnceLock` shares nothing under
  nextest's process per test ([nextest, how it works](https://nexte.st/docs/design/how-it-works/)),
  and 88% of all test time was one crate; assertions on constants and on what the setup had
  already waited for; expected values that restated the formula; walking tests that slept on wall
  time and flaked (its issue #76); and a server test that could not fail in the workspace build,
  because the client's Bevy features unified `multi_threaded` in (its issue #153). Merging and
  sizing took its tests from 363 to 248 s without dropping an assertion (measured, its
  faster-verify plan). `CARGO_TARGET_TMPDIR` is set for integration tests only
  ([cargo environment variables](https://doc.rust-lang.org/cargo/reference/environment-variables.html)).
- **Alternatives:** Fixtures shared through `OnceLock` (buys nothing under nextest); `#[ignore]`d
  reports (unreachable by the gate); one assertion per test (one process and one fixture build
  each).
- **Implemented in:** `template/AGENTS.md.liquid` (the Tests section);
  `template/docs/dev/rust-conventions.md`, Tests.
- **Enforced by:** Instruction only. `scripts/check_project.py` checks that the Tests section
  exists on every matrix row.
- **Revisit when:** nextest shares fixtures across tests, or a project moves to another runner.
- **Status:** accepted, template v0.2.0, 2026-11-02.

## D-TL-38 Error crates from the start
- **Decision:** Every kind depends on `thiserror` (typed errors in the library), and app and bevy
  also on `anyhow` (context at the program's edge), from generation; in a workspace the versions
  live in `[workspace.dependencies]` and the member inherits them. With dependencies in every
  kind no rendered `Cargo.lock` ships: the first cargo command writes it, and the generated
  README's first-commit steps run `just verify` before `git add`, as the Bevy kind already did.
- **Default / option:** No option; `anyhow` renders for `app` and `bevy`.
- **Why:** rust-conventions prescribes both crates, yet v0.1.0 left adding them a dependency
  decision; Nebula wrote about a dozen hand-rolled `impl Error`s and `Result<_, String>`s across
  its crates before adopting them a month in (its ADR 0027, 2026-10-30), a conversion every
  project would repeat [own repositories]. Both are the ecosystem's standard pair for the two sides of an error
  ([thiserror](https://docs.rs/thiserror), [anyhow](https://docs.rs/anyhow)). A rendered lock is
  exact only without dependencies (D-CG-11), so it goes: cargo writes the lock on the first
  command and `--locked` applies only in CI (D-TL-15), so nothing breaks locally; the matrix's
  build and lock rows check the first build writes it.
- **Alternatives:** Leaving them to the first error type (Nebula's month); `thiserror` alone
  everywhere (the binary's edge then wraps by hand); a rendered lock with pinned dependency
  versions and checksums (one per kind, stale from the day it is written).
- **Implemented in:** `template/Cargo.toml.liquid`; `template/crates/{{project-name}}/Cargo.toml.liquid`;
  `template/cargo-generate.toml` (no `Cargo.lock` in `include`, no Bevy ignore); the Errors line
  of `template/AGENTS.md.liquid`; Errors and panics in `template/docs/dev/rust-conventions.md`;
  First commit in `template/README.md.liquid`.
- **Enforced by:** `scripts/check_project.py`: exactly these dependencies per kind and layout, and
  no `Cargo.lock` at generation; `test-matrix.sh`'s build rows (a lock exists after `just verify`)
  and lock rows (D-TL-15). Cost: the app and lib build and lock rows now fetch the two crates and
  thiserror's tree from the registry, where v0.1.0's built offline (`MATRIX_OFFLINE` covers only
  cargo-deny and `cargo metadata`).
- **Revisit when:** The skeleton code gains an error type (it then uses them), or a kind should
  stay dependency-free.
- **Status:** accepted, template v0.2.0, 2026-11-02.
