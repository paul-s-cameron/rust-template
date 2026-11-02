# rust-template

<!-- D-DL-01: what the template is, how to use it, and every decision with its reason. The index
format is specified in docs/maintaining.md, "Decision log formats"; `just check-decisions` checks
it. -->

A [cargo-generate](https://cargo-generate.github.io/cargo-generate/) template for new Rust
projects: a command-line application, a library or a Bevy game, as one package or as a workspace.
Each generated project has one definition of done (`just verify`), lint tables, a pinned
toolchain, cargo-deny and CI. It also ships the agent instructions (`AGENTS.md`, `CLAUDE.md`,
`docs/dev/`) and the Claude Code configuration that define how coding agents plan, edit, check
and commit in it.

The developer has made Rust their main language, and every new project starts from this template.
Its choices were researched once, from primary documentation, the developer's own repositories and
measurements on their code, and are recorded here. This README lists every decision with its
reason in one row, and [docs/decisions/](docs/decisions/) holds the full record of each. A new
Claude session or a person can read this file to learn what was built and why.

The file is longer than one read for an agent. Sections 1 to 10 are the guide. The decision index
comes last and is most of the file: read it one area table at a time (each starts at a
`### <area>:` heading and stands on its own), or search for a decision ID such as `D-TL-01`.

Status: version 0.1.0 is commit a124d46 (its `v0.1.0` tag is the maintainer's to add; ADR 0001's
record links need the tags); version 0.2.0 is in progress ([CHANGELOG.md](CHANGELOG.md)). Checked on Windows 11 with cargo-generate 0.23.7;
[Known limitations](#known-limitations) lists what has not run yet.

Contents:
1. [Quick start](#quick-start)
2. [Options](#options)
3. [What you get](#what-you-get)
4. [How the agent workflow works](#how-the-agent-workflow-works)
5. [Customising](#customising)
6. [Embedded / no_std](#embedded--no_std)
7. [Updating a generated project](#updating-a-generated-project)
8. [Personal setup](#personal-setup)
9. [Maintaining](#maintaining)
10. [Known limitations](#known-limitations)
11. [Decision index](#decision-index)

## Quick start

### Prerequisites

| Tool | Needed for | Install |
|---|---|---|
| Rust through [rustup](https://rustup.rs/) | the toolchain each project pins | rustup's installer |
| [cargo-generate](https://cargo-generate.github.io/cargo-generate/) 0.23.7 or later | generating a project | `cargo install --locked cargo-generate` |
| [just](https://just.systems/) | every recipe, `just verify` included | `cargo install --locked just@1.58.0` |
| [cargo-nextest](https://nexte.st/) | `just test` | `cargo install --locked cargo-nextest@0.9.137` |
| [cargo-deny](https://embarkstudios.github.io/cargo-deny/) | `just deny`, `just audit` | `cargo install --locked cargo-deny@0.19.8` |
| [Git for Windows](https://gitforwindows.org/), on Windows only | the git hook, the `check` Stop hook, Claude Code's Bash tool | its installer |

Every check ran with cargo-generate 0.23.7, just 1.58.0, cargo-nextest 0.9.137 and cargo-deny
0.19.8; a generated project's README installs, and its CI pins, the same versions of the last three
(D-TL-29). Claude Code users install
the rust-analyzer plugin once: `/plugin install rust-analyzer-lsp@claude-plugins-official`.
Generated settings enable it but cannot install it (D-CC-01).

### Generate a project

Interactively:

```sh
cargo generate --git https://github.com/paul-s-cameron/rust-template template --name my-app
```

`--git` takes the repository's URL, or a local checkout's path, and `template` names the payload
folder. cargo-generate clones the last commit of the default branch (of a local checkout, its
checked-out branch), so try uncommitted template edits with `just preview` or
`--path <checkout>/template`. Never pass a bare `--path <checkout>`: it copies the whole checkout
first, built `preview/` projects and Claude Code worktrees included (D-CG-02).

cargo-generate asks four questions, each with its default preselected: the kind, the layout, the
module file style, and whether to customise the nine advanced options. The spelling of the name
sets the crate name's casing: `my_app` stays snake_case, anything else becomes kebab-case
(D-MO-10). The name must be a valid crate name: generation stops on one that starts with a digit,
is a Rust keyword or a reserved name such as `test`, `std` or `build`, or holds characters other
than ASCII letters, digits, `-` and `_`; `--force`, which keeps a name as typed, works only for a
name already in lowercase snake_case or kebab-case (D-CG-13). `--lib` is a shortcut for
`kind = lib` (D-CG-07).

Without prompts, `--silent` takes the default of every value that is not given:

```sh
cargo generate --git https://github.com/paul-s-cameron/rust-template template \
    --name my_lib --silent -d kind=lib -d layout=workspace
cargo generate --git https://github.com/paul-s-cameron/rust-template template \
    --name my-tool --silent -d commit_policy=per-feature -d ci=linux+windows
```

An advanced option given with `-d` applies while `customize` stays `false`, and an invalid value
stops generation with a message that names it (D-CG-06). A stopped generation still creates the
project folder (the path on its `Destination:` line, for example `my-app`) and leaves it empty.
Running again with the same name then fails with `Target directory already exists, aborting!`,
even with `--overwrite` or `--force`. Remove the folder first: `rmdir my-app` works in PowerShell
and Git Bash, and in Git Bash it refuses a folder that is not empty.

Generate outside any Cargo workspace, that is, below no directory whose Cargo.toml has a
`[workspace]` table (checked with cargo-generate 0.23.7 and Cargo 1.99):
- Directly below a workspace root that lists `members`, cargo-generate adds a single-layout
  project to them and prints "Project added as member to workspace". It rewrites that Cargo.toml,
  dropping its comments, and skips `git init`; Cargo then uses the host's Cargo.lock and target
  directory and ignores a Bevy project's profiles. A workspace-layout project stops there with "No
  [package] section found" after its files are written, and no repository is created.
- Anywhere else inside a workspace that does not list it, `--no-workspace` included, every cargo
  command in a single-layout project fails with "current package believes it's in a workspace
  when it's not" ([cargo#9922](https://github.com/rust-lang/cargo/issues/9922)). `--no-workspace`
  only prevents the manifest rewrite; a workspace-layout project builds, being a workspace itself.

To add a crate to an existing workspace, run `cargo new crates/<name> --lib` in it instead.

### Preset your preferences once

A cargo-generate favorite shortens the command and pins personal values for this template only
(D-CG-15). Put this in `~/.cargo/cargo-generate.toml`:

```toml
# ~/.cargo/cargo-generate.toml  (C:\Users\tuples\.cargo\cargo-generate.toml)
[favorites.rust]
description = "Rust project template"
git = "https://github.com/paul-s-cameron/rust-template"   # or a local checkout's path
subfolder = "template"
vcs = "Git"

[favorites.rust.values]
module_style = "mod_rs"   # your majority style
branch_model = "trunk"    # works although customize stays false
```

Then run `cargo generate rust --name my_game -d kind=bevy`, or `cargo generate rust` to be asked.
Values the favorite supplies are never asked for: with the block above, cargo-generate asks only
for the kind, the layout and `customize` (checked with cargo-generate 0.23.7). Like `--git`, the
favorite generates from the last commit of the default branch, or of a local checkout's
checked-out branch (D-CG-02). The two values are the developer's own: `mod_rs` since 2026-10-03,
and `trunk` with experiment branches since 2026-10-05; a developer who mostly makes Bevy games
adds `layout = "workspace"` (D-MO-06); what goes in the file is each developer's choice.

### After generating

```sh
cd my-app
just setup            # rustup toolchain install: downloads the pinned toolchain if it is missing
just doctor           # prints the version of every tool the gate needs
just verify           # the definition of done: format, lints, docs, dependency policy, tests
git add -A
git add --chmod=+x .githooks/pre-commit
git commit -m "Initial commit from rust-template v0.2.0"
just install-hooks    # optional: a format check before each commit (D-TL-30)
```

- `just setup` downloads the toolchain that `rust-toolchain.toml` pins, `1.99.0` by default. An
  installed `stable` of the same version does not count, so expect one download per machine. Any
  first cargo command would download it too, unless `RUSTUP_AUTO_INSTALL=0` (D-TL-01, D-TL-29).
- cargo-generate creates the git repository but no commit (D-CG-14), except with `--init` or
  `--vcs none`, inside another git repository (it reuses that one, while still printing
  "Initializing a fresh Git repository") or when the project joins a Cargo workspace. Pass
  `--force-git-init` when generating, or run `git init` in the project before `git add`; the
  generated README's First commit section says the same. Until the first commit exists, AGENTS.md
  step 2 tells an agent to stop and ask for it.
- The second `git add` keeps the hook executable in clones on Linux and macOS, because Git for
  Windows records mode 100644.
- The first build writes `Cargo.lock` (no kind ships one, D-TL-38), so `just verify` runs before
  `git add` and the lock is in the first commit (D-TL-15).
- The first branch is the template checkout's branch (`main` today) when you generate through the
  favorite or `--git <repository> template`, and git's `init.defaultBranch` (`master` on this
  machine) with `--path <repository>/template`. The agent files say "the default branch" either
  way.

## Options

### Placeholders

The first four are asked every time, in this order; the next nine only when `customize` is
`true`. `preset` means the chosen kind's value from the [preset table](#presets-per-kind).

| Placeholder | Prompt | Choices (default first) | Default | What it changes | Decision |
|---|---|---|---|---|---|
| `project-name` (built in) | Project Name | free text, a valid crate name | none | crate and folder name; typed snake_case is kept, anything else becomes kebab-case | D-MO-10, D-CG-13 |
| `kind` | Project kind (app = library + thin main.rs; lib = library only; bevy = Bevy game) | `app`, `lib`, `bevy` | `app` | `src/main.rs` for app and bevy; the preset row; the Bevy dependency, feature, profiles, lint delta, CI steps and AGENTS.md section; `anyhow` for app and bevy | D-MO-09, D-TL-28, D-TL-38 |
| `layout` | Layout (single = one package at the root; workspace = virtual root + crates/\<name\>) | `single`, `workspace` | `single` | one package at the root, or a virtual workspace with the package in `crates/<name>/`; AGENTS.md's new-crate, workspace-lints and Crates lines; `workspace` is recommended for a Bevy game (Kinds) | D-MO-06 |
| `module_style` | Module file style for a module with children (self_named = foo.rs + foo/; mod_rs = foo/mod.rs) | `self_named`, `mod_rs` | `self_named` | which Clippy module-style lint is on; AGENTS.md's module line | D-MO-01 |
| `customize` | Customize advanced options? (false = the defaults for the chosen kind) | `false`, `true` | `false` | asks the nine options below | D-CG-04 |
| `lint_profile` | Clippy profile (preset = the kind's default; strict = pedantic group on) | `preset`, `strict`, `standard` | `preset` | the Clippy lint table | D-TL-05 |
| `unsafe_policy` | unsafe code (preset = the kind's default; forbid = never; deny = allowed with #[expect] + SAFETY comment) | `preset`, `forbid`, `deny` | `preset` | the `unsafe_code` level; with `deny`, AGENTS.md's unsafe line | D-TL-10 |
| `license` | License (preset = the kind's default; proprietary = no license field or files) | `preset`, `proprietary`, `MIT OR Apache-2.0`, `MIT`, `Apache-2.0`, `Prosperity-3.0.0` | `preset` | the manifest's `license` or `license-file`; the LICENSE files; the README's License section | D-TL-32 |
| `commit_policy` | When may the agent commit? (preset = the kind's default) | `preset`, `ask`, `per-feature`, `never` | `preset` | where the `git commit` permission rules sit; AGENTS.md step 10 | D-WF-10 |
| `commit_style` | Commit message style (preset = the kind's default) | `preset`, `plain`, `conventional` | `preset` | AGENTS.md step 10; workflow.md section 6 | D-WF-11 |
| `branch_model` | Branch model (preset = the kind's default) | `preset`, `feature`, `dev`, `trunk` | `preset` | AGENTS.md steps 2, 4 and 10; workflow.md sections 1 and 2; the branch-switch allow rules | D-WF-12 |
| `ci` | GitHub Actions CI (preset = the kind's default; none = no workflow and no Dependabot) | `preset`, `linux`, `linux+windows`, `none` | `preset` | the CI operating systems; `none` removes `.github/` and the text that refers to CI | D-TL-24, D-TL-25 |
| `stop_hook` | Claude Code Stop hook (preset = the kind's default; fmt = cargo fmt; check = fmt + cargo check gate) | `preset`, `off`, `fmt`, `check` | `preset` | the `hooks` key in settings.json; `.claude/hooks/stop-check.sh`; a CLAUDE.md line | D-CC-08 |
| `rust_toolchain` | rust-toolchain.toml channel (preset = the kind's default; an exact version is recommended) | free text: `stable`, `beta`, `nightly`, `nightly-YYYY-MM-DD`, `x.y` or `x.y.z` (1.85 or later; for bevy, Bevy's `rust-version` or later) | `preset` | the pinned channel; the derived `rust-version` | D-TL-01 |

`template/pre.rhai` also derives four values that are never asked: `missing_docs` (D-TL-05),
`rust_version` and `msrv_job` (D-TL-02), and `template_version` (D-CG-18).

### Presets per kind

The only copy of the defaults is the preset table in `template/pre.rhai`; the test matrix keeps an
independent copy as its oracle (D-CG-04).

| Value | app | lib | bevy |
|---|---|---|---|
| `lint_profile` | `strict` | `strict` | `standard` |
| `unsafe_policy` | `forbid` | `forbid` | `forbid` |
| `license` | `proprietary` | `MIT OR Apache-2.0` | `proprietary` |
| `commit_policy` | `ask` | `ask` | `ask` |
| `commit_style` | `plain` | `plain` | `plain` |
| `branch_model` | `feature` | `feature` | `feature` |
| `ci` | `linux` | `linux+windows` | `linux` |
| `stop_hook` | `off` | `off` | `off` |
| `rust_toolchain` | `1.99.0` | `1.99.0` | `1.99.0` |
| `missing_docs` (derived) | `allow` | `warn` | `allow` |
| `rust_version` (derived) | the pin's major.minor; `1.85` for a channel name | `1.85` | the pin's major.minor; `1.95` (Bevy 0.19.1's) for a channel name |
| `msrv_job` (derived) | `off` | `on` | `off` |
| `template_version` (derived) | `0.1.0` | `0.1.0` | `0.1.0` |

### Where values come from

cargo-generate applies values in this order, the later winning (checked with cargo-generate 0.23.7
on every matrix run, by row `v01`, D-CG-15):

1. The template default (`preset` for the advanced options).
2. `[values]` in `~/.cargo/cargo-generate.toml`.
3. The favorite's `[favorites.<name>.values]`.
4. The file named by `CARGO_GENERATE_TEMPLATE_VALUES_FILE`. The name in cargo-generate's book,
   `CARGO_GENERATE_TEMPLATE_VALUES`, does nothing.
5. `CARGO_GENERATE_VALUE_<NAME>` environment variables.
6. `--values-file`, a TOML file with a `[values]` table.
7. `--define` (`-d`).

A value supplied in any of these ways is not asked for. `pre.rhai` fills an advanced option only
when it is unset or `preset`, so a supplied value always survives; it then validates every value
and aborts on a bad one (D-CG-06). Two exceptions: `--lib` beats `-d kind=app`, because the init
hook runs before supplied values are applied (D-CG-07), and `template_version` is always the
version of the template doing the rendering (D-CG-18).

## What you get

### Single layout (`kind = app`, the default)

```text
my-app/
├── .claude/
│   ├── settings.json             permissions, optional Stop hook, worktree base, rust-analyzer plugin
│   ├── hooks/stop-check.sh       only with stop_hook = check
│   └── skills/
│       ├── verify/SKILL.md       step 8: just fmt, just verify, one Verified: line
│       └── feature/SKILL.md      /feature <goal>: the user's way to start T2/T3 work
├── .config/nextest.toml          nextest's ci profile: no fail-fast, hung tests killed after 5 minutes
├── .github/                      absent with ci = none
│   ├── workflows/ci.yml          just verify on every push and pull request; weekly advisories
│   └── dependabot.yml            monthly grouped updates of crates, actions and the toolchain
├── .githooks/pre-commit          cargo fmt --all --check; off until just install-hooks
├── docs/
│   ├── dev/workflow.md           tiers, step detail, plan and ADR templates, review, commit format
│   ├── dev/rust-conventions.md   errors, API, docs, tests, dependencies, modules, crates
│   └── decisions/0001-template-baseline.md
│                                 ADR: template version, every option value, a [values] block
├── src/
│   ├── lib.rs                    the code: a documented pub fn with a doctest and a unit test
│   └── main.rs                   thin binary that calls the library
├── tests/it/main.rs              the one integration-test binary
├── .editorconfig                 UTF-8, LF, final newline, 4-space indent
├── .gitattributes                LF in every checkout, Rust diff driver, CRLF for .cmd and .bat
├── .gitignore                    /target and the personal Claude Code files
├── AGENTS.md                     instructions for every agent: commands, tiers, steps, conduct, Rust
├── CLAUDE.md                     @AGENTS.md plus the Claude Code mechanics
├── CHANGELOG.md                  Keep a Changelog, starting with [Unreleased]
├── README.md                     a TODO description, getting started, first commit, conventions
├── Cargo.toml                    the package: thiserror and anyhow, publish = false, lint tables at warn
├── clippy.toml                   unwrap, expect and printing allowed in tests
├── deny.toml                     licence allow-list, bans, crates.io as the only source
├── rustfmt.toml                  style_edition = "2024" and nothing else
├── rust-toolchain.toml           the exact pin, with rustfmt, clippy and rust-analyzer
└── justfile                      verify, fmt, fmt-check, lint, test, test-one, doc, deny, audit,
                                  doctor, setup, install-hooks
```

The app default is `proprietary`, so it has no LICENSE file. `MIT OR Apache-2.0` adds
`LICENSE-MIT` and `LICENSE-APACHE`, `MIT` and `Apache-2.0` one of them, and `Prosperity-3.0.0`
adds `LICENSE.md`.

### Workspace layout

```text
my-app/
├── Cargo.toml                    virtual root: resolver 3, members = ["crates/*"], [workspace.package],
│                                 [workspace.dependencies], [workspace.lints], the profiles for
│                                 kind = bevy only, a commented default-members stanza
├── crates/
│   └── my-app/
│       ├── Cargo.toml            [package] name, every other field .workspace = true,
│       │                         [lints] workspace = true
│       ├── src/lib.rs, src/main.rs
│       └── tests/it/main.rs
└── every other file of the single layout, at the root
```

AGENTS.md gains the new-crate command, the rule that lints live only in `[workspace.lints]`, and a
`## Crates` section with one line per crate.

### Kinds

| | app | lib | bevy |
|---|---|---|---|
| `src/main.rs` | thin, prints a greeting | none | runs the `App` with `DefaultPlugins` |
| `src/lib.rs` | `greeting` with doctest and test | the same | `plugin` (spawns a `Camera2d`) and a `MinimalPlugins` test |
| dependencies | `thiserror`, `anyhow` | `thiserror` | `thiserror`, `anyhow`, `bevy` |
| `Cargo.lock` | written by the first build | written by the first build | written by the first build |
| recommended `layout` | `single` | `single` | `workspace`: a game outgrows one package early, as its simulation crates must build without the renderer (one project converted the day it was generated); generate with `-d layout=workspace` or pin it in your favorite |
| licence | none | `MIT OR Apache-2.0` | none |
| `rust-version` | the pin's major.minor | `1.85` | the pin's major.minor |
| lints | `strict` | `strict` plus `missing_docs` | `standard` plus the Bevy delta |
| CI | Linux; job timeouts of 30 minutes (advisories 10) | Linux and Windows, plus an `msrv` job (20 minutes) | Linux, Bevy's system libraries, 40-minute timeouts |
| Bevy additions | | | `bevy = "0.19"`; a `dev` feature for dynamic linking and dev tools, run by `just dev`; dev, release and `ci` profiles; AGENTS.md's Bevy section; README notes |

Not shipped on purpose: `.cargo/config.toml` (D-TL-23), `.claude/agents/` (D-CC-11),
`.claude/rules/` (D-AG-06), `.mcp.json` (D-CC-01), `ARCHITECTURE.md` (D-AG-07), an AI
contribution policy (D-AG-11), and `docs/plans/`, which the first plan creates (D-WF-03).

## How the agent workflow works

`CLAUDE.md` imports `AGENTS.md`, so Claude Code loads it in every session, and other agents read
`AGENTS.md` directly (D-AG-01). It stays within 150 lines in every option combination; the default
render is 103 lines and the longest variant 120, about 4.3k tokens for the default by a
character-based estimate (v0.1.0: 98 lines, about 2.5k) (D-AG-02). Before any task that changes the repository, the agent states
the task's tier in one line, and the tier decides which of the eleven steps run (D-WF-01,
D-WF-02). Any T3 signal makes it T3; otherwise it is T0 or T1 when all of that tier's signals fit,
else T2, and the higher of two tiers when unsure:

| Tier | Signals | Steps |
|---|---|---|
| T0 trivial | one file, no behaviour change, the diff fits in one sentence | 2, 6, 8, 10, 11 |
| T1 small | about three files or fewer, obvious approach, no new dependency or public API | 1-3, 5-8, 10, 11 |
| T2 feature | several files, real design choices, a new dependency or public API, a bug of unclear cause | all |
| T3 architecture | crate layout, a data format other programs read or a breaking change to a saved or shared format, breaking API, cross-cutting refactor | all; the plan adds options and an ADR |

Public API is every new `pub` item in a library; in an app or game, whose library serves only
`main.rs` and its tests, it is what users see: arguments, output, file and save formats (D-MO-07).

The steps: 1 Intake, 2 Orient, 3 Plan, 4 Prepare, 5 Red, 6 Green, 7 Tidy, 8 Verify, 9 Review,
10 Commit, 11 Report and record. Step 2 stops in a repository without a first commit and, for T1
to T3, records which checks already fail (D-CG-14, D-WF-02). T2 and T3 write a dated plan file
with its base commit and stop until the user approves it (D-WF-03). The agent stops and re-tiers
when the work grows. `docs/dev/workflow.md` holds the detail and is read before T2/T3 work;
`docs/dev/rust-conventions.md` before adding a module folder, crate or dependency (D-AG-06).

Two skills package the workflow for Claude Code. `verify` formats (asking first when that would
touch the user's uncommitted files), runs `just verify` and reports one `Verified:` line that also
goes into the commit message; Claude Code's built-in commit instructions (2.1.286 or later) tell
Claude to run it before each commit, and it reuses a green run when nothing changed (D-CC-05).
`/feature <goal>` is a user-only entry to T2/T3 work (D-CC-06).

Gates:

| Gate | When it runs | Binds | Decisions |
|---|---|---|---|
| `[lints.rust]` in Cargo.toml | every build; warnings fail only at the gate (`just lint`, `just test`, `just doc`) | everyone | D-TL-04, D-TL-05, D-TL-12 |
| `[lints.clippy]`, clippy.toml, rustfmt.toml | `just lint`; `just fmt` and `just fmt-check` | everyone | D-TL-05, D-TL-08, D-TL-11 |
| rust-analyzer plugin | after each edit | Claude Code, once each user has installed the plugin | D-CC-09 |
| `verify` skill (`just verify`) | before each commit that is not docs- or tests-only, and on request | Claude Code | D-CC-05 |
| `just verify` in CI | every push and pull request, unless `ci = none` | everyone | D-TL-24 |
| Permission rules | every tool call | Claude Code | D-CC-02, D-WF-10 |
| Opt-in: pre-commit format check, Stop hook | each commit; each turn | whoever turns them on | D-TL-30, D-CC-08 |

What is deliberately not automated, and why:
- No hooks by default. Per-turn hooks cost time on every turn, a blocking check fights the
  deliberate red step of test-first work, and formatting in the middle of a change caused stale
  edits (D-CC-08, D-CC-09).
- No tier-reminder hook and no model-invocable workflow skill. The always-loaded tier table is the
  channel; the reminder is a documented fallback for when tiering is seen to be skipped (D-CC-07).
- No custom subagents and no plan-mode plans: a fresh general-purpose subagent, given the plan and
  its base commit, reviews, and step 3 writes the plan file itself; a plan approved on leaving plan
  mode is saved there unchanged (D-CC-11, D-CC-10).
- The judgement half of the workflow (test-first, review, scope, honest reports) is instruction
  only. CI cannot run Claude without secrets, so the adherence protocol checks it by hand after
  releases and upgrades (D-WF-05, D-WF-16).
- The agent asks before committing by default and never pushes, merges or opens a pull request
  unasked (D-WF-10). In Claude Code, ask rules prompt even in auto mode: `cargo add`, `remove`,
  `update` and `install`, `cargo run` (and `just dev` for Bevy), `git push`, `git switch` with
  `-f`, `--force` or `--discard-changes` and `git checkout` with `-f` or `--force`, `cargo publish`,
  `yank` and `owner`, `git commit` when `commit_policy = ask`, and edits to the justfile,
  clippy.toml, rustfmt.toml, deny.toml, rust-toolchain.toml and `.github/workflows/**` (D-CC-02,
  D-WF-10). Edits to Cargo.toml (its dependency and `[lints]` tables), `.config/nextest.toml`,
  `.githooks/pre-commit` and `.github/dependabot.yml` have no rule: auto mode applies them without
  a prompt, so AGENTS.md's Boundaries are the only control there (D-CC-02, D-TL-05, D-WF-07).
  Writes to `.claude/` are protected-path writes: Manual mode prompts for each, while auto mode
  leaves them to its classifier (D-CC-02).
- Security advisories never block the gate; the weekly CI run fails, and so notifies, on a new
  one (D-TL-18).

## Customising

The template ships a small default and documents everything else as an edit made after
generating. [docs/customising.md](docs/customising.md) gives each edit with its exact snippet, the
other files it touches and how it was checked. Lasting changes get an ADR that supersedes the
matching part of ADR 0001.

- [Profiles](docs/customising.md#profiles) (D-TL-27): optimised dependencies in dev builds,
  line-table debug information, release LTO with one codegen unit, `panic = "abort"` for
  applications, a profiling profile.
- [Lints and formatting](docs/customising.md#lints-and-formatting): nightly import grouping, which
  also moves `just fmt`, CI and the hooks to a pinned nightly (D-TL-11); `unreachable_pub` off
  (D-MO-07); `expect_used` on and a hardened lint set (D-TL-07); the Bevy cast lints back on in one
  module (D-TL-06).
- [Feature sets](docs/customising.md#feature-sets) (D-WF-06): explicit lint and test lines when
  `--all-features` cannot build.
- [Dependencies](docs/customising.md#dependencies): thiserror, anyhow, color-eyre, tracing,
  proptest, insta and criterion, each a `cargo add` that Claude Code asks about first.
- [Tests](docs/customising.md#tests): `cargo test` instead of nextest (D-TL-16), separate
  integration-test binaries (D-TL-17), a tidy test (D-TL-35).
- [CI extras](docs/customising.md#ci-extras) (D-TL-26): typos, zizmor, cargo-machete or cargo-shear
  (D-TL-19), a TOML formatter, a macOS runner, cargo-semver-checks, cargo-hack, minimal versions,
  coverage, mutation testing, a weekly slow job, and Renovate instead of Dependabot (D-TL-25).
- [Releases](docs/customising.md#releases) (D-TL-31): making a crate publishable, release-plz,
  trusted publishing on a tag, cargo-release, cargo-dist.
- [Structure](docs/customising.md#structure): single package to workspace (D-MO-13),
  `default-members` (D-TL-33), xtask (D-TL-13), `ARCHITECTURE.md` (D-AG-07), VS Code settings.
- [Claude Code extras](docs/customising.md#claude-code-extras): the tier-reminder hook (D-CC-07),
  reviewer and test-runner subagents (D-CC-11), a hook against piping cargo output, path-scoped
  rules, an AI contribution policy (D-AG-11).
- [Platforms](docs/customising.md#platforms): a Bevy library (the lib kind plus Bevy's
  `rust-version`, lint delta and CI libraries), bevy_lint, a wasm32 check, faster Bevy links on
  Windows (D-TL-23), and embedded, below.

The snippets were applied to freshly generated projects on 2026-10-03 and passed `just verify` or
the named recipe, except where an entry says it was not run: tools that are not installed locally,
release workflows, bevy_lint and the wasm build, GitHub's runners and live Claude Code sessions
([How the snippets were checked](docs/customising.md#how-the-snippets-were-checked)).

## Embedded / no_std

Embedded is not a kind (D-TL-34): toolchains, runners and HAL features are vendor-specific, and
the vendors maintain generators. [docs/embedded.md](docs/embedded.md) gives the exact edits for
three cases:

1. [A no_std library made with this template](docs/embedded.md#1-a-no_std-library-made-with-this-template):
   `kind = lib` with `unsafe_policy = deny` (D-TL-10), the bare-metal target in
   `rust-toolchain.toml`, `std` and `alloc` features, the `std_instead_of_core`,
   `std_instead_of_alloc` and `alloc_instead_of_core` lints, and one Clippy line per target
   configuration.
2. [Firmware from a vendor generator](docs/embedded.md#2-firmware-from-a-vendor-generator):
   esp-generate for Espressif chips or knurling's app-template for Cortex-M, with this template's
   agent files, justfile, settings and CI layered on. The vendor keeps its tracked
   `.cargo/config.toml` (D-TL-23).
3. [Both in one workspace](docs/embedded.md#3-a-no_std-library-and-firmware-in-one-workspace), with
   host tests run through `--target host-tuple`.

[Never on bare metal](docs/embedded.md#never-on-bare-metal): `--all-targets` or `--all-features`
with the chip as target, `unsafe_policy = forbid`, the template's application profiles, and
flashing commands (`cargo run`, `cargo test` with a runner, `cargo embed`, `cargo flash`, probe-rs,
espflash) without the user; those are ask rules, never allow rules (D-CC-02). Case 1 and the
layering were checked on 2026-10-03; firmware builds and flashing were not run.

## Updating a generated project

cargo-generate has no update command, so updating is manual (D-CG-19). From the project's
`docs/decisions/0001-template-baseline.md`:

1. Save its `[values]` block as `values.toml`.
2. Generate the same project from the newer template into a temporary directory outside any Cargo
   workspace:

   ```sh
   cargo generate rust --name <name> --values-file values.toml --destination <temp dir>
   ```

   `rust` is the favorite; without it, use `--path <template checkout>/template`. The command
   leaves out `--silent` on purpose: options that the newer template added are asked for (an added
   advanced option only when the block says `customize = true`; otherwise it takes its preset).
3. Diff `<temp dir>/<name>` against the project and merge by hand. The new ADR 0001 shows the new
   template version.

With an unchanged template, this command reproduced a generated project file for file (checked on
2026-10-03, apart from `.git`; on a later day ADR 0001's date differs too). The test matrix repeats
that replay for the pairwise and four edge rows on every run (D-CG-18).

### Adopting the template in an existing repository

A project that predates the template takes its agent files and tooling without being regenerated
(D-CG-19). Nebula did this on 2026-10-03, at about 18 kLOC:

1. Generate the project you would have generated, with the repository's crate name and the
   options you want, into a temporary directory outside any Cargo workspace.
2. Copy in the agent files and the tooling: `AGENTS.md`, `CLAUDE.md`, `.claude/`, `docs/dev/`,
   `docs/decisions/0001-template-baseline.md`, `justfile`, `clippy.toml`, `rustfmt.toml`,
   `deny.toml`, `rust-toolchain.toml`, `.config/nextest.toml`, `.editorconfig`, `.gitattributes`
   and `.githooks/`; merge the generated manifest's lint tables, profiles and dependencies into
   yours. Keep your own `Cargo.toml`, sources and CI.
3. Expect the lint tables to raise hundreds of warnings on code written without them (Nebula: 210
   Clippy warnings and 2 rustdoc), so `just verify` is red until they are fixed. Land the fixes
   per lint family in separate commits, and read each one: one of Nebula's was a real bug, a
   debug assertion that release builds had skipped.
4. Record the adaptations in ADR 0001 (a differently named standing branch, features the gate
   cannot build, versions kept), as Nebula's does, so a later regeneration (above) knows what not
   to reproduce.

## Personal setup

[docs/personal-setup.md](docs/personal-setup.md) holds the user-level `~/.claude/CLAUDE.md` that
D-AG-09 keeps out of generated projects: nine principles (plan and agree first, evidence first,
git limits, editing discipline) that hold in any project. Machine facts, framework habits and
commit cadence are left out: they belong in each repository (`commit_policy`). Nothing in the
template installs the file; the developer installed it by hand.

Other choices that are the developer's to make, none needed for the template to work:
- creating the favorite in `~/.cargo/cargo-generate.toml` ([above](#preset-your-preferences-once));
- `git config --global init.defaultBranch main`, which matters only for `--path .../template`
  generation (D-CG-14);
- hosting the repository, privately on GitHub for example, so that template CI runs and generated
  projects can link the decision records by URL (D-CG-02, D-CG-17, D-DL-05);
- generalising the rover-specific `autoMode.environment` text in `~/.claude/settings.json`.

## Maintaining

[docs/maintaining.md](docs/maintaining.md) is the maintainer's manual: the test matrix, adding or
changing an option (eight places, in order), the decision-log formats this README follows,
template CI, the release checklist and the adherence protocol. The root `AGENTS.md`, `CLAUDE.md`
and maintainer `verify` skill hold the rules for agents working here (D-CG-20).

| Command | What it does | Time on the maintainer's machine |
|---|---|---|
| `just check-decisions` | checks this index, the records and the IDs in files against each other (D-DL-04) | seconds |
| `just matrix` | generates all 65 matrix rows and runs the static checks (D-CG-16) | about a minute |
| `just matrix-full` | also builds each project, runs its `just verify`, probes and hook smoke tests | about 6 minutes, all cores; ask first on a shared machine |
| `just preview <name> -d key=value ...` | generates one project into the gitignored `preview/` | seconds |

Template CI (D-CG-17) runs the decision check and the matrix on every push, on pull requests,
weekly and on request. A release (D-CG-18) follows the
[release checklist](docs/maintaining.md#release-checklist): the newest stable as the toolchain
pin (D-TL-01), lints on it (D-TL-05), the Bevy bump (D-TL-28), action SHAs (D-TL-24), equal tool
pins (D-TL-29), the cargo-generate floor (D-CG-03), the full matrix, the prompts checked by hand
(D-CG-05), the version and CHANGELOG, and for the first release and after major model or Claude
Code upgrades the adherence protocol (D-WF-16). The user commits, tags `vX.Y.Z` and pushes.

## Known limitations

As of 2026-11-02, what has not run yet, and the gaps that are known:

- **Template CI on GitHub.** The push of v0.1.0 (2026-10-06) passed every matrix job on Linux and
  Windows at the floor and the newest cargo-generate, and the decisions job. The weekly runs since
  2026-10-12 fail twice over, unresolved as of 2026-11-02: the `latest` matrix jobs on both
  runners fail the ten abort rows, because the newest cargo-generate reports a `pre.rhai` abort
  as "Failed executing script ... Runtime error: ..." and the expected phrase is no longer in
  what the matrix captures (D-CG-06, D-CG-13); and the weekly Bevy job's `just verify` died
  linking the test binaries with `ld terminated with signal 7 [Bus error]` on ubuntu-latest
  (D-TL-28), which v0.2.0's lighter test links (D-TL-36, line tables) may or may not cure. A
  generated project's CI has not run (D-TL-24, D-TL-25), and zizmor has not been run on the
  workflows (D-TL-26).
- **The 1.99.0 pin.** Local matrix rows build with `-d rust_toolchain=stable`. Nebula has built on
  the pin since 2026-10-03, with the toolchain rustup installed from `rust-toolchain.toml`; a clean
  runner installing it is still untested until template CI runs (D-TL-01).
- **The MSRV job.** The lib kind's `cargo +1.85 check` job has never run; Rust 1.85 is not
  installed locally (D-TL-02).
- **The Bevy CI path.** One Bevy project was compiled, linted and tested locally without `CI`, so
  the `ci` profile (`--profile ci`, nextest's `--cargo-profile ci`) and Bevy with
  `ci = linux+windows` are untested. By rule the game was never launched (D-TL-28).
- **Agent adherence.** The scripted adherence protocol has not been run. Nebula's first month is
  the first live observation, logged in [docs/adherence-log.md](docs/adherence-log.md): tiers
  stated, plans stopped for approval, reviews run, Gotchas proposed, and the failures that became
  v0.2.0's rules (D-WF-16).
- **Facts read from the Claude Code 2.1.286 bundle**, not from documentation: a Bash deny rule
  without a PowerShell rule switches the PowerShell tool off; `includeGitInstructions: false`
  also drops the git status snapshot; comments are stripped from an imported `AGENTS.md`;
  plan-mode files get `.workshop.md` companions; the PowerShell tool's description has no verify
  line. Re-check them after Claude Code upgrades (D-CC-03, D-CC-04, D-AG-05, D-CC-10).
- **The rust-analyzer plugin** is enabled in settings, but each user installs it once, and the
  generated README does not say so yet (D-CC-01).
- **Logs from Windows PowerShell 5.1.** A redirected `just verify > target/verify.log 2>&1` log
  starts with a `NativeCommandError` block, because just and cargo write to stderr; it is not a
  failure, and AGENTS.md and the `verify` skill say so (D-CC-05).
- **Token figures** for the instruction files are estimates from character counts, not tokenizer
  counts (D-AG-02).
- **The settings schema URL** `json.schemastore.org/claude-code-settings.json` now redirects to
  `www.schemastore.org`; it still works.
- **Dated upstream state.** Bevy 0.20 release candidates were on crates.io on 2026-09-28, so a Bevy
  bump is near (D-TL-28), and bevy_lint has no release for Bevy 0.19. Firmware builds and the
  esp-generate 1.4 command line in docs/embedded.md were not run (D-TL-34).

## Decision index

One row per decision, in one table per area. Each table stands on its own, so read the index one
area at a time:

1. [AG: agent instruction files](#ag-agent-instruction-files)
2. [CC: `.claude` configuration](#cc-claude-configuration)
3. [WF: development workflow and conduct](#wf-development-workflow-and-conduct)
4. [TL: Rust tooling, CI and repository hygiene](#tl-rust-tooling-ci-and-repository-hygiene)
5. [MO: module organisation and crate splitting](#mo-module-organisation-and-crate-splitting)
6. [CG: cargo-generate mechanics and options](#cg-cargo-generate-mechanics-and-options)
7. [DL: documentation and the decision log](#dl-documentation-and-the-decision-log)

A row states the decision and its reason in a sentence or two and names the main alternatives;
the ID links to the full record, which adds the evidence, the reasons against each alternative,
how the decision is enforced and when to revisit it. Option names the placeholders a decision
introduces; Files lists what implements it, as paths in a generated project, or in this
repository when they start with `/`. Claims are worded by the strength of their evidence
(D-DL-06): "preprint" marks an arXiv paper that is not peer reviewed, "single vendor" a vendor's
evaluation of its own scenario, "self-reported" an author's own numbers, and "dated" a fact about
Rust 1.97 to 1.100 taken from release notes and true on 2026-10-03. "Verified locally" means run
on the maintainer's machine, "measured" counted on the developer's code, "own repositories"
observed in the developer's other repositories, and "judgement" a design call without outside
evidence.

<!-- decision-index:start -->
### AG: agent instruction files

Records: [docs/decisions/agent-files.md](docs/decisions/agent-files.md).

| ID | Decision | Default | Option | Why | Alternatives | Files | Sources |
|---|---|---|---|---|---|---|---|
| [D-AG-01](docs/decisions/agent-files.md#d-ag-01-agentsmd-is-canonical-and-claudemd-imports-it) | `AGENTS.md` is the one tool-neutral instruction file; `CLAUDE.md` is `@AGENTS.md` plus a short Claude-only section | - | - | Claude Code reads `AGENTS.md` by itself only from 2.1.277 and only when no `CLAUDE.md` or `CLAUDE.local.md` exists, while other agents read only `AGENTS.md`; the import works in every version, and ruff and rust-lang/rust use the same shape | A `CLAUDE.md` symlink (fragile on Windows); `AGENTS.md` or `CLAUDE.md` alone; a generated copy with a sync check; an `agent_files` option | `AGENTS.md`, `CLAUDE.md`, `/AGENTS.md`, `/CLAUDE.md` | [memory][cc-memory], [agents.md](https://agents.md/), [ruff CLAUDE.md](https://github.com/astral-sh/ruff/blob/main/CLAUDE.md) |
| [D-AG-02](docs/decisions/agent-files.md#d-ag-02-size-budget-for-the-instruction-files) | A rendered `AGENTS.md` stays within 150 lines and about 4k tokens in every option combination; the `CLAUDE.md` section within 20 lines | - | - | Longer instruction files cost context on every turn and are followed less well; the budget leaves room for Gotchas, and 150 holds the rules a month of Nebula earned | Anthropic's 200-line ceiling alone, which ignores long lines; no budget; 120 with the Crates section imported | `AGENTS.md`, `CLAUDE.md`, `/scripts/check_project.py` | [memory][cc-memory], [IFScale, arXiv 2507.11538](https://arxiv.org/abs/2507.11538) (preprint), [Gloaguen et al.][gloaguen] (preprint, 2026) |
| [D-AG-03](docs/decisions/agent-files.md#d-ag-03-only-non-derivable-actionable-lines) | The agent files hold only lines an agent cannot derive from the code and that change what it does; no persona, tree, restated lint rules, "double-check" advice or capitalised emphasis | - | - | Anthropic's include and exclude lists say exactly this; explicit verify instructions make Opus 5 over-verify, and aggressive wording makes recent models overtrigger | Architecture overviews in the file; absolute "iron laws" (obra/superpowers); lint rules restated in prose | `AGENTS.md`, `docs/dev/rust-conventions.md` | [best practices][cc-best], [Opus 5 prompting][opus5], [zed .rules](https://github.com/zed-industries/zed/blob/main/.rules) |
| [D-AG-04](docs/decisions/agent-files.md#d-ag-04-rules-grow-from-observed-failures) | A rule enters `AGENTS.md` only after an observed failure: the agent proposes a one-line Gotcha and the user decides; unbuilt feature sets go under Known-broken; rules are pruned after model upgrades | - | - | Every rule added to rover's `CLAUDE.md` after its first day came from a breakage or a pruning, and Anthropic's trigger for a new line is Claude getting something wrong twice | Speculative rules up front; agents adding rules on their own | `AGENTS.md`, `CLAUDE.md` | [features overview][cc-features], [Cai et al., arXiv 2606.12231](https://arxiv.org/abs/2606.12231) (preprint, 2026), own repositories |
| [D-AG-05](docs/decisions/agent-files.md#d-ag-05-maintainer-notes-in-html-comments) | Maintainer notes and decision IDs go in short block-level HTML comments, with IDs listed one by one | - | - | Claude Code strips block-level HTML comments before loading the file, so they cost no tokens; other agents read them, hence short | Notes as prose (tokens every turn); notes only in the template's log (invisible where they apply) | `AGENTS.md`, `CLAUDE.md`, `docs/dev/*.md` | [memory][cc-memory], [Claude Code changelog][cc-changelog] (2.1.72) |
| [D-AG-06](docs/decisions/agent-files.md#d-ag-06-two-pointer-docs-with-read-triggers) | Detail lives in two documents `AGENTS.md` names with read triggers: `docs/dev/workflow.md` before T2/T3, `docs/dev/rust-conventions.md` before a module folder, crate or dependency; no `.claude/rules/` | - | - | Always-loaded text with explicit triggers is the dependable channel; path-scoped rules are Claude-only and never load for a shell command such as `cargo add` | More pointer documents; `.claude/rules/rust.md`; everything inline (breaks D-AG-02) | `AGENTS.md`, `docs/dev/workflow.md`, `docs/dev/rust-conventions.md` | [memory][cc-memory], [Vercel][vercel] (single vendor) |
| [D-AG-07](docs/decisions/agent-files.md#d-ag-07-crates-section-for-workspaces) | A workspace's `AGENTS.md` has a `## Crates` section, one line per crate with its job and invariants; no tree and no `ARCHITECTURE.md` at generation | - | - | Invariants cannot be derived from the code while a tree can, and repository overviews did not help agents | Architecture content in the instruction file; an `ARCHITECTURE.md` with nothing to describe yet | `AGENTS.md` | [matklad, ARCHITECTURE.md](https://matklad.github.io/2021/02/06/ARCHITECTURE.md.html), [Gloaguen et al.][gloaguen] (preprint, 2026) |
| [D-AG-08](docs/decisions/agent-files.md#d-ag-08-durable-rules-live-in-the-repository) | Rules, plans and decisions are committed to the repository; an agent's auto memory holds only machine-local notes | - | - | Auto memory stays on one machine, and in the developer's two most active projects memory notes contradicted each other and a memory rule went unfollowed | Rules in auto memory; plans where plan mode writes them | `AGENTS.md`, `CLAUDE.md` | [memory][cc-memory], own repositories |
| [D-AG-09](docs/decisions/agent-files.md#d-ag-09-personal-setup-stays-out-of-the-payload) | Preferences that hold in every project belong in a user-level `~/.claude/CLAUDE.md` of principles, kept here and installed only by the developer; machine facts and per-project choices never go there | - | - | The user file loads in every project, Rust or not, and when a user rule and a project rule conflict Claude may follow either | Personal rules copied into every `AGENTS.md`; commit cadence in the user file | `/docs/personal-setup.md` | [memory][cc-memory] |
| [D-AG-10](docs/decisions/agent-files.md#d-ag-10-agent-files-speak-of-the-user) | Agent files and skills speak of "the user", never "me" or "I" | - | - | The template should work for any owner and stay shareable | Instructions in the developer's first person | `AGENTS.md`, `CLAUDE.md`, `.claude/skills/*/SKILL.md` | judgement |
| [D-AG-11](docs/decisions/agent-files.md#d-ag-11-no-ai-contribution-policy-by-default) | No AI contribution policy (`AI_POLICY.md`) is shipped; a public project adds one by hand | - | - | Such policies govern outside contributions to public projects, and generated projects start personal or private | An `AI_POLICY.md` in every project (noise for a one-person project) | `/docs/customising.md` | [ripgrep AI_POLICY.md](https://github.com/BurntSushi/ripgrep/blob/master/AI_POLICY.md), [wasmtime AGENTS.md](https://github.com/bytecodealliance/wasmtime/blob/main/AGENTS.md) |

### CC: `.claude` configuration

Records: [docs/decisions/claude-config.md](docs/decisions/claude-config.md).

| ID | Decision | Default | Option | Why | Alternatives | Files | Sources |
|---|---|---|---|---|---|---|---|
| [D-CC-01](docs/decisions/claude-config.md#d-cc-01-a-small-shared-settings-file) | A small checked-in `.claude/settings.json`: `$schema`, permissions, at most one Stop hook, `worktree.baseRef` and the `rust-analyzer-lsp` plugin with its marketplace; nothing personal, no `.mcp.json` | - | - | The Rust repositories studied that check in Claude Code settings (buffa, nextest, iddqd) keep them to permissions and a few hooks; model, mode and attribution are personal, and the plugin reports diagnostics after each edit | Personal keys in the project file; an `.mcp.json`; no settings file | `.claude/settings.json`, `rust-toolchain.toml` | [permission modes][cc-modes], [code intelligence][cc-lsp], [nextest settings.json](https://github.com/nextest-rs/nextest/blob/main/.claude/settings.json) |
| [D-CC-02](docs/decisions/claude-config.md#d-cc-02-permission-sets) | Allow build, gate and named git commands; ask before push, publish, dependency changes, running the program, gate-config edits and discarding switch/checkout flags; deny secrets and `Cargo.lock` edits | - | - | Ask rules prompt even in auto mode, so they back most of the Boundaries of `AGENTS.md` for Claude, while a command no rule names goes to the auto-mode classifier; Cargo.toml edits have no rule, and the rules are guardrails, not a security boundary | Allowing or denying `cargo run`; `git commit` allowed everywhere; `git switch *` or `just *`; an `Edit(Cargo.toml)` ask rule (every manifest edit would prompt) | `.claude/settings.json`, `AGENTS.md` | [permissions][cc-perms], [permission modes][cc-modes] |
| [D-CC-03](docs/decisions/claude-config.md#d-cc-03-powershell-twins-for-every-shell-rule) | Every `Bash(...)` rule has a `PowerShell(...)` twin in the same list | - | - | Bash and PowerShell rules are separate rule sets, PowerShell is the main shell on Windows for many accounts, and a Bash deny rule without a PowerShell rule turns the PowerShell tool off (read from the 2.1.286 bundle) | Telling Windows users to switch the PowerShell tool off; Bash rules only | `.claude/settings.json` | [permissions][cc-perms], [tools reference][cc-tools] |
| [D-CC-04](docs/decisions/claude-config.md#d-cc-04-built-in-git-instructions-stay-on) | `includeGitInstructions` keeps its default, `true`; the project's commit and branch rules agree with Claude Code's built-in git instructions | - | - | Switching it off also removes the instruction to run the `verify` skill before each commit; the built-in "branch first on the default branch" matches step 10 under the defaults | `includeGitInstructions: false` with the project's own commit rules | `.claude/settings.json`, `AGENTS.md` | [settings reference][cc-settings], [skills][cc-skills] |
| [D-CC-05](docs/decisions/claude-config.md#d-cc-05-project-verify-skill) | A model-invocable `verify` skill without `allowed-tools`: format, `just verify`, failures compared with the step-2 baseline, one `Verified:` line; a green run is reused when nothing changed | - | - | Since 2.1.286 Claude Code's commit instructions tell Claude to run a project skill named `verify` before each commit that is not docs- or tests-only, which puts the gate at the commit boundary at no per-turn cost | `allowed-tools` (prompts and skips workspace trust); a user-only skill (loses the commit hook-in); nested skills (never drive it) | `.claude/skills/verify/SKILL.md`, `.claude/settings.json`, `CLAUDE.md` | [skills][cc-skills], [best practices][cc-best], [Claude Code changelog][cc-changelog] |
| [D-CC-06](docs/decisions/claude-config.md#d-cc-06-user-only-feature-skill) | A user-only `feature` skill (`/feature <goal>`) starts T2/T3 work: tier, plan file, stop for approval, then steps 5-8 and 10 per plan step, one review and step 11 | - | - | A user-only skill costs no context until typed, and the procedure stays in `workflow.md`, its one source; the name avoids the built-in `/plan` | The whole procedure inside the skill; a model-invocable workflow skill (D-CC-07) | `.claude/skills/feature/SKILL.md`, `CLAUDE.md` | [skills][cc-skills], [features overview][cc-features] |
| [D-CC-07](docs/decisions/claude-config.md#d-cc-07-no-workflow-skill-or-prompt-reminder-hook) | No model-invocable workflow skill and no UserPromptSubmit tier reminder; the always-loaded tier table carries the workflow, and the reminder is a documented fallback | - | - | Anthropic puts always-apply rules in `CLAUDE.md` and prefers it to hooks for fixed instructions, and a skill loaded by description may simply not load | A `prompt_reminder` option; a `workflow` skill | `AGENTS.md`, `/docs/customising.md`, `/docs/maintaining.md` | [features overview][cc-features], [hooks][cc-hooks], [Vercel][vercel] (single vendor) |
| [D-CC-08](docs/decisions/claude-config.md#d-cc-08-stop-hook-option) | No hooks by default; `stop_hook` adds one Stop handler: `fmt` runs `cargo fmt --all`, and `check` also runs `cargo check` and blocks the end of the turn once when it fails | `off` | `stop_hook` | Formatting mid-change caused stale edits, and a blocking check fights the red step of test-first work and costs minutes on Bevy; matching hooks run in parallel, so one handler does both jobs | A Stop `fmt` hook on by default; a per-edit rustfmt hook; separate format and gate options | `.claude/settings.json`, `.claude/hooks/stop-check.sh`, `CLAUDE.md`, `post.rhai` | [hooks][cc-hooks], [hooks guide][cc-hooks-guide] |
| [D-CC-09](docs/decisions/claude-config.md#d-cc-09-default-gate-set) | Default gates: rustc lints on every build, Clippy and rustfmt in `just verify`, rust-analyzer after each edit, `verify` before each commit, CI on every push; opt-in: a pre-commit check, `stop_hook` | - | - | CI is the one gate that people and every agent share and cannot skip, and `verify` puts the same check at the commit boundary at no per-turn cost | A pre-commit hook running clippy (slow hooks get bypassed); a Stop gate by default | `.github/workflows/ci.yml`, `justfile`, `.githooks/pre-commit` | [best practices][cc-best], [code intelligence][cc-lsp] |
| [D-CC-10](docs/decisions/claude-config.md#d-cc-10-plans-written-by-the-workflow-not-plan-mode) | `plansDirectory` stays unset; step 3 writes `docs/plans/YYYY-MM-DD-<slug>.md` itself, and finished plans move to `docs/plans/done/` | - | - | Plan mode names its files after the prompt plus random words (since 2.1.111), so they cannot follow the dated convention or move while Claude Code tracks them | A `plans_dir` option that sets `plansDirectory` | `AGENTS.md`, `docs/dev/workflow.md` | [settings reference][cc-settings], [Claude Code changelog][cc-changelog] |
| [D-CC-11](docs/decisions/claude-config.md#d-cc-11-no-custom-subagents) | No `.claude/agents/`; the step-9 reviewer is a fresh general-purpose subagent given the plan, its base commit and `git diff <base>`; the bundled `code-review` skill is at most an extra pass | - | - | A review against a plan needs only a prompt naming the plan, while `/code-review` reviews a branch's commits ahead of its upstream (on `dev` or an unpushed trunk, earlier units too) and cannot see the plan | A `rust-reviewer` agent; a `test-runner` agent (both documented extras); `/code-review` as the reviewer | `CLAUDE.md`, `/docs/customising.md` | [best practices][cc-best], [code review](https://code.claude.com/docs/en/code-review), [Claude Code changelog][cc-changelog] |
| [D-CC-12](docs/decisions/claude-config.md#d-cc-12-worktrees-branch-from-local-head) | `worktree.baseRef` is `"head"`, so worktree sessions start from local `HEAD`; feature branches also start from the current branch | - | - | The default, `fresh`, branches from the remote's default branch, which lags behind for a developer who rarely pushes | Setting it only for some branch models; keeping the default | `.claude/settings.json` | [worktrees][cc-worktrees], [Claude Code changelog][cc-changelog] |
| [D-CC-13](docs/decisions/claude-config.md#d-cc-13-gitignore-personal-claude-code-files) | `.gitignore` ignores only the personal Claude Code files: `settings.local.json`, `CLAUDE.local.md`, `.claude/worktrees/`, `.claude/agent-memory-local/`, the scheduled-task files | - | - | Anthropic's docs say to ignore most of these and keep scheduled tasks to the folder that made them, while ignoring all of `.claude/` would hide the shared settings and skills | Ignoring `.claude/` entirely; ignoring nothing | `.gitignore` | [memory][cc-memory], [worktrees][cc-worktrees], [scheduled tasks](https://code.claude.com/docs/en/scheduled-tasks) |

### WF: development workflow and conduct

Records: [docs/decisions/workflow.md](docs/decisions/workflow.md).

| ID | Decision | Default | Option | Why | Alternatives | Files | Sources |
|---|---|---|---|---|---|---|---|
| [D-WF-01](docs/decisions/workflow.md#d-wf-01-task-tiers) | Before any task that changes the repository, the agent states its tier (T0 trivial, T1 small, T2 feature, T3 architecture) in one line, sized by observable signals, the higher tier when unsure | - | - | Ceremony has to scale with the task: Anthropic's guide skips the plan when the diff fits in one sentence, and a one-size spec workflow turned a small bug into several user stories; the visible line lets the user correct the tier | One process for every size (spec-kit, Kiro); a skill or reminder hook that triggers tiering (D-CC-07) | `AGENTS.md`, `docs/dev/workflow.md`, `.claude/skills/feature/SKILL.md` | [best practices][cc-best], [Böckeler](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html), [superpowers v6.3.0](https://github.com/obra/superpowers/releases/tag/v6.3.0) |
| [D-WF-02](docs/decisions/workflow.md#d-wf-02-eleven-steps-and-escalation) | Eleven named steps (Intake, Orient, Plan, Prepare, Red, Green, Tidy, Verify, Review, Commit, Report and record), a subset per tier, and triggers to stop and re-tier | - | - | Published methods converge on this skeleton, from Beck's test-driven cycles to Anthropic's long-running-agent harness, and named steps with exit conditions can be checked | Explore, plan, implement, commit alone (no test, review or record step); superpowers' heavier skill chain | `AGENTS.md`, `docs/dev/workflow.md` | [Beck][beck], [Anthropic engineering][anthropic-harness] |
| [D-WF-03](docs/decisions/workflow.md#d-wf-03-plans) | T1 plans in chat; T2 and T3 write a dated plan file in `docs/plans/` with its base commit and stop for approval; plans record decisions, not code; finished plans move to `done/` | - | - | Decision-level plans cost much less at equal quality (self-reported), and the Progress section survives compaction and new sessions | Deleting finished plans; `plansDirectory` (D-CC-10); a `plans_dir` option | `AGENTS.md`, `docs/dev/workflow.md`, `.claude/skills/feature/SKILL.md` | [superpowers v6.4.2](https://github.com/obra/superpowers/releases/tag/v6.4.2) (self-reported), [Kiro](https://kiro.dev/blog/bug-fix-paradox/), [Anthropic engineering][anthropic-harness] |
| [D-WF-04](docs/decisions/workflow.md#d-wf-04-architecture-decision-records) | ADRs in MADR's minimal form for T3 decisions and lasting T2 ones, numbered from 0002 after the generated 0001, superseded rather than edited, each ending in a Confirmation line naming its check | - | - | Without the recorded reason a decision can only be accepted or changed blindly, and naming the enforcing check keeps agents from relitigating it | An ADR-format option; an ADR for every change; decisions in `ARCHITECTURE.md` | `docs/dev/workflow.md`, `docs/decisions/0001-template-baseline.md` | [Nygard](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions), [MADR][madr] |
| [D-WF-05](docs/decisions/workflow.md#d-wf-05-definition-of-done) | Done means `just verify` passes, plus judgement: tests for new behaviour and fixed bugs, none weakened, a clean diff, a smoke run after wiring changes once the user agrees, an exact report | - | - | A gate that lives in prose rots, so one recipe holds it and CI runs the same recipe; green checks do not prove a program starts | `--all-features` hard-wired; machete or typos in the gate (not installed everywhere); advisories in the gate | `justfile`, `AGENTS.md`, `.claude/skills/verify/SKILL.md`, `.github/workflows/ci.yml` | [Clippy in CI](https://doc.rust-lang.org/clippy/continuous_integration/index.html), [nextest running][nextest-running], [Opus 5 prompting][opus5] |
| [D-WF-06](docs/decisions/workflow.md#d-wf-06-feature-set-gates) | The justfile's `lint_features` and `test_features` name the feature sets the gate builds; others are listed under Known-broken; `#[cfg]` switches whole modules, never a lone `use` | - | - | Cargo unifies features, so non-default builds go unchecked, and `--all-features` cannot build exclusive or SDK-gated features | A `features_policy` option; cargo-hack powersets in the baseline | `justfile`, `AGENTS.md` | [Cargo feature unification](https://doc.rust-lang.org/cargo/reference/features.html#feature-unification), own repositories (rover), verified locally |
| [D-WF-07](docs/decisions/workflow.md#d-wf-07-conduct-rules) | Eleven one-line conduct rules, among them: fix the code, not the check; never edit gate config to get green; stay in scope; honest reports. Boundaries ask before git commands that discard work | - | - | Test gaming and scope creep are documented model tendencies, and in METR's tasks telling models not to cheat barely helped, so permission rules and lints back the rules where they can | 24 separate rules (over the budget); capitalised absolute rules | `AGENTS.md`, `.claude/settings.json`, `Cargo.toml` | [ImpossibleBench, arXiv 2510.20270](https://arxiv.org/abs/2510.20270) (preprint), [METR](https://metr.org/blog/2025-06-05-recent-reward-hacking/), [Opus 5 prompting][opus5] |
| [D-WF-08](docs/decisions/workflow.md#d-wf-08-review) | T2/T3 work is reviewed once per plan by a fresh reviewer given the plan, its base commit and `git diff <base>`; it reports every finding by severity, and Critical and Important ones are fixed | - | - | Anthropic warns that reviewers asked for gaps over-report, while its Opus 5 guide says limiting reports makes the model under-report: report everything, act on the top two severities | Reporting only high severity; fixing every finding; a custom reviewer agent | `AGENTS.md`, `CLAUDE.md`, `docs/dev/workflow.md` | [best practices][cc-best], [Opus 5 prompting][opus5], [superpowers review skill](https://github.com/obra/superpowers/blob/main/skills/requesting-code-review/SKILL.md) |
| [D-WF-09](docs/decisions/workflow.md#d-wf-09-test-first) | New behaviour and bug fixes start with a test seen failing for the expected reason; docs, config and pure refactors skip it; a tests-only commit only on an unmerged feature branch | - | - | A test seen failing proves it can catch the defect and makes test gaming visible; Beck commits only when all tests pass | Test-first for everything; tests optional; tests committed before code everywhere | `AGENTS.md`, `docs/dev/workflow.md` | [best practices][cc-best], [Beck][beck] |
| [D-WF-10](docs/decisions/workflow.md#d-wf-10-commit-policy) | When the agent commits: `ask` proposes a message and waits, `per-feature` commits each verified unit, `never` leaves it to the user; it never pushes, merges or opens a pull request unasked | `ask` | `commit_policy` | Matches Claude Code's built-in rule and most of the developer's agent-era repositories; a permission rule is deterministic where a sentence is not, and a favorite pins a personal choice | `per-feature` as the default; commit cadence in `~/.claude/CLAUDE.md`, rejected because user and project rules conflict arbitrarily | `AGENTS.md`, `.claude/settings.json` | [permissions][cc-perms], [memory][cc-memory] |
| [D-WF-11](docs/decisions/workflow.md#d-wf-11-commit-message-style) | `plain`: an imperative summary, a body that says why, the `Verified:` line, trailers; `conventional`: Conventional Commits 1.0 with the same body | `plain` | `commit_style` | Conventional Commits pays off when release tooling consumes it, and the template ships none; the developer's repositories use both styles | Conventional Commits by default; a commit-msg hook | `AGENTS.md`, `docs/dev/workflow.md` | [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/), [cbea.ms](https://cbea.ms/git-commit/) |
| [D-WF-12](docs/decisions/workflow.md#d-wf-12-branch-model) | `feature`: `feat/<slug>` branches off the current branch for T2/T3 and default-branch commits; `dev`: a standing `dev` branch; `trunk`: the default branch, `exp/<slug>` experiments; CI on every branch | `feature` | `branch_model` | The developer's repositories use all three, and rover's CI skipped its `dev` branch for a long run of commits, so CI triggers on every branch; branches start from the current branch because the remote lags | CI only on `main`; feature branches from the default branch; no option; a fourth value for trunk with experiments | `AGENTS.md`, `docs/dev/workflow.md`, `.github/workflows/ci.yml`, `.claude/settings.json` | [workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), own repositories |
| [D-WF-13](docs/decisions/workflow.md#d-wf-13-ask-versus-proceed) | Ask only when readings lead to materially different work, an action is irreversible or a recorded decision would change, at most three questions at once; otherwise state the assumption and proceed | - | - | That is Anthropic's guidance for Opus 5, and spec-kit also caps clarifications at three | One question per message; never asking; asking often | `AGENTS.md`, `docs/dev/workflow.md` | [Opus 5 prompting][opus5], [spec-kit specify](https://github.com/github/spec-kit/blob/main/templates/commands/specify.md) |
| [D-WF-14](docs/decisions/workflow.md#d-wf-14-edit-hygiene) | Small exact edits on freshly read text, never through the shell; a whole-file write only for a new file or an announced rewrite; no `cargo fmt` between dependent edits | - | - | Shell-scripted edits and replacements built from text that `cargo fmt` had re-wrapped were the developer's observed failures, and the Edit tool matches exactly | A per-edit rustfmt hook; formatting after every edit | `AGENTS.md`, `CLAUDE.md` | [tools reference][cc-tools], [best practices][cc-best], own repositories |
| [D-WF-15](docs/decisions/workflow.md#d-wf-15-session-hygiene) | One task per session; restart from the plan after two corrections; state lives in the plan and in commits; instructions are pruned after model upgrades; `CLAUDE.md` lists what to keep when compacting | - | - | Performance degrades as the context fills, and a fresh session with a better prompt beats a cluttered one; `/doctor prompt-audit` finds stale instructions | Auto memory as session state; long sessions holding many tasks | `docs/dev/workflow.md`, `CLAUDE.md` | [best practices][cc-best], [memory][cc-memory] |
| [D-WF-16](docs/decisions/workflow.md#d-wf-16-adherence-check) | Adherence is checked by hand after the first release and each major model or Claude Code upgrade: a planted typo and bug, three scripted prompts (T0, T1, T2), one row per run in the adherence log | - | - | Instruction files are context, not enforced configuration, and template CI cannot drive a Claude session without secrets, so behaviour has to be observed | `claude -p` in template CI (needs a key, flaky); the reminder hook switched on in advance | `/docs/maintaining.md`, `/docs/adherence-log.md` | [memory][cc-memory], [best practices][cc-best] |
| [D-WF-17](docs/decisions/workflow.md#d-wf-17-copied-code-and-secrets) | Copied code keeps its licence notice and records its source and licence; secrets are never read, printed or committed, backed by deny rules for `.env` files and cargo credentials | - | - | Licences travel with copied code and cargo-deny cannot see pasted code; Read deny rules stop Claude's file tools from opening those paths | An AI contribution policy by default (D-AG-11); denying every dot file | `docs/dev/workflow.md`, `.claude/settings.json` | [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0), [kernel coding assistants](https://docs.kernel.org/process/coding-assistants.html), [permissions][cc-perms] |
| [D-WF-18](docs/decisions/workflow.md#d-wf-18-reports-environment-logging-and-comments) | Functions over 100 lines are named in the report; one `Result` function reads the environment; `tracing`, not `eprintln!`; comments cite ADRs, never plan steps, within 100 columns | - | - | Nebula's audit found long functions whose numbered comments named their parts, silent defaults for unparsable variables, prints in libraries and stale plan references in comments (measured) | `too_many_lines` (noise, D-MO-04); a configuration crate by default | `AGENTS.md`, `docs/dev/rust-conventions.md` | [rustfmt wrap_comments](https://rust-lang.github.io/rustfmt/?version=master&search=wrap_comments) |
| [D-WF-19](docs/decisions/workflow.md#d-wf-19-issues-are-the-store-for-loose-ends) | With CI (GitHub), loose ends are issues: step 11 opens one per follow-up, plans name the issues they take up, commits carry `Fixes #N`, and issue work needs no go-ahead | - | - | Nebula's ISSUES.md grew for three weeks into entries nobody could filter or close from a commit, then moved to GitHub issues (own repositories) | An ISSUES.md; a go-ahead per issue; a project board | `.github/ISSUE_TEMPLATE/finding.md`, `AGENTS.md`, `docs/dev/workflow.md` | [GitHub: linking a commit to an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue) |

### TL: Rust tooling, CI and repository hygiene

Records: [docs/decisions/tooling.md](docs/decisions/tooling.md).

| ID | Decision | Default | Option | Why | Alternatives | Files | Sources |
|---|---|---|---|---|---|---|---|
| [D-TL-01](docs/decisions/tooling.md#d-tl-01-toolchain-pin) | `rust-toolchain.toml` pins one exact release with rustfmt, clippy and rust-analyzer; `just setup` and CI install it, Dependabot proposes bumps; a pin below the `rust-version` floor aborts generation | `1.99.0` | `rust_toolchain` | Local builds, CI and rust-analyzer use one compiler, so new lints arrive as a reviewed bump instead of a red build on release day | Floating `stable` (still a value); no toolchain file; libraries never pinning (the MSRV job covers users) | `rust-toolchain.toml`, `pre.rhai`, `.github/dependabot.yml` | [rustup overrides][rustup-overrides], [Dependabot rust-toolchain](https://github.blog/changelog/2025-08-19-dependabot-now-supports-rust-toolchain-updates/) |
| [D-TL-02](docs/decisions/tooling.md#d-tl-02-minimum-supported-rust-version) | `rust-version` is the pin's major.minor for app and bevy and `1.85` for lib, whose CI adds an `msrv` job; a channel pin falls back to `1.85` (bevy: Bevy's `1.95`); a value below that floor aborts | lib `1.85`, else the pin's major.minor | `rust_version`, `msrv_job` | With resolver 3 a low `rust-version` makes Cargo pick older dependencies, which helps a library's users and only hurts an application; Clippy reads `rust-version`, so clippy.toml has no `msrv` | One rule for every kind; `msrv` in clippy.toml; MSRV jobs for applications | `Cargo.toml`, `.github/workflows/ci.yml`, `pre.rhai` | [rust-version](https://doc.rust-lang.org/cargo/reference/rust-version.html), [resolver][cargo-resolver], [Clippy README](https://github.com/rust-lang/rust-clippy/blob/master/README.md) |
| [D-TL-03](docs/decisions/tooling.md#d-tl-03-edition-2024-and-resolver-3) | Edition 2024 in every manifest; the virtual workspace root writes `resolver = "3"` | - | - | A virtual root has no edition to infer the resolver from and fell back to resolver 1 (verified locally); resolver 3 brings the `rust-version`-aware fallback | `resolver = "2"`; leaving the line out | `Cargo.toml`, `crates/<name>/Cargo.toml` | [workspaces][cargo-workspaces], [resolver][cargo-resolver] |
| [D-TL-04](docs/decisions/tooling.md#d-tl-04-lints-in-the-manifest-at-warn) | Lint levels live in `[lints]` or `[workspace.lints]` at `warn` and are denied only by `just lint`; never `#![deny(warnings)]`; a suppression is `#[expect(lint, reason = "...")]` | - | - | An exploratory build or a toolchain bump should never stop on a warning, and denying warnings in source makes every new lint a breaking change | `#![deny(warnings)]`; deny levels in the manifest; member lint tables (Cargo rejects them) | `Cargo.toml`, `crates/<name>/Cargo.toml` | [deny(warnings) anti-pattern](https://rust-unofficial.github.io/patterns/anti_patterns/deny-warnings.html), [cargo#13157](https://github.com/rust-lang/cargo/issues/13157) |
| [D-TL-05](docs/decisions/tooling.md#d-tl-05-lint-tables-and-lint-profile) | Fixed lint tables: rustc idiom lints, `unreachable_pub`, `missing_docs` for lib; Clippy `strict` (pedantic minus noisy lints) or `standard`; restriction lints aimed at agent failures | `strict` (app, lib), `standard` (bevy) | `lint_profile`, `missing_docs` | Pedantic is cheapest on day one and its findings on the developer's code were mostly real (measured), but on Bevy code mostly noise, hence `standard` there | Whole restriction or nursery groups; `clippy::cargo`; `unused_crate_dependencies`; a curated list without pedantic as the default | `Cargo.toml` | [Clippy lints](https://doc.rust-lang.org/clippy/lints.html), measured |
| [D-TL-06](docs/decisions/tooling.md#d-tl-06-bevy-lint-delta) | With `kind = bevy`: `elided_lifetimes_in_paths`, `too_many_arguments` and `type_complexity` allowed, and under `strict` also `needless_pass_by_value` and the cast lints | - | - | On the developer's Bevy game these hits were almost all system parameters and numeric code (measured), and Bevy and bevy_new_2d allow the same Clippy lints | No delta; `rust_2018_idioms` off as a whole; cast lints kept for games | `Cargo.toml` | [Bevy Cargo.toml](https://github.com/bevyengine/bevy/blob/main/Cargo.toml), [bevy#17249](https://github.com/bevyengine/bevy/pull/17249), measured |
| [D-TL-07](docs/decisions/tooling.md#d-tl-07-restriction-lints-kept-and-dropped) | `expect_used` and `let_underscore_must_use` stay off; panics mean bugs, and an `expect` message says why failure is impossible | - | - | `let_underscore_must_use` hit mostly benign code and is bypassed with `_ =` (measured), and an `expect` that states its invariant is the documented use | `expect_used = "warn"`; a ban on `expect` | `Cargo.toml`, `docs/dev/rust-conventions.md` | [Result::expect](https://doc.rust-lang.org/std/result/enum.Result.html#method.expect), [BurntSushi on unwrap](https://burntsushi.net/unwrap/) |
| [D-TL-08](docs/decisions/tooling.md#d-tl-08-clippy-configuration) | `clippy.toml` allows unwrap, expect and printing in tests and shows a commented `disallowed-methods` example; no `allow-dbg-in-tests`, no `msrv` | - | - | In a test a panic is a failure with a message, a `dbg!` is still debris, and `disallowed-methods` is the cheapest home for a project rule | Only the unwrap and expect allowances; `allow-dbg-in-tests`; an `msrv` key | `clippy.toml` | [Clippy configuration](https://doc.rust-lang.org/clippy/lint_configuration.html) |
| [D-TL-09](docs/decisions/tooling.md#d-tl-09-printing-binaries-opt-out-at-the-crate-root) | Print lints warn everywhere; a binary that prints opts out at its crate root with a multi-line `#![expect(clippy::print_stdout, reason = "...")]`, which the app's `main.rs` has and Bevy's does not | - | - | Library code logs and binaries write results (measured: no library print hits, many in binaries), and an `expect` whose lint never fires warns | Print lints for library crates only; printing allowed everywhere | `src/main.rs` | measured, verified locally |
| [D-TL-10](docs/decisions/tooling.md#d-tl-10-unsafe-code-policy) | `unsafe_code = "forbid"`; with `deny`, unsafe code is allowed per item with `#[expect(unsafe_code, reason = "...")]`, a `// SAFETY:` comment and the user's go-ahead | `forbid` | `unsafe_policy` | Most projects never need unsafe, and `forbid` cannot be lowered in source; `deny` fits FFI and firmware, as in the developer's rover | `deny` as the default; no `unsafe_code` lint | `Cargo.toml`, `AGENTS.md` | [rustc lint levels](https://doc.rust-lang.org/rustc/lints/levels.html), own repositories |
| [D-TL-11](docs/decisions/tooling.md#d-tl-11-rustfmt-configuration) | `rustfmt.toml` holds only `style_edition = "2024"`; nightly import grouping is a documented edit | - | - | It keeps a bare `rustfmt` and `cargo fmt` in agreement, unstable options only warn and are ignored on stable, and line endings are `.gitattributes`' job | `newline_style`; a dumped full configuration; nightly-only options by default | `rustfmt.toml` | [Edition Guide](https://doc.rust-lang.org/edition-guide/rust-2024/rustfmt-style-edition.html), [rustfmt configuration][rustfmt-config] |
| [D-TL-12](docs/decisions/tooling.md#d-tl-12-warnings-denied-at-the-gate) | `just lint` runs Clippy with `-D warnings`, the justfile exports `RUSTDOCFLAGS="-D warnings"`, and the gate recipes set `CARGO_BUILD_WARNINGS=deny`, as CI does; never `RUSTFLAGS` | - | - | `-D warnings` cannot deny a misspelled or removed lint name in the `[lints]` tables, which then passed locally and failed CI, while `build.warnings` does, from Cargo 1.97 (dated); only rustdoc reads `RUSTDOCFLAGS`, so it costs no rebuilds | `CARGO_BUILD_WARNINGS` alone; a global export of it (the exploratory `test-one` would stop on warnings); `RUSTFLAGS`; `#![deny(warnings)]` | `justfile`, `.github/workflows/ci.yml` | [Cargo build.warnings](https://doc.rust-lang.org/cargo/reference/config.html#buildwarnings), [Rust 1.97.0](https://blog.rust-lang.org/2026/07/09/Rust-1.97.0/) (dated) |
| [D-TL-13](docs/decisions/tooling.md#d-tl-13-just-as-the-task-runner) | `just` is the one entry point for people, agents and CI; on Windows recipes run in PowerShell and stay shell-neutral; xtask is the upgrade path | - | - | The same recipes behaved identically from PowerShell and Git Bash, and one file is easy to allow, document and call from CI; xtask would force a workspace into the single layout | A `task_runner` option; xtask by default; make; Cargo aliases | `justfile` | [just](https://github.com/casey/just), [cargo-xtask](https://github.com/matklad/cargo-xtask) |
| [D-TL-14](docs/decisions/tooling.md#d-tl-14-the-verify-recipe) | The definition-of-done recipe is `just verify` (`fmt-check`, `lint`, `doc`, `deny`, then `test`, the longest step); there is no `check` recipe | - | - | "check" suggests `cargo check`, and `verify` matches the skill Claude Code runs before commits, so the recipe, the skill and CI share one name; tests last, so a cheap failure shows in a minute | `just ci`; `just check`; the tests third (v0.1.0) | `justfile`, `.claude/skills/verify/SKILL.md` | [skills][cc-skills] |
| [D-TL-15](docs/decisions/tooling.md#d-tl-15-lockfile-policy) | `Cargo.lock` is committed; `--locked` applies only when `CI` is set; no kind ships a lock, the first build writes it and the first commit holds it | - | - | CI still fails on a stale lock, while two local traps (a new workspace member, a first build with dependencies) disappear | `--locked` everywhere; a mandatory setup step; running cargo from `post.rhai` | `justfile`, `README.md` | [cargo build --locked](https://doc.rust-lang.org/cargo/commands/cargo-build.html), [Rust blog, 2023][lockfiles] |
| [D-TL-16](docs/decisions/tooling.md#d-tl-16-test-runner) | `just test` runs nextest, then `cargo test --doc`; CI uses nextest's `ci` profile, which kills a test still running after five minutes; every crate ships a real test | - | - | nextest isolates tests and reports failures clearly but runs no doctests, and it exits with an error when there are no tests | Plain `cargo test` (a documented edit); a `nextest-version` key | `justfile`, `.config/nextest.toml`, `tests/it/main.rs` | [nextest running][nextest-running], [nextest configuration](https://nexte.st/docs/configuration/) |
| [D-TL-17](docs/decisions/tooling.md#d-tl-17-test-layout) | Unit tests inline, moving to a child `tests.rs` once they dominate a file; integration tests in one binary, `tests/it/main.rs` | - | - | Each file in `tests/` is its own crate and link step; consolidating them made Cargo's own test suite much faster to build | One binary per file; a separate tidy test binary | `tests/it/main.rs`, `src/lib.rs` | [matklad, integration tests](https://matklad.github.io/2021/02/27/delete-cargo-integration-tests.html), [Cargo targets](https://doc.rust-lang.org/cargo/reference/cargo-targets.html) |
| [D-TL-18](docs/decisions/tooling.md#d-tl-18-cargo-deny-policy) | A static `deny.toml` (a licence allow-list, bans, crates.io only); `just deny` is in the gate; `just audit` runs in a separate CI job that never blocks pushes or pull requests and fails the weekly run | - | - | A new advisory appears without any commit and would turn unrelated builds red, while a weekly run that cannot fail notifies nobody; the allowed licences suit closed and open projects alike | cargo-audit (advisories only); cargo-deny-action (its own Rust version); advisories in `just verify`; `-L error` (hides every warning) | `deny.toml`, `justfile` | [cargo-deny-action](https://github.com/EmbarkStudios/cargo-deny-action), [cargo-deny configuration](https://embarkstudios.github.io/cargo-deny/checks/cfg.html) |
| [D-TL-19](docs/decisions/tooling.md#d-tl-19-no-unused-dependency-tool) | No unused-dependency check in the baseline; cargo-machete and cargo-shear are documented extras | - | - | A tool missing from some machines breaks local and CI parity, and Cargo's own `unused_dependencies` lint is due in 1.100 (dated) | cargo-machete as a CI gate; pre-allowing it in settings | `/docs/customising.md` | [Cargo lints](https://doc.rust-lang.org/nightly/cargo/reference/lints.html) (dated) |
| [D-TL-20](docs/decisions/tooling.md#d-tl-20-git-attributes) | `.gitattributes`: `* text=auto eol=lf`, `*.rs diff=rust`, CRLF for `.cmd` and `.bat`; the template root has the same rules | - | - | `eol` overrides `core.autocrlf`, which is on for the developer's machine, and `cargo generate --git` needs the root copy to check payload files out with LF (verified locally) | Relying on `core.autocrlf`; the payload copy only | `.gitattributes`, `/.gitattributes` | [gitattributes](https://git-scm.com/docs/gitattributes) |
| [D-TL-21](docs/decisions/tooling.md#d-tl-21-editorconfig) | `.editorconfig`: UTF-8, LF, final newline, trimmed trailing whitespace, 4-space indent; 2 for YAML and JSON; Markdown keeps trailing spaces | - | - | It is cheap and editor-neutral, and with `.gitattributes` it keeps CRLF and stray whitespace out of diffs | No file; per-editor settings | `.editorconfig` | [EditorConfig](https://editorconfig.org/) |
| [D-TL-22](docs/decisions/tooling.md#d-tl-22-git-ignore-rules) | `.gitignore` holds `/target` and the personal Claude Code files, never `Cargo.lock`; editor and OS files belong in each user's global ignore file | - | - | The lock is committed, and editor patterns differ per person, which is what `core.excludesFile` is for | A long generic list; ignoring `Cargo.lock` | `.gitignore` | [Rust blog, 2023][lockfiles] |
| [D-TL-23](docs/decisions/tooling.md#d-tl-23-no-cargo-config-file) | No `.cargo/config.toml`; when a project needs one it holds only project-intrinsic settings, and machine settings (linker, SDK paths, Bevy's fast-build file) stay out of the repository | - | - | The developer's repositories show both needs, including a tracked absolute path that broke elsewhere, and Cargo merges configuration from several levels | Never a config file; an inactive copy of Bevy's fast-build configuration | `/docs/embedded.md`, `/docs/customising.md` | [Cargo configuration](https://doc.rust-lang.org/cargo/reference/config.html) |
| [D-TL-24](docs/decisions/tooling.md#d-tl-24-ci-workflow) | One `ci.yml` runs `just verify` on every push and pull request and advisories weekly; read-only permissions, actions pinned to commit SHAs, job timeouts, tool versions equal to the local installs | `linux` (app, bevy), `linux+windows` (lib) | `ci` | One entry point keeps CI identical to a local run, and a full SHA is the only immutable action reference; libraries serve every OS, while applications are checked locally on Windows | One workflow per check; tag references; a toolchain action; Windows for every kind | `.github/workflows/ci.yml`, `post.rhai` | [GitHub secure use](https://docs.github.com/en/actions/reference/security/secure-use), [zizmor audits][zizmor] |
| [D-TL-25](docs/decisions/tooling.md#d-tl-25-dependabot) | Unless `ci = none`, Dependabot updates crates, GitHub Actions and the toolchain monthly, grouped, after a 7-day cooldown | - | - | It keeps the SHA and toolchain pins current; skipping a release's first days is a general supply-chain rule, illustrated by the 2026 arrayref compromise | Renovate (needs an app install); weekly updates; no cooldown | `.github/dependabot.yml` | [Dependabot options](https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference), [arrayref](https://blog.rust-lang.org/2026/08/20/supply-chain-attack-on-arrayref/) (illustration) |
| [D-TL-26](docs/decisions/tooling.md#d-tl-26-ci-extras-are-opt-in) | typos, zizmor, semver checks, cargo-hack, coverage, macOS, release tooling, bevy_lint, a wasm check and more are documented extras; a check extra adds a `just` recipe and the CI step that calls it | - | - | These tools are not installed on every machine, so a default CI job would fail where `just verify` passes | typos as a default CI job | `/docs/customising.md` | judgement (local and CI parity), [zizmor audits][zizmor] |
| [D-TL-27](docs/decisions/tooling.md#d-tl-27-build-profiles) | app and lib keep Cargo's default profiles; profile tweaks are documented edits | - | - | Every tweak trades compile time for speed and should follow a measurement | Profile options in the template | `Cargo.toml`, `/docs/customising.md` | [Cargo profiles](https://doc.rust-lang.org/cargo/reference/profiles.html), [Rust Performance Book](https://nnethercote.github.io/perf-book/build-configuration.html) |
| [D-TL-28](docs/decisions/tooling.md#d-tl-28-bevy-kind) | `kind = bevy` adds `bevy = "0.19"`, a plugin with headless tests, a `dev` feature outside `default` for `just dev`, Bevy's profiles plus a `ci` profile, CI system libraries and an AGENTS.md section | - | - | Bevy is the developer's main framework, and its setup guide recommends these profiles and dynamic linking while developing; keeping `dev` out of `default` means a release build never needs the Bevy dylib | bevy_new_2d's `dev_native` in `default`; a dynamic-linking sub-option; `bevy_lint` by default (no release for Bevy 0.19, dated); a Bevy-library kind | `Cargo.toml`, `src/lib.rs`, `src/main.rs`, `justfile`, `.github/workflows/ci.yml`, `deny.toml` | [Bevy setup](https://bevy.org/learn/quick-start/getting-started/setup/), [bevy#14291](https://github.com/bevyengine/bevy/issues/14291), [Bevy Linux dependencies](https://github.com/bevyengine/bevy/blob/main/docs/linux_dependencies.md), [cargo remove source](https://github.com/rust-lang/cargo/blob/master/src/bin/cargo/commands/remove.rs) |
| [D-TL-29](docs/decisions/tooling.md#d-tl-29-tool-doctor-and-setup) | `just doctor` prints the tool versions and `just setup` runs `rustup toolchain install`; the generated README installs the tools at the versions CI pins, which equal the local installs | - | - | Local and CI versions must match, or a check passes in one place and fails in the other (an unversioned install got cargo-deny 0.20 against CI's 0.19), and downloading a toolchain should be a deliberate step | A setup recipe that runs `cargo install`; no doctor recipe; an unversioned install line | `justfile`, `README.md` | [rustup overrides][rustup-overrides], verified locally |
| [D-TL-30](docs/decisions/tooling.md#d-tl-30-opt-in-git-hook) | `.githooks/pre-commit` runs `cargo fmt --all --check` and is off until `just install-hooks`; the template stores it as mode 100755 | - | - | Git for Windows runs hooks with its own `sh`; a fast format check catches the docs- and tests-only commits the verify step skips, and slow hooks get bypassed | cargo-husky; the pre-commit framework; lefthook; a hook running all of `just verify` | `.githooks/pre-commit`, `justfile` | [githooks](https://git-scm.com/docs/githooks), verified locally |
| [D-TL-31](docs/decisions/tooling.md#d-tl-31-no-release-tooling) | Every project has a Keep a Changelog `CHANGELOG.md` and `publish = false`; release-plz, cargo-dist and trusted publishing are documented extras | - | - | Nothing reaches crates.io by accident, and release automation pays off only for projects that publish | release-plz or cargo-dist by default | `CHANGELOG.md`, `Cargo.toml`, `/docs/customising.md` | [Keep a Changelog][keepachangelog], [release-plz](https://release-plz.dev/docs) |
| [D-TL-32](docs/decisions/tooling.md#d-tl-32-licence-from-one-value) | One value sets both the manifest's licence and the LICENSE files; `proprietary` writes neither; Prosperity, which is not an SPDX identifier, writes `license-file = "LICENSE.md"` | `proprietary` (app, bevy), `MIT OR Apache-2.0` (lib) | `license` | A template that silently gives a private application MIT is a reported complaint, while libraries follow the ecosystem's dual licence | `MIT OR Apache-2.0` for every kind; no licence handling; `license = "Prosperity-3.0.0"` (not SPDX) | `Cargo.toml`, `LICENSE-MIT`, `LICENSE-APACHE`, `LICENSE-PROSPERITY.md`, `post.rhai` | [Cargo licence fields](https://doc.rust-lang.org/cargo/reference/manifest.html#the-license-and-license-file-fields), [ratatui/templates#118](https://github.com/ratatui/templates/issues/118), [API guidelines](https://rust-lang.github.io/api-guidelines/necessities.html) |
| [D-TL-33](docs/decisions/tooling.md#d-tl-33-no-default-members) | The workspace root leaves `default-members` unset, with a commented stanza for when to set it; every recipe passes `--workspace` | - | - | Unset, commands cover every member; set, it silently narrows a bare `cargo test`, which pays off only beside a heavy crate | `default-members` set to the light crates | `Cargo.toml` | [workspaces][cargo-workspaces] |
| [D-TL-34](docs/decisions/tooling.md#d-tl-34-embedded-is-not-a-kind) | Embedded is not a kind and there is no `no_std` option; [docs/embedded.md](docs/embedded.md) gives the exact edits, and firmware starts from a vendor generator with this template's files layered on | - | - | Toolchains, runners and HAL features are vendor-specific and the vendors maintain generators; the evidence for a `no_std` option is a single crate | An `embedded` kind; a `no_std` option | `/docs/embedded.md` | [esp-generate](https://github.com/esp-rs/esp-generate), [knurling app-template](https://github.com/knurling-rs/app-template) |
| [D-TL-35](docs/decisions/tooling.md#d-tl-35-no-tidy-test) | No tidy test; a `tests/it/tidy.rs` module is a documented extra | - | - | Its checks are covered by lints and by `cargo new` writing the lint inheritance itself, until a project has conventions that no lint covers | A tidy test by default | `/docs/customising.md` | [matklad, Mechanical habits](https://matklad.github.io/2025/12/06/mechanical-habits.html) |
| [D-TL-36](docs/decisions/tooling.md#d-tl-36-fewer-links-in-the-test-build) | Binaries are declared `test = false` and the nextest lines pass `--tests`, so `just test` links only the targets that hold tests | - | - | A binary without tests still linked as a harness, and every example too: with the line tables, Nebula's test build after a leaf edit fell from 94 to 34 s (measured) | Merging the lib and `it` test binaries; leaving the binary a harness | `Cargo.toml`, `crates/<name>/Cargo.toml`, `justfile` | [cargo test target selection](https://doc.rust-lang.org/cargo/commands/cargo-test.html#target-selection) |
| [D-TL-37](docs/decisions/tooling.md#d-tl-37-what-a-test-asserts-and-how-long-it-runs) | Assertions that can fail, expected values from an independent route, one `#[test]` per expensive fixture, runs sized to their check, no sleeps or wall clocks | - | - | Nebula's audit found each fault three or more times; under nextest's process per test a shared fixture is rebuilt per test, and 88% of its test time was one crate (measured) | Fixtures in `OnceLock`; `#[ignore]`d reports; one assertion per test | `AGENTS.md`, `docs/dev/rust-conventions.md` | [nextest, how it works](https://nexte.st/docs/design/how-it-works/), [cargo environment variables](https://doc.rust-lang.org/cargo/reference/environment-variables.html) |
| [D-TL-38](docs/decisions/tooling.md#d-tl-38-error-crates-from-the-start) | Every kind depends on `thiserror`, app and bevy also on `anyhow`, from generation; no kind ships a rendered `Cargo.lock`, the first build writes it | - | - | The conventions prescribe both, but as a dependency decision they came late: Nebula converted about a dozen hand-written error impls a month in (own repositories) | Adding them at the first error type; `thiserror` alone; a rendered lock with pinned versions | `Cargo.toml`, `crates/<name>/Cargo.toml`, `/template/cargo-generate.toml` | [thiserror](https://docs.rs/thiserror), [anyhow](https://docs.rs/anyhow) |

### MO: module organisation and crate splitting

Records: [docs/decisions/modules.md](docs/decisions/modules.md).

| ID | Decision | Default | Option | Why | Alternatives | Files | Sources |
|---|---|---|---|---|---|---|---|
| [D-MO-01](docs/decisions/modules.md#d-mo-01-module-file-style) | A module with children uses one file style, enforced by one Clippy lint: `self_named` (`foo.rs` plus `foo/`, lint `mod_module_files`) or `mod_rs` (`foo/mod.rs`, lint `self_named_module_files`) | `self_named` | `module_style` | A mix is the documented failure; the Reference and the Book favour self-named files, which also save agents a file move, while most large projects and most of the developer's code use `mod.rs`, hence a prompt | An unenforced choice; a conversion hook (D-MO-02); `mod_rs` as the default | `Cargo.toml`, `AGENTS.md` | [Book ch. 7.5](https://doc.rust-lang.org/book/ch07-05-separating-modules-into-different-files.html), [Reference: modules](https://doc.rust-lang.org/reference/items/modules.html) |
| [D-MO-02](docs/decisions/modules.md#d-mo-02-no-module-style-conversion-hook) | Generation never converts module files between the two styles | - | - | The skeleton has no module with children, so a conversion step would never change anything | A `post.rhai` step renaming module files | `post.rhai` | judgement |
| [D-MO-03](docs/decisions/modules.md#d-mo-03-when-to-create-a-module) | One concept per module, named for the domain, never `utils`, `helpers`, `common`, `misc`, `types` or `manager`; a module protects an invariant, serves two or more callers, or isolates platform code | - | - | The module is Rust's unit of privacy, and modules named for a kind of thing say nothing about what they contain | Splitting by size; organising by kind (`types.rs`, `traits.rs`) | `docs/dev/rust-conventions.md`, `AGENTS.md` | [Reference: visibility](https://doc.rust-lang.org/reference/visibility-and-privacy.html), [Go blog: package names](https://go.dev/blog/package-names) |
| [D-MO-04](docs/decisions/modules.md#d-mo-04-size-thresholds-are-prompts) | Past about 500 lines look for a seam, past about 1000 split or justify, and a function past about 100 lines gets a second look; no lint enforces it | - | - | The defect research finds no reliable size threshold, but large files cost agents (a read returns a partial view) and grew unchecked in the developer's code | A hard limit or a file-length lint; `too_many_lines` on; one threshold | `AGENTS.md`, `docs/dev/rust-conventions.md` | [rustc tidy](https://github.com/rust-lang/rust/blob/main/src/tools/tidy/src/style.rs), [tools reference][cc-tools], measured |
| [D-MO-05](docs/decisions/modules.md#d-mo-05-when-a-module-becomes-a-folder) | A module becomes a folder for two or more cohesive sub-concepts, outgrown tests or per-platform variants; its root is the facade; the tree stays about three levels deep | - | - | A facade with `pub use` lets files split without changing public paths, and flat trees need less upkeep than deep ones | Folders from the start; no depth guidance | `docs/dev/rust-conventions.md` | [Book ch. 7.4](https://doc.rust-lang.org/book/ch07-04-bringing-paths-into-scope-with-the-use-keyword.html), [matklad, Large Rust Workspaces][matklad-workspaces] |
| [D-MO-06](docs/decisions/modules.md#d-mo-06-workspace-layout) | `workspace` gives a virtual root (resolver 3, `crates/*`, shared package, dependency and lint tables; Bevy's profiles for `kind = bevy` only) and flat `crates/<name>/` members that inherit everything | `single` | `layout` | A virtual root treats every member alike, and `cargo new crates/<name> --lib` writes the inheritance lines itself (verified locally); one package is the right start | A root package plus members; nested crate folders; a separate template per layout | `Cargo.toml`, `crates/<name>/Cargo.toml`, `post.rhai` | [matklad, Large Rust Workspaces][matklad-workspaces], [workspaces][cargo-workspaces] |
| [D-MO-07](docs/decisions/modules.md#d-mo-07-visibility) | Items are private or `pub(crate)` unless they are API (`unreachable_pub` on); a new `pub` item is a T2 decision only in a library, as an app's public API is what users see; one public path per item | - | - | rustc recommends `pub(crate)` for crate-internal items, and a small public surface keeps dead-code warnings working; in an app every function `main.rs` or `tests/it` calls must be `pub`, so "`pub` = T2" made routine app work a planned feature | Plain `pub` inside private modules; `redundant_pub_crate`; the lint only in libraries | `Cargo.toml`, `AGENTS.md` | [rustc lints](https://doc.rust-lang.org/rustc/lints/listing/allowed-by-default.html), [Pragmatic Rust Guidelines](https://microsoft.github.io/rust-guidelines/) |
| [D-MO-08](docs/decisions/modules.md#d-mo-08-when-to-split-a-crate) | One package by default; a new crate needs a reason (a proc macro, a boundary the compiler should enforce, heavy optional dependencies, platform code, reuse, a measured build bottleneck) | - | - | Build parallelism depends on the shape of the crate graph, a split ends dead-code analysis across it, and proc macros must be their own crate | Many small crates (Microsoft's M-SMALLER-CRATES); one crate per layer | `docs/dev/rust-conventions.md` | [matklad, Fast Rust Builds](https://matklad.github.io/2021/09/04/fast-rust-builds.html), [Reference: procedural macros](https://doc.rust-lang.org/reference/procedural-macros.html), [Cargo resolver: features](https://doc.rust-lang.org/cargo/reference/resolver.html#features) |
| [D-MO-09](docs/decisions/modules.md#d-mo-09-library-plus-a-thin-main) | Every kind has a library target and tests; app and bevy add a thin `src/main.rs` that uses the library by crate name and never declares `mod`; lib has no `main.rs` | `app` | `kind` | `main` cannot be tested directly, `cargo test --doc` fails without a library and nextest without a test, and a `mod` declared in both roots compiles a file twice | A binary-only crate; separate library and binary crates from the start | `src/lib.rs`, `src/main.rs`, `tests/it/main.rs`, `cargo-generate.toml` | [Book ch. 12.3](https://doc.rust-lang.org/book/ch12-03-improving-error-handling-and-modularity.html), [internals thread](https://internals.rust-lang.org/t/deprecating-having-both-src-lib-rs-and-src-main-rs-in-the-same-package/23033) |
| [D-MO-10](docs/decisions/modules.md#d-mo-10-crate-name-casing) | Crate-name casing is not an option: a name typed in snake_case stays snake_case, any other becomes kebab-case; new members follow the existing casing | - | - | cargo-generate already behaves this way, so an option would duplicate the name, and the API guidelines leave crate casing open | A `crate_case` option; always kebab-case | `AGENTS.md`, `docs/dev/rust-conventions.md` | [cargo-generate built-in placeholders][cg-builtins], [API guidelines: naming](https://rust-lang.github.io/api-guidelines/naming.html) |
| [D-MO-11](docs/decisions/modules.md#d-mo-11-item-order-and-imports) | In a file: `use`, then `mod`, then the main items, types before functions; imports grouped std, external, `crate::` by convention | - | - | The Style Guide orders items this way, and rustfmt's `group_imports` is unstable, so the grouping is written down instead | Nightly `group_imports` (a documented edit); `arbitrary_source_item_ordering` | `docs/dev/rust-conventions.md`, `rustfmt.toml` | [Style Guide: items](https://doc.rust-lang.org/style-guide/items.html), [rustfmt configuration][rustfmt-config] |
| [D-MO-12](docs/decisions/modules.md#d-mo-12-module-lints-left-off) | `module_name_repetitions`, `redundant_pub_crate`, `arbitrary_source_item_ordering` and `inline_modules` stay off; `module_inception` stays on | - | - | Clippy moved the first to restriction as too pedantic, the second contradicts `unreachable_pub`, and the third defeats top-down reading order | Enabling any of them; whole restriction or nursery groups | `Cargo.toml`, `docs/dev/rust-conventions.md` | [clippy#13541](https://github.com/rust-lang/rust-clippy/pull/13541), [clippy#5369](https://github.com/rust-lang/rust-clippy/issues/5369) |
| [D-MO-13](docs/decisions/modules.md#d-mo-13-single-to-workspace-migration) | A single package becomes a workspace by a documented recipe, as a T3 change with an ADR; a young project can copy the manifests of a fresh workspace generation | - | - | Scripted, the recipe gave manifests identical to a fresh `workspace` generation and an unchanged lock, so `layout` is not a one-way door | A full regeneration and manual merge; an automated migration command | `docs/dev/rust-conventions.md`, `/docs/customising.md` | verified locally |
| [D-MO-14](docs/decisions/modules.md#d-mo-14-one-home-for-each-value-types-that-say-what-they-hold) | One home per value (no parallel arrays, shared numbers defined once), tuples only for nameless parts, enums for modes, fixed-width types across boundaries, one copy of a helper, three import groups | - | - | Nebula's audit found parallel arrays that drifted, constants duplicated between WGSL and Rust, `usize` on the wire and a helper written twice, each behind a bug or a review round (measured) | Lints (none exist for these); a shader-constant generator by default | `AGENTS.md`, `docs/dev/rust-conventions.md` | [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/) |

### CG: cargo-generate mechanics and options

Records: [docs/decisions/cargo-generate.md](docs/decisions/cargo-generate.md).

| ID | Decision | Default | Option | Why | Alternatives | Files | Sources |
|---|---|---|---|---|---|---|---|
| [D-CG-01](docs/decisions/cargo-generate.md#d-cg-01-repository-layout) | The payload lives in `template/`; the root holds maintainer files only and has no `Cargo.toml` | - | - | A root workspace failed three ways: `RUSTUP_TOOLCHAIN` leaked into generated projects, projects generated inside it failed every cargo command, and cargo-generate rewrote the root manifest | The template at the root; a committed snapshot workspace; an xtask matrix | `/justfile`, `/test-matrix.sh`, `/.gitignore` | [rustup environment variables](https://rust-lang.github.io/rustup/environment-variables.html), [cargo#9922](https://github.com/rust-lang/cargo/issues/9922), verified locally |
| [D-CG-02](docs/decisions/cargo-generate.md#d-cg-02-location-and-favorite-name) | The template lives at `Misc/rust-template` with the favorite `rust`; the favorite and the README's commands reach the checkout with `git =` or `--git` and the subfolder `template` | - | - | The developer asked for it beside his other utility repositories, and a one-word favorite keeps the everyday command short; `git =` clones only committed files, while `path =` copied the whole checkout, built previews included (verified locally) | A path inside one project; a GitHub-only template; a `path =` favorite; a favorite pointing at `<checkout>/template` | `docs/decisions/0001-template-baseline.md` | the developer's request, verified locally |
| [D-CG-03](docs/decisions/cargo-generate.md#d-cg-03-minimum-cargo-generate-version) | `cargo_generate_version = ">=0.23.7"` | - | - | The field is a Cargo version requirement, so a bare version would be a caret requirement that refuses 0.24 and later; 0.23.7 is what every check ran on | A caret requirement; raising the floor to 0.25 | `cargo-generate.toml`, `/.github/workflows/template-ci.yml` | [require_version](https://cargo-generate.github.io/cargo-generate/templates/require_version.html) |
| [D-CG-04](docs/decisions/cargo-generate.md#d-cg-04-option-architecture) | Four prompts plus the name; nine advanced options behind `customize`, each defaulting to `preset` and filled from one preset table in `pre.rhai`; everything else is a documented edit | `false` | `customize` | Every prompt costs every user and every option multiplies the combinations to keep correct, and the sentinel keeps each default in one place | About forty prompted options; `sub_templates` per variant (they cannot share files); defaults in two files | `cargo-generate.toml`, `pre.rhai`, `/scripts/matrix_rows.py` | [conditionals](https://cargo-generate.github.io/cargo-generate/templates/conditional.html), [cargo-generate#1054][cg-1054] |
| [D-CG-05](docs/decisions/cargo-generate.md#d-cg-05-default-first-in-every-choice-list) | Every choice list puts its default first (`preset` for the advanced options) | - | - | cargo-generate 0.23.x preselects the default with a binary search over the unsorted list, and a list with the default elsewhere preselected the wrong value (verified locally) | Sorted lists, right only by coincidence | `cargo-generate.toml` | [interactive.rs, v0.23.7](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/interactive.rs) |
| [D-CG-06](docs/decisions/cargo-generate.md#d-cg-06-hook-discipline) | `pre.rhai` fills a value only when unset or `preset`, validates every option and aborts on a bad one; advanced options are strings; `[conditional]` uses only prompted placeholders | - | - | An unguarded set silently beats every supplied value, and undeclared values skip validation, reach no conditional and arrive as strings in which `"false"` is true (all verified locally) | Unguarded sets; bool advanced options; conditionals on advanced options | `pre.rhai`, `post.rhai`, `cargo-generate.toml` | [lib.rs, v0.23.7](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/lib.rs), verified locally |
| [D-CG-07](docs/decisions/cargo-generate.md#d-cg-07-the-lib-flag-selects-the-lib-kind) | `init.rhai` maps `--lib` to `kind = lib`; `--bin` changes nothing | - | - | `crate_type` is `bin` unless `--lib` is given, and a value set in the init hook feeds the conditionals and wins over `-d kind=...` | Ignoring `--lib`; a separate `crate_type` option | `init.rhai` | [cargo-generate built-in placeholders][cg-builtins] |
| [D-CG-08](docs/decisions/cargo-generate.md#d-cg-08-liquid-include-allowlist) | Only the files in the `include` allowlist go through Liquid, the rest are copied byte for byte; GitHub's and just's braces sit in raw blocks | - | - | Liquid fails silently, so a new file that needs a variable should leak its placeholder visibly instead of having braces rewritten; the MIT and Prosperity licences are rendered for their copyright lines | An exclude list; rendering every file | `cargo-generate.toml`, `justfile`, `.github/workflows/ci.yml`, `LICENSE-MIT`, `LICENSE-PROSPERITY.md` | [cargo-generate pitfalls](https://cargo-generate.github.io/cargo-generate/templates/pitfalls.html), verified locally |
| [D-CG-09](docs/decisions/cargo-generate.md#d-cg-09-liquid-suffix-on-tool-discovered-files) | Every payload file a tool finds by name (agent files, skills, settings, manifests, the lock, the toolchain file, the justfile) carries a `.liquid` suffix; maintainer settings add `claudeMdExcludes` | - | - | cargo-generate strips the suffix anyway, and without it Claude Code, rustup and just would pick up the payload's files while the template is being maintained | `claudeMdExcludes` alone; renaming files in `post.rhai` | `/.claude/settings.json`, `/AGENTS.md` | [memory][cc-memory], [skills][cc-skills] |
| [D-CG-10](docs/decisions/cargo-generate.md#d-cg-10-one-source-tree-for-both-layouts) | One source tree serves both layouts: for `workspace`, `post.rhai` moves `src`, `tests`, `benches`, `examples` and `build.rs` into `crates/<name>/` | - | - | One copy of every source file, and the moved tree builds with all targets (verified locally) | Two source trees; `sub_templates` per layout; separate repositories | `post.rhai`, `crates/<name>/Cargo.toml` | [cargo-generate#1054][cg-1054], verified locally |
| [D-CG-11](docs/decisions/cargo-generate.md#d-cg-11-rendered-lockfile) | Superseded by D-TL-38: app and lib shipped a rendered one-package `Cargo.lock` while they had no dependencies; since v0.2.0 every kind's first cargo command writes it | - | - | For a package without dependencies the rendered lock was byte-identical to Cargo's (verified locally); with dependencies in every kind no rendered lock is exact | A setup step; cargo run from `post.rhai` (needs `--allow-commands`); no lock (the outcome) | `cargo-generate.toml` | verified locally, [Rust blog, 2023][lockfiles] |
| [D-CG-12](docs/decisions/cargo-generate.md#d-cg-12-comma-safe-settings-json) | In `settings.json.liquid` every conditional entry ends with its own comma and precedes an always-present one; decision IDs live in Liquid comments | - | - | Settings are strict JSON and one trailing comma breaks a project's settings; with one optional hook this is simpler than a leading separator, and Windows PowerShell 5.1 is a strict second parser | The leading-separator pattern everywhere; building the JSON in a hook; checking with the lenient PowerShell 7 | `.claude/settings.json` | [ConvertFrom-Json](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/convertfrom-json?view=powershell-7.5), verified locally |
| [D-CG-13](docs/decisions/cargo-generate.md#d-cg-13-generated-code-is-clean-for-any-valid-crate-name) | Generated Rust names the crate only in `use` lines and backticks, so it is format- and lint-clean for any valid crate name; `pre.rhai` rejects any other name | - | - | In the prototype a long name broke `cargo fmt --check` and a snake_case name tripped Clippy's `doc_markdown`; names such as `2048-game`, `match` or `MyApp` with `--force` generated and then failed every cargo command | Accepting a reformat on the first `just fmt`; restricting names beyond what Cargo and the generated `use` lines need | `src/lib.rs`, `src/main.rs`, `tests/it/main.rs`, `pre.rhai` | verified locally (matrix rows with a 56-character and a snake_case name, and four abort rows), [crate_name.rs, v0.23.7](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/template_variables/crate_name.rs) |
| [D-CG-14](docs/decisions/cargo-generate.md#d-cg-14-git) | The git repository starts without a commit: the generated README gives the first-commit commands, AGENTS.md step 2 stops until one exists, and agent files say "the default branch" | - | - | The first branch depends on how the template is reached, a commit from a hook would need `--allow-commands`, and before the first commit there is no base to branch from, diff against or review | A commit from `post.rhai`; naming `main` in the agent files | `README.md`, `AGENTS.md`, `docs/dev/workflow.md` | [git/utils.rs, v0.23.7](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/git/utils.rs), verified locally |
| [D-CG-15](docs/decisions/cargo-generate.md#d-cg-15-personal-defaults-in-a-favorite) | Personal preferences go in `[favorites.rust.values]` of `~/.cargo/cargo-generate.toml`, not in global `[values]` and not in the template's defaults | - | - | Favorite values apply to this template only, beat its defaults, suppress their prompts and work for advanced options while `customize` stays false (verified locally; the matrix row `v01` checks the order of every value source on each run) | The developer's taste as the template defaults; global `[values]` | `pre.rhai` | verified locally, [favorites](https://cargo-generate.github.io/cargo-generate/favorites.html), [default values for placeholders](https://cargo-generate.github.io/cargo-generate/templates/template_defined_placeholders.html#default-values-for-placeholders), [interactive.rs, v0.23.7](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/interactive.rs), [app_config.rs, v0.23.7](https://github.com/cargo-generate/cargo-generate/blob/v0.23.7/src/app_config.rs) |
| [D-CG-16](docs/decisions/cargo-generate.md#d-cg-16-template-test-matrix) | `test-matrix.sh` generates 65 rows outside the repository (prompts, pairwise over all 13 options, settings variants, edge cases, value sources, lock, resolve, abort); `just matrix-full` adds builds | - | - | Building every combination is out of reach and the interactions that matter are between two options or inside one file; each check was seen failing on an injected defect, after the first abort and lock checks were found unable to fail | An xtask matrix; cargo-generate's `--test`; the full product of options | `/test-matrix.sh`, `/scripts/matrix_rows.py`, `/scripts/check_project.py`, `/scripts/check_schema.py`, `/justfile` | verified and measured locally |
| [D-CG-17](docs/decisions/cargo-generate.md#d-cg-17-template-ci) | Template CI runs the decision check and the matrix on Ubuntu and Windows with cargo-generate 0.23.7 (render) and the latest (full), weekly in full on all four, plus a weekly Bevy build | - | - | The cargo-generate version affects only rendering, so a floor render plus a latest full run covers both at about half the cost; the official action is Linux-only and pins 0.20.0 | cargo-generate-action; four full jobs per push; Linux only | `/.github/workflows/template-ci.yml` | [cargo-generate-action](https://github.com/cargo-generate/cargo-generate-action), [install-action TOOLS.md](https://github.com/taiki-e/install-action/blob/main/TOOLS.md) |
| [D-CG-18](docs/decisions/cargo-generate.md#d-cg-18-template-versioning) | Releases are `vX.Y.Z` tags with a Keep a Changelog file; `pre.rhai` always sets `template_version`, and each project records it with every option value in ADR 0001 | `0.1.0` | `template_version` | The update path needs to know which template made a project and with which values, and replaying an old values block must not stamp an old version on a newer render | Commit hashes only; a version in Cargo.toml metadata | `pre.rhai`, `docs/decisions/0001-template-baseline.md`, `/CHANGELOG.md` | [Keep a Changelog][keepachangelog], [SemVer 2.0.0](https://semver.org/spec/v2.0.0.html) |
| [D-CG-19](docs/decisions/cargo-generate.md#d-cg-19-manual-update-path) | Updating a project is manual: regenerate from ADR 0001's `[values]` block into a temporary directory and merge the difference by hand | - | - | cargo-generate 0.23.7 has no command that re-applies a template, and merge-based distribution suits a CI-only repository, not a project whose owner edits every file | Merge-based distribution (jonhoo's rust-ci-conf); an update script | `docs/decisions/0001-template-baseline.md` | [rust-ci-conf DOCS.md][jonhoo-docs], verified locally (`cargo generate --help`) |
| [D-CG-20](docs/decisions/cargo-generate.md#d-cg-20-maintainer-tooling) | The repository has its own agent setup for maintaining the template: `AGENTS.md`, `CLAUDE.md`, a maintainer `verify` skill, a justfile that calls Git Bash explicitly, settings with `claudeMdExcludes` | - | - | The verify-before-commit instruction then runs the template's own gate, and `bash` on PowerShell's PATH is the WSL launcher | No maintainer agent files; a skill with `allowed-tools` | `/AGENTS.md`, `/CLAUDE.md`, `/.claude/settings.json`, `/.claude/skills/verify/SKILL.md`, `/justfile` | [skills][cc-skills], verified locally |

### DL: documentation and the decision log

Records: [docs/decisions/docs.md](docs/decisions/docs.md).

| ID | Decision | Default | Option | Why | Alternatives | Files | Sources |
|---|---|---|---|---|---|---|---|
| [D-DL-01](docs/decisions/docs.md#d-dl-01-template-readme) | This README: the guide, from quick start to known limitations, then the decision index, one table per area with short rows; the exact snippets live in two linked guides | - | - | The developer asked that the README list and explain every decision, so a new thread or a person understands what was built and why; short rows in per-area tables read one area at a time, and the depth is one click away | Everything in `<details>` blocks; comments only (rust-ci-conf); prose only (bevy_new_2d); the index in per-area files | `/README.md`, `/docs/customising.md`, `/docs/embedded.md` | the developer's request, [rust-ci-conf DOCS.md][jonhoo-docs], [bevy_new_2d design.md](https://github.com/TheBevyFlock/bevy_new_2d/blob/main/docs/design.md) |
| [D-DL-02](docs/decisions/docs.md#d-dl-02-detail-records) | One record per decision in `docs/decisions/<area>.md`, with eight fields; IDs are never renumbered or reused | - | - | A record carries what someone needs before changing a decision (evidence, rejected options, files, checks, a revisit trigger), in MADR's shape plus implementation and enforcement fields | One MADR file per decision; the records inside the README | `/docs/decisions/*.md`, `/docs/maintaining.md` | [MADR][madr] |
| [D-DL-03](docs/decisions/docs.md#d-dl-03-decision-ids-at-the-point-of-use) | Files carry the IDs of the decisions they implement, in comments; JSON, skills and `Cargo.lock` are listed in this index's Files column instead | - | - | "Why is this line here?" gets an answer in place, and Claude Code strips block comments, so IDs in instruction files cost no tokens | IDs only in the README; IDs in visible text | `/docs/maintaining.md` | [memory][cc-memory] |
| [D-DL-04](docs/decisions/docs.md#d-dl-04-decision-log-check) | `scripts/check_decisions.py` (`just check-decisions`, template CI) fails when this index, the records, the placeholders, the IDs in files and the Files entries disagree, or an index cell is too long | - | - | None of the templates studied stops code, placeholders and documentation from drifting apart; stdlib Python parses the nested TOML reliably | A bash script; an xtask; no check | `/scripts/check_decisions.py`, `/justfile`, `/.github/workflows/template-ci.yml` | judgement, verified locally (injected defects caught) |
| [D-DL-05](docs/decisions/docs.md#d-dl-05-documentation-in-a-generated-project) | A generated project starts with a short README, `CHANGELOG.md`, the two `docs/dev/` files and ADR 0001, recording every option value and where the template's records are; later ADRs start at 0002 | - | - | A project needs its starting conventions on record where agents look, without the noise of the template's whole log | Copying the template's log into each project; no ADR | `README.md`, `CHANGELOG.md`, `docs/decisions/0001-template-baseline.md`, `docs/dev/*.md` | [MADR][madr] |
| [D-DL-06](docs/decisions/docs.md#d-dl-06-calibrated-claims) | Claims are worded by evidence strength: no precise census numbers; 2026 preprints, single-vendor and self-reported results labelled; incidents as illustrations; Rust 1.97 to 1.100 facts marked dated | - | - | A review found claims stated more firmly than their evidence, and a decision defended for the wrong reason is fragile | Quoting figures as found; dropping weak evidence | `/README.md`, `/docs/decisions/*.md` | [Gloaguen et al.][gloaguen] (an example preprint), [Vercel][vercel] (an example single-vendor result) |
<!-- decision-index:end -->

[cc-memory]: https://code.claude.com/docs/en/memory
[cc-best]: https://code.claude.com/docs/en/best-practices
[cc-skills]: https://code.claude.com/docs/en/skills
[cc-perms]: https://code.claude.com/docs/en/permissions
[cc-modes]: https://code.claude.com/docs/en/permission-modes
[cc-hooks]: https://code.claude.com/docs/en/hooks
[cc-hooks-guide]: https://code.claude.com/docs/en/hooks-guide
[cc-settings]: https://code.claude.com/docs/en/settings-reference
[cc-tools]: https://code.claude.com/docs/en/tools-reference
[cc-worktrees]: https://code.claude.com/docs/en/worktrees
[cc-features]: https://code.claude.com/docs/en/features-overview
[cc-lsp]: https://code.claude.com/docs/en/plugins/code-intelligence
[cc-changelog]: https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md
[opus5]: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5
[vercel]: https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals
[gloaguen]: https://arxiv.org/abs/2602.11988
[beck]: https://newsletter.kentbeck.com/p/augmented-coding-beyond-the-vibes
[anthropic-harness]: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
[madr]: https://adr.github.io/madr/
[nextest-running]: https://nexte.st/docs/running/
[cargo-workspaces]: https://doc.rust-lang.org/cargo/reference/workspaces.html
[cargo-resolver]: https://doc.rust-lang.org/cargo/reference/resolver.html
[lockfiles]: https://blog.rust-lang.org/2023/08/29/committing-lockfiles/
[rustfmt-config]: https://github.com/rust-lang/rustfmt/blob/master/Configurations.md
[rustup-overrides]: https://rust-lang.github.io/rustup/overrides.html
[zizmor]: https://docs.zizmor.sh/audits/
[keepachangelog]: https://keepachangelog.com/en/1.1.0/
[matklad-workspaces]: https://matklad.github.io/2021/08/22/large-rust-workspaces.html
[cg-builtins]: https://cargo-generate.github.io/cargo-generate/templates/builtin_placeholders.html
[cg-1054]: https://github.com/cargo-generate/cargo-generate/issues/1054
[jonhoo-docs]: https://github.com/jonhoo/rust-ci-conf/blob/main/.github/DOCS.md
