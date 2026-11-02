# Rust conventions
<!-- Judgement rules that tooling cannot check; the mechanical rules live in Cargo.toml [lints],
clippy.toml, rustfmt.toml and deny.toml and are not restated here. Copied verbatim for every
option value, so nothing here may depend on one. Decision records: rust-template D-MO-*, D-TL-*. -->

Read this before adding a module folder, a crate or a dependency. AGENTS.md has the short form of
these rules; this file has the detail.

## Errors and panics
<!-- D-TL-07, D-WF-18 -->
- Libraries: typed errors (thiserror). One error type per module boundary or family of operations
  that a caller could handle differently; not one crate-wide catch-all enum, not one per function.
- Variants carry the context needed to act or report (path, key, index). Use `#[from]` only when
  the source error alone is enough; otherwise add fields. Never discard the cause
  (`map_err(|_| ...)`).
- Error messages: lowercase, no trailing period. A wrapped error is either the `source()` or part of
  the message, not both.
- Binaries: anyhow, with `.context(...)` at each layer, printed as `{error:#}` (the error and its
  causes on one line). thiserror is a dependency from the start, and so is anyhow in an
  application.
- Panics mean bugs. An `expect("...")` message states who guaranteed the precondition ("because
  `load` validated the config"); when no one did, handle the `Err` instead. Public functions that
  can panic document `# Panics`; fallible ones document `# Errors`.
- A fallback value (`unwrap_or(0)`, `unwrap_or_default()`) in a computation that carries an
  invariant hides the bug a panic would show: `expect` the precondition, or make the lookup
  infallible (a table the type guarantees covers every key).
- Configuration: a binary reads its environment in one function that returns a `Result` and passes
  the parsed settings down; nothing else reads a variable. A value that is set but cannot be parsed
  stops the program with the variable's name; only an unset variable takes the default.

## Types and API
<!-- D-MO-14 -->
- Make invalid states unrepresentable where an invariant exists: newtypes with a fallible
  constructor (`TryFrom`, `FromStr`), enums instead of bool or `Option` flags. Don't wrap every
  number. A parameter that changes what a function does is an `enum` that names each case; a
  struct never holds two `Option`s whose combination means something.
- A value that belongs to one item of a set (a channel's step, bound, name or order) lives with that
  item: an `enum` whose methods return it, or one table of structs. Parallel arrays indexed by the
  same positions drift apart silently when one of them gains an entry.
- Tuples only for parts with no names worth giving. Three parts, or two of one type (a minimum and a
  maximum), make a `struct`, whether the tuple crosses a function boundary, sits in a `Vec` or is a
  field.
- A struct's fields are all private or all public: a mix means an invariant guards some fields and
  not the others.
- Values that cross the wire, the save or the GPU (indices, counts, ids) have a fixed-width type
  (`u32`, `u16`) where they are made; `usize` stays in memory and never reaches a `Serialize` type
  or an `as u32`. A mirror of a domain type for one of them sits beside its mirror with exactly one
  `From` each way; where it narrows (`as f32`), its doc says once why the precision is enough.
- A number two sides must agree on (a shader constant and its Rust twin) is defined once and
  reaches the other side as a shader def or a generated include. A constant commented "must match"
  waits for the edit that forgets it. A number with a name anywhere in the workspace is written by
  that name everywhere, tools and examples included.
- Borrow to read (`&str`, `&[T]`, `&Path`), take ownership to store. Clones are fine off hot paths.
- Generics on crate boundaries cost compile time downstream: put a thin generic wrapper over a
  non-generic inner function (as `std::fs::read` does).
- `#[non_exhaustive]` only on public types of crates published for others; inside a workspace it
  silently removes exhaustiveness checks. `#[must_use]` where ignoring the value is almost always a
  bug.

## Docs and comments
- Every public item: a one-sentence summary, then semantics, invariants, `# Errors`, `# Panics`,
  `# Safety`, and an example that uses `?`. Don't restate the signature.
- Comments explain why. Docs describe the end state, never the design journey or the conversation.
- Update docs in the same change as the code. Prefer doctests and intra-doc links: both are checked.
- Comments cite ADRs and papers. They never name a plan's step, phase, stage or milestone, say "for
  now", or record who chose: those go stale the day the plan closes. Alternatives tried go in
  docs/dev or the plan, not beside the code.
- A constant's doc gives its meaning, its unit and the one figure that justifies its value.
- After editing a doc paragraph, reflow it; rustfmt doesn't wrap comments, so no `///` or `//!`
  line passes 100 columns.

## Tests
<!-- D-TL-09, D-TL-17, D-TL-37 -->
- Test behaviour through the narrowest public surface that shows it. A test must fail if the
  implementation is wrong; don't restate constants or mirror the implementation.
- An assertion must be able to fail when the code is wrong. Never assert what the setup helper
  already waited for, what a `const` equals, what the function was just called with, or what the
  language guarantees: IEEE arithmetic, a derived `PartialEq` or `Clone`, an exhaustive `match`, a
  pure function returning the same value twice.
- The expected value comes from an independent fact (a published figure, a hand-worked case) or an
  independent route (a brute-force search, the inverse function), never from the implementation's
  formula typed again in the test.
- Deterministic: seeded randomness, injected clocks, temp dirs, no network, no process-wide
  environment changes. A headless test never sleeps or reads `Instant`: work meant for threads
  finishes inside the step and deadlines count ticks. A performance figure is a benchmark or a
  report command, never a test's assertion.
- nextest runs every test in its own process, so a `OnceLock` or `LazyLock` fixture is built once
  per test, never shared. An expensive fixture belongs to one `#[test]` that asserts everything it
  supports, each assertion with a message naming what failed.
- A test's run is as long as its check needs: an invariant holds in any state and needs a short run;
  a calibration needs the production one. The comment cites the margin measured at the chosen
  length.
- A crate whose tests depend on a dependency's feature (Bevy's `multi_threaded`) names it in its own
  `[dev-dependencies]`: in a workspace build another crate may turn it on, so the test would pass
  there and behave differently alone.
- Scratch files go under `env!("CARGO_TARGET_TMPDIR")` in integration tests and
  `std::env::temp_dir()` in unit tests, in a directory whose name carries the process id, removed by
  a guard's `Drop` so a failing test cleans up too.
- Test what ships: the app or value a test analyses comes from the crate's own constructor, never
  assembled again in the test. Scaffolding used by two test files is defined once and imported.
- Name tests for the behaviour (`rejects_empty_input`), grouped in a `mod` per unit; no `test_`
  prefix.
- Unit tests go inline in `#[cfg(test)] mod tests`. Once they are half the file, the next change
  first moves them to a child `tests.rs` (`#[cfg(test)] mod tests;`), in a commit of its own, which
  makes the module a folder in the project's module style.
- Every test is reachable by `just test`: an example holds tests only with `test = true` in its
  `[[example]]`, and a report for tuning by hand is a program's subcommand, never an `#[ignore]`d
  test.
- Integration tests are one binary: `tests/it/main.rs` plus modules, not one binary per file.
- clippy.toml allows `unwrap`, `expect` and printing only in `#[test]` functions and `#[cfg(test)]`
  code. A helper in `tests/` outside those that unwraps either returns `Result` or its crate root
  carries `#![expect(clippy::unwrap_used, reason = "...")]`.
- Snapshot tests (insta): review every change with `cargo insta review`; never bulk-accept.
- Property tests (proptest): commit `proptest-regressions/`.

## Dependencies
- Prefer std and the existing dependencies. Before proposing a new one, record without changing
  the manifest: maintenance (a recent release) and adoption (crates.io or lib.rs); licence and MSRV
  (`cargo info <crate>`); advisories (rustsec.org/packages/<crate>.html); the approximate size of
  its dependency tree (lib.rs). Adding one needs the user's go-ahead.
- Add it with `cargo add`, so the version comes from the registry, then read the docs of that
  version.
- After `cargo add`, and before any code uses the crate, check what it brought into this project:
  `cargo tree -e normal` (what gets built), `cargo tree -d` and `just deny` (duplicates, licences,
  bans, sources), and `just audit` (advisories across the new tree). Record the result in the
  plan's Progress section. If it contradicts what the plan approved (an advisory, a rejected
  licence, a much larger tree or new duplicates of a heavy crate), stop and ask before going on.
