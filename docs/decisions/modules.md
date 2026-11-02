# Module decisions (MO)

This area covers how code in a generated project is divided into modules, files, folders and
crates: the module file style option, when to create a module, a folder or a crate, visibility,
item order, the workspace layout and how to switch to it. Most of it is judgement that an agent
applies while writing code, so it lives in `docs/dev/rust-conventions.md` with a short form in
`AGENTS.md`; the mechanical parts are rustc and Clippy lints in `Cargo.toml`. Paths below are
template repository paths (`template/` is the payload). In **Why**, [verified] means run on the
maintainer's machine (Windows 11, Rust 1.96.0, cargo-generate 0.23.7, 2026-10-02 unless stated),
[documented] means the linked primary source says so, [measured] means counted for this template,
and [judgement] marks a design call.

## D-MO-01 Module file style
- **Decision:** A module with children uses one file style per project, chosen at generation and
  enforced by exactly one Clippy lint: `self_named` (`foo.rs` plus `foo/`) turns on
  `mod_module_files`, and `mod_rs` (`foo/mod.rs`) turns on `self_named_module_files`. AGENTS.md
  names the style, its lint and how to convert a module.
- **Default / option:** `module_style` = `self_named` (default) | `mod_rs`; prompted.
- **Why:** Mixing styles is the failure to prevent: the Book says a mix "might be confusing", and
  both lints give that reason [documented:
  [Book ch. 7.5](https://doc.rust-lang.org/book/ch07-05-separating-modules-into-different-files.html)].
  The default follows the Reference, which encourages the self-named convention, and the Book and
  Edition Guide, which call `mod.rs` the older style [documented:
  [Reference: modules](https://doc.rust-lang.org/reference/items/modules.html)]. For agents it also
  saves work: giving a leaf module children needs no file move, and a half-done move from `foo.rs`
  to `foo/mod.rs` fails with E0761 [verified]; RFC 2126 makes the same refactoring argument
  [documented: [RFC 2126](https://rust-lang.github.io/rfcs/2126-path-clarity.html)]. Against it,
  most large projects in two independent surveys of GitHub trees use `mod.rs` (Bevy among them;
  Cargo and clap enforce it with the lint), as does most of the developer's own code [measured].
  Hence a real prompt, with the developer's preference pinned in a favorite (D-CG-15).
  `mod_module_files` exempts any `mod.rs` under a `tests` path, so `tests/common/mod.rs` stays legal
  [verified; [module_style.rs](https://github.com/rust-lang/rust-clippy/blob/master/clippy_lints/src/module_style.rs)].
- **Alternatives:** An unenforced choice, rejected because a mix is the documented failure. A hook
  that converts files at generation, rejected (D-MO-02). `mod_rs` as the default, rejected because
  it costs a file move each time a leaf module grows.
- **Implemented in:** `template/cargo-generate.toml` (`module_style`); `template/Cargo.toml.liquid`
  (one of the two lints at `warn` in `[lints.clippy]` or `[workspace.lints.clippy]`);
  `template/AGENTS.md.liquid`, Rust section (the style, its lint, and conversion with `git mv` or
  rust-analyzer's `move_from_mod_rs` / `move_to_mod_rs` assist; `git mv` was added because an agent
  may have no way to run an assist); `template/docs/dev/rust-conventions.md`, Modules;
  `template/docs/decisions/0001-template-baseline.md.liquid` records the value.
- **Enforced by:** The Clippy lint, denied by `just lint` (`-D warnings`) inside `just verify`,
  locally and in the generated CI. `test-matrix.sh`'s negative probe adds a module in the other
  style to every build row and requires `just lint` to fail naming the lint, then pass once the
  file is moved. `scripts/check_project.py` checks the lint table exactly and that AGENTS.md names
  the configured lint and not the other.
- **Revisit when:** Clippy renames either lint; the Rust project deprecates one of the styles.
  (`git mv` is in the D-CC-02 allow list, so a conversion does not prompt.)
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-MO-02 No module style conversion hook
- **Decision:** Generation never converts module files between the two styles; the template has
  no hook for it.
- **Default / option:** Not an option.
- **Why:** The skeleton has no module with children (`src/lib.rs`, `src/main.rs` and
  `tests/it/main.rs` are single files), so a conversion step would never change anything; the lint
  of D-MO-01 governs the modules a project adds later [judgement]. The earlier prototype's
  conversion hook was dropped for this reason, with no change to any output.
- **Alternatives:** A `post.rhai` step that renames `foo.rs` and `foo/mod.rs` by `module_style`,
  rejected as code with no input to act on.
- **Implemented in:** `template/post.rhai` has no module-style step; the skeleton files named
  above.
- **Enforced by:** `scripts/check_project.py`'s provenance section: every generated file must come
  from a template file at the path its `destination()` rules predict, so a hook that renamed or
  added module files would fail every matrix row.
- **Revisit when:** The skeleton gains a module with children.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-MO-03 When to create a module
- **Decision:** One concept per module, named for what it is or does in the domain, never
  `utils`, `helpers`, `common`, `misc`, `types` or `manager`. Create a module when code owns an
  invariant that privacy should protect, has a nameable responsibility used from two or more
  places, or is platform- or cfg-specific; not for a single caller and not for size alone. A
  shared utility module needs a charter: domain-agnostic code that could live in std.
- **Default / option:** Not an option.
- **Why:** The module is Rust's unit of privacy: a private item is visible to its module and that
  module's descendants, so a module boundary is what keeps an invariant local [documented:
  [Reference: visibility](https://doc.rust-lang.org/reference/visibility-and-privacy.html)].
  Kind-named packages "provide clients with no sense of what the package contains" [documented:
  [Go blog: package names](https://go.dev/blog/package-names)]. A module with one caller adds
  interface and `pub(crate)` surface without hiding anything, the "shallow module" of Ousterhout's
  argument [documented: [aposd-vs-clean-code](https://github.com/johnousterhout/aposd-vs-clean-code)];
  applying it to Rust modules is [judgement]. rust-analyzer's `stdx` crate shows a utility home with
  a narrow charter.
- **Alternatives:** Splitting by size (D-MO-04 makes size a prompt only); organising by kind
  (`types.rs`, `traits.rs`); a lint, which does not exist for this.
- **Implemented in:** `template/docs/dev/rust-conventions.md`, Modules; `template/AGENTS.md.liquid`,
  Rust section (the short form, and "Read docs/dev/rust-conventions.md before adding a module
  folder, crate or dependency").
- **Enforced by:** Instruction only; the review step (step 9) checks T2 and T3 work.
- **Revisit when:** The adherence protocol (D-WF-16) or reviews show agents creating catch-all or
  single-caller modules.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-MO-04 Size thresholds are prompts
- **Decision:** Past about 500 lines of non-test code, look for a seam when adding to a file; past
  about 1000, split the file or justify its size in its `//!` docs. A function past about 100 lines
  gets a second look, and a new or edited one over 100 lines is named in the report with the
  reason it stays whole (D-WF-18). Inline tests move to a child `tests.rs` once they are half
  the file, in a commit of their own, before the next change to that file. No lint enforces any
  of this.
- **Default / option:** Not an option.
- **Why:** The defect research finds no reliable size threshold (Fenton and Neil 1999, El Emam et
  al. 2002), and large Rust projects agree only loosely: most files are a few hundred lines and
  files over about 1000 lines are a minority [measured], while rustc's tidy fails a file only past
  3000 lines and has an opt-out [documented:
  [tidy style.rs](https://github.com/rust-lang/rust/blob/main/src/tools/tidy/src/style.rs)]. In the
  developer's repositories, odyssers' "review past about 400 lines" rule goes with few large files,
  while nnbuilder, with no rule, grew a file of over 10,000 lines [measured]. Large files also cost
  an agent: Claude Code's Read returns only a partial view of a file past its token limit
  [documented: [tools reference](https://code.claude.com/docs/en/tools-reference)]. The two steps
  combine the developer's 400-600 practice with the research's 1000 [judgement].
- **Alternatives:** A hard limit or file-length lint (Clippy has none; a number would be arbitrary);
  `clippy::too_many_lines` on, rejected as noise for a judgement call; a single threshold of 1000 or
  of 400-600.
- **Implemented in:** `template/AGENTS.md.liquid`, Rust section (500 and 1000, the 100-line
  report), Tests and Done means (the `tests.rs` move); `template/docs/dev/rust-conventions.md`,
  Modules (500, 1000, 100, what to keep together) and Tests (the `tests.rs` move);
  `template/Cargo.toml.liquid` sets `too_many_lines = "allow"` in the strict profile, with this
  ID.
- **Enforced by:** Instruction only. `scripts/check_project.py`'s exact lint-table comparison keeps
  `too_many_lines` allowed.
- **Revisit when:** Reviews keep finding oversized files that agents did not flag.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): the `tests.rs`
  move at half the file in its own commit, and the 100-line report.

## D-MO-05 When a module becomes a folder
- **Decision:** A module becomes a folder when it has two or more cohesive sub-concepts, its tests
  outgrow it, or it has per-platform variants. The module root is the facade: `//!` docs, `mod`
  lines, `pub use` of the API and usually the central type. The tree stays about three levels deep
  below the crate root.
- **Default / option:** Not an option; D-MO-01 decides how the folder is spelled.
- **Why:** A facade decouples files from API: private child modules plus `pub use` let a file split
  without changing any public path [documented:
  [Book ch. 7.4](https://doc.rust-lang.org/book/ch07-04-bringing-paths-into-scope-with-the-use-keyword.html)].
  Tests in a child `tests.rs` leave the library fresh when only the tests change [verified; matklad,
  [Delete Cargo Integration Tests](https://matklad.github.io/2021/02/27/delete-cargo-integration-tests.html)],
  and std, rustc and rust-analyzer use that pattern widely [measured]. Flat structures need less
  upkeep than deep trees [documented: matklad,
  [Large Rust Workspaces](https://matklad.github.io/2021/08/22/large-rust-workspaces.html)]; more
  than about three levels usually means a crate wants out or the tree classifies by kind
  [judgement].
- **Alternatives:** Folders from the start, rejected as premature structure; no depth guidance.
- **Implemented in:** `template/docs/dev/rust-conventions.md`, Modules (folder rule, facade, depth)
  and Tests (`tests.rs`, phrased for either module style because the file is copied verbatim).
- **Enforced by:** Instruction only.
- **Revisit when:** Reviews show deep or premature folder trees.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-MO-06 Workspace layout
- **Decision:** The `workspace` layout has a virtual root manifest with `resolver = "3"`,
  `members = ["crates/*"]`, `[workspace.package]`, `[workspace.dependencies]` and
  `[workspace.lints]`, and a flat `crates/<name>/` whose folder name equals the package name.
  Members inherit every package field and declare `[lints] workspace = true`; new crates come from
  `cargo new crates/<name> --lib`. Profiles stay at the root. A member never overrides
  `default-features` of an inherited dependency; the workspace table sets it.
- **Default / option:** `layout` = `single` (default) | `workspace`; prompted. The README
  recommends `workspace` for a Bevy game (`-d layout=workspace`, or pinned in a favorite); the
  prompt has one static default for every kind.
- **Why:** A virtual root keeps `src/` out of the root and treats every member alike [documented:
  matklad, [Large Rust Workspaces](https://matklad.github.io/2021/08/22/large-rust-workspaces.html)].
  A virtual workspace has no package edition to infer the resolver from, so it must set `resolver`
  [documented: [Cargo: workspaces](https://doc.rust-lang.org/cargo/reference/workspaces.html)].
  In such a workspace `cargo new crates/<name> --lib` writes the inherited fields and
  `[lints] workspace = true` itself and leaves the glob-covered root untouched [verified]. A member
  that sets `default-features` on an inherited dependency is a hard error on Cargo 1.96 [verified];
  Cargo 1.99 allows it on edition 2024 (dated fact, from the
  [Cargo changelog](https://doc.rust-lang.org/nightly/cargo/CHANGELOG.html)), so the rule that works
  on both stays. `single` is the default because one package is the right start (D-MO-08) for an
  application or a library; a Bevy game outgrows it early: Nebula, generated `single` on
  2026-10-03, became a workspace the next day (its ADR 0002), because its simulation crates must
  build without the renderer, and later grouped its crates by role [own repositories]. A per-kind
  prompt default would need `layout` declared as a conditional placeholder per kind, which the
  interactive check of the release checklist has not covered, so the recommendation lives in the
  README and the user's favorite (D-CG-15) [judgement, 2026-11-02].
- **Alternatives:** A root package plus members (Bevy, Cargo), rejected because the main crate
  fills the root and plain commands skip the members; nested crate folders; a separate template or
  `sub_templates` per layout (D-CG-10); `workspace` as the default for every kind (against
  D-MO-08 for apps and libraries); a per-kind prompt default (unverified cargo-generate behaviour).
- **Implemented in:** `template/Cargo.toml.liquid` (workspace branch, with the commented
  `default-members` stanza of D-TL-33); `template/crates/{{project-name}}/Cargo.toml.liquid`;
  `template/post.rhai` (the move, D-CG-10); `template/cargo-generate.toml` (`layout`, and `crates`
  ignored for `single`); `template/AGENTS.md.liquid` (new-crate line, Crates section and
  workspace-lints line, workspace only); `template/docs/dev/rust-conventions.md`, Crates and
  Dependencies.
- **Enforced by:** Cargo rejects member lint tables beside `workspace = true`.
  `scripts/check_project.py` checks the manifests (virtual root, resolver 3, the members glob, no
  `default-members`, inherited fields, member `[lints]` exactly `workspace = true`, no member
  profiles) and that AGENTS.md has the `cargo new crates/` line exactly for workspaces. Lock row
  `l02` adds a member with `cargo new` and checks the D-TL-15 lock behaviour.
- **Revisit when:** Cargo's `missing_lints_inheritance` lint becomes stable (still behind
  `-Zcargo-lints` in the changelog up to 1.100, a dated fact), so a member without
  `[lints] workspace = true` would warn; or cargo-generate's conditional placeholders are verified
  interactively, so the Bevy kind can preselect `workspace`.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): `workspace`
  recommended for a Bevy game.

## D-MO-07 Visibility
- **Decision:** Items are private or `pub(crate)` unless they are real API, and `unreachable_pub`
  warns in every kind. For `kind = lib`, new `pub` items, re-exports and crates are API decisions
  (tier T2 or higher). For `app` and `bevy`, the library's `pub` items exist for `main.rs` and
  `tests/it`, so they are internal: they do not raise the tier, trigger a re-tier or count as
  public API, which there is what users see (arguments, output, file and save formats); a new
  crate is T3. Each public item has one public path; no internal preludes and no glob re-exports.
  Importing a prelude that a dependency designed for it (`bevy::prelude::*`) is fine.
- **Default / option:** Not an option; the tier rule for `pub` items renders per `kind`.
- **Why:** rustc recommends `pub(crate)` for crate-internal items, and `unreachable_pub` says so
  [documented: [rustc allowed-by-default lints](https://doc.rust-lang.org/rustc/lints/listing/allowed-by-default.html)];
  its fixes are machine-applicable, and on the developer's Bevy project `cargo clippy --fix`
  cleared every hit [measured]. In an app's library every `pub` item counts as used, so a small
  public surface keeps dead-code warnings working [documented: kpreid on
  [Modern Rust project layouts](https://users.rust-lang.org/t/modern-rust-project-layouts/137003)].
  One path per item is Microsoft's M-SINGLE-ITEM-PATH [documented:
  [Pragmatic Rust Guidelines](https://microsoft.github.io/rust-guidelines/)], and preludes and glob
  imports hide where names come from [documented:
  [Don't Use Preludes And Globs](https://corrode.dev/blog/dont-use-preludes-and-globs/)].
  Deviation from the design: the design applied "`pub` = T2" to every kind. In an app, `main.rs`
  calls the library by crate name (D-MO-09), so every new entry point it or `tests/it` calls must
  be `pub`, while a crate-private one with no caller fails `just lint` as dead code [verified, a
  generated app]; the rule turned routine app work into plan files and approval stops, and
  contradicted the manifest's own "an application's library is internal API" (D-TL-05).
- **Alternatives:** Plain `pub` inside private modules (legal, the Reference's own idiom), rejected
  because the lint then cannot help; `redundant_pub_crate`, which demands the opposite (D-MO-12);
  `unreachable_pub` only in libraries.
- **Implemented in:** `template/Cargo.toml.liquid` (`unreachable_pub = "warn"`);
  `template/AGENTS.md.liquid`, Rust section (visibility line, rendered per `kind`), the T1 and T2
  rows and the re-tier line, and Bevy section (feature modules expose `pub(super) fn plugin`);
  `template/docs/dev/workflow.md.liquid` §1, the Escalate paragraph and §5;
  `template/docs/dev/rust-conventions.md`, Modules.
- **Enforced by:** rustc's `unreachable_pub`, denied by `just lint` in `just verify` and CI;
  Clippy's `wildcard_imports` (through pedantic in the strict profile, explicit in the standard
  one) flags glob imports outside preludes and test modules; `scripts/check_project.py` checks the
  lint table. One path per item, no internal preludes and the tier rule are instruction only.
- **Revisit when:** `unreachable_pub` becomes warn by default upstream, or its false positives
  (macros, associated types) start costing `#[expect]`s.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: "`pub` = T2" applies to `kind = lib` only.

## D-MO-08 When to split a crate
- **Decision:** The default is one package: a library plus a thin `main.rs`. Add a crate only for a
  proc macro; a boundary the compiler should enforce, written as an invariant in AGENTS.md's Crates
  section; heavy or optional dependencies most code should not pay for; platform or FFI code; a
  library meant for reuse; or a build bottleneck, measured with `cargo build --timings`, that the
  split actually parallelises. Never split along layers into a chain, and avoid crates under about
  1-2k lines without one of these reasons. A crate that must build without a sibling's
  dependencies gets its own `cargo clippy -p <crate> --all-targets` line in `just lint`.
- **Default / option:** Not an option; `layout` (D-MO-06) only decides the starting shape.
- **Why:** Proc macros must be their own crate [documented:
  [Reference: procedural macros](https://doc.rust-lang.org/reference/procedural-macros.html)].
  Build parallelism depends on the shape of the crate graph, not the number of crates: a chain
  compiles one crate after another [documented: matklad,
  [Fast Rust Builds](https://matklad.github.io/2021/09/04/fast-rust-builds.html)]. The 2025
  compiler performance survey counts splitting among the effective fixes but notes that changing a
  crate recompiles all its dependents [documented:
  [survey results](https://blog.rust-lang.org/2025/09/10/rust-compiler-performance-survey-2025-results)].
  A split also ends dead-code analysis across the boundary [documented: kpreid on
  [Modern Rust project layouts](https://users.rust-lang.org/t/modern-rust-project-layouts/137003)].
  A boundary is enforced only when the crate is built on its own: building several members in
  one invocation unifies their dependencies' features, and separate invocations avoid it
  [documented: [Cargo resolver, Features](https://doc.rust-lang.org/cargo/reference/resolver.html#features)],
  so code that compiles only thanks to a sibling's features passes a `--workspace` lint.
  bevy_galaxy's justfile gained such a line (2026-10-04) for its engine-free `planet_generation`
  crate, whose `glam` a workspace build compiles with the Bevy crate's features [judgement: a
  precaution, not a bug it caught].
- **Alternatives:** Microsoft's M-SMALLER-CRATES ("err on the side of having too many crates"),
  rejected because it pays off at a larger scale than a new project; one crate per layer.
- **Implemented in:** `template/docs/dev/rust-conventions.md`, Crates; `template/AGENTS.md.liquid`
  (crates are API decisions at T2 or higher; "crate layout" is a T3 signal in the tier table).
- **Enforced by:** Instruction only; the tier rule makes a new crate a T3 task with a plan and an
  ADR.
- **Revisit when:** rustc's parallel front end reaches stable (a 2026 project goal), which changes
  the build-time argument.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-05: the separate lint line.

## D-MO-09 Library plus a thin main
- **Decision:** An app or game is one package whose code lives in `src/lib.rs`, with a thin
  `src/main.rs` that uses the library by crate name and never declares `mod` for library files.
  `kind = lib` has no `main.rs`. Every kind has a library target and at least one unit test and one
  integration test (`tests/it/main.rs`).
- **Default / option:** `kind` = `app` (default) | `lib` | `bevy`; prompted. This decision covers
  what `kind` does to the targets; D-TL-28 covers the Bevy deltas and D-CG-07 the `--lib` shortcut.
- **Why:** The Book moves logic into the library because `main` cannot be tested directly
  [documented: [Book ch. 12.3](https://doc.rust-lang.org/book/ch12-03-improving-error-handling-and-modularity.html)].
  A library target and a test keep `just test` safe: `cargo test --doc` exits 101 when no member
  has a library, and nextest exits 4 when there is no test [verified, nextest 0.9.137]. Declaring
  the same `mod` in both `main.rs` and `lib.rs` compiles that file into two crates [documented:
  [internals thread](https://internals.rust-lang.org/t/deprecating-having-both-src-lib-rs-and-src-main-rs-in-the-same-package/23033)],
  so the binary uses only the library's public API [judgement].
- **Alternatives:** A binary-only crate, rejected because `main` cannot be tested and the doctest
  and nextest steps break; separate library and binary crates from the start (D-MO-08).
- **Implemented in:** `template/src/lib.rs.liquid` (a documented `pub fn greeting` with a doctest
  and a unit test; for Bevy a `pub fn plugin` with a `MinimalPlugins` test);
  `template/src/main.rs.liquid` (calls the library through a `use` line; the app's
  `#![expect(clippy::print_stdout, reason = ...)]`; Bevy's `fn main() -> AppExit` without that
  `expect`, which would never fire and so warn); `template/tests/it/main.rs.liquid`;
  `template/cargo-generate.toml` (`[conditional.'kind == "lib"'] ignore = ["src/main.rs"]`);
  `template/AGENTS.md.liquid`, the "`main.rs` stays thin" line for app and bevy (not in the spec's
  AGENTS.md outline; kept because it prevents a common agent mistake);
  `template/docs/dev/rust-conventions.md`, Crates.
- **Enforced by:** `scripts/check_project.py` (`main.rs` present exactly when `kind` is not `lib`);
  every build row's `just verify` runs nextest and the doctests, which fail without a library or a
  test. "Never declares `mod`" is instruction only.
- **Revisit when:** Rust starts warning about modules shared by `lib.rs` and `main.rs` (proposed on
  the internals forum, undecided).
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-MO-10 Crate name casing
- **Decision:** Crate name casing is not an option. cargo-generate keeps a project name typed in
  snake_case and turns any other name into kebab-case, so typing `my_app` or `my-app` chooses. New
  workspace members follow the existing crates' casing. `--force`, which keeps the name exactly as
  typed, is accepted only for a name that is already lowercase snake_case or kebab-case: pre.rhai
  rejects any other (D-CG-13).
- **Default / option:** Not an option; the spelling of the project name decides.
- **Why:** The mechanism already exists in cargo-generate since 0.21 [documented:
  [built-in placeholders](https://cargo-generate.github.io/cargo-generate/templates/builtin_placeholders.html);
  verified], so an option would add a prompt that duplicates the name. The Rust API Guidelines call
  crate-name casing "unclear" [documented:
  [API Guidelines: naming](https://rust-lang.github.io/api-guidelines/naming.html)], and the
  developer's repositories use both [measured].
- **Alternatives:** A `crate_case` option, rejected as an extra prompt; always kebab-case.
- **Implemented in:** cargo-generate's `project-name` handling; `template/AGENTS.md.liquid`
  ("Follow the existing crates' name casing", workspace only);
  `template/docs/dev/rust-conventions.md`, Crates; step 0 of `template/pre.rhai` (the `--force`
  check); `scripts/matrix_rows.py` rows `e04_snake_name` and `MyApp`; the template README's quick
  start states the typing rule.
- **Enforced by:** The matrix's snake_case build row (generation, static checks and `just verify`
  with an underscore name) and the `MyApp` abort row (`--force` with an upper-case name). Member
  casing is instruction only.
- **Revisit when:** Cargo's unstable `non_kebab_case_packages` and `non_snake_case_packages` lints
  stabilise; then the project could pin its casing.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: `--force` is limited to names that need no conversion.

## D-MO-11 Item order and imports
- **Decision:** Inside a file: `use` lines, then `mod` lines, then the most important items, types
  before functions. Imports form three groups: std, external crates, then `crate::`. There is no
  rule on `crate::` versus `super::`.
- **Default / option:** Not an option.
- **Why:** The Style Guide puts imports before module declarations and both before other items
  [documented: [Style Guide: items](https://doc.rust-lang.org/style-guide/items.html)]. rustfmt's
  `group_imports`, which could enforce the grouping, is unstable [documented:
  [rustfmt configurations](https://github.com/rust-lang/rustfmt/blob/master/Configurations.md);
  verified that stable 1.96 only warns and ignores it], so the grouping is written down instead.
  rust-analyzer's default import prefix is already `crate` [documented:
  [rust-analyzer config.rs](https://github.com/rust-lang/rust-analyzer/blob/master/crates/rust-analyzer/src/config.rs)],
  so a `crate::` rule would only restate what the editor does.
- **Alternatives:** Nightly rustfmt with `group_imports = "StdExternalCrate"` (a documented
  post-generation edit); `clippy::arbitrary_source_item_ordering` (D-MO-12); rust-analyzer's own
  order, `mod` before `use`.
- **Implemented in:** `template/docs/dev/rust-conventions.md`, Modules; `template/rustfmt.toml`
  carries no unstable option (D-TL-11).
- **Enforced by:** Instruction only; stable rustfmt sorts within each group of imports.
- **Revisit when:** `group_imports` stabilises.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-MO-12 Module lints left off
- **Decision:** `module_name_repetitions`, `redundant_pub_crate`, `arbitrary_source_item_ordering`
  and `inline_modules` stay off. `module_inception` stays on, as Clippy's default.
- **Default / option:** Not an option.
- **Why:** `module_name_repetitions` moved from pedantic to restriction in Clippy 1.84 as too
  pedantic, citing std's own `std::vec::Vec` [documented:
  [clippy#13541](https://github.com/rust-lang/rust-clippy/pull/13541)]. `redundant_pub_crate`
  (nursery) flags exactly the `pub(crate)` that `unreachable_pub` asks for [documented:
  [clippy#5369](https://github.com/rust-lang/rust-clippy/issues/5369)].
  `arbitrary_source_item_ordering` enforces alphabetical order, which defeats the reading order of
  D-MO-11. `inline_modules` exists only from Clippy 1.97 (dated fact) and bans inline modules that
  are sometimes right. `module_inception` catches `foo/foo.rs`, a third layout that neither style
  lint covers [judgement].
- **Alternatives:** Enabling any of them; the whole restriction or nursery group.
- **Implemented in:** `template/Cargo.toml.liquid` (none of them in the lint tables);
  `template/docs/dev/rust-conventions.md`, Modules ("Lints that are off on purpose; don't turn them
  on to tidy up").
- **Enforced by:** `scripts/check_project.py` compares the generated lint tables exactly (D-TL-05),
  so the template cannot gain one unnoticed. In a project, AGENTS.md's ask-first rule for lint
  config and the rust-conventions line are instruction only.
- **Revisit when:** A toolchain bump renames or regroups any of these lints (release checklist
  step 2).
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-MO-13 Single to workspace migration
- **Decision:** A single-package project becomes a workspace by a recipe, as a T3 change with an
  ADR: `git mv` the targets into `crates/<name>/`, write the member manifest, rewrite the root as
  `[workspace]`, `[workspace.package]` and `[workspace.lints]` with profiles kept at the root, add
  the AGENTS.md workspace lines (the new-crate command, the lints rule and the Crates section) and
  the `cargo new crates/*` allow rule pair in `.claude/settings.json`, then run `just verify`. A
  shortcut for a young project: generate a fresh workspace with the values in ADR 0001 and copy
  its two manifests, its AGENTS.md lines and that settings pair.
- **Default / option:** Not an option.
- **Why:** Scripted on a zero-dependency project, the recipe gave manifests identical to a fresh
  `layout = workspace` generation, left Cargo.lock unchanged, and git recorded the moves as renames
  [verified]. So the `layout` prompt is not a one-way door, and a choice made at generation can be
  revisited cheaply. The recipe used to name only the Crates lines: bevy_galaxy, converted by
  hand, lacked the `cargo new crates/*` allow rule until a render of the template with its options
  was compared with it [verified, 2026-10-05].
- **Alternatives:** Regenerating the whole project and merging by hand (D-CG-19), heavier; an
  automated migration command, not worth building for a rare change.
- **Implemented in:** `template/docs/dev/rust-conventions.md`, Crates (the recipe);
  `docs/customising.md`, "Single package to workspace" (the steps);
  `template/AGENTS.md.liquid` (crate layout is a T3 signal).
- **Enforced by:** Instruction only; `just verify` checks the result.
- **Revisit when:** The payload gains a target directory the recipe does not move (it follows
  `post.rhai`'s list: src, tests, benches, examples, build.rs).
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-05: the workspace lines and
  the allow rule.

## D-MO-14 One home for each value, types that say what they hold
- **Decision:** A value that belongs to one item of a set (a channel's step, bound, name or
  order) lives with that item, in an `enum` with methods or one table of structs, never in a
  second array indexed by the same positions. A number with a name is written by that name
  everywhere; a literal whose unit sits in a comment is a constant nobody declared; for Bevy, a
  number WGSL and Rust share is defined once in Rust and reaches WGSL as a shader def or a
  generated include. Tuples only for parts with no names worth giving: three parts, or two of one
  type, make a `struct`; a parameter that changes what a function does is an `enum`, never a
  `bool` or `Option`; a struct never holds two `Option`s whose combination means something; a
  struct's fields are all private or all public; a crate's modules are private and its root
  `pub use`s the API. A value that crosses the wire, a save or the GPU has a fixed-width type at
  its source, and a mirror type has exactly one `From` each way with its precision argument
  stated once. Before writing a generator, lattice, hash, recorder, parser or geometry helper,
  search the workspace; a second copy moves to the lowest crate both users depend on (one module
  both import, in a single package), in the same change. Import groups: std, external crates,
  then `crate::` and `super::`, separated by blank lines.
- **Default / option:** No option; the WGSL clause renders for `kind = bevy` and the crate
  clause per `layout`.
- **Why:** Nebula's audit (2026-10-30) found parallel arrays indexed by the same positions that
  had drifted, constants duplicated between WGSL and Rust behind "must match" comments, `usize`
  on the wire, tuples of three unnamed parts in fields, two `Option`s whose combination carried
  meaning, and the same lattice helper written in two crates; each had cost a bug or a review
  round [measured, its audit's §5]. The newtype and enum rules extend D-TL-07's "make invalid
  states unrepresentable" ([Rust API Guidelines](https://rust-lang.github.io/api-guidelines/)).
- **Alternatives:** Lints for each (none exist for parallel arrays or shared constants); a
  shader-constant generator by default (a build step the template does not ship, D-TL-23).
- **Implemented in:** `template/AGENTS.md.liquid` (Rust section);
  `template/docs/dev/rust-conventions.md` (Types and API, Modules).
- **Enforced by:** Instruction only.
- **Revisit when:** A lint covers one of these, or a project adopts a shader-constant generator.
- **Status:** accepted, template v0.2.0, 2026-11-02.
