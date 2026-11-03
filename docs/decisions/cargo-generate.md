# cargo-generate decisions (CG)

This area covers how the template is built, rendered and tested as a cargo-generate template: the
repository layout, the option machinery (prompts, conditional placeholders, the Rhai hooks and the
preset table), Liquid rendering, the lockfile, git, personal defaults, versioning, the
update path, the test matrix, template CI and the maintainer's own agent setup. It concerns the
template repository; a generated project sees only the results. Paths below are template
repository paths (`template/` is the payload). In **Why**, [verified] means run on the
maintainer's machine (Windows 11, Git Bash and Windows PowerShell 5.1, cargo-generate 0.23.7,
Rust 1.96.0, 2026-10-02 unless stated), [documented] means the linked primary source says so,
[measured] means counted or timed for this template, and [judgement] marks a design call.

## D-CG-01 Repository layout
- **Decision:** The payload lives in `template/`. The repository root holds maintainer files only
  and has no `Cargo.toml`.
- **Default / option:** Not an option.
- **Why:** A root workspace was tried and failed three ways [verified]. Anything run under
  `cargo test` inherits `RUSTUP_TOOLCHAIN`, which overrides every generated project's
  rust-toolchain.toml [documented:
  [rustup environment variables](https://rust-lang.github.io/rustup/environment-variables.html)].
  A project generated anywhere inside the repository fails every cargo command with "believes it's
  in a workspace", because cargo walks up to the parent manifest
  ([cargo#9922](https://github.com/rust-lang/cargo/issues/9922)). And cargo-generate 0.23.7 adds a
  project generated directly under a workspace root to its `members`, rewriting the root manifest
  and dropping its comments. A single `template/cargo-generate.toml` is found automatically and
  works with `--silent` [verified], and root files never reach a project, so they need no Liquid
  escaping.
- **Alternatives:** The template at the repository root (rust-github, aya), which must then ignore
  its own CI and scripts; ratatui's committed snapshot workspace, which makes the root a workspace
  again and needs a drift check; an xtask matrix, which would need all three workarounds.
- **Implemented in:** The repository tree; `test-matrix.sh` (generates into a temporary directory
  outside the repository with `--no-workspace`, unsets `RUSTUP_TOOLCHAIN`, refuses a `MATRIX_OUT`
  inside the repository); the root `justfile`'s `preview` recipe (only into the gitignored
  `preview/`, with `--no-workspace`); `.gitignore` (root-anchored, so it never hides payload files
  from a `--git` clone); `AGENTS.md` and `docs/maintaining.md` explain the missing manifest.
- **Enforced by:** `test-matrix.sh` exits before creating anything when `MATRIX_OUT` is inside the
  repository. The rest is instruction only (AGENTS.md: never generate into the repository except
  `preview/`, never run cargo in `template/`).
- **Revisit when:** cargo-generate or Cargo changes how it finds an enclosing workspace
  (cargo-generate 0.24 and later walk every ancestor when adding a member).
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CG-02 Location and favorite name
- **Decision:** The template's home is `https://github.com/paul-s-cameron/rust-template`
  (`TEMPLATE_REPO` in `template/pre.rhai`, rendered into ADR 0001's record links, D-DL-05); it is
  maintained in a checkout at `C:/Users/tuples/Documents/Coding/Rust/Misc/rust-template`, beside
  the developer's other Misc repositories. Its cargo-generate favorite is named `rust`, so a
  project starts with `cargo generate rust --name <name>`. The favorite reaches the repository
  with `git = "<URL>"` (or a local checkout's path) and `subfolder = "template"`, and the README's
  direct commands use `--git <URL> template`; both clone the last commit of the default branch
  (of a checkout, its checked-out branch). Uncommitted template edits are tried with
  `just preview` or `--path <checkout>/template`.
- **Default / option:** Not an option.
- **Why:** The developer asked for a template there, and Misc already holds his utility
  repositories. A one-word favorite keeps the everyday command short. The repository was pushed to
  GitHub in October 2026, so ADR 0001 links its records by URL and template CI can run. A local
  `path =` favorite, or `--path <checkout>`, first copies the whole checkout except `.git`,
  including the gitignored `preview/`, `target/` and `.claude/worktrees/`: with a built preview
  of 20,000 files each generation took about 20 s against well under a second through `git =`,
  and a Claude Code worktree under `.claude/worktrees/` holds a second `cargo-generate.toml`, so a
  bare `--path <checkout>` asked which template to expand and failed under `--silent`
  [verified, cargo-generate 0.23.7: `copy_files_recursively` skips only `.git`, and the
  subfolder applies after the copy (src/copy.rs, src/lib.rs)]. A local `git =` clones only
  committed files and still starts the project on the checkout's branch (D-CG-14).
- **Alternatives:** A path inside one of the projects; a GitHub-only template used with `--git`; a
  `path =` favorite (copies the gitignored folders above); a favorite pointing at
  `<checkout>/template` (no copy, but the first branch becomes git's `init.defaultBranch`).
- **Implemented in:** `TEMPLATE_REPO` in `template/pre.rhai`;
  `template/docs/decisions/0001-template-baseline.md.liquid` (the regeneration command uses
  `cargo generate rust`, with a `--path <checkout>/template` fallback, and the record links use
  the URL); `docs/maintaining.md`, release checklist step 8; the favorite snippet and the commands
  in the README's quick start.
- **Enforced by:** Instruction only; the matrix's hygiene check fails an unrendered
  `template_repo`.
- **Revisit when:** The repository moves (change `TEMPLATE_REPO`, the README and the favorite
  together).
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the favorite and the README commands use `git =` and `--git` instead of `path =` and a
  bare `--path`; revised 2026-11-02 (v0.2.0): the hosted URL.

## D-CG-03 Minimum cargo-generate version
- **Decision:** `cargo_generate_version = ">=0.23.7"`.
- **Default / option:** Not an option.
- **Why:** The field takes a Cargo version requirement [documented:
  [require_version](https://cargo-generate.github.io/cargo-generate/templates/require_version.html)],
  so a bare `"0.23.7"` is a caret requirement that rejects 0.24 and later; a template requiring
  `"0.22"` failed on 0.23.7 [verified]. 0.23.7 is the installed version that every check ran on,
  and nothing in the template needs a newer one.
- **Alternatives:** A caret requirement (bevy_new_2d's `"0.23"` refuses 0.24 and later); raising
  the floor to 0.25, which needs an install and buys nothing the template uses.
- **Implemented in:** `template/cargo-generate.toml`; `.github/workflows/template-ci.yml` installs
  `cargo-generate@0.23.7` for the floor jobs; `docs/maintaining.md`, release checklist step 6.
- **Enforced by:** cargo-generate refuses an older version; template CI renders every row at the
  floor and runs the full tier at the newest release.
- **Revisit when:** A needed fix arrives after 0.23.7, for example 0.24's correct interactive
  default (D-CG-05).
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CG-04 Option architecture
- **Decision:** Options come in four groups: four prompts plus the project name (`kind`, `layout`,
  `module_style`, `customize`); eight advanced options asked only when `customize` is true; derived
  values and every advanced default, held in one preset table in `template/pre.rhai`; and
  everything else as a documented post-generation edit in `docs/customising.md`, which the README's
  Customising section summarises.
- **Default / option:** `customize` = `false` (default) | `true`; prompted. Each other placeholder
  belongs to its own decision.
- **Why:** Each prompt costs every user every time, and each option multiplies the configurations
  that must stay correct: today's choices give 6,912 combinations before toolchain spellings
  (v0.1.0's nine options gave about 39,000) [measured, from `template/cargo-generate.toml`].
  Placeholders under
  `[conditional.'customize'.placeholders]` work with `--silent` and interactively [verified with a
  pseudo-console driver; documented:
  [conditionals](https://cargo-generate.github.io/cargo-generate/templates/conditional.html)]. Each
  advanced option defaults to the sentinel `"preset"`, which `pre.rhai` replaces from the kind's
  row, so each default exists once whether or not the user customises. The integration run
  confirmed the four prompts in order with their defaults preselected, the advanced prompts
  after `customize = true`, and supplied values suppressing their prompts [verified]. v0.2.0
  dropped `commit_style` and a value each of `branch_model`, `license` and `stop_hook`, none of
  them chosen in a month of use (D-WF-11, D-WF-12, D-TL-32, D-CC-08).
- **Alternatives:** Some 40 separately prompted options (fission-codes-style prompt fatigue);
  `sub_templates` per variant, rejected because sub-templates cannot share files
  ([cargo-generate#1054](https://github.com/cargo-generate/cargo-generate/issues/1054)) and need a
  subfolder argument under `--silent` on 0.23.7 [verified]; defaults in both
  `cargo-generate.toml` and `pre.rhai`, two copies that drift.
- **Implemented in:** `template/cargo-generate.toml` (prompted `[placeholders.*]`, advanced
  `[conditional.'customize'.placeholders.*]`, written as standard sub-tables rather than the
  spec's one-line inline tables: the same data, with prompt order and preselection verified
  interactively); `template/pre.rhai` (`presets`, `allowed`, and the derived `missing_docs`,
  `rust_version`, `msrv_job`, `template_version`); `scripts/matrix_rows.py` (`PRESET_DEFAULTS`, an
  independent oracle copy).
- **Enforced by:** The matrix's `p` rows generate every prompted combination with
  `customize = false` and check each resolved value against `PRESET_DEFAULTS`;
  `scripts/check_decisions.py` requires every placeholder in exactly one index row;
  `docs/maintaining.md`, "Adding or changing an option", lists the eight places an option touches.
- **Revisit when:** An option is added or stops earning its prompt; the floor reaches 0.24, whose
  labelled choices could shorten the prompt texts.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): eight advanced
  options, after `commit_style` and three values went unused for a month.

## D-CG-05 Default first in every choice list
- **Decision:** Every `choices` list puts its default first; for advanced options that is
  `"preset"`.
- **Default / option:** Not an option.
- **Why:** cargo-generate 0.23.x preselects the interactive default with a binary search over the
  unsorted list and falls back to the first item [documented in source:
  [interactive.rs](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/interactive.rs)].
  With choices `["hardened", "strict", "standard"]` and default `standard`, the cursor started on
  `hardened` and Enter generated it [verified, interactively]. `--silent` reads `default` directly
  and is unaffected; 0.24.0 replaced the binary search.
- **Alternatives:** Sorted lists, correct only when the default happens to sort first.
- **Implemented in:** `template/cargo-generate.toml` (every list, and the rule in its header
  comment); `docs/maintaining.md`, "Adding or changing an option", step 1.
- **Enforced by:** Instruction only, plus the manual interactive check of the release checklist
  (step 8), which looks at the preselected defaults.
- **Revisit when:** The floor (D-CG-03) reaches 0.24.0 or later.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CG-06 Hook discipline
- **Decision:** `pre.rhai` sets a value only when it is unset or `"preset"`, validates every option
  against an `allowed` map (and the toolchain and `rust_version` spellings), and calls `abort()`
  with the bad value. Advanced on/off options are strings, never bools. `[conditional]` blocks use
  only the prompted placeholders; files that belong to advanced options are deleted in `post.rhai`.
- **Default / option:** Not an option.
- **Why:** Every supplied value is already in place when the pre hook runs, so an unguarded
  `variable::set` silently beats `--define`, `CARGO_GENERATE_VALUE_*`, `--values-file`, the
  values-file environment variable, user `[values]` and favorite values alike [verified for each;
  hook order in [lib.rs](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/lib.rs)].
  While `customize` is false the advanced placeholders are undeclared: cargo-generate neither
  checks their `choices` or `regex` nor shows them to `[conditional]` blocks, and their values
  arrive as strings, where Liquid treats `"false"` as true [verified]. D-CG-18 is the one
  deliberate exception to the guard.
- **Alternatives:** Unguarded sets; bool advanced options; `[conditional] ignore` keyed on advanced
  options, which silently never fires for undeclared values.
- **Implemented in:** `template/pre.rhai` (guarded fill, `allowed`, `is_toolchain`, `is_version`,
  `abort`); `template/post.rhai` (drops `.github/` and LICENSE files by value);
  `template/cargo-generate.toml` (string choices; conditionals on `kind` and `layout` only).
- **Enforced by:** Matrix rows `x01` to `x03` (an undeclared bad advanced value, a bad prompted
  value and an undeclared bad toolchain must abort, and the phrase that names the value must
  appear after the log's `Error` line, because cargo-generate echoes every supplied value before
  it fails; each was seen failing when pre.rhai's messages were replaced by `abort("invalid
  option")`); the pairwise `w` rows pass advanced values with `customize = false`, so every
  advanced value is exercised undeclared; the `v01` row supplies values through every source at
  once; `scripts/check_project.py`'s files and provenance sections check each `post.rhai`
  deletion.
- **Revisit when:** cargo-generate starts validating or exposing undeclared values, or changes how
  value sources combine (0.24 let `--define` override built-ins, cargo-generate#1761); the `v01`
  row and the floor-versus-latest CI jobs would show it.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CG-07 The lib flag selects the lib kind
- **Decision:** `init.rhai` maps cargo-generate's built-in `crate_type == "lib"`, set by `--lib`,
  to `kind = lib`. `--bin` changes nothing.
- **Default / option:** Not an option; it sets `kind` (D-MO-09).
- **Why:** `crate_type` is never prompted and is `"bin"` unless `--lib` is given, so `--bin` cannot
  be told from the default [documented:
  [built-in placeholders](https://cargo-generate.github.io/cargo-generate/templates/builtin_placeholders.html)].
  A value set in the init hook is never prompted for and does feed the `[conditional]` blocks, and
  because the hook runs before supplied values are applied, `--lib` also wins over `-d kind=app`
  [verified].
- **Alternatives:** Ignoring `--lib`, which surprises users of cargo-generate's own flag; a
  separate `crate_type` option duplicating `kind`.
- **Implemented in:** `template/init.rhai`; `template/cargo-generate.toml` (`kind`).
- **Enforced by:** Matrix rows `e01-lib-flag` and `e02-lib-flag-beats-define`, checked against the
  lib preset.
- **Revisit when:** cargo-generate changes the order of init hooks and supplied values (0.24 let
  `--define` override built-ins).
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CG-08 Liquid include allowlist
- **Decision:** Only the files named in `include` go through Liquid; every other file is copied
  byte for byte. The anchored list: the root `Cargo.toml` and `Cargo.lock`, `crates/*`,
  `src/lib.rs`, `src/main.rs`, `tests/it/main.rs`, `README.md`, `AGENTS.md`, `CLAUDE.md`,
  `docs/dev/workflow.md`, ADR 0001, `.claude/settings.json`, `rust-toolchain.toml`, `justfile`,
  `.github/workflows/ci.yml` and `LICENSE-MIT`. In rendered files,
  GitHub's `${{ }}` and just's `{{ }}` sit inside `{% raw %}` blocks.
- **Default / option:** Not an option.
- **Why:** Liquid fails silently: an undefined simple variable renders as an empty string, and an
  undefined dotted name leaves the whole file unrendered [verified; see also the
  [pitfalls page](https://cargo-generate.github.io/cargo-generate/templates/pitfalls.html)]. An
  allowlist and an exclude-list gave byte-identical output over 48 combinations; they differ when
  a file is added later. Under the allowlist a new file that needs a variable leaks `{{...}}` and
  the checker fails; under an exclude-list a new Rust file containing `format!("{{x}} {}")`
  silently compiles as `format!(" {}")` [verified]. `crates/*` must be listed because 0.23.7
  cannot copy a templated directory name outside `include` ("Access is denied") [verified].
  `LICENSE-MIT` was added beyond the spec's list so its copyright line gets the year and the
  author, falling back to the licence's own placeholder; `LICENSE-APACHE` stays verbatim.
- **Alternatives:** `exclude` plus `{% raw %}` everywhere, rejected for its silent failure;
  rendering every file.
- **Implemented in:** `template/cargo-generate.toml` (`include`); the `{% raw %}` blocks in
  `template/justfile.liquid` and `template/.github/workflows/ci.yml.liquid`;
  `template/LICENSE-MIT`.
- **Enforced by:** `scripts/check_project.py` on every matrix row: hygiene (no `{%` or
  `{{ variable }}` left, LF only, no trailing whitespace, which is the usual sign of a variable that
  rendered empty, no blank-line runs or missing final newline in rendered files), provenance
  (every file outside `include` byte-identical to its source), syntax (strict JSON and TOML), and
  ci.yml's `${{ }}` expressions intact.
- **Revisit when:** A verbatim payload file needs a variable: add it to `include`, with raw blocks
  where it has braces.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CG-09 Liquid suffix on tool-discovered files
- **Decision:** Every payload file that a tool finds by name carries a `.liquid` suffix, rendered
  or not: `AGENTS.md`, `CLAUDE.md`, both `SKILL.md` files, `settings.json`, both `Cargo.toml`
  files, `Cargo.lock`, `rust-toolchain.toml` and `justfile`. The maintainer settings also keep
  `template/` and `preview/` instruction files out with `claudeMdExcludes`.
- **Default / option:** Not an option.
- **Why:** cargo-generate strips the suffix whether or not the file is in `include` [verified].
  Without it, Claude Code would load the payload's CLAUDE.md, AGENTS.md and skills on demand once
  someone reads a file under `template/` [documented:
  [memory](https://code.claude.com/docs/en/memory), [skills](https://code.claude.com/docs/en/skills)],
  so the payload's `verify` could be offered for template work; rustup would switch toolchain
  inside `template/`, and `just` would find the payload's justfile. Skills have no path-based
  exclusion, so the suffix is their only guard; `claudeMdExcludes` is a second layer for the
  instruction files.
- **Alternatives:** `claudeMdExcludes` alone, which covers neither skills nor rustup nor just;
  renaming files in `post.rhai`, more hook code for the same effect.
- **Implemented in:** The payload file names under `template/`; `.claude/settings.json`
  (`claudeMdExcludes` for `**/template/` and, beyond the spec, `**/preview/*/` CLAUDE.md and
  AGENTS.md, since previews are real projects); `AGENTS.md` and `CLAUDE.md` at the root.
- **Enforced by:** `scripts/check_project.py` fails when a `.liquid` file reaches a generated
  project and compares suffixed verbatim files byte for byte. Giving a new tool-discovered file
  the suffix is instruction only (root AGENTS.md).
- **Revisit when:** Claude Code adds a path exclusion for skills, or another tool starts
  discovering payload files by name.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CG-10 One source tree for both layouts
- **Decision:** The payload has one source tree. For `layout = workspace`, `post.rhai` moves `src`,
  `tests`, `benches`, `examples` and `build.rs`, whichever exist, into `crates/<name>/`. The member
  manifest ships in the template, so its folder exists before the move; `layout = single` ignores
  `crates/`.
- **Default / option:** Not an option; it implements `layout` (D-MO-06).
- **Why:** `file::rename` does not create parent directories [verified]. With benches, examples and
  a build script added to a copy of the payload, the moved workspace passed
  `cargo clippy --all-targets` and `cargo build --all-targets` [verified]. One tree means one copy
  of every source file, and `include` patterns match before the move, so `/src/lib.rs` covers both
  layouts.
- **Alternatives:** Two source trees with duplicated files; `sub_templates` per layout, which
  cannot share files ([cargo-generate#1054](https://github.com/cargo-generate/cargo-generate/issues/1054));
  separate repositories, as Leptos has.
- **Implemented in:** `template/post.rhai`, step 1;
  `template/crates/{{project-name}}/Cargo.toml.liquid`; `template/cargo-generate.toml`
  (`[conditional.'layout == "single"'] ignore = ["crates"]`).
- **Enforced by:** `scripts/check_project.py` (provenance maps every file through the same move,
  `MOVED_TO_MEMBER`; the files section checks `crates/` and `src/` per layout); the workspace build
  rows run `just verify`.
- **Revisit when:** The payload adds another top-level target directory.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CG-11 Rendered lockfile
- **Decision:** app and lib ship a Liquid-rendered `Cargo.lock` (format version 4, one package);
  bevy drops it with `[conditional.'kind == "bevy"'] ignore = ["Cargo.lock"]` and gets its lock
  from the first cargo command.
- **Default / option:** Not an option; it follows `kind`.
- **Why:** For a package with no dependencies the rendered lock is byte-identical to
  `cargo generate-lockfile` in both layouts, so a new project has an exact lock to commit with no
  extra step [verified]. Running `cargo generate-lockfile` from `post.rhai` would need
  `--allow-commands`, which `--silent` users must pass and interactive users are asked about. Bevy
  has dependencies, so its lock cannot be written before resolution; D-TL-15 covers how CI-only
  `--locked` handles both cases.
- **Alternatives:** A `just setup` step that writes the lock, easily forgotten; `system::command`
  in `post.rhai`; no lock for any kind.
- **Implemented in:** `template/Cargo.lock.liquid` (removed in v0.2.0) and
  `template/cargo-generate.toml`.
- **Enforced by:** Until v0.2.0, `scripts/check_project.py` (lock format 4 with exactly the project's package;
  absent for bevy); every build row compares the lock before and after `just verify` byte for
  byte; lock rows `l01`, `l02` and resolve row `r01` (D-TL-15).
- **Revisit when:** A kind becomes dependency-free again, so a rendered lock is exact for it.
- **Status:** superseded by D-TL-38, template v0.2.0, 2026-11-02: every kind gained the error
  crates, so no rendered lock is exact and none ships; the first cargo command writes it
  (D-TL-15).

## D-CG-12 Comma-safe settings JSON
- **Decision:** In `template/.claude/settings.json.liquid` every conditional entry comes before an
  always-present one and ends with its own comma. The optional `"hooks"` key, which holds at most
  one Stop handler, is such an entry and precedes the always-present `"worktree"` key. Decision
  IDs sit in Liquid comment blocks, which render to nothing.
- **Default / option:** Not an option.
- **Why:** Claude Code settings are strict JSON, and one combination with a trailing comma breaks
  the file for that project. The spec asked for the leading-separator `sep` pattern inside the
  hooks object; with a single optional hook the trailing-comma form is simpler and equally safe,
  so the implementation uses it, and a Liquid comment plus `docs/maintaining.md` say to switch to
  `sep` when a second optional hook appears. Windows PowerShell 5.1's `ConvertFrom-Json` rejects
  comments and trailing commas [verified], while PowerShell 6 and later accept JSON with comments
  [documented: [ConvertFrom-Json](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/convertfrom-json?view=powershell-7.5)],
  so Python's `json` is the authority and PowerShell 5.1 a second opinion.
- **Alternatives:** The `sep` pattern everywhere (more Liquid for no gain today); building the JSON
  in a hook; checking with PowerShell 7, which is lenient.
- **Implemented in:** `template/.claude/settings.json.liquid`; `docs/maintaining.md`, "Adding or
  changing an option".
- **Enforced by:** `scripts/check_project.py` parses every rendered settings.json with Python's
  `json`; `test-matrix.sh` passes them all through Windows PowerShell 5.1 `ConvertFrom-Json` where
  available; `scripts/check_schema.py` validates them against the published schema (always in
  template CI, locally with `MATRIX_SCHEMA`); the `s` rows render all nine `commit_policy` x
  `stop_hook` variants.
- **Revisit when:** A second optional hook or another optional key is added.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CG-13 Generated code is clean for any valid crate name
- **Decision:** In generated Rust the crate name appears only in `use` lines and inside backticks
  in docs. Long attributes are pre-wrapped, and in Bevy files the `use bevy::prelude::*;` line and
  the line that imports the crate are separated by a blank line. `pre.rhai` rejects, before
  anything is rendered, a name that is not a valid crate name: one that `--force` would keep in a
  form other than cargo-generate's `crate_name` (which the `use` lines import), an empty one, one
  with characters other than ASCII letters, digits, `-` and `_`, one starting with a digit, a Rust
  keyword of editions 2015 to 2024 (`gen` included, weak keywords such as `union` not), the crates
  every build links (`test`, `std`, `core`, `alloc`, `proc_macro`), Cargo's build-directory names
  (`build`, `deps`, `examples`, `incremental`) and Windows device names (`con`, `nul`, `com1` and
  so on). A rejected generation leaves its empty destination folder behind, as cargo-generate does
  for every abort.
- **Default / option:** Not an option.
- **Why:** The matrix found real defects in the prototype [verified]: a `#![expect(...)]` line past
  100 columns failed `cargo fmt --check`, and a snake_case name in the crate doc tripped
  `clippy::doc_markdown`. rustfmt never re-wraps a single-path `use`, so `use <name>::greeting;` is
  clean for any length; the doctest therefore imports the function instead of calling it by a
  crate-qualified path. The blank line stops rustfmt from reordering the two imports when the
  crate name sorts before `bevy`. Deviation from the design: the design claimed "clean for any
  name" and rejected restricting names, but names that are not valid crate names generated
  without error and then failed every cargo command: `1project` and `2048-game` (a leading digit),
  `match`, `async` or `gen` (keywords), `self`, `crate`, `super`, `test`, `std`, a non-ASCII name,
  `build` and `deps` for a kind with a binary, and with `--force` any name that differs from its
  own snake_case, such as `MyApp`, because the `use` lines import cargo-generate's `crate_name`
  [verified, cargo-generate 0.23.7 and Cargo 1.96; `crate_name` in
  [crate_name.rs](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/template_variables/crate_name.rs)].
  The check mirrors `cargo new`, which refuses most of these names; `core`, `alloc` and
  `proc_macro` build in this template and draw only a warning from `cargo new`, but are rejected
  as names that shadow a standard crate.
- **Alternatives:** Accepting a reformat on first `just fmt`; restricting names beyond what Cargo
  and the generated `use` lines need (no reason found).
- **Implemented in:** `template/src/lib.rs.liquid`, `template/src/main.rs.liquid`,
  `template/tests/it/main.rs.liquid`; step 0 of `template/pre.rhai`.
- **Enforced by:** Build rows with a 56-character name (`e03-...`) and a snake_case name
  (`e04_snake_name`) in `scripts/matrix_rows.py`, each running `just verify` (format check and
  Clippy); every other build row does the same with ordinary names. Abort rows `match`,
  `2048-game`, `MyApp` (with `--force`) and `build` (kind `lib`) must fail with pre.rhai's message.
- **Revisit when:** Generated code gains another use of the name, or Rust reserves new keywords.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: invalid crate names are rejected.

## D-CG-14 Git
- **Decision:** cargo-generate creates the git repository but makes no commit, except that it
  creates none with `--init` or `--vcs none`, inside another git repository (it reuses that one),
  or when the project joins a Cargo workspace. The generated README gives the first-commit
  commands: `just verify`, `git add -A`, then
  `git commit -m "Initial commit from rust-template v<version>"`; with `--init` (the built-in
  `is_init`) it adds `git init` first, and otherwise it names the exceptions and
  `git rev-parse --show-toplevel`. When the repository has no commits yet, AGENTS.md and
  workflow.md step 2 tell the agent to stop and ask the user for the first commit before it
  branches, edits or commits. The agent files never name the default branch; only
  `.claude/settings.json` does, for `branch_model = trunk`, with exact allow rules for both
  `git switch main` and `git switch master` (D-WF-12), so switching back to a default branch with
  any other name prompts.
- **Default / option:** Not an option.
- **Why:** cargo-generate's git step only initialises the repository and sets its first branch
  [documented in source: [git/mod.rs](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/git/mod.rs);
  verified: no commit, empty index]. It initialises only when `!vcs.is_none() && (!init ||
  force_git_init())`, and sets `should_initialize_git = with_force` when the project was added to
  a workspace ([lib.rs](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/lib.rs));
  `init` calls `Repository::discover` and returns an enclosing repository unless
  `--force-git-init` is given, while still printing "Initializing a fresh Git repository"
  [verified 2026-10-03 with cargo-generate 0.23.7 for `--init` and for a project inside another
  repository; the workspace case is documented in source]. On an unborn branch, `git switch -c` silently
  replaces the default branch, and there is no base commit to diff or review against [verified,
  Git 2.52], hence the step-2 stop. The branch is the template's branch where cargo-generate can
  find one: the cloned branch with `--git` (as the favorite's `git =` does) and with `--path`
  pointing at a git checkout's root, `main` for this repository today. `--path
  <checkout>/template` is not a checkout root, so git's `init.defaultBranch` applies, which is
  `master` when it is unset and on this machine [verified 2026-10-03 with cargo-generate 0.23.7;
  `try_get_branch_from_path` in [git/utils.rs](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/git/utils.rs)].
  Either way the agent files say "the default branch". A commit from a hook would need
  `--allow-commands`. Until v0.2.0 a second `git add --chmod=+x` kept the opt-in git hook
  executable, Git for Windows recording mode 100644; the hook is gone (D-TL-30). Deviation from
  the design: the design said cargo-generate always created the repository and gave the agent
  no instruction for the state before the first commit.
- **Alternatives:** A commit from `post.rhai` through `system::command`; naming `main` in the agent
  files, wrong wherever `master` is the default.
- **Implemented in:** `template/README.md.liquid` (First commit, with the `is_init` branch; for
  bevy, "run `just verify` before you add the files" so the first Cargo.lock is committed);
  `template/AGENTS.md.liquid` step 2; `template/docs/dev/workflow.md.liquid` §2 step 2; both name
  the default branch only as "the default branch".
- **Enforced by:** `scripts/check_project.py`'s step-4 and step-10 texts never require a branch
  name, and every row's AGENTS.md must carry the step-2 stop (`FIRST_COMMIT_RULE`). The commands
  themselves are instruction only.
- **Revisit when:** The developer sets `init.defaultBranch main` (README, Personal setup), or
  cargo-generate starts committing or changes its `--init` or discover behaviour.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the exceptions to "creates the repository" and the step-2 stop before the first commit;
  revised 2026-10-05: `trunk`'s switch rules name `main` and `master` in the settings; revised
  2026-11-02 (v0.2.0): no `--chmod` step, the hook being gone.

## D-CG-15 Personal defaults in a favorite
- **Decision:** The developer's own preferences (for example `module_style = "mod_rs"`) go in
  `~/.cargo/cargo-generate.toml` under `[favorites.rust.values]`, scoped to this template, not in
  global `[values]` and not in the template's defaults.
- **Default / option:** Not an option.
- **Why:** cargo-generate applies values in a fixed order, later winning: template default, user
  `[values]`, the favorite's values, the file named by `CARGO_GENERATE_TEMPLATE_VALUES_FILE`,
  `CARGO_GENERATE_VALUE_<NAME>`, `--values-file`, `--define` [verified, each level, and on every
  matrix run by row `v01`]; any supplied value suppresses its prompt [verified, cargo-generate
  0.23.7: the favorite below generated with stdin not a terminal, and the same favorite without
  `values` stopped at the module prompt; documented in source: `prompt_and_check_variable` in
  [interactive.rs](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/interactive.rs)
  returns a supplied value without prompting]. A favorite's `values` table is documented under
  [default values for placeholders](https://cargo-generate.github.io/cargo-generate/templates/template_defined_placeholders.html#default-values-for-placeholders);
  its `path` and `git` keys appear in source (`FavoriteConfig` in
  [app_config.rs](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/app_config.rs)),
  and the [favorites](https://cargo-generate.github.io/cargo-generate/favorites.html) page covers
  favorites and the config file. Global `[values]` would reach every template that uses the same
  placeholder name. Advanced values in a favorite apply while `customize` stays false, because
  `pre.rhai` fills only unset or `"preset"` values: in the integration run a favorite with
  `module_style = mod_rs` and `commit_policy = per-feature` suppressed the module prompt and put
  `git commit` in the allow list [verified, 2026-10-03].
- **Alternatives:** The developer's taste as the template default (wrong for a shared template,
  and each default has its own reasons); global `[values]`.
- **Implemented in:** The guarded fill in `template/pre.rhai` (D-CG-06); the favorite snippet in
  the README's quick start (`git =`, D-CG-02); `docs/maintaining.md`, release checklist step 8.
  The developer's `~/.cargo/cargo-generate.toml` does not exist yet.
- **Enforced by:** cargo-generate's precedence, checked on every matrix run by row `v01`, which
  supplies values through user `[values]`, a favorite, the values-file variable,
  `CARGO_GENERATE_VALUE_*`, `--values-file` and `--define` at once and expects each to beat the
  one before (and `CARGO_GENERATE_TEMPLATE_VALUES`, the name in cargo-generate's book, to do
  nothing). Every other row runs with an empty `--config` and those variables unset, so a
  developer's own `~/.cargo/cargo-generate.toml` cannot change it. The `w` rows pass advanced
  values while `customize = false`, the same path a favorite's values take.
- **Revisit when:** cargo-generate changes how favorites supply values.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CG-16 Template test matrix
- **Decision:** `test-matrix.sh` (bash) and stdlib Python 3.11+ scripts generate every row of
  `scripts/matrix_rows.py` into a temporary directory outside the repository and check it. Rows:
  the prompted product with `customize = false` (12), a greedy pairwise array over all eleven
  options (18), `commit_policy` x `stop_hook` (6, render only), edge cases (7), every value source
  at once (1), lockfile (2), Bevy resolve (1) and abort (13: bad and dropped option values,
  toolchains and rust-versions below the floor, and invalid crate names), 60 in all. The `w` rows and four edge
  rows are also regenerated from their ADR 0001 `[values]` block, which must give the same tree.
  Every generation runs with an empty `--config` and the caller's `CARGO_GENERATE_*` value
  variables unset. `just matrix` renders and runs the static checks; `just matrix-full` also
  builds.
- **Default / option:** Not an option.
- **Why:** Building every combination is out of reach (D-CG-04), and the interactions that matter
  are between two options or within one file. In the full tier each build row runs the generated
  project's own `just verify`, so the gate tested is the gate shipped (the spec listed the recipes
  separately); reports `cargo deny check advisories` without failing on it, since advisories change
  without commits (D-TL-18); checks a lock exists after the build; runs negative probes (a module
  in the other style must fail naming the lint, dead code must fail `just lint`, a broken
  intra-doc link must fail `just doc`, a misspelled lint name must fail `just lint`, and a red test
  with a warning stub must still run under `just test-one`); and smoke-tests the fmt Stop hook
  exactly as settings.json states it. Abort rows
  look for a phrase of the error message after the log's `Error` line,
  and the lock rows for Cargo's own "--locked was passed to prevent this": the value and the flag
  alone are echoed into every log, so the first version of both checks could not fail. A check
  is trusted only after it has been seen failing: 27 defects injected into a passing project were
  all caught, and in the pre-release review each new check failed on a broken copy of the template
  [verified]. On the maintainer's machine the render tier takes about a minute and the full tier
  several minutes [measured, 2026-10-03].
- **Alternatives:** An xtask matrix (D-CG-01); cargo-generate's `--test`, which expands the
  template into a folder inside itself and failed under `--silent` [verified]; the full product of
  options.
- **Implemented in:** `test-matrix.sh` (local defaults `MATRIX_TOOLCHAIN=stable`,
  `RUSTUP_AUTO_INSTALL=0`, `MATRIX_OFFLINE=1`; `--no-workspace`; `RUSTUP_TOOLCHAIN`, `CI` and the
  `CARGO_GENERATE_*` value variables unset, and an empty `--config`; fixed `CARGO_NAME` and
  `CARGO_EMAIL`; one short shared `CARGO_TARGET_DIR` for the Windows path limit; Bevy rows only
  render unless `MATRIX_BEVY_BUILD=1`; `replay_row`, `gen_sources`); `scripts/matrix_rows.py`;
  `scripts/check_project.py`; `scripts/check_schema.py` (schema validation batched once per run,
  because loading jsonschema per row doubled the render time); the root `justfile` (`matrix`,
  `matrix-full`); `docs/maintaining.md`, "The test matrix".
- **Enforced by:** The maintainer `verify` skill runs the matrix before each commit (D-CG-20);
  template CI runs it on every push (D-CG-17).
- **Revisit when:** An option is added (its values go into `matrix_rows.py`); a Bevy build becomes
  cheap enough to run on every push.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: abort and lock checks that can fail, the value-source and replay rows, isolation from the
  caller's cargo-generate settings, and the new probes and hook cases; revised 2026-11-02
  (v0.2.0): no pre-commit hook smoke test, and only the fmt Stop hook is smoke-tested, since the
  `check` value went with D-CC-08's revision; `x07` to `x09` abort on the dropped values; 60 rows.

## D-CG-17 Template CI
- **Decision:** `.github/workflows/template-ci.yml` runs on every push, on pull requests, weekly and
  on request. Job `decisions` runs `scripts/check_decisions.py`. Job `matrix` covers {ubuntu,
  windows} x {cargo-generate 0.23.7, latest}: the floor renders, the latest runs the full tier, and
  the weekly run is full on all four. Job `bevy` (weekly and on request) compiles one Bevy row on
  Ubuntu with Bevy's system libraries. Rows build with their real toolchain pin, cargo-deny goes
  online, and every rendered settings.json is validated against the schema fetched from
  SchemaStore. The concurrency group includes the event, so a push to the default branch does not
  cancel the weekly or requested run.
- **Default / option:** Not an option.
- **Why:** The cargo-generate version only changes rendering, so rendering at the floor and
  building at the latest covers both for about half the cost of four full jobs [judgement]; the
  weekly run catches toolchain, tool and runner drift that arrives without a commit. A scheduled
  run uses the default branch's ref [documented:
  [events that trigger workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)],
  so with a ref-only group a push during the weekly run cancelled it, and with it the full floor
  rows and the `bevy` job, which run nowhere else. The official
  cargo-generate-action is Docker-based, Linux only, and pins cargo-generate 0.20.0 [documented:
  [cargo-generate-action](https://github.com/cargo-generate/cargo-generate-action), Dockerfile read
  2026-10-03], so tools come from `taiki-e/install-action`, cargo-generate through its
  cargo-binstall fallback because it has no manifest [documented:
  [TOOLS.md](https://github.com/taiki-e/install-action/blob/main/TOOLS.md)]. Actions are pinned to
  commit SHAs with a version comment, checkout keeps no credentials, and the workflow has only
  `contents: read` and no secrets (D-TL-24).
- **Alternatives:** cargo-generate-action; the full tier on all four jobs for every push; Linux
  only.
- **Implemented in:** `.github/workflows/template-ci.yml` (`TOOLS` equal to the payload ci.yml's
  pins: just 1.58.0, cargo-nextest 0.9.137, cargo-deny 0.19.8; jsonschema 4.26.0; Python 3.14);
  `docs/maintaining.md`, "Template CI" and release checklist steps 4 to 6.
- **Enforced by:** GitHub Actions. The push of v0.1.0 (2026-10-06) ran every job green; the
  weekly runs since 2026-10-12 fail in the `latest` matrix jobs and the Bevy job (the README's
  Known limitations say how).
- **Revisit when:** The first push (read the first run); cargo-generate gains an install-action
  manifest.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the event is part of the concurrency group; revised 2026-11-02 (v0.2.0): what the
  first runs showed.

## D-CG-18 Template versioning
- **Decision:** Releases are semver tags `vX.Y.Z` with a Keep a Changelog `CHANGELOG.md`.
  `pre.rhai` holds `const TEMPLATE_VERSION`, bumped by the release checklist, and sets
  `template_version` unconditionally. Each generated project records the version and every option
  value in ADR 0001, including a `[values]` TOML block, and its README names the version.
- **Default / option:** Not an option; `template_version` is derived.
- **Why:** The update path (D-CG-19) needs to know which template made a project and with which
  values. The version is set unconditionally, unlike every other value, because it describes the
  template doing the rendering: replaying an older project's values must not stamp its old number
  on a newer render. This deviates from the spec, which let any value source override the derived
  values. The `[values]` block holds the 13 placeholder values and leaves the derived ones out, so
  a newer template derives them again. CHANGELOG.md defines the levels for a template: major when
  a generated project would need a manual change to keep building or keep its options' meaning,
  minor for a new option, file or rule, patch for a fix [documented:
  [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/),
  [SemVer 2.0.0](https://semver.org/spec/v2.0.0.html)].
- **Alternatives:** Commit hashes only, which carry no meaning; a version field in the project's
  Cargo.toml metadata.
- **Implemented in:** `template/pre.rhai` (`TEMPLATE_VERSION = "0.1.0"`); `CHANGELOG.md`
  (`[Unreleased]`, to be tagged v0.1.0); `template/docs/decisions/0001-template-baseline.md.liquid`;
  `template/README.md.liquid` (Conventions and the first-commit message); `docs/maintaining.md`,
  release checklist step 9.
- **Enforced by:** `scripts/check_project.py`'s baseline section (exactly one `[values]` block,
  valid TOML, equal to the resolved options); on every matrix run, the `w` rows and the edge rows
  `e01`, `e02`, `e06` and `e07` are regenerated from their block with `--values-file`, and the tree
  must equal the original apart from the ADR's Date line (`replay_row` in test-matrix.sh; it
  failed when a rendered file was made to depend on `--lib` itself). The bump is instruction only
  (release checklist).
- **Revisit when:** The first release is tagged, or a project needs the exact template commit.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CG-19 Manual update path
- **Decision:** Updating a project to a newer template is manual: save ADR 0001's `[values]` block
  as `values.toml`, run `cargo generate rust --name <name> --values-file values.toml --destination
  <temp dir>` (or `--path <checkout>/template`), diff that tree against the project and merge by
  hand. Options the newer template added are prompted for.
- **Default / option:** Not an option.
- **Why:** cargo-generate is one-shot: version 0.23.7 has no command that re-applies a template to
  an existing project [verified, `cargo generate --help`]. jonhoo's rust-ci-conf is updated by
  `git merge --allow-unrelated-histories` [documented:
  [DOCS.md](https://github.com/jonhoo/rust-ci-conf/blob/main/.github/DOCS.md)], which suits a
  CI-only repository but not a whole project whose owner edits every file. A thin payload keeps
  the diff small. The command leaves out `--silent` so new options are asked for.
- **Alternatives:** Merge-based distribution; an update hook or script, more machinery than a rare
  update needs.
- **Implemented in:** `template/docs/decisions/0001-template-baseline.md.liquid` (Consequences,
  with the command); the README's update-path section and its "Adopting the template in an
  existing repository" subsection (generate beside the project, copy the agent files and
  tooling, expect the lint tables to raise hundreds of warnings on old code and land them per
  lint family, record the adaptations in ADR 0001), from Nebula's adoption of 2026-10-03 at
  about 18 kLOC: 210 Clippy warnings and 2 rustdoc, one of them a real bug [own repositories].
- **Enforced by:** Instruction only. `scripts/check_project.py` checks that the `[values]` block
  matches the resolved options, so the regeneration starts from the right values.
- **Revisit when:** cargo-generate gains an update or re-apply feature.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): the adoption
  recipe.

## D-CG-20 Maintainer tooling
- **Decision:** The repository root has its own agent setup for maintaining the template:
  `AGENTS.md`, `CLAUDE.md` importing it, a maintainer `verify` skill, a justfile that calls Git for
  Windows' bash explicitly, and `.claude/settings.json` with `claudeMdExcludes` and permissions for
  the matrix mirrored for PowerShell.
- **Default / option:** Not an option.
- **Why:** Claude Code's commit instructions run a model-invocable `verify` skill before each
  commit (D-CC-05), so a root `verify` that runs `just check-decisions` and the matrix makes the
  template's own gate run at that moment; the payload's suffixed skills stay inert (D-CG-09). The
  skill runs `just matrix-full` when `template/`, `scripts/` or `test-matrix.sh` changed (the spec
  named `template/` only, but the matrix tooling changes what the full tier checks) and asks first
  when a game or timed GPU job may be running. On Windows, `bash` on PowerShell's PATH is the WSL
  launcher, so the justfile names `C:/Program Files/Git/bin/bash.exe` under `[windows]` and `bash`
  under `[unix]`; two plain `set shell` lines are an error [verified, just 1.58.0]. The settings
  allow the matrix, the scripts and `git add`; ask before commits, pushes, tool installs and edits
  to the gate (`test-matrix.sh`, `scripts/`, workflows, the justfile); and have no deny rules,
  because a Bash deny rule without a PowerShell twin turns the PowerShell tool off (D-CC-03).
- **Alternatives:** No maintainer agent files, which leaves agents without the template's rules; a
  maintainer skill with `allowed-tools` (rejected as in D-CC-05).
- **Implemented in:** `AGENTS.md`, `CLAUDE.md`, `.claude/settings.json`,
  `.claude/skills/verify/SKILL.md`, `justfile` (`matrix`, `matrix-full`, `preview`,
  `check-decisions`), `.gitignore`, `docs/maintaining.md`.
- **Enforced by:** Claude Code's permission rules and its verify-before-commit instruction; the
  rest is instruction only.
- **Revisit when:** Claude Code changes how nested skills load or how the verify step is chosen.
- **Status:** accepted, template v0.1.0, 2026-10-03.
