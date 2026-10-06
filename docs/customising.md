# Customising a generated project

<!-- D-DL-01: the README's "Customising" section links here. Every edit below is a documented
post-generation edit: spec section 3.5 of the design, D-TL-26 (CI extras), D-TL-27 (profiles),
D-MO-13 (single to workspace), D-WF-06 (feature sets), D-CC-07 and D-CC-11 (Claude Code extras),
D-TL-35 (tidy test), D-TL-11 (nightly import grouping), D-TL-16 (cargo test), D-TL-25 (Renovate)
and D-TL-33 (default-members). Embedded and no_std edits are in embedded.md (D-TL-34). -->

The template keeps a small default and documents everything else as an edit you make after
generating. This file lists those edits. Each entry says when you would want it, gives the exact
snippet or steps, lists what else must change so that the project stays consistent, and names
the decision it belongs to.

Contents:
1. [Before you edit](#before-you-edit)
2. [Profiles](#profiles)
3. [Lints and formatting](#lints-and-formatting)
4. [Feature sets](#feature-sets)
5. [Dependencies](#dependencies)
6. [Tests](#tests)
7. [CI extras](#ci-extras)
8. [Releases](#releases)
9. [Structure](#structure)
10. [Claude Code extras](#claude-code-extras)
11. [Platforms](#platforms)
12. [How the snippets were checked](#how-the-snippets-were-checked)

## Before you edit

A generated project keeps four things in agreement, and most edits touch more than one:

| Surface | Files | What it does |
|---|---|---|
| Local gate | `justfile` (`just verify`), Cargo.toml `[lints]`, clippy.toml, rustfmt.toml, deny.toml, rust-toolchain.toml | The definition of done (D-WF-05) |
| CI | `.github/workflows/ci.yml`, `.github/dependabot.yml` | Runs `just verify` with the same tools, pinned (D-TL-24) |
| Agent instructions | AGENTS.md, CLAUDE.md, docs/dev/, the `verify` and `feature` skills | What agents run and how they work (D-AG-01) |
| Permissions | `.claude/settings.json` | Which commands Claude Code may run without asking (D-CC-02) |

Rules for every entry:
- The edits change gate configuration. Claude Code's file tools ask before editing the justfile,
  clippy.toml, rustfmt.toml, deny.toml, rust-toolchain.toml or anything under
  `.github/workflows/`: those are ask rules, which prompt even in auto mode. `.claude/` is only a
  protected path: Manual mode prompts for each write there, but in auto mode, the default start,
  the classifier may approve it without asking. Cargo.toml has no rule at all. Make these edits
  yourself, or switch to Manual mode first (D-CC-02).
- A lasting change gets an ADR in `docs/decisions/` (the next number after 0001) that supersedes
  the part of ADR 0001 it changes, and ADR 0001's Status line names it (D-DL-05, D-WF-04).
- Every Bash permission rule has a PowerShell twin on the same line (D-CC-03). An entry that adds
  `Bash(just x *)` also adds `PowerShell(just x *)`.
- A config line that carries a decision gets the decision's ID in a comment (`# D-XX-NN`), as the
  generated files do. Snippets below already carry them.
- Run `just verify` after the edit. Tool versions in ci.yml stay equal to the versions installed
  locally (`just doctor`) and to the `cargo install` line in README.md's Getting started;
  Dependabot does not bump them (D-TL-24, D-TL-29).

The checked state of each snippet is given in its entry and summarised in the
[last section](#how-the-snippets-were-checked). "Verified" means applied to a freshly generated
project, after which `just verify` (or the named recipe) passed.

## Profiles

D-TL-27. App and lib projects use Cargo's default profiles; Bevy projects already carry the
profiles of D-TL-28. Each change trades build time for run time or debuggability, so measure
before and after. Profiles are read from the root manifest only: in the workspace layout they go
in the root `Cargo.toml`, never in `crates/<name>/Cargo.toml`. TOML allows each table once, so
merge snippets that share a table (`[profile.dev]`, `[profile.release]`), and in a Bevy project
edit its existing tables instead of adding second ones.

Verified together on an app (single layout): `just verify`, `cargo build --release` and
`cargo build --profile profiling` passed, and both binaries ran.

### Optimised dependencies in dev builds

When: debug builds run too slowly (simulations, games, heavy numeric code), while your own crate
should still rebuild quickly.

```toml
# D-TL-27: dependencies are optimised once; the project's own code stays quick to rebuild.
[profile.dev]
opt-level = 1

[profile.dev.package."*"]
opt-level = 3
```

Nothing else changes. The first build after the edit recompiles every dependency.

### Line-table debug information

When: builds or `target/` are large and you only need file and line numbers in backtraces.

```toml
[profile.dev]
# D-TL-27: line numbers in backtraces and profilers, without variable or type information.
debug = "line-tables-only"
```

A debugger then shows no local variables; remove the line for a debugging session.

### Release builds with LTO and one codegen unit

When: release binaries should be as fast or small as possible and slower release builds are
acceptable.

```toml
# D-TL-27: slower release builds for a faster, smaller binary. Measure before and after.
[profile.release]
lto = "fat"
codegen-units = 1
```

`lto = "thin"` builds faster for most of the gain; Bevy's profile uses it (D-TL-28).

### `panic = "abort"` (applications only)

When: an application never catches panics and a smaller binary matters. Never in a library:
the choice belongs to the final binary.

```toml
[profile.release]
# D-TL-27: applications only. No unwinding: a panic ends the process at once, Drop does not run
# and catch_unwind cannot catch it. Tests and benchmarks ignore this setting.
panic = "abort"
```

### A profiling profile

When: you profile release code and need symbols and line numbers.

```toml
# D-TL-27: `cargo build --profile profiling` builds release code that profilers can map to lines.
[profile.profiling]
inherits = "release"
debug = "line-tables-only"
```

Binaries land in `target/profiling/`. Do not call the profile `debug`: Cargo 1.99 added a
built-in `debug` profile, and older Cargo rejects the name as reserved (dated fact, Cargo 1.99
changelog).

## Lints and formatting

### Nightly import grouping

D-TL-11. When: you want imports grouped (std, external crates, `crate::`) and merged per module
by rustfmt, as docs/dev/rust-conventions.md describes, instead of by hand. These rustfmt options
exist only on nightly, so formatting moves to a dated nightly while building, linting and testing
stay on the pinned toolchain.

1. rustfmt.toml:

   ```toml
   # D-TL-11: the style edition, plus nightly-only import formatting. `just fmt` runs the dated
   # nightly named in the justfile; a stable rustfmt warns about the two import options and skips
   # them. Line endings are .gitattributes' job.
   style_edition = "2024"
   group_imports = "StdExternalCrate"
   imports_granularity = "Module"
   ```

2. justfile: add the variable after `test_features`, change `fmt`, `fmt-check` and `setup`, add
   `setup-fmt`, and add a line to `doctor`. Pick a dated nightly that ships rustfmt.

   ```just
   # D-TL-11: rustfmt.toml has nightly-only import options, so formatting runs on this dated nightly.
   # Builds, lints and tests stay on rust-toolchain.toml. Dependabot does not bump this line.
   fmt_nightly := "nightly-2026-06-10"

   # Format all code
   fmt:
       cargo +{{fmt_nightly}} fmt --all

   # Fail if any file is not formatted
   fmt-check:
       cargo +{{fmt_nightly}} fmt --all --check

   # D-TL-01, D-TL-29: rustup reads the channel and components from rust-toolchain.toml.
   # Install the pinned Rust toolchain and the nightly rustfmt
   setup: setup-fmt
       rustup toolchain install

   # D-TL-11
   # Install the dated nightly rustfmt that `just fmt` uses
   setup-fmt:
       rustup toolchain install {{fmt_nightly}} --profile minimal --component rustfmt
   ```

   In `doctor`, add `cargo +{{fmt_nightly}} fmt --version`.
3. ci.yml, `verify` job: before `- run: just verify`, add

   ```yaml
         # D-TL-11: the dated nightly rustfmt that `just fmt-check` runs.
         - run: just setup-fmt
   ```

4. `.githooks/pre-commit`: replace `cargo fmt --all --check` with `just fmt-check`, so the date
   lives only in the justfile.
5. With `stop_hook = fmt`: in `.claude/settings.json`, change the Stop handler to

   ```json
             { "type": "command", "command": "just", "args": ["fmt"], "timeout": 120, "statusMessage": "just fmt" }
   ```

   With `stop_hook = check`: in `.claude/hooks/stop-check.sh`, replace `cargo fmt --all` with
   `just fmt`.
6. AGENTS.md, Commands: add

   ```markdown
   - Format with `just fmt` only: rustfmt.toml has nightly-only options that a plain `cargo fmt` skips.
   ```

7. Editors that format on save: point rust-analyzer's formatter at the nightly. In VS Code's
   settings.json (not tried here):

   ```json
   "rust-analyzer.rustfmt.overrideCommand": ["rustup", "run", "nightly-2026-06-10", "rustfmt", "--edition", "2024"]
   ```

Keep in agreement: `fmt_nightly` is the only copy of the date; bump it by hand with the toolchain
pin. Stable rustfmt prints two warnings per run with this file and leaves existing groups alone
(checked), but it does not group new imports, so only `just fmt` produces what `just fmt-check`
accepts. `rustup toolchain install` may also update rustup itself, which is rustup's
auto-self-update default.

Checked: verified on an app. `just verify`, `just doctor` and the pre-commit hook passed with
nightly-2026-06-10; a probe file was regrouped into std, external and crate groups by the nightly
and left ungrouped by stable; the ci.yml and settings.json edits validate against their
SchemaStore schemas.

### `unreachable_pub` off

D-MO-07. When: you prefer plain `pub` on items inside private modules, letting the module tree
bound their visibility, over `pub(crate)`.

Delete this line from `[lints.rust]` (`[workspace.lints.rust]` in a workspace):

```toml
unreachable_pub = "warn"  # D-MO-07: private or pub(crate) unless the item is real API
```

Keep in agreement: docs/dev/rust-conventions.md, Modules, says "(`unreachable_pub` warns)":
delete that clause. AGENTS.md's visibility line ("private or `pub(crate)` by default") still
describes the intent: reword it to the plain-`pub` style. To enforce that style, Clippy's
`redundant_pub_crate` (a nursery lint) flags `pub(crate)` inside private modules; D-MO-12 keeps it
off only because it contradicts `unreachable_pub`, so it can be turned on once that lint is off
(not run here).

Checked: verified on an app (`just verify` passed with the line removed).

### `expect_used` on

D-TL-07. When: library or long-running code where a panic is never acceptable, so every
`expect` outside tests should become an error return.

In `[lints.clippy]`, replace the two comment lines above `dbg_macro` with:

```toml
# D-TL-05, D-TL-07: restriction lints, each tied to a known failure.
# D-TL-07: expect_used on: outside tests, return an error instead of calling expect.
expect_used = "warn"
```

clippy.toml already has `allow-expect-in-tests = true`, so `#[test]` code is unaffected.

Keep in agreement: AGENTS.md, Rust, says "an `expect` message says why failure is impossible";
change it to "no `expect` outside tests: return an error". docs/dev/rust-conventions.md, Errors
and panics, says the same; change it too.

Checked: verified on an app; a negative probe (an `expect` in library code) failed `just lint`
with `clippy::expect_used`.

### A hardened lint set

D-TL-07, D-TL-04. When: code where a panic or a silent wrap-around is a defect: parsers of
untrusted input, protocol and safety code, firmware. Each lint fires on idioms that are fine
elsewhere, so it is noisy on ordinary application code.

For the whole crate or workspace, add to `[lints.clippy]`:

```toml
# D-TL-07: hardened profile, for code where a panic or a silent wrap-around is a defect.
indexing_slicing = "warn"  # v[i] and v[a..b] panic out of range: use get()
arithmetic_side_effects = "warn"  # overflow: use checked_, wrapping_ or saturating_ methods
panic = "warn"  # panic!() outside tests: return an error
as_conversions = "warn"  # `as` truncates or wraps silently: use From or TryFrom
```

and to the root manifest:

```toml
# D-TL-07: integer overflow panics in release builds too, as it does in debug builds.
[profile.release]
overflow-checks = true
```

and to clippy.toml, so tests may index and panic:

```toml
# D-TL-07: the hardened lints' own exemptions for #[test] code.
allow-indexing-slicing-in-tests = true
allow-panic-in-tests = true
```

For one crate of a workspace only, member lint tables are not possible (D-TL-04); put the lints
in that crate's root (`src/lib.rs` or `src/main.rs`) instead, and repeat them in its tests,
examples and benches, which are separate crate roots:

```rust
#![warn(
    clippy::indexing_slicing,
    clippy::arithmetic_side_effects,
    clippy::panic,
    clippy::as_conversions
)]
```

`just lint` turns these warnings into errors. A crate-root `#![deny(...)]` of named lints is the
stricter variant D-TL-04 allows for safety crates; never `#![deny(warnings)]`.

Keep in agreement: AGENTS.md, Rust: add one line naming the hardened crates, for example
"`<crate>` is hardened: no indexing, unchecked arithmetic, `panic!` or `as`; use `get`,
`checked_*` and `TryFrom`."

Checked: verified on an app with the manifest, profile and clippy.toml snippets: `just verify`
passed, including a test that indexes and panics; a negative probe failed `just lint` with
`indexing_slicing`, `arithmetic_side_effects`, `panic` and `as_conversions`. The crate-root form
was not run. All four lints and both clippy.toml keys exist in Clippy 1.85, 1.96 and 1.99
(Clippy's published lint lists).

### Re-enabling the cast lints in one Bevy module

D-TL-06. When: a Bevy project with `lint_profile = strict` has a module where numeric
conversions matter (save formats, networking). The strict Bevy profile allows the four `cast_*`
lints project-wide; turn them back on at the top of that module file:

```rust
#![warn(
    clippy::cast_possible_truncation,
    clippy::cast_possible_wrap,
    clippy::cast_precision_loss,
    clippy::cast_sign_loss
)]
```

Checked: not compiled here (Bevy projects were only rendered); the four lint names exist in
Clippy 1.85, 1.96 and 1.99.

## Feature sets

D-WF-06. When: a feature is mutually exclusive with another (chip or backend selection), needs an
SDK that CI lacks, or is known-broken. Then `--all-features` cannot build, and the justfile's
`lint_features` and `test_features` variables give way to explicit feature sets.

Example: `backend-a` (a default feature) and `backend-b` exclude each other. In the justfile,
replace the two variables and their comment with:

```just
# D-WF-06: explicit feature sets. backend-a (a default feature) and backend-b are mutually
# exclusive, so --all-features cannot build: the default set runs with the two variables below,
# and the backend-b set has its own lines in `lint` and `test`.
lint_features := ""
test_features := ""
backend_b := "--no-default-features --features backend-b"
```

then add the second set's line under the existing one in `lint` and in `test`:

```just
lint:
    cargo clippy --workspace --all-targets {{lint_features}} {{locked}} -- -D warnings
    cargo clippy --workspace --all-targets {{backend_b}} {{locked}} -- -D warnings

test:
    cargo nextest run --workspace {{test_features}} {{locked}}
    cargo nextest run --workspace {{backend_b}} {{locked}}
    cargo test --doc --workspace {{test_features}} {{locked}}
```

In a workspace, name the crate that has the features:
`backend_b := "-p <crate> --no-default-features --features backend-b"`, and drop `--workspace`
from the two new lines. Bevy projects keep `{{cargo_profile}}` and `{{nextest_profile}}` on every
line, as the generated recipes do.

A set that cannot run at all (an SDK CI lacks, a broken backend) gets no line. List it in
AGENTS.md instead, under "Known-broken (not gated)", with the trigger for gating it again:

```markdown
- `--features dlss`: needs the NVIDIA SDK, which CI lacks; gate it again when CI has the SDK.
```

Keep in agreement: CI runs `just verify`, so it follows the justfile. deny.toml keeps
`[graph] all-features = true`: cargo-deny resolves features without compiling, so exclusive
features do not break it (checked). AGENTS.md's "Done means" line names `lint_features` and
`test_features`; it stays true while the variables exist. For many features, cargo-hack checks
every combination ([CI extras](#cargo-hack-feature-combinations)).

Checked: verified on an app (single) and a lib (workspace) with the two features above and a
`compile_error!` guard: `--all-features` failed `just lint`, and `just verify` with explicit sets
passed, including in CI mode (`CI=true`, which adds `--locked`). At a virtual workspace root,
`-p <crate>`, `--workspace --features x` and `--features <crate>/x` all worked with one member;
`-p` is the form that stays correct with several.

## Dependencies

The template ships no dependencies. Each of these is a dependency decision: `cargo add` is an
ask rule in Claude Code (D-CC-02), and docs/dev/rust-conventions.md asks for the user's go-ahead
and a vetting check first. `cargo add` picks the newest version compatible with `rust-version`.

| Crate | When | Command | Also change |
|---|---|---|---|
| thiserror | typed errors in a library (AGENTS.md, Rust) | `cargo add thiserror` | nothing |
| anyhow | errors with context in a binary | `cargo add anyhow` | nothing; `main` returns `anyhow::Result<()>` |
| color-eyre | anyhow's role, with coloured reports and span traces | `cargo add color-eyre` | call `color_eyre::install()?` first in `main`; AGENTS.md, Rust: name color-eyre (`.wrap_err(...)`) where it names anyhow (`.context(...)`) |
| tracing | diagnostics instead of `println!` (rust-conventions.md, Logging) | `cargo add tracing`; in the binary also `cargo add tracing-subscriber` | only the binary installs a subscriber |
| proptest | property tests | `cargo add --dev proptest` | commit `proptest-regressions/` when a case fails (rust-conventions.md) |
| insta | snapshot tests | `cargo add --dev insta --features yaml` | `.gitignore`: add `*.snap.new` and `*.pending-snap`; review with `cargo insta review` (`cargo install --locked cargo-insta`), never bulk-accept (AGENTS.md, Conduct) |
| criterion | benchmarks | `cargo add --dev criterion` | a `[[bench]]` target with `harness = false`, below |

A criterion benchmark, in Cargo.toml and `benches/greeting.rs` (`<crate_name>` is the project
name with hyphens turned into underscores):

```toml
# criterion provides its own main function, so the bench target has no libtest harness.
[[bench]]
name = "greeting"
harness = false
```

```rust
//! Benchmarks for `greeting`; run them with `cargo bench`.

use std::hint::black_box;

use criterion::{Criterion, criterion_group, criterion_main};

use <crate_name>::greeting;

fn bench_greeting(c: &mut Criterion) {
    c.bench_function("greeting", |b| b.iter(|| greeting(black_box("Ferris"))));
}

criterion_group!(benches, bench_greeting);
criterion_main!(benches);
```

`just lint` compiles benches (`--all-targets`). `cargo bench` is deliberately not in the
permission allow list (D-CC-02): benchmarks need a quiet machine, so Claude Code asks first.

In a workspace, declare the version once in the root `[workspace.dependencies]` (for example
`thiserror = "2"`), then run `cargo add -p <crate> thiserror`: with the workspace entry present,
cargo writes `thiserror.workspace = true` into the member (checked). Without the workspace entry,
`cargo add -p` writes a version into the member.

Keep in agreement: deny.toml's licence allow-list. cargo-deny accepted the trees of all the
crates above except insta and tracing-subscriber (not checked), and `just verify` reports any
licence the list lacks. Removing the last dependency with `cargo remove` also deletes the empty
`[dependencies]` table, and in a workspace the empty `[workspace.dependencies]` table (checked);
add them back when needed.

Checked: anyhow, thiserror, tracing, color-eyre, proptest and criterion (with the bench and a
proptest module above) were added offline from the local cache to an app; `just verify` passed,
including cargo-deny. Versions came from the cache (criterion 0.5.1, older than the current
release), so a fresh `cargo add` picks newer ones. insta was not cached and was not built.
tracing-subscriber was not added.

## Tests

### `cargo test` instead of nextest

D-TL-16. When: you do not want cargo-nextest as a tool dependency, or a test relies on running in
one shared process.

1. justfile, `test` and `test-one`:

   ```just
   # D-TL-16: plain cargo test runs unit, integration and doc tests; --no-fail-fast reports every
   # failing test binary instead of stopping at the first.
   # Unit, integration and doc tests
   test:
       cargo test --workspace --no-fail-fast {{test_features}} {{locked}}

   # Run the tests whose name matches FILTER, e.g. `just test-one greeting`
   test-one filter:
       cargo test --workspace {{test_features}} {{locked}} {{filter}}
   ```

   Bevy projects: use `{{cargo_profile}}` in place of `{{nextest_profile}}`, since `cargo test`
   takes Cargo's `--profile`.
2. justfile, `doctor`: delete `cargo nextest --version`.
3. Delete `.config/nextest.toml`.
4. ci.yml: delete the `NEXTEST_PROFILE: ci` line and its comment from `env`, and
   `cargo-nextest@0.9.137,` from the `verify` job's `tool:` list.
5. AGENTS.md, Commands: in the `just verify` line, replace "nextest and doctests" with "cargo test
   (unit, integration and doc tests)"; replace "Narrow first: `cargo nextest run -p <crate>
   <filter>`" with "Narrow first: `cargo test -p <crate> <filter>`".
6. `.claude/skills/verify/SKILL.md`, description: replace "nextest and doctests" with "tests and
   doctests".
7. README.md, Getting started: drop cargo-nextest from the tool list and the `cargo install` line.
8. `.claude/settings.json`: the `cargo nextest` rule pair may stay; it is harmless.

Checked: verified on an app: `just verify`, `just test-one greets` and `CI=true just test`
passed; ci.yml validates against the SchemaStore workflow schema.

### Integration tests in separate binaries

D-TL-17. When: a test needs a process of its own: global state such as a logger or allocator,
`harness = false`, or a custom test runner. Everything else stays in the one `tests/it/` binary,
which links once.

Add `tests/<name>.rs`. Each such file is its own crate root, so:
- for `kind = lib` (`missing_docs` on), it starts with a `//!` line, or `just lint` fails with
  "missing documentation for the crate" (checked);
- crate-root attributes of the library (`#![expect(...)]`) are repeated in it (D-TL-04).

Keep in agreement: docs/dev/rust-conventions.md, Tests, says "Integration tests are one binary";
add the exception, for example "except a test that needs its own process, in `tests/<name>.rs`".

Checked: verified on an app (`just verify` ran the new binary) and on a lib (the missing `//!`
failed `just lint`).

### A tidy test

D-TL-35. When: you want checks that no lint performs: every source file has a `//!` module doc,
no `FIXME` is left for merge, and every workspace member inherits the workspace lints. They run
in `just test`, so CI runs them.

Add `tests/it/tidy.rs` (in a workspace, inside one member, for example
`crates/<name>/tests/it/tidy.rs`; it walks the whole workspace), and `mod tidy;` to
`tests/it/main.rs`:

```rust
//! Repository conventions that no lint checks, run by `just test` like any other test. Each
//! failure names the convention and the fix. Std only, so it adds no dependency.

use std::fs;
use std::path::{Path, PathBuf};

/// The workspace root: the first directory, from this package upwards, that holds `Cargo.lock`.
fn root() -> PathBuf {
    let package = Path::new(env!("CARGO_MANIFEST_DIR"));
    package
        .ancestors()
        .find(|dir| dir.join("Cargo.lock").is_file())
        .unwrap_or(package)
        .to_path_buf()
}

/// Every file under `dir` whose name ends with `suffix`, skipping `target` and hidden folders.
fn files(dir: &Path, suffix: &str) -> Vec<PathBuf> {
    let mut found = Vec::new();
    let Ok(entries) = fs::read_dir(dir) else {
        return found;
    };
    for entry in entries.flatten() {
        let path = entry.path();
        let name = entry.file_name().to_string_lossy().into_owned();
        if path.is_dir() {
            if name != "target" && !name.starts_with('.') {
                found.extend(files(&path, suffix));
            }
        } else if name.ends_with(suffix) {
            found.push(path);
        }
    }
    found
}

/// `path` relative to `root`, with forward slashes, for messages.
fn shown(root: &Path, path: &Path) -> String {
    let relative = path.strip_prefix(root).unwrap_or(path);
    relative.to_string_lossy().replace('\\', "/")
}

/// Every Rust file in a package's `src/` starts with a `//!` line saying what it is for.
#[test]
fn every_source_file_has_a_module_doc() {
    let root = root();
    let mut missing = Vec::new();
    for manifest in files(&root, "Cargo.toml") {
        for source in files(&manifest.parent().unwrap().join("src"), ".rs") {
            let text = fs::read_to_string(&source).unwrap();
            if !text.trim_start_matches('\u{feff}').starts_with("//!") {
                missing.push(shown(&root, &source));
            }
        }
    }
    assert!(
        missing.is_empty(),
        "start each of these files with a `//!` line saying what the module is for:\n  {}",
        missing.join("\n  ")
    );
}

/// `FIXME` marks work that must be finished before merging; `TODO` may stay.
#[test]
fn no_fixme_markers() {
    let root = root();
    let mut hits = Vec::new();
    for source in files(&root, ".rs") {
        if source.ends_with("tests/it/tidy.rs") {
            continue;
        }
        let text = fs::read_to_string(&source).unwrap();
        for (number, line) in text.lines().enumerate() {
            if line.contains("FIXME") {
                hits.push(format!("{}:{}", shown(&root, &source), number + 1));
            }
        }
    }
    assert!(
        hits.is_empty(),
        "finish or remove these FIXMEs before merging:\n  {}",
        hits.join("\n  ")
    );
}

/// Every workspace member inherits the workspace lints; a member without the table escapes them.
#[test]
fn members_inherit_workspace_lints() {
    let root = root();
    let mut escaped = Vec::new();
    for manifest in files(&root, "Cargo.toml") {
        if manifest.parent() == Some(root.as_path()) {
            continue;
        }
        let text = fs::read_to_string(&manifest).unwrap().replace('\r', "");
        if !text.contains("[lints]\nworkspace = true") {
            escaped.push(shown(&root, &manifest));
        }
    }
    assert!(
        escaped.is_empty(),
        "add `[lints]` with `workspace = true` to these manifests:\n  {}",
        escaped.join("\n  ")
    );
}
```

The helpers use no `unwrap`: clippy.toml's `allow-unwrap-in-tests` covers `#[test]` functions and
`#[cfg(test)]` code, not plain helpers in `tests/` (D-TL-08). The first check also covers private
modules, which `missing_docs` does not. The third covers a gap that Cargo's
`missing_lints_inheritance` lint is expected to close in Cargo 1.100, due 2026-11-12 (dated, from
the Cargo changelog); `cargo new crates/<name> --lib` writes the table anyway (checked with Cargo
1.99).

Keep in agreement: decide whether `FIXME` or `TODO` is the merge-blocking marker and say so in
docs/dev/workflow.md section 5 (the self-review checklist); the template's own files use
`TODO(owner)`, which this test allows.

Checked: verified in an app (single layout) and a lib (workspace): strict lints, `just verify`
passed. A negative probe in the workspace (a crate from `cargo new` without a `//!` line, with
its `[lints]` table removed and a `FIXME` added) failed all three tests with the messages above.

## CI extras

D-TL-26. Each check extra adds a `just` recipe and the CI step that calls it, so local runs and
CI agree; the macOS runner is a matrix entry, Renovate replaces dependabot.yml, and the release
tools in [Releases](#releases) add their own workflow or run locally. None is a default because
the tools are not installed with the template's prerequisites, and a CI-only check fails where
`just verify` passes.

Two patterns:
- Fast checks join `verify`. Then every machine that runs `just verify` needs the tool: add the
  install command to README.md, Getting started; a `--version` line to `just doctor`; the tool to
  the `verify` job's `tool:` list in ci.yml; and the check to the `just verify` line in AGENTS.md
  and to the description in `.claude/skills/verify/SKILL.md`.
- Slow or nightly-only checks get their own recipe and their own CI job outside `verify`. Add
  `Bash(just <recipe> *)` and its PowerShell twin to the allow list only if agents may run them
  unasked.

Tool versions below are the newest that taiki-e/install-action v2.87.22 (the action the template
pins) lists, checked on 2026-10-03. Install the same version locally.

The recipes in this section were checked with `just --summary` and `just -n <recipe>`, which
parse the justfile and print each command, and the ci.yml edits against the SchemaStore
workflow schema. Only cargo-machete is installed here, so it is the only tool that was run; the
other tools' flags come from their documentation, read on 2026-10-03.

### typos

Spelling mistakes in code, comments and docs. Joins `verify`.

```just
# D-TL-26: spelling in code, comments and docs; a false positive goes in _typos.toml.
# Check spelling (typos)
typos:
    typos
```

- `verify: fmt-check lint test doc deny typos`; doctor: `typos --version`.
- ci.yml `tool:` list: add `typos@1.50.3`. Install locally: `cargo install --locked typos-cli`.
- A false positive goes in `_typos.toml` at the root:

  ```toml
  [default.extend-words]
  # "ser" is serde's abbreviation, not a misspelling.
  ser = "ser"
  ```

Not run locally (typos is not installed); flags from https://github.com/crate-ci/typos.

### zizmor

Audits the GitHub workflows for unpinned actions, broad permissions and persisted credentials.
The shipped workflows are written to pass it (D-TL-24), which no zizmor run has confirmed yet.
Joins `verify`.

```just
# D-TL-26: pins, permissions and credentials in the GitHub workflows; offline, so no token.
# Audit the GitHub Actions workflows (zizmor)
zizmor:
    zizmor --offline .github/workflows
```

- `verify` gains `zizmor`; doctor: `zizmor --version`; ci.yml `tool:` list: `zizmor@1.30.1`.
  Install locally: `cargo install --locked zizmor`.
- `--offline` skips the audits that query GitHub, so no token is needed and local and CI runs
  agree. zizmor exits 11 to 14 by the highest severity it found, so any finding fails the gate.

Not run locally; flags from https://docs.zizmor.sh/usage/.

### Unused dependencies: cargo-machete or cargo-shear

D-TL-19. Cargo 1.100, due 2026-11-12, is expected to warn about unused dependencies by itself
(dated, from the Cargo changelog); until the pin reaches it, one of these tools does. Joins
`verify`.

```just
# D-TL-19, D-TL-26: text-based and fast; a false positive goes in
# [package.metadata.cargo-machete] ignored = ["<crate>"].
# Find unused dependencies (cargo-machete)
machete:
    cargo machete
```

or, reading Cargo's metadata instead of searching the source text:

```just
# D-TL-19, D-TL-26: the cargo-shear alternative to `machete`; reads Cargo's metadata instead of
# searching text. A false positive goes in [package.metadata.cargo-shear] ignored = ["<crate>"].
# Find unused dependencies (cargo-shear)
shear:
    cargo shear
```

- `verify` gains `machete` (or `shear`); doctor: `cargo machete --version` (or
  `cargo shear --version`); ci.yml `tool:` list: `cargo-machete@0.9.2` (or
  `cargo-shear@1.14.0`). Install locally: `cargo install --locked cargo-machete` (or
  `cargo install --locked cargo-shear`).
- The template keeps `cargo machete` out of the permission rules (D-CC-02); `just machete` needs
  its own allow rule pair if agents should run it alone.

Checked: `cargo machete` 0.9.2 was run: exit 0 on a generated app, exit 1 listing anyhow,
color-eyre, thiserror and tracing after they were added unused. cargo-shear: not run locally;
flags from https://github.com/Boshen/cargo-shear.

### A TOML formatter

When: you want Cargo.toml and the other TOML files formatted mechanically. Joins `verify`.

```just
# D-TL-26: `taplo fmt` fixes what this reports.
# Check TOML formatting (taplo)
toml-check:
    taplo fmt --check
```

- `verify` gains `toml-check`; doctor: `taplo --version`; ci.yml `tool:` list: `taplo@0.10.0`.
  Install locally: `cargo install --locked taplo-cli`.
- Run `taplo fmt` once and commit the result on its own: it may realign the generated files'
  comments. tombi (`tombi format`) is the younger alternative; its check flag was not confirmed
  in its docs.

Not run locally; flags from https://taplo.tamasfe.dev/cli/usage/formatting.html.

### A macOS runner

D-TL-24. When: the project must build on macOS. In ci.yml, `verify` job:

```yaml
        os: [ubuntu-latest, macos-latest]
```

Keep `windows-latest` in the list when `ci = linux+windows`. The Bevy apt step already runs on
Linux only (`if: runner.os == 'Linux'`). macOS runner minutes cost more than Linux minutes on
private repositories (see GitHub's Actions billing page).

Checked: the edited ci.yml validates against the SchemaStore workflow schema; no run on GitHub.

### cargo-semver-checks

When: a library published on crates.io, to catch breaking API changes before a release. Own job,
on pull requests.

```just
# D-TL-26: a published library's public API against its last release on crates.io.
# Check semver compatibility with the last release (cargo-semver-checks)
semver:
    cargo semver-checks --workspace
```

ci.yml, a job after `advisories`:

```yaml
  # D-TL-26: API compatibility of a published library, on pull requests.
  semver:
    if: github.event_name == 'pull_request'
    timeout-minutes: 20
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Install the pinned toolchain
        run: rustup toolchain install
      - uses: taiki-e/install-action@83ac0ad63c0167e6f06796fab0fce28db1bf3db0 # v2.87.22
        with:
          tool: just@1.58.0,cargo-semver-checks@0.50.0
      - run: just semver
```

The default baseline is the latest release on crates.io; an unpublished crate needs
`--baseline-rev <git revision>` instead. Install locally:
`cargo install --locked cargo-semver-checks`.

Not run locally; flags from https://github.com/obi1kenobi/cargo-semver-checks.

### cargo-hack: feature combinations

When: a crate with several features, to check that every combination builds, which
`--all-features` and the default set alone do not show (D-WF-06). Slow: one build per
combination.

```just
# D-TL-26: one check build per feature combination, so it is slow.
# Check every combination of features (cargo-hack)
hack:
    cargo hack check --workspace --feature-powerset --no-dev-deps
```

- Mutually exclusive features: add `--mutually-exclusive-features a,b` (once per group).
- Never add `--ignore-private`: it skips `publish = false` packages, which is every generated
  crate.
- `--no-dev-deps` removes dev-dependencies from the real Cargo.toml while it runs and restores
  them afterwards; do not edit manifests during a run.
- CI: in the weekly `slow` job below. Install locally: `cargo install --locked cargo-hack`.

Not run locally; flags from https://github.com/taiki-e/cargo-hack.

### Minimal dependency versions

When: a library, to check that the lowest versions its Cargo.toml allows still build. Needs a
nightly toolchain installed, which the tool calls for `cargo update -Z minimal-versions`.

```just
# D-TL-26: the lowest dependency versions Cargo.toml allows; needs a nightly toolchain installed.
# Check with the minimal versions of all dependencies (cargo-minimal-versions)
minimal-versions:
    cargo minimal-versions check --workspace
```

No `{{locked}}`: the check resolves different versions than Cargo.lock holds. CI: the `slow`
job below. Install locally:
`cargo install --locked cargo-minimal-versions` (it also needs cargo-hack).

Not run locally; flags from https://github.com/taiki-e/cargo-minimal-versions.

### Coverage

When: you want to see which code the tests never run.

```just
# D-TL-26: line coverage of unit and integration tests; doctests are not counted.
# Measure test coverage (cargo-llvm-cov)
coverage:
    cargo llvm-cov nextest --workspace {{test_features}}
```

- Needs the `llvm-tools` component of the pinned toolchain: `rustup component add llvm-tools`.
- `--lcov --output-path target/lcov.info` writes a file for a coverage service; uploading it
  needs a further pinned action, not shown here.
- Install locally: `cargo install --locked cargo-llvm-cov`. CI: the `slow` job below.

Not run locally; flags from https://github.com/taiki-e/cargo-llvm-cov.

### Mutation testing

When: you want to know whether the tests would notice a change in the code. Slow: one build and
test run per mutant.

```just
# D-TL-26: one build and test run per mutant, so it is slow; results go to mutants.out/.
# Find code the tests do not check (cargo-mutants)
mutants:
    cargo mutants --workspace --test-tool nextest
```

- `.gitignore`: add `/mutants.out*`.
- nextest skips doctests, so code covered only by a doctest shows as missed; drop
  `--test-tool nextest` to use `cargo test`.
- Exit code 2 means some mutants survived. `--in-diff <file>` limits a run to a diff.
- Install locally: `cargo install --locked cargo-mutants`. CI: the `slow` job below.

Not run locally; flags from https://mutants.rs/.

### The weekly `slow` job

For hack, minimal versions, coverage and mutation testing: weekly (the existing `schedule`
trigger) and on request, one matrix entry per check. The job never runs on pushes or pull
requests, so it blocks no change; a failure fails the weekly run, and GitHub notifies. Add after
`advisories`, and keep only the checks you adopted:

```yaml
  # D-TL-26: slow checks, weekly and on request, one job each. No continue-on-error: a job-level
  # continue-on-error would let the run pass, and GitHub notifies only about failed runs.
  slow:
    if: github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'
    timeout-minutes: 120
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        check: [hack, minimal-versions, coverage, mutants]
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Install the pinned toolchain
        run: rustup toolchain install
      - name: Install nightly for cargo-minimal-versions, llvm-tools for cargo-llvm-cov
        run: |
          rustup toolchain install nightly --profile minimal
          rustup component add llvm-tools
      - uses: taiki-e/install-action@83ac0ad63c0167e6f06796fab0fce28db1bf3db0 # v2.87.22
        with:
          tool: just@1.58.0,cargo-nextest@0.9.137,cargo-hack@0.6.45,cargo-minimal-versions@0.1.37,cargo-llvm-cov@0.9.1,cargo-mutants@27.1.0
      - run: just "$CHECK"
        env:
          CHECK: ${{ matrix.check }}
```

The matrix value reaches the shell through an environment variable rather than an inline
`${{ }}` expression, the form zizmor's template-injection audit asks for. Update the comment
above `schedule:` in ci.yml, which says only the advisories job runs on that trigger.

### Renovate instead of Dependabot

D-TL-25. When: you want Renovate's lock-file maintenance or its grouping rules, and can install
the Renovate GitHub App on the repository (your action).

1. Delete `.github/dependabot.yml`.
2. Add `renovate.json` at the root, matching the shipped Dependabot policy (monthly, grouped,
   releases at least seven days old):

   ```json
   {
     "$schema": "https://docs.renovatebot.com/renovate-schema.json",
     "extends": ["config:recommended", "helpers:pinGitHubActionDigests"],
     "schedule": ["* 0-3 1 * *"],
     "minimumReleaseAge": "7 days",
     "lockFileMaintenance": { "enabled": true },
     "packageRules": [
       { "matchManagers": ["cargo"], "groupName": "cargo" },
       { "matchManagers": ["github-actions"], "groupName": "github-actions" }
     ]
   }
   ```

Keep in agreement: Renovate's rust-toolchain manager, on by default, bumps rust-toolchain.toml
as Dependabot's `rust-toolchain` ecosystem did. Neither updates the tool versions in ci.yml's
`tool:` lines.

Checked: the file parses as JSON; not validated against Renovate's schema and not run. Option
names from https://docs.renovatebot.com/configuration-options/ and the cargo and rust-toolchain
manager pages.

## Releases

D-TL-31. Nothing is published by default: `publish = false` is set and no release tooling ships.

### Making a crate publishable

1. Licence: crates.io needs `license` or `license-file`, so `license = proprietary` must change
   first (D-TL-32: the manifest field and the LICENSE files change together).
2. Delete `publish = false` (in a workspace, from `[workspace.package]`, and
   `publish.workspace = true` from the member). Add a repository next to the licence:

   ```toml
   # D-TL-31: published to crates.io, which also needs a description and benefits from a repository.
   repository = "https://github.com/<owner>/<repo>"
   ```

   and `description = "One sentence on what the crate does."` to the crate's own `[package]`. In
   a workspace, `repository` goes in `[workspace.package]` and the member gets
   `repository.workspace = true`.
3. In a workspace, copy LICENSE-MIT and LICENSE-APACHE into `crates/<name>/`: the package
   contains only files under the crate's folder (checked with `cargo package --list`).
4. cargo-deny no longer treats the crate as private (`[licenses.private]`), so its own licence
   must be in deny.toml's allow-list; MIT and Apache-2.0 are.

Keep in agreement: AGENTS.md's Boundaries already ask before publishing, and `cargo publish` is
an ask rule (D-CC-02).

Checked: a lib (workspace) with these edits packaged offline (`cargo package --workspace`) and
passed `just deny`.

### release-plz

When: a published library released from CI: release-plz opens a release pull request with
version bumps and a CHANGELOG built from the commits, and publishes once it is merged. Its
changelog groups commits by Conventional Commits types, so generate with
`commit_style = conventional` or switch to it (D-WF-11).

`.github/workflows/release-plz.yml`, with trusted publishing:

```yaml
# D-TL-31: release-plz opens a release pull request (version bumps, CHANGELOG from the commits)
# and publishes what was merged to crates.io through trusted publishing. Release jobs restore no
# cache (D-TL-24), and only they get write permissions.
name: Release-plz

on:
  push:
    branches:
      - main

permissions:
  contents: read

jobs:
  release-plz-release:
    timeout-minutes: 20
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: read
      id-token: write
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          fetch-depth: 0
          persist-credentials: false
      - name: Install the pinned toolchain
        run: rustup toolchain install
      - uses: release-plz/action@b8d6b54b02889ff2ae2bb82e8b57c3a8fc1683a5 # v0.5.139
        with:
          command: release
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}

  release-plz-pr:
    timeout-minutes: 20
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write
    concurrency:
      group: release-plz-${{ github.ref }}
      cancel-in-progress: false
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          fetch-depth: 0
          persist-credentials: false
      - name: Install the pinned toolchain
        run: rustup toolchain install
      - uses: release-plz/action@b8d6b54b02889ff2ae2bb82e8b57c3a8fc1683a5 # v0.5.139
        with:
          command: release-pr
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

- Replace `main` with the repository's default branch. Through the favorite or `--git
  <repository> template` it is the template checkout's branch (`main`); with `--path
  <repository>/template` it is git's `init.defaultBranch`, which is `master` when unset (D-CG-14).
- In the repository's Actions settings, allow workflows to create pull requests. Configure trusted
  publishing on crates.io for this workflow file; the first release of a new crate is published by
  hand with an API token (a crates.io limitation that release-plz's docs state).
- These jobs write to the repository, unlike ci.yml, whose jobs only read (D-TL-24). Dependabot
  keeps the SHA pins current.
- AGENTS.md step 11 asks for CHANGELOG `[Unreleased]` entries by hand; with release-plz the
  CHANGELOG comes from commit messages, so change that clause to "commit messages carry the
  changelog".

Checked: validates against the SchemaStore workflow schema; not run. Workflow shape from
https://release-plz.dev/docs/github/quickstart; action SHAs resolved with `gh api` on 2026-10-03.

### Trusted publishing on a tag, without release-plz

When: you bump versions yourself and want CI to publish when you push a tag.

`.github/workflows/publish.yml`:

```yaml
# D-TL-31: pushing a tag vX.Y.Z publishes the crate to crates.io with trusted publishing: a
# 30-minute token from GitHub's OIDC identity, no stored secret. The crate's first release is
# published by hand with an API token; crates.io then trusts this workflow file by name.
name: Publish

on:
  push:
    tags: ["v*"]

permissions:
  contents: read

jobs:
  publish:
    timeout-minutes: 20
    runs-on: ubuntu-latest
    environment: release
    permissions:
      contents: read
      id-token: write
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Install the pinned toolchain
        run: rustup toolchain install
      - uses: rust-lang/crates-io-auth-action@c6f97d42243bad5fab37ca0427f495c86d5b1a18 # v1.0.5
        id: auth
      - run: cargo publish --workspace --locked
        env:
          CARGO_REGISTRY_TOKEN: ${{ steps.auth.outputs.token }}
```

- On crates.io, under the crate's Settings, Trusted Publishing: add GitHub with the repository
  owner, the repository name, the workflow file name `publish.yml` and the environment `release`.
- Create the `release` environment in the repository settings; protection rules there (required
  reviewers) gate every publish.
- A job-level `permissions:` block replaces the workflow-level one, so it lists
  `contents: read` again.

Checked: validates against the SchemaStore workflow schema; not run. Shape from
https://crates.io/docs/trusted-publishing (page source read through `gh api`).

### cargo-release

When: releases from your own machine: version bump, commit, tag, publish and push in one
command.

- Install: `cargo install --locked cargo-release`.
- `cargo release patch` is a dry run; `cargo release patch --execute` performs it.
- By default it tags, publishes and pushes. To keep pushing a separate, explicit step, add
  `release.toml` at the root:

  ```toml
  # D-TL-31: cargo-release stops before pushing; push yourself after checking the release.
  push = false
  ```

- `.claude/settings.json`: add `"Bash(cargo release *)", "PowerShell(cargo release *)",` to
  `ask`, so Claude Code asks even in auto mode.

Not run locally; options from https://github.com/crate-ci/cargo-release (docs/reference.md).

### cargo-dist

When: an application distributed as prebuilt binaries and installers on GitHub Releases.

1. Install: `cargo install --locked cargo-dist` (the command is `dist`).
2. Run `dist init`. It writes `[workspace.metadata.dist]` (or `dist-workspace.toml`), a
   `[profile.dist]`, and `.github/workflows/release.yml`; it needs `repository` in Cargo.toml.
3. Pushing a tag such as `v0.1.0` starts a release. `dist plan` and `dist build` run locally.

Keep in agreement: the generated release.yml is dist's, not this template's style; check its
action pins, permissions and credentials against D-TL-24 (zizmor helps). If you pin actions by
hand, set `allow-dirty = ["ci"]` in the dist config, or `dist` will regenerate the file; dist's
docs advise against that setting because dist then stops updating the file.

Not run locally; steps from the dist book (quickstart, install and config pages).

## Structure

### Single package to workspace

D-MO-13. When: a second crate is due (D-MO-08 lists the reasons). This is T3 work: write an ADR
first (docs/dev/rust-conventions.md, Crates).

Shortcut: generate a workspace project with the same values into a temporary directory and copy
its two manifests (`Cargo.toml`, `crates/<name>/Cargo.toml`), its AGENTS.md lines and its
`cargo new crates/*` allow pair from `.claude/settings.json`.
`cargo generate rust --name <name> --values-file values.toml --destination <temp dir>` with
`layout = "workspace"` in the `[values]` block copied from ADR 0001.

By hand, from the project root, with the work committed:

1. Move the package's targets, keeping history:

   ```sh
   mkdir -p crates/<name>
   git mv src crates/<name>/src
   git mv tests crates/<name>/tests
   ```

   Also move `benches/`, `examples/` and `build.rs` if they exist.
2. Write `crates/<name>/Cargo.toml`. Add `license.workspace = true` after `rust-version` when the
   project has a licence (`license-file.workspace = true` for Prosperity-3.0.0); move the
   package's `[dependencies]`, `[dev-dependencies]` and `[features]` here, each dependency as
   `<crate>.workspace = true`.

   ```toml
   # D-MO-06: every field below is inherited from the root's [workspace.package];
   # `cargo new crates/<name> --lib` writes the same lines for a new crate.
   [package]
   name = "<name>"
   version.workspace = true
   edition.workspace = true
   rust-version.workspace = true
   publish.workspace = true

   [dependencies]

   # D-TL-04: a member only inherits. Cargo rejects member lint tables next to `workspace = true`,
   # so a per-crate delta is a crate-root #![expect(...)] or #![deny(...)] attribute.
   [lints]
   workspace = true
   ```

3. In the root `Cargo.toml`: replace `[package]` and its `name` line with the block below, rename
   `[dependencies]` to `[workspace.dependencies]` (versions stay here), `[lints.rust]` to
   `[workspace.lints.rust]` and `[lints.clippy]` to `[workspace.lints.clippy]`. Profiles stay in
   the root.

   ```toml
   # D-MO-06: a virtual workspace root. Every crate lives in crates/<name>; make one with
   # `cargo new crates/<name> --lib`, which writes the inheritance lines by itself.
   [workspace]
   # D-TL-03: without this line a virtual workspace falls back to resolver 1, even on edition 2024.
   resolver = "3"
   members = ["crates/*"]
   # D-TL-33: default-members stays unset, so plain cargo commands cover every crate. Set it only
   # when a heavy crate (a Bevy app, a simulator) slows down work on light ones; every recipe passes
   # --workspace either way.
   # default-members = ["crates/<light-crate>"]

   # Members inherit these fields with `<field>.workspace = true`.
   [workspace.package]
   ```

4. AGENTS.md: add, in Commands after the line about redirecting long output,

   ```markdown
   - New crate: `cargo new crates/<name> --lib`, then confirm its Cargo.toml has `[lints] workspace = true`. Follow the existing crates' name casing.
   ```

   in Rust, after the `#[cfg]` line,

   ```markdown
   - Lints live only in `[workspace.lints]`. A per-crate delta is a crate-root `#![expect(lint, reason = "...")]` (or `deny`), repeated in that crate's examples, tests and benches, which are separate crate roots.
   ```

   and after "Where to look",

   ```markdown
   ## Crates
   <!-- D-AG-07: one line per crate with its job and its invariants (for example "no I/O"); not a tree. -->
   - `<name>`: TODO(owner): its job and invariants.
   ```

5. `.claude/settings.json`: add to `allow`, after the branch rules, the pair a workspace
   generation has (D-CC-02, D-CC-03):

   ```json
   "Bash(cargo new crates/*)", "PowerShell(cargo new crates/*)",
   ```

6. README.md, Conventions: change `layout = single` to `layout = workspace` and mention the ADR.
7. Run `just verify`. The recipes already pass `--workspace`, and ci.yml needs no change.

Checked: verified on an app. After these steps the manifests and AGENTS.md were byte-identical
to a fresh workspace generation with the same values, Cargo.lock was unchanged, `git status`
showed the moves as renames, and `just verify` passed. settings.json also differs, by the allow
pair of step 5: that check did not catch it, and step 5 was added on 2026-10-05 after
bevy_galaxy's hand conversion missed the pair (not re-run since). README.md and ADR 0001 differ
too, which step 6 and the ADR cover.

### default-members

D-TL-33. When: a workspace with one heavy crate (a Bevy app, a simulator) next to light crates,
and bare `cargo check` or `cargo test` at the root should skip the heavy one.

In the root `Cargo.toml`, replace the commented line with the light crates:

```toml
default-members = ["crates/<light-crate>"]
```

Keep in agreement: every `just` recipe and the CI msrv job pass `--workspace`, so `just verify`
and CI still cover every crate. A bare `cargo test` at the root no longer does, and
rust-analyzer checks the whole workspace regardless. Add an AGENTS.md Gotcha so agents do not
read a narrow run as complete: "Bare `cargo test` at the root skips `<heavy-crate>`; use the
`just` recipes or `--workspace`."

Checked: verified on a lib (workspace) with a second crate: `just verify` built, linted, tested
and documented both crates; a bare `cargo test` and `cargo nextest run` ran only the default
member.

### xtask

D-TL-13. When: automation outgrows one-line recipes: code generation, packaging, deployment.
Needs the workspace layout; in a single package, convert first (above).

1. `cargo new crates/xtask --bin` (it inherits the workspace fields and lints).
2. `crates/xtask/src/main.rs`, a starting point that passes the strict lints:

   ```rust
   //! Project automation that outgrew one-line `just` recipes. Run it as `cargo xtask <task>`.
   #![expect(
       clippy::print_stdout,
       clippy::print_stderr,
       reason = "xtask reports to the developer on the terminal"
   )]

   use std::env;
   use std::process::ExitCode;

   fn main() -> ExitCode {
       let task = env::args().nth(1);
       if task.as_deref() == Some("hello") {
           println!("xtask is wired up");
           return ExitCode::SUCCESS;
       }
       eprintln!("usage: cargo xtask <task>\ntasks: hello");
       ExitCode::FAILURE
   }
   ```

3. `.cargo/config.toml`, tracked because it holds only a project-intrinsic alias (D-TL-23):

   ```toml
   # D-TL-23: tracked, because it holds only a project-intrinsic alias: `cargo xtask <task>`.
   [alias]
   xtask = "run --package xtask --"
   ```

4. justfile: the entry point stays `just`:

   ```just
   # D-TL-13: automation beyond one-line recipes lives in crates/xtask.
   # Run a task from crates/xtask, e.g. `just xtask hello`
   xtask *args:
       cargo xtask {{args}}
   ```

Keep in agreement: AGENTS.md, Crates: a line for `xtask`. `.claude/settings.json`: add
`"Bash(just xtask *)", "PowerShell(just xtask *)",` to allow only if every task is safe to run
unasked. `.cargo/` is a protected path for Claude Code.

Checked: verified on a lib (workspace): `just verify` passed with the xtask crate (all targets
linted, its missing tests harmless), and `just xtask hello` printed its line.

### ARCHITECTURE.md

D-AG-07. When: several crates, or a structure a newcomer cannot see from the tree. AGENTS.md's
Crates lines hold each crate's job and invariants; ARCHITECTURE.md holds the map.

```markdown
# Architecture

## Bird's-eye view
What the system does, and the main flow of data through it, in a few paragraphs.

## Code map
One short paragraph per crate or major module: what it is for, and what it must not do.
Name things, so they can be searched for; don't link to them, links rot.

## Invariants
Rules the code relies on that the compiler does not enforce, such as "core never does I/O".

## Cross-cutting concerns
Errors, logging, configuration, testing: how each works across the whole project.
```

Keep in agreement: AGENTS.md, Where to look: add "ARCHITECTURE.md: the code map and invariants.
Read it before T3 work." Keep invariants in one place: the Crates lines name each crate's,
ARCHITECTURE.md the cross-crate ones. The structure follows
https://matklad.github.io/2021/02/06/ARCHITECTURE.md.html.

### Editor settings for VS Code

D-MO-01, D-TL-22. When: you edit in VS Code and want the settings shared. The template ships none
because editor files belong in each user's global gitignore (D-TL-22), and the Claude Code
rust-analyzer plugin does not read VS Code settings.

`.vscode/settings.json`:

```json
{
  "workbench.editor.customLabels.patterns": { "**/mod.rs": "${dirname}/mod.rs" },
  "rust-analyzer.check.command": "clippy"
}
```

- The `customLabels` line shows a `mod.rs` tab as `<folder>/mod.rs`; it helps with
  `module_style = mod_rs` (VS Code 1.88 and later). It does not apply to file search or the diff
  editor.
- `.vscode/extensions.json`: `{ "recommendations": ["rust-lang.rust-analyzer"] }`.
- A global gitignore that ignores `.vscode/` needs `git add -f .vscode/settings.json` once.
- `.vscode` is a protected path for Claude Code.

Checked: both files parse as JSON; not loaded in VS Code here.

## Claude Code extras

### The tier reminder hook

D-CC-07. When: the adherence check (D-WF-16, run by the template maintainer) or your own sessions
show agents skipping the one-line tier statement. A UserPromptSubmit hook then adds one factual
sentence to the context of every prompt. It costs a process start and a few tokens per prompt,
and the sentence is replayed on resume, which is why it is off by default.

1. justfile:

   ```just
   # D-CC-07: Claude Code's UserPromptSubmit hook adds this line to the context of every prompt.
   # One factual sentence on how tasks run here (used by a Claude Code hook)
   agent-reminder:
       @echo "This project tiers every task T0-T3 and follows the steps in AGENTS.md."
   ```

2. `.claude/settings.json`, before `"worktree"`:

   ```json
     "hooks": {
       "UserPromptSubmit": [
         {
           "hooks": [
             { "type": "command", "command": "just", "args": ["agent-reminder"], "timeout": 10 }
           ]
         }
       ]
     },
   ```

   If the file already has `"hooks"` (from `stop_hook`), add the `"UserPromptSubmit"` array inside
   it instead.

Do not add `--quiet` to the arguments: `just --quiet` suppresses all output, including the
recipe's (checked; the design notes' draft had it). Claude Code adds a UserPromptSubmit hook's
standard output to the context. The exec form (`args`) runs `just.exe` directly, without a
shell. Record the change in an ADR with the evidence that prompted it.

Checked: `just agent-reminder` printed the sentence from PowerShell and Git Bash; the settings
file passed the claude-code-settings schema and Windows PowerShell 5.1's `ConvertFrom-Json`. The
hook was not exercised in a live Claude Code session.

### Reviewer and test-runner subagents

D-CC-11. When: you want the step 9 review done by a fixed reviewer prompt instead of an ad hoc
general-purpose subagent, or test output is too long for the main context (a large workspace,
Bevy).

`.claude/agents/rust-reviewer.md`:

```markdown
---
name: rust-reviewer
description: Reviews a branch's Rust diff in a fresh context against its plan and this project's conventions. Use for workflow step 9 (Review) of T2/T3 work, after just verify passed and before committing.
tools: Read, Grep, Glob, Bash
model: inherit
---
You review; you never change files. Use the shell only for `git diff`, `git status`, `git log`,
`git show`, `git blame`, `cargo check` and `cargo clippy`.

1. You are given a plan path and a base commit. Read the plan, AGENTS.md and
   docs/dev/rust-conventions.md, then `git diff <base>` and the untracked files `git status`
   lists.
2. Check the diff against the plan and the conventions: correctness and edge cases; error
   handling (typed errors in libraries, context in binaries, panics only for bugs); ownership and
   needless clones; public API and visibility; module placement and file style; tests for new
   behaviour and fixed bugs, none weakened or removed; `unsafe` and its `// SAFETY:` comments;
   every new `#[expect]` has a reason.
3. Report each finding with file:line, a concrete fix and a severity: Critical (wrong or
   unsafe), Important (misses a requirement or the plan), Minor (style, nice to have). If there
   is no Critical or Important finding, say so in the first line.
```

`.claude/agents/test-runner.md`:

```markdown
---
name: test-runner
description: Runs this project's tests and returns only the failures. Use when test or build output would be long, such as a full just test on a large workspace or a Bevy project.
tools: Bash, Read, Grep, Glob
model: sonnet
---
Run the command you were given (`just test` when none was given) once, with its output
redirected: `just test > target/test-runner.log 2>&1`. Never edit files, and never rerun the
command to see more of its output: read and search the log instead.

Report only:
- the command and its exit code;
- each failing test: its name, the assertion or panic message, and the file:line it names;
- if the build failed: the first error of each kind, with file:line;
- the numbers of passed, failed and skipped tests.
```

Keep in agreement: CLAUDE.md, replace the "Review (step 9)" line with

```markdown
- Review (step 9): give the `rust-reviewer` agent the plan path and the base commit.
- For a long test run, use the `test-runner` agent: it returns only the failures.
```

The severities match docs/dev/workflow.md step 9. Subagents inherit the session's permission
rules, so the allow list already covers what they run. The `tools` list is the only hard limit;
the body's shell restriction is an instruction.

Checked: the frontmatter parses as YAML and uses only fields from
https://code.claude.com/docs/en/sub-agents (name, description, tools, model); not run in a live
session.

### A hook against piping cargo output

D-CC-08. When: agents keep rerunning long builds or test suites to see a different slice of
their output (`cargo test 2>&1 | tail`). A PreToolUse hook blocks piping slow cargo or just
commands into a filter and tells the agent to redirect once and read the file, as AGENTS.md
already says.

`.claude/hooks/pipe-guard.sh`:

```bash
#!/usr/bin/env bash
# Claude Code PreToolUse hook for the Bash and PowerShell tools (D-CC-08, a documented extra).
# Blocks piping the output of a slow cargo or just command into a filter (grep, head, tail,
# Select-String and the like): the next question about that output would rebuild and rerun it.
# Run the command once with its output redirected to target/<name>.log, then read that file.
# Exit 2 blocks the tool call and shows stderr to Claude. Needs Git Bash on Windows (shell form).
set -u
input=$(cat)

# The command string, still JSON-escaped, which is enough to find a pipe.
command_re='"command"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)"'
[[ $input =~ $command_re ]] || exit 0
cmd=${BASH_REMATCH[1]}

slow='(^|[^[:alnum:]_-])(cargo|just)[^|;&]*[[:space:]](build|check|clippy|test|nextest|doc|verify|lint)'
filter='\|[[:space:]]*(grep|rg|head|tail|less|more|sort|findstr|Select-String|sls|Select-Object)'
if [[ $cmd =~ ${slow}[^|]*${filter} ]]; then
  printf '%s\n' "Blocked: don't pipe cargo or just output into a filter." \
    "Run it once with the output redirected (> target/<name>.log 2>&1), then read that file." >&2
  exit 2
fi
exit 0
```

`.claude/settings.json`, in `"hooks"` (create the key before `"worktree"` if it is missing):

```json
    "PreToolUse": [
      {
        "matcher": "Bash|PowerShell",
        "hooks": [
          { "type": "command", "command": "bash \"${CLAUDE_PROJECT_DIR}/.claude/hooks/pipe-guard.sh\"", "timeout": 10 }
        ]
      }
    ]
```

Keep in agreement: CLAUDE.md gains "A PreToolUse hook blocks piping cargo or just output into
grep, head, tail or Select-String: redirect it to `target/<name>.log` once and read the file."
Write the script with an editor, not a shell heredoc, which can drop the backslashes. On Linux
and macOS, `git add --chmod=+x .claude/hooks/pipe-guard.sh` is optional, since settings.json
runs it through `bash`.

Checked: a smoke test fed 12 tool inputs through Git Bash: blocked (exit 2) `cargo test 2>&1 |
tail -20`, `just verify 2>&1 | grep ...`, `cargo clippy ... | Select-String error`, `cargo nextest
run ... | head` and `cargo build ... | rg ...`; allowed `cargo test > target/test.log 2>&1`, `grep
... target/test.log | head`, `git log | head`, `cargo tree | head`, `cargo test || echo failed`,
`Get-Content ... | Select-String` and `cargo-machete | grep`. The settings variant passed the
schema; the hook was not exercised in a live session.

### Path-scoped rules

D-AG-06. When: Claude-only guidance that matters for one part of the tree and would cost tokens
if it were always loaded. Rules in `.claude/rules/` load when Claude reads, writes or edits a
matching file, not when it runs a shell command, and other agents never see them; anything that
must hold for every agent or for shell commands belongs in AGENTS.md, docs/dev/ or a permission
rule.

`.claude/rules/shaders.md`, as an example:

```markdown
---
paths:
  - "assets/shaders/**"
  - "src/render/**/*.rs"
---
# Shaders and render code
- The bind group layouts in `src/render/` and the `@group`/`@binding` numbers in
  `assets/shaders/*.wgsl` change together, in the same commit.
- A shader change is checked by running the game, which only the user does: say in the report
  that it was not run.
```

A rule without `paths` loads in every session, like CLAUDE.md. Checked: the frontmatter parses
as YAML; `paths` is the only field Claude Code reads (https://code.claude.com/docs/en/memory).

### An AI-contribution policy

D-AG-11. When: the repository becomes public and accepts outside contributions. Add
`AI_POLICY.md` and link it from README.md; for example:

```markdown
# AI-assisted contributions

This project is developed with coding agents; AGENTS.md is the instruction file they follow.
Contributions made with AI tools are welcome on these terms:

- You are the author. You have read and understood every line you submit, run `just verify`,
  and can explain the change in review.
- Say in the pull request which tools you used and for what.
- Don't post unedited agent output in issues or reviews.
- Code copied from elsewhere follows docs/dev/workflow.md section 8 (licence and attribution).
```

Keep in agreement: if the policy restricts agents (no co-author trailers, no pull requests
opened by agents), add the restriction to AGENTS.md's Boundaries, where agents read it.

## Platforms

### Embedded and no_std

D-TL-34. See [embedded.md](embedded.md).

### A Bevy library

D-TL-06, D-TL-28. When: a plugin crate for Bevy games rather than a game. Generate with
`kind = lib`, which keeps `missing_docs` and the MSRV job, then:

1. Cargo.toml: raise `rust-version` to the Bevy release's own, add the dependency, and add the
   Bevy lint delta (the same lines a `kind = bevy` project gets; the second group only with
   `lint_profile = strict`):

   ```toml
   # D-TL-02, D-TL-28: Bevy 0.19's own rust-version; no older compiler builds it. The CI msrv job
   # checks it.
   rust-version = "1.95"
   ```

   ```toml
   [dependencies]
   # D-TL-28: the template's Bevy minor. A plugin library can turn default features off and list
   # the ones it uses, so games that depend on it choose the rest.
   bevy = "0.19"
   ```

   In `[lints.rust]`:

   ```toml
   # D-TL-06: Bevy system parameters (Res, Query, Commands) carry hidden lifetimes, and writing
   # `Res<'_, T>` is not idiomatic Bevy.
   elided_lifetimes_in_paths = "allow"
   ```

   At the end of `[lints.clippy]`:

   ```toml
   # D-TL-06: Bevy calls systems and injects their arguments itself; Bevy's workspace allows both.
   too_many_arguments = "allow"
   type_complexity = "allow"
   # D-TL-06: with pedantic on, systems take Res and Query by value, and numeric game code casts
   # freely. Where conversions matter (save formats, networking), re-enable the casts for that
   # module with #![warn(clippy::cast_possible_truncation, ...)].
   needless_pass_by_value = "allow"
   cast_precision_loss = "allow"
   cast_possible_truncation = "allow"
   cast_sign_loss = "allow"
   cast_possible_wrap = "allow"
   ```

2. ci.yml: in the `msrv` job, change every `1.85` (the step name, the install line and the
   `cargo +1.85 check` line) to `1.95`; copy the "Install Bevy's Linux dependencies" step from a
   `kind = bevy` project's ci.yml into the `verify` and `msrv` jobs, and raise their
   `timeout-minutes` (30 and 20) to 40, as a Bevy project has.
3. AGENTS.md: add a `## Bevy` section with the plugin and system-parameter lines of a
   `kind = bevy` project (without the launch line: a library has no app).
4. Optional, for faster tests: `[profile.dev.package."*"] opt-level = 3` (D-TL-27).

Keep in agreement: deny.toml already allows the licences in Bevy 0.19.1's tree (D-TL-18).
docs/decisions/0001 records `kind = lib`; an ADR records the Bevy dependency.

Checked: resolved offline with Bevy 0.19.1 (`cargo metadata`, which writes Cargo.lock without
compiling) and `cargo deny check bans licenses sources` passed; not compiled. With
`rust-version = "1.85"` the library would declare a Rust that cannot build Bevy 0.19.

### bevy_lint

D-TL-28, D-TL-26. When: Bevy-specific lints (system ordering, query misuse). As of 2026-10-03 no
bevy_lint release supports Bevy 0.19: the newest, lint-v0.6.0, supports Bevy 0.18, and the
development version 0.7.0-dev also lists 0.18
(https://thebevyflock.github.io/bevy_cli/linter/compatibility.html). Adopt it once a release
lists your Bevy version:

1. Install the release's pinned nightly with its components, then the linter, using the tag and
   toolchain from the compatibility table:

   ```sh
   rustup toolchain install <nightly-from-table> --component rustc-dev --component llvm-tools
   rustup run <nightly-from-table> cargo install --git https://github.com/TheBevyFlock/bevy_cli.git --tag <lint-tag> --locked bevy_lint
   ```

2. justfile:

   ```just
   # D-TL-26, D-TL-28: Bevy-specific lints; needs bevy_lint and its pinned nightly installed.
   # Run the Bevy lints (bevy_lint)
   bevy-lint:
       bevy_lint --workspace --all-targets {{locked}} {{cargo_profile}}
   ```

3. CI: a job that installs the same nightly and bevy_lint, plus Bevy's Linux libraries, then runs
   `just bevy-lint`. The nightly must stay installed, because bevy_lint loads rustc's internal
   libraries at run time.

Keep it out of `verify` unless every machine has the nightly. Checked: the recipe parses
(`just -n bevy-lint`); bevy_lint was not installed or run.

### A wasm32 check for a Bevy game

D-TL-26. When: the game should keep compiling for the browser.

1. rust-toolchain.toml:

   ```toml
   # D-TL-26: the browser target for `just check-web`; `rustup toolchain install` adds it.
   targets = ["wasm32-unknown-unknown"]
   ```

2. justfile:

   ```just
   # D-TL-26: compiles the game for the browser (WebGL2) without running it. The `dev` feature stays
   # off: dynamic linking does not exist on wasm32.
   # Check that the game compiles for the web (wasm32)
   check-web:
       cargo check --target wasm32-unknown-unknown {{locked}} {{cargo_profile}}
   ```

3. ci.yml, a job after `advisories`:

   ```yaml
     # D-TL-26: the game keeps compiling for the browser.
     web:
       if: github.event_name != 'schedule'
       timeout-minutes: 40
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
           with:
             persist-credentials: false
         - name: Install the pinned toolchain
           run: rustup toolchain install
         - uses: Swatinem/rust-cache@6323deb102c322ba6fcbdcafc7e3dddab59af2b6 # v2.9.2
           with:
             save-if: ${{ github.ref == format('refs/heads/{0}', github.event.repository.default_branch) }}
         - uses: taiki-e/install-action@83ac0ad63c0167e6f06796fab0fce28db1bf3db0 # v2.87.22
           with:
             tool: just@1.58.0
         - run: just check-web
   ```

If a dependency brings `getrandom` to wasm32, it needs its web backend selected
(`cargo tree --target wasm32-unknown-unknown -i getrandom` shows it). Bevy 0.19.1 with default
features does not: offline resolution showed no getrandom on that target (checked), although
bevy_new_2d sets the backend for its own dependency set.

Checked: the toolchain file parses, `just -n check-web` shows the command with and without `CI`,
and the ci.yml validates against the SchemaStore workflow schema. The wasm build itself was not
run (Bevy projects were only rendered).

### Faster Bevy links on Windows

D-TL-23. When: Bevy's incremental builds spend their time linking. Bevy's
`.cargo/config_fast_builds.toml` (https://github.com/bevyengine/bevy/blob/main/.cargo/config_fast_builds.toml)
documents linker and nightly settings per platform; on Windows it sets `rust-lld.exe`. These
settings depend on what is installed on a machine, so they go in `$CARGO_HOME/config.toml`
(`%USERPROFILE%\.cargo\config.toml` on Windows) or another untracked file, never in a tracked
`.cargo/config.toml`. Copy the table for your platform from the current upstream file rather than
from here, because the file changes with Bevy releases. Not run here.

## How the snippets were checked

On 2026-10-03, on Windows 11 with Rust 1.99.0 stable (rustc 2026-09-28), nightly-2026-06-10,
just 1.58.0, cargo-nextest 0.9.137, cargo-deny 0.19.8, cargo-machete 0.9.2 and cargo-generate
0.23.7. Projects were generated from this repository with `--vcs none --no-workspace`,
`-d rust_toolchain=stable` and `RUSTUP_AUTO_INSTALL=0` into a temporary directory, built offline
from the local crate cache, and deleted afterwards.

| Entry | Project | How |
|---|---|---|
| Profiles | app, single | `just verify`, release and profiling builds, binaries run |
| Nightly import grouping | app, single | `just verify`, `just doctor`, pre-commit hook, regrouping probe; ci.yml and settings.json schema-valid |
| `unreachable_pub` off, `expect_used` on, hardened set | app, single | `just verify`; negative probe fired all five lints |
| Lint names | none | present in Clippy 1.85, 1.96 and 1.99 lint lists (`rust-1.x.0/index.html` on rust-clippy's gh-pages) |
| Feature sets | app, single; lib, workspace | `--all-features` failed; explicit sets passed `just verify` and `CI=true just lint` |
| Dependencies | app, single; lib, workspace | six crates built and passed `just verify` and cargo-deny; insta and tracing-subscriber not built |
| `cargo test` | app, single | `just verify`, `just test-one`, `CI=true just test`; ci.yml schema-valid |
| Separate integration test | app, single; lib, workspace | `just verify`; missing `//!` failed `just lint` on the lib |
| Tidy test | app, single; lib, workspace | `just verify`; negative probe failed all three tests |
| CI extras | app, single | recipes parse (`just -n`); ci.yml schema-valid; cargo-machete run; other tools not installed |
| Renovate | none | JSON parses; not run |
| Release | lib, workspace | `cargo package --workspace` offline and `just deny`; workflows schema-valid; not run |
| Single to workspace | app, single | identical manifests and AGENTS.md to a fresh workspace generation; lock unchanged; `just verify` |
| default-members | lib, workspace | `just verify` covered both crates; bare `cargo test` did not |
| xtask | lib, workspace | `just verify`, `just xtask hello` |
| Reminder hook | app, single | recipe output; settings schema-valid and PowerShell `ConvertFrom-Json` |
| Subagents, rules | app, single | YAML frontmatter parses; fields checked against the docs |
| Pipe guard | app, single | 12-case smoke test; settings schema-valid |
| Bevy library | lib, single | offline `cargo metadata` and cargo-deny with Bevy 0.19.1; not compiled |
| bevy_lint, wasm check | bevy, single | recipes parse; ci.yml schema-valid; not built |

Schemas: the claude-code-settings schema saved from https://json.schemastore.org on 2026-10-02,
and SchemaStore's github-workflow schema fetched on 2026-10-03. Nothing here ran on GitHub's
runners or in a live Claude Code session.
