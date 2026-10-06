# Rust conventions
<!-- Judgement rules that tooling cannot check; the mechanical rules live in Cargo.toml [lints],
clippy.toml, rustfmt.toml and deny.toml and are not restated here. Copied verbatim for every
option value, so nothing here may depend on one. Decision records: rust-template D-MO-*, D-TL-*. -->

Read this before adding a module folder, a crate or a dependency. AGENTS.md has the short form of
these rules; this file has the detail.

## Errors and panics
<!-- D-TL-07 -->
- Libraries: typed errors (thiserror). One error type per module boundary or family of operations
  that a caller could handle differently; not one crate-wide catch-all enum, not one per function.
- Variants carry the context needed to act or report (path, key, index). Use `#[from]` only when
  the source error alone is enough; otherwise add fields. Never discard the cause
  (`map_err(|_| ...)`).
- Error messages: lowercase, no trailing period. A wrapped error is either the `source()` or part of
  the message, not both.
- Binaries: anyhow, with `.context(...)` at each layer. Adding thiserror or anyhow is a dependency
  decision like any other.
- Panics mean bugs. An `expect("...")` message states the precondition ("config was validated in
  `load`"). Public functions that can panic document `# Panics`; fallible ones document `# Errors`.

## Types and API
- Make invalid states unrepresentable where an invariant exists: newtypes with a fallible
  constructor (`TryFrom`, `FromStr`), enums instead of bool or `Option` flags. Don't wrap every
  number.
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

## Tests
<!-- D-TL-09, D-TL-17 -->
- Test behaviour through the narrowest public surface that shows it. A test must fail if the
  implementation is wrong; don't restate constants or mirror the implementation.
- Deterministic: seeded randomness, injected clocks, temp dirs, no network, no process-wide
  environment changes.
- Name tests for the behaviour (`rejects_empty_input`), grouped in a `mod` per unit; no `test_`
  prefix.
- Unit tests go inline in `#[cfg(test)] mod tests`. Once they dominate a file, move them to a child
  `tests.rs` (`#[cfg(test)] mod tests;`), which makes the module a folder in the project's module
  style.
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

## Logging
- Diagnostics go through `tracing` macros (in Bevy, its `info!` and `warn!` re-exports), never
  `println!`. Only the binary installs a subscriber. Adding `tracing` is a dependency decision.

## Modules
<!-- D-MO-03, D-MO-04, D-MO-05, D-MO-07, D-MO-11, D-MO-12 -->
- One concept per module, named for what it is or does in the domain, never `utils`, `helpers`,
  `common`, `misc`, `types` or `manager`. A shared utility module needs a charter (domain-agnostic
  code that could live in std) and a name for its contents (`text_wrap`).
- Create a module when code owns an invariant that privacy should protect, has a nameable
  responsibility used from two or more places, or is platform- or cfg-specific. Not for one caller,
  not for size alone.
- Size is a prompt, not a rule. When adding to a file past about 500 lines of non-test code, look
  for a seam; past about 1000, split it or justify the size in its `//!` docs. A function past about
  100 lines deserves a second look. Keep together code that shares private helpers or must be read
  together.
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
  functions. Import groups: std, external crates, then `crate::`.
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
  that compiles only thanks to a sibling's features passes there.
- Flat `crates/<name>/` layout; the folder name equals the package name, and new crates follow the
  existing name casing (snake_case or kebab-case). Create one with `cargo new crates/<name> --lib`;
  every member has `[lints] workspace = true`.
- Workspace lints can't be overridden per member: use a crate-root
  `#![expect(lint, reason = "...")]` (or `deny`) and repeat it in that crate's examples, tests and
  benches, which are separate crate roots.