- Workspace: declare versions once in `[workspace.dependencies]`. A member that uses
  `workspace = true` can't override `default-features`; set it in the workspace table.
- Features are additive; optional dependencies use `dep:`.

## Performance
- Measure first (a criterion benchmark, a profiler). No `unsafe`, `get_unchecked` or
  `#[inline(always)]` without a benchmark that shows the need. Cheap defaults are fine:
  `with_capacity`, iterating instead of collecting, borrowing instead of cloning.
- Timings and counters live in a stats struct or a sink the caller passes, never in fields of the
  thing measured, so that type stays a plain value and measuring can be left out.

## Logging
- Diagnostics go through `tracing` macros (in Bevy, its `info!` and `warn!` re-exports), never
  `println!`. Only the binary installs a subscriber. Adding `tracing` is a dependency decision.
  `eprintln!` appears only in `main.rs` before the subscriber exists and in command-line examples,
  and one crate's feature never makes another print.

## Modules
<!-- D-MO-03, D-MO-04, D-MO-05, D-MO-07, D-MO-11, D-MO-12, D-MO-14, D-WF-18 -->
- One concept per module, named for what it is or does in the domain, never `utils`, `helpers`,
  `common`, `misc`, `types` or `manager`. A shared utility module needs a charter (domain-agnostic
  code that could live in std) and a name for its contents (`text_wrap`).
