# Embedded and no_std

<!-- D-TL-34, with D-TL-10 (unsafe_policy = deny), D-TL-23 (tracked .cargo/config.toml),
D-TL-27 (profiles), D-WF-06 (feature sets) and D-CC-02 (permissions). The README's
"Embedded / no_std" section links here. -->

Embedded is not a template kind (D-TL-34). Toolchains, runners, linker scripts and HAL features
are specific to each vendor and chip, and the vendors maintain project generators for them. This
template adds what those generators leave out: the agent files, the workflow, the lints and the
`just verify` gate. This file gives the exact edits, in order, for three cases:

1. [A no_std library made with this template](#1-a-no_std-library-made-with-this-template):
   host-testable code, linted for a bare-metal target too.
2. [Firmware from a vendor generator](#2-firmware-from-a-vendor-generator), with this template's
   files layered on: [esp-generate](#esp-generate) for Espressif chips, or
   [knurling's app-template](#knurlings-app-template) for Cortex-M with probe-rs.
3. [Both in one workspace](#3-a-no_std-library-and-firmware-in-one-workspace).

The rules that hold in every case are in [Never on bare metal](#never-on-bare-metal), and what
was run is in [How this was checked](#how-this-was-checked).

## 1. A no_std library made with this template

When: a library that must build without `std` (for firmware, or for dependents that turn default
features off) and whose logic you test on the host. The examples use `riscv32imc-unknown-none-elf`
(ESP32-C3); use your chip's target.

1. Generate a library with `unsafe_policy = deny`, which D-TL-10 recommends for embedded code
   (forbid cannot be overridden at a single site):

   ```sh
   cargo generate rust --name <name> -d kind=lib -d unsafe_policy=deny
   ```

   `customize` can stay false: an advanced value given with `-d` is still honoured (D-CG-06).
   Without the favorite named `rust`, use `--path <template checkout>/template`.
2. rust-toolchain.toml: add the target after `components`:

   ```toml
   # D-TL-34: the bare-metal target, added to the host; `rustup toolchain install` installs both.
   targets = ["riscv32imc-unknown-none-elf"]
   ```

3. Cargo.toml: add the features after `[dependencies]`, and the three import lints at the end of
   `[lints.clippy]`. In a workspace, the features go in the library member's Cargo.toml and the
   lints in the root's `[workspace.lints.clippy]`:

   ```toml
   # D-TL-34: no_std by default for dependents that turn default features off; `alloc` adds what
   # needs a heap and `std` what needs an operating system. Host tests run with all features.
   [features]
   default = ["std"]
   std = ["alloc"]
   alloc = []
   ```

   ```toml
   # D-TL-34: import from core and alloc wherever they have the item, so turning std off cannot
   # break the build.
   std_instead_of_core = "warn"
   std_instead_of_alloc = "warn"
   alloc_instead_of_core = "warn"
   ```

   Keep the print lints: they cost nothing in no_std code and still guard the `std` path.
4. src/lib.rs: make the crate `#![no_std]` and pull in `alloc` behind its feature. The generated
   `greeting` returns a `String`, so it moves behind `alloc`:

   ```rust
   //! `<name>`: replace this line with one sentence on what the crate does.
   //!
   //! The crate is `no_std`. The `alloc` feature adds the items that need a heap, and `std` (a
   //! default feature) the items that need an operating system.
   #![no_std]

   #[cfg(feature = "alloc")]
   extern crate alloc;

   #[cfg(feature = "alloc")]
   use alloc::{format, string::String};

   /// Returns a greeting for `name`.
   ///
   /// # Examples
   ///
   /// ```
   /// use <crate_name>::greeting;
   ///
   /// assert_eq!(greeting("world"), "Hello, world!");
   /// ```
   #[cfg(feature = "alloc")]
   #[must_use]
   pub fn greeting(name: &str) -> String {
       format!("Hello, {name}!")
   }
   ```

   `<crate_name>` is the name with hyphens turned into underscores, as in the generated file.
   Keep the generated `#[cfg(test)] mod tests` below it unchanged. Add
   `#[cfg(feature = "std")] extern crate std;` only when the first `std`-only item arrives: an
   unused `extern crate` fails the gate (`unused_extern_crates`, part of `rust_2018_idioms`).
   Host tests and doctests build with every feature, so they may use `alloc` freely.
5. justfile: name the target after `test_features`, add a recipe after `lint`, and add it to
   `verify`:

   ```just
   # D-TL-34: the bare-metal target the no_std library must build for (also in rust-toolchain.toml).
   target := "riscv32imc-unknown-none-elf"
   ```

   ```just
   # D-TL-34: each no_std configuration is linted for the bare-metal target. Only the library:
   # tests, examples and dev-dependencies need std, so never --all-targets here.
   # Clippy on the library for the bare-metal target, without and with alloc
   lint-target:
       cargo clippy --lib --target {{target}} --no-default-features {{locked}} -- -D warnings
       cargo clippy --lib --target {{target}} --no-default-features --features alloc {{locked}} -- -D warnings
   ```

   ```just
   verify: fmt-check lint lint-target test doc deny
   ```

   In a workspace, add `-p <crate>` to both lines, so other members are not built for the target.
   One line per configuration the firmware uses (D-WF-06); `lint`, `test` and `doc` stay on the
   host with `--all-features`.
6. AGENTS.md, Commands: change the `just verify` line to mention "clippy on the host and, for the
   library, on the bare-metal target", and add to Rust:

   ```markdown
   - The library is `#![no_std]`: use `core::` and `alloc::` paths; `std` only behind the `std` feature. `just lint-target` checks the no_std builds.
   ```

7. CI needs no edit: the `verify` job runs `just verify`, and `rustup toolchain install` installs
   the target that rust-toolchain.toml lists. The lib's `msrv` job checks the host build only.
8. `.claude/settings.json` needs no edit: nothing here has a runner, so `cargo test` stays a host
   command. Add `"Bash(just lint-target *)", "PowerShell(just lint-target *)",` to `allow` if
   agents should run the recipe on its own.

No profiles: a library's profiles do not reach the firmware that depends on it (D-TL-27).

## 2. Firmware from a vendor generator

Generate the firmware with the vendor's tool, then copy this template's files onto it. The
vendor's files that know the chip stay: Cargo.toml (extended below), rust-toolchain.toml,
`.cargo/config.toml`, `build.rs`, `src/`, `tests/` and linker scripts.

### esp-generate

For Espressif chips. The commands follow esp-generate v1.4.0 (released 2026-09-18), checked
against its README and `template/template.yaml`. The installed 1.2.0 used for the check here takes
`--chip esp32c3` instead of `-o esp32c3` and has no `agents` option.

1. Generate the firmware. `agents` writes an AGENTS.md with esp-generate's chip, runner and
   esp-config notes; this guide keeps it as a pointer document:

   ```sh
   esp-generate --headless -o esp32c3 -o probe-rs -o defmt -o embedded-test -o agents <name>
   cd <name>
   mkdir -p docs/dev
   mv AGENTS.md docs/dev/esp.md
   ```

   Leave out `-o ci`: this template's ci.yml replaces it. `esp-generate list-options` lists the
   chips and options.
2. Generate this template with the same name into a temporary directory:

   ```sh
   cargo generate rust --name <name> --destination <temp dir> --vcs none -d kind=app -d unsafe_policy=deny
   ```

   `kind = app` matches the firmware's shape (a library plus a binary); `-d ci=none` leaves CI out
   if you want none.
3. Copy the template's files into the firmware project (Git Bash, from the firmware root):

   ```sh
   t=<temp dir>/<name>
   mkdir -p docs/dev docs/decisions .github/workflows
   cp -r "$t"/AGENTS.md "$t"/CLAUDE.md "$t"/README.md "$t"/CHANGELOG.md "$t"/.claude "$t"/.githooks .
   cp "$t"/justfile "$t"/clippy.toml "$t"/deny.toml "$t"/rustfmt.toml "$t"/.editorconfig "$t"/.gitattributes .
   cp "$t"/docs/dev/workflow.md "$t"/docs/dev/rust-conventions.md docs/dev/
   cp "$t"/docs/decisions/0001-template-baseline.md docs/decisions/
   cp "$t"/.github/workflows/ci.yml .github/workflows/
   cp "$t"/.github/dependabot.yml .github/
   rm -f .github/workflows/rust_ci.yml
   ```

   Do not copy the template's Cargo.toml, Cargo.lock, rust-toolchain.toml, .gitignore, src/ or
   tests/. With `ci = none`, skip the two `.github` copies.
4. clippy.toml: esp-generate ships `.clippy.toml`, and with both files present Clippy reads
   `.clippy.toml` and ignores `clippy.toml`, printing only a warning that does not fail the gate
   (checked). Move the setting and delete the vendor file:

   ```toml
   # D-TL-34: from esp-generate's .clippy.toml, which was deleted: with both files present, Clippy
   # reads .clippy.toml and ignores this one.
   stack-size-threshold = 1024
   ```

   ```sh
   rm .clippy.toml
   ```

5. .gitignore: keep the vendor's and append the Claude Code entries (D-CC-13):

   ```gitignore
   # D-CC-13: personal, machine-local Claude Code files. settings.json and the skills are shared and
   # committed.
   **/.claude/settings.local.json
   CLAUDE.local.md
   .claude/worktrees/
   .claude/agent-memory-local/
   .claude/scheduled_tasks.json
   .claude/scheduled_tasks.lock
   ```

6. rust-toolchain.toml (RISC-V chips): add the components the gate and the rust-analyzer plugin
   need (D-TL-01):

   ```toml
   components = ["rust-src", "rustfmt", "clippy", "rust-analyzer"]  # D-TL-01, D-TL-34
   ```

   Xtensa chips (ESP32, -S2, -S3) use the `esp` toolchain from espup, which rustup can neither
   download nor add components to; leave that file as generated.
7. Cargo.toml:
   - after `version`, add `publish = false` (D-TL-31). Without it cargo-deny treats the
     unlicensed crate as public and rejects it (D-TL-32);
   - copy the `[lints.rust]` and `[lints.clippy]` tables, with their comments, from the temporary
     project's Cargo.toml, and append the three import lints of
     [case 1, step 3](#1-a-no_std-library-made-with-this-template);
   - keep the vendor's profiles and target settings. They are already the embedded profiles of
     D-TL-34 (`opt-level = "s"`, `lto = "fat"`, `codegen-units = 1`, `debug = 2`) and the
     `test = false` / `harness = false` settings that keep `cargo test` from wrapping the
     firmware in libtest.
8. justfile: replace everything from the `# D-WF-06` comment through the `doc` recipe with the
   block below, and in `doctor` replace `cargo nextest --version` with `probe-rs --version`
   (`espflash --version` when the runner is espflash).

   ```just
   # D-TL-34: .cargo/config.toml sets the MCU as the build target, so cargo commands below build for
   # the chip. Its runner flashes the board: `cargo run` and `cargo test` need the hardware, and only
   # the user runs them (`just flash`, `just test-device`).

   # List the recipes
   default:
       @just --list

   # D-TL-14, D-WF-05, D-TL-34: the definition of done. CI runs exactly this recipe.
   # Format check, lints, release build, docs and dependency policy; nothing here touches the board
   verify: fmt-check lint build doc deny

   # Format all code
   fmt:
       cargo fmt --all

   # Fail if any file is not formatted
   fmt-check:
       cargo fmt --all --check

   # D-TL-04, D-TL-12, D-TL-34: the library and binaries for the chip. Never --all-targets on bare
   # metal: test targets and dev-dependencies may need std.
   # Clippy for the chip; warnings are errors
   lint:
       cargo clippy --workspace {{locked}} -- -D warnings

   # D-TL-34: proves that the firmware links.
   # Build the release firmware
   build:
       cargo build --release {{locked}}

   # D-TL-34: flashes the board through the runner in .cargo/config.toml. The user runs this.
   # Flash the release firmware and show its log (needs the board)
   flash:
       cargo run --release

   # D-TL-34: on-device tests (embedded-test); flashes the board. The user runs this.
   # Run the tests on the board (needs the board)
   test-device:
       cargo test

   # Build the docs; rustdoc warnings are errors
   doc:
       cargo doc --workspace --no-deps {{locked}}
   ```

   A chip-feature combination the gate does not build goes under "Known-broken" in AGENTS.md
   (D-WF-06).
9. `.claude/settings.json` (D-CC-02):
   - delete from `allow` the pairs for `cargo test *`, `cargo nextest *`, `just test *` and
     `just test-one *`; add `"Bash(just build *)", "PowerShell(just build *)",`;
   - add to `ask`, after `cargo run`:

     ```json
           "Bash(cargo test *)", "PowerShell(cargo test *)",
           "Bash(cargo nextest *)", "PowerShell(cargo nextest *)",
           "Bash(cargo embed *)", "PowerShell(cargo embed *)",
           "Bash(cargo flash *)", "PowerShell(cargo flash *)",
           "Bash(cargo espflash *)", "PowerShell(cargo espflash *)",
           "Bash(probe-rs *)", "PowerShell(probe-rs *)",
           "Bash(espflash *)", "PowerShell(espflash *)",
           "Bash(just flash *)", "PowerShell(just flash *)",
           "Bash(just test-device *)", "PowerShell(just test-device *)",
     ```

   An ask rule prompts even in auto mode, where a command missing from every list could be
   approved by the classifier; that is why flashing commands go in `ask` rather than staying
   unlisted. `cargo run *` is already an ask rule. `.cargo/` is a protected path, but in auto
   mode the classifier, not you, decides on writes there. To be asked about every runner change
   Claude makes with its file tools, also add `"Edit(.cargo/**)",` to `ask`; as an ask rule it
   matches a `.cargo` folder at any depth. A shell write there (a redirect, `tee`, a script) is
   not matched by ask rules and still reaches the classifier.
10. AGENTS.md (it stays well under 150 lines; 101 in the check, before v0.2.0's rules):
    - Commands: replace the first four bullets with

      ```markdown
      - `just verify` is the definition of done: format check, clippy for the chip with warnings denied, the release build, rustdoc with warnings denied, cargo-deny. CI runs the same recipe.
      - While iterating: `just fmt`, `just lint`, `just build`, `just doc`. `just doctor` prints the tool versions.
      - The build target is the chip (.cargo/config.toml), and its runner flashes the board: never run `cargo run`, `cargo test`, `just flash` or `just test-device`; ask the user to.
      - Run one cargo command at a time. Don't run `cargo clean` unless asked.
      ```

    - Done means: replace the smoke-run bullet with

      ```markdown
      - After changes to peripherals, wiring or startup, the user ran the firmware on the board; until then the report says it was not run on hardware.
      ```

    - Rust: after the `main.rs` line, add

      ```markdown
      - The crate is `#![no_std]`: use `core::` and `alloc::` paths, never `std`. Keep HAL features and examples matched to the chip in Cargo.toml.
      ```

    - Where to look: add

      ```markdown
      - docs/dev/esp.md: chip, runner, logging and esp-config notes from esp-generate. Read it before changing HAL features, .cargo/config.toml or the runner.
      ```

11. `.claude/skills/verify/SKILL.md`, description: replace "nextest and doctests" with "the
    release build". README.md, Getting started: list probe-rs (or espflash) instead of
    cargo-nextest, and replace the description TODO.
12. ci.yml: delete the `NEXTEST_PROFILE: ci` line and its comment from `env`, and
    `cargo-nextest@0.9.137,` from the `verify` job's `tool:` list. For RISC-V chips,
    `rustup toolchain install` reads the vendor's rust-toolchain.toml, target and components
    included. For Xtensa chips, replace the "Install the pinned toolchain" step in both jobs
    (`advisories` runs cargo too) with:

    ```yaml
          # D-TL-34: Xtensa chips need Espressif's `esp` toolchain, which rustup cannot download.
          - uses: esp-rs/xtensa-toolchain@ec6d36527049a7f4fb2cb0c1a644668c1bb8a2a4 # v1.7.0
            with:
              default: true
              buildtargets: esp32
              ldproxy: false
    ```

    `buildtargets` names the chip (`esp32`, `esp32s2` or `esp32s3`); `ldproxy` is only needed
    for `std` projects.
13. Run `just verify` and fix what the template's lints find in the generated code. For example,
    the `src/bin/main.rs` that esp-generate 1.2.0 wrote uses
    `#[allow(clippy::large_stack_frames, ...)]`, which `allow_attributes` flags: make it
    `#[expect(...)]` if the lint fires there, or remove it. Each fix follows AGENTS.md
    (`#[expect(lint, reason = "...")]` at the narrowest scope). Not run here.
14. Record the layering in an ADR (`docs/decisions/0002-...`) that supersedes the parts of
    ADR 0001 it changes: the generator and its version, the chip, and the recipes and permissions
    above. Then make the first commit, as the template README describes.

rust-analyzer checks the target that `[build] target` in `.cargo/config.toml` names, which is
what the Claude Code plugin needs. Its default check runs over all targets; if tests cause
spurious errors for the chip, editor users set `rust-analyzer.cargo.allTargets = false`, as
esp-generate's editor options do. The Claude Code plugin's handling of that setting was not
checked.

### knurling's app-template

For Cortex-M chips with probe-rs, defmt and flip-link. The differences from esp-generate:

1. Generate, then fill in its TODOs (chip in `.cargo/config.toml`'s runner, target, HAL
   dependency) as its README describes; it needs `cargo install flip-link` and probe-rs:

   ```sh
   cargo generate --git https://github.com/knurling-rs/app-template --branch main --name <name>
   ```

2. It ships no rust-toolchain.toml: copy the template's and add the target that
   `.cargo/config.toml` names, for example:

   ```toml
   targets = ["thumbv7em-none-eabihf"]
   ```

3. Copy the same files as in [esp-generate step 3](#esp-generate); the template's README.md
   replaces the app-template's, which documents the template itself. There is no AGENTS.md or
   `.clippy.toml` to move. Apply steps 5, 7 to 11, the nextest part of 12, and 13 to 14; in
   AGENTS.md, leave out the docs/dev/esp.md line.
4. Its `.cargo/config.toml` defines the aliases `rb` (`run --bin`) and `rrb`
   (`run --release --bin`), which flash too, and which the `cargo run *` rule does not match. Add
   to `ask`:

   ```json
         "Bash(cargo rb *)", "PowerShell(cargo rb *)",
         "Bash(cargo rrb *)", "PowerShell(cargo rrb *)",
   ```

5. Its library has `harness = false` and on-device tests (defmt-test), so `cargo test` flashes
   here too; `just test-device` stays as above.
6. CI and every machine that runs `just build` need flip-link, the linker its
   `.cargo/config.toml` names: add a step `- run: cargo install --locked flip-link` before
   `just verify` in ci.yml, and the same command to README.md.

Not generated or run here; the files were read from the repository's main branch with `gh api`
(last push 2025-08-19).

## 3. A no_std library and firmware in one workspace

When: host-tested logic in its own crate next to the firmware crate (the layout D-MO-08 calls a
boundary the compiler should enforce). Two Cargo facts shape it:
- `.cargo/config.toml` is read from the directory cargo runs in and its parents, not from member
  crates. A firmware crate's `[build] target` therefore has to sit at the workspace root, where it
  applies to every member.
- Features unify across a workspace build, so a no_std crate built together with a `std` member
  gets `std` turned on. Lint it alone (`-p`), as `lint-target` in case 1 does.

With `[build] target` at the root, the host crate's tests need an explicit host target. This
recipe passed, locally and with `CI` set, in a probe crate with a firmware-style `[build] target`
(Cargo 1.99, nextest 0.9.137), where a plain `cargo nextest run` failed with "can't find crate
for `test`":

```just
# D-TL-34: [build] target is the chip, so host tests name the host target explicitly.
# Unit, integration and doc tests of the host-testable crate
test-host:
    cargo nextest run --target host-tuple -p <core> --all-features {{locked}}
    cargo test --doc --target host-tuple -p <core> --all-features {{locked}}
```

and for its host lint, `cargo clippy --target host-tuple -p <core> --all-targets --all-features
{{locked}} -- -D warnings`. Add `test-host` to `verify` and allow it in settings.json
(`"Bash(just test-host *)", "PowerShell(just test-host *)",`). If this gets awkward, keep the
firmware in a workspace of its own and depend on the library by path; that is the simpler layout.

## Never on bare metal

- `--all-targets` with the chip as target: test targets and dev-dependencies need `std` (a probe
  failed with "can't find crate for `test`" and "for `std`").
- `--all-features` when features select the chip or HAL: they exclude each other (D-WF-06).
- `cargo run`, `cargo test` (with a runner), `cargo embed`, `cargo flash`, probe-rs or espflash
  without the user: they flash and reset a device. They are ask rules, never allow rules.
- `unsafe_policy = forbid` in firmware: a single site that needs `unsafe` could not be allowed
  (D-TL-10).
- The template's Bevy or app profiles: firmware wants the vendor's (`opt-level = "s"` even in
  dev).

## How this was checked

On 2026-10-03, on Windows 11 with Rust 1.99.0 stable, just 1.58.0, cargo-nextest 0.9.137,
cargo-deny 0.19.8, esp-generate 1.2.0 and cargo-generate 0.23.7, offline from the local crate
cache.

| Step | How |
|---|---|
| Case 1, all steps | A lib generated with `-d unsafe_policy=deny` (`unsafe_code = "deny"` rendered) and edited as above: `just verify` passed, running clippy on the host and twice for `riscv32imc-unknown-none-elf`, the host tests, the doctest, docs and cargo-deny |
| Case 1, lints | A negative probe fired `std_instead_of_core`, `std_instead_of_alloc` and `alloc_instead_of_core`; the three lints exist in Clippy 1.85, 1.96 and 1.99 |
| `--all-targets` on bare metal | Failed with "can't find crate for `test`" |
| Case 3, `test-host` recipe and host clippy | Passed (also with `CI=true`) with `[build] target = "riscv32imc-unknown-none-elf"` in `.cargo/config.toml`; plain `cargo nextest run` failed there |
| esp-generate layering | A firmware project from esp-generate 1.2.0 (`--chip esp32c3 -o probe-rs -o defmt -o embedded-test -o ci`), with the template's files layered on as in steps 3 to 12: every TOML file parsed, settings.json passed the claude-code-settings schema and PowerShell's `ConvertFrom-Json`, ci.yml and dependabot.yml passed their SchemaStore schemas, `just --summary` and `just -n verify` showed the recipes, every `just` recipe named in AGENTS.md, CLAUDE.md and the skills existed, AGENTS.md had 101 lines, and the vendor's Rust sources passed `rustfmt --check` with the template's rustfmt.toml |
| Two Clippy config files | With both `clippy.toml` and `.clippy.toml`, Clippy used `.clippy.toml` and `cargo clippy -- -D warnings` still exited 0 |
| Firmware build, lint and flash | Not run: the esp-hal crates are not in the local cache, and nothing was downloaded |
| esp-generate v1.4.0 options, knurling app-template, xtensa-toolchain | Read from the repositories with `gh api`; not run |