- Create a module when code owns an invariant that privacy should protect, has a nameable
  responsibility used from two or more places, or is platform- or cfg-specific. Not for one caller,
  not for size alone.
- Size is a prompt, not a rule. When adding to a file past about 500 lines of non-test code, look
  for a seam; past about 1000, split it or justify the size in its `//!` docs. Keep together code
  that shares private helpers or must be read together.
- A numbered comment (`// 3. erode`) or an `info_span!` inside a function names a function that
  wants out: extract it before adding the next step. A new or edited function over 100 lines is
  named in the report with the reason it stays whole.
- Before writing a generator, lattice, hash, recorder, parser or geometry helper, search the
  workspace for one. A second copy moves to the lowest crate both users depend on (in a single
  package, to one module both import), in the same change.
- Make a module a folder when it has two or more cohesive sub-concepts, its tests outgrow it, or it
  has per-platform variants. The module root is the facade: `//!` docs, `mod` lines, `pub use` of
  the API, usually the central type.
- Keep the tree shallow, about three levels below the crate root; deeper usually means a crate wants
  out.
- Visibility: private or `pub(crate)` by default (`unreachable_pub` warns). File layout is
  independent of the API: private submodules plus `pub use`, one public path per item, no internal
  preludes, no glob re-exports. Importing a prelude that a dependency designed for it
  (`bevy::prelude::*`) is fine.
- Order inside a file: `use` lines, then `mod` lines, then the most important items, types before
  functions. Import groups, separated by blank lines: std, external crates, then `crate::` and
  `super::`.
- Switching a module between the `foo.rs` and `foo/mod.rs` forms: use `git mv` or rust-analyzer's
  `move_to_mod_rs` and `move_from_mod_rs` assists, never a half-done manual move (error E0761).
- Lints that are off on purpose; don't turn them on to tidy up: `module_name_repetitions`
  (`config::ConfigError` is fine), `redundant_pub_crate` (contradicts `unreachable_pub`),
  `arbitrary_source_item_ordering` (items go in order of importance), `inline_modules`.

## Crates (workspaces)
<!-- D-MO-06, D-MO-08, D-MO-09, D-MO-10, D-MO-13, D-TL-04 -->
- Default to one package: a library plus a thin `main.rs` that uses the library by crate name and
  never declares `mod` for library files. Add a crate only for: a proc macro; a boundary the
  compiler should enforce ("core never depends on io"), written as an invariant in AGENTS.md; heavy
  or optional dependencies that most code shouldn't pay for; platform or FFI code; a library meant
  for reuse; or a build bottleneck, measured with `cargo build --timings`, that the split actually
  parallelises.
- Don't split along layers into a chain (A depends on B depends on C): no parallelism, all the
  cost. Avoid crates under about 1-2k lines without one of the reasons above.
- A single-package project becomes a workspace through an ADR (T3): `git mv` the package into
  `crates/<name>/`, write the member manifest, turn the root into `[workspace]` with
  `[workspace.package]` and `[workspace.lints]`, add the AGENTS.md workspace lines (the new-crate
  command, the lints rule and the Crates section) and the `cargo new crates/*` allow rule pair in
  .claude/settings.json, run `just verify`.
- A crate that must build without a sibling's dependencies (an engine-free core next to a Bevy
  crate) gets its own line in `just lint`, a copy of the `--workspace` clippy line with
  `-p <crate>` in its place: a workspace build unifies dependency features across members, so code
  that compiles only thanks to a sibling's features passes there. A crate whose tests depend on a
  feature a sibling turns on (Bevy's `multi_threaded`) likewise gets its own
  `cargo nextest run -p <crate>` line in `just test`, beside the `[dev-dependencies]` entry the
  Tests section asks for, so a test that only passes with the feature is run without it too.
- Flat `crates/<name>/` layout; the folder name equals the package name, and new crates follow the
  existing name casing (snake_case or kebab-case). Create one with `cargo new crates/<name> --lib`;
  every member has `[lints] workspace = true`.
- Workspace lints can't be overridden per member: use a crate-root
  `#![expect(lint, reason = "...")]` (or `deny`) and repeat it in that crate's examples, tests and
  benches, which are separate crate roots.
