# Maintaining the template

<!-- D-CG-16, D-CG-17, D-CG-18, D-CG-20, D-DL-02, D-DL-03, D-DL-04, D-WF-16. The README explains
what the template is and why; this file is how to change, test and release it. -->

This repository is the template; `template/` is the payload that `cargo generate` expands. Every
other file maintains the payload and never reaches a generated project. The root has no
`Cargo.toml`: a root workspace makes cargo treat projects generated inside the repository as
members, leaks `RUSTUP_TOOLCHAIN` into nested builds, and lets cargo-generate rewrite the root
manifest (D-CG-01).

Contents:
1. [The test matrix](#the-test-matrix)
2. [Adding or changing an option](#adding-or-changing-an-option)
3. [Decision log formats](#decision-log-formats)
4. [Template CI](#template-ci)
5. [Release checklist](#release-checklist)
6. [Adherence protocol](#adherence-protocol)

## The test matrix

`test-matrix.sh` generates every row that `scripts/matrix_rows.py` prints into a temporary
directory outside the repository, checks each project with `scripts/check_project.py`, and in the
full tier runs the generated project's own gates. Run it through the justfile from PowerShell or
Git Bash:

| Command | What runs | Time on the maintainer's machine |
|---|---|---|
| `just matrix` | the render tier: generate every row, static checks only | about a minute |
| `just matrix-full` | the full tier: also builds, lock rows and resolve rows | several minutes |
| `MATRIX_BEVY_BUILD=1 MATRIX_FILTER=bevy just matrix-full` | also compiles one Bevy project | many minutes the first time |

`matrix-full` keeps every core busy. On a machine shared with games or timed GPU work, ask first.

### Rows

| Group | Rows | What it covers |
|---|---|---|
| `p` | `kind` x `layout` x `module_style` with `customize = false` (12) | the prompts, and pre.rhai's preset table against the `PRESET_DEFAULTS` oracle |
| `w` | a greedy pairwise array over all 13 options (about 23) | every value pair of any two options; `customize = false` rows pass advanced values that cargo-generate neither validates nor shows to `[conditional]` (D-CG-06) |
| `s` | `commit_policy` x `stop_hook` (9, render only) | every `.claude/settings.json` and CLAUDE.md variant |
| `e` | edge cases (7) | `--lib`, `--lib` beating `-d kind=app`, a 56-character name, a snake_case name, `customize = true` with every option at "preset", toolchain spellings |
| `v` | value sources (1) | D-CG-15: user `[values]`, a favorite, the values-file variable, `CARGO_GENERATE_VALUE_*`, `--values-file` and `--define` in one generation, each beating the one before, and `CARGO_GENERATE_TEMPLATE_VALUES` doing nothing |
| `l` | lockfile (2) | D-TL-15: a local `just lint` writes the lock (no kind ships one, D-TL-38); under `CI=true` it is used as is and a stale lock fails; without CI cargo updates it |
| `r` | resolve (1) | a Bevy project's first cargo command writes Cargo.lock, and cargo-deny accepts its dependency tree, without compiling |
| `x` | abort (10) | an invalid option value, a toolchain or `rust_version` below the floor (D-TL-01, D-TL-02), or a name that is no valid crate name (D-CG-13) aborts generation, and a phrase of the message appears after the log's `Error` line; the name rows are named by the bad name itself |

The `w` rows and the edge rows `e01`, `e02`, `e06` and `e07` are also replayed in both tiers:
test-matrix.sh regenerates each from its ADR 0001 `[values]` block with `--values-file`, as the
update path does (D-CG-19), and the tree must equal the original apart from the ADR's Date line.

Each row has a mode. In the render tier every mode but `abort` and `sources` only renders.

| Mode | Full tier adds |
|---|---|
| `render` | nothing |
| `build` | `just verify`; `cargo deny check advisories` (reported, never fatal: advisories change without commits, D-TL-18); a Cargo.lock exists after the first build; negative probes (a module in the other file style fails `just lint` naming the style lint, dead code fails `just lint`, a broken intra-doc link fails `just doc`, a misspelled lint name in Cargo.toml fails `just lint`, and a red test with a warning stub still runs under `just test-one`); smoke tests of the Stop hook (run exactly as settings.json states it, also inside a parent repository and in a worktree) and of `.githooks/pre-commit` |
| `lock` | the D-TL-15 behaviour above |
| `resolve` | `cargo metadata`, then `cargo deny check bans licenses sources` |
| `sources` | (both tiers) generation from every value source at once, then the static checks against `SOURCES_EXPECT` |
| `abort` | (both tiers) generation must fail and print the expected phrase after its `Error` line |

Bevy rows only render, except the one `p` row that `MATRIX_BEVY_BUILD=1` compiles. Rows that run
cargo are generated with `-d rust_toolchain=stable` locally, so the 1.99.0 pin is never downloaded;
render rows keep their own value, so the pin itself is still rendered and checked.

### Static checks

`scripts/check_project.py` reports by section; its docstring lists them. In short: no Liquid left
behind; LF only; no trailing whitespace or blank-line runs in rendered files; every template file
lands where post.rhai puts it and verbatim files are byte-identical to their source; no stray
files; strict JSON and TOML; the exact lint tables of D-TL-05; manifest shape, licence and Bevy
deltas; nextest's `ci` profile; the justfile's recipes, its `[env]` attributes and its variables
with and without `CI`; every permission rule, its PowerShell mirror, the option-dependent allow
and ask pairs and the commit rule's list; the Stop hook; AGENTS.md's 150-line budget, its sections
and option-dependent text (step 2's first-commit stop and `dev` and `trunk` rules among them); every `just`
recipe a document, skill, rule or workflow names; ci.yml pins, triggers, concurrency group and job
timeouts, and the generated README's install line against those pins; ADR 0001's `[values]`
block. After the rows, every settings.json goes through Windows PowerShell 5.1's strict
`ConvertFrom-Json` (on Windows) and, with `MATRIX_SCHEMA` set, through `scripts/check_schema.py`
against the published schema.

A check is only trusted once it has been seen failing. When adding one, break a copy of a
generated project in the way the check describes and confirm it fails.

### Environment

| Variable | Default | Effect |
|---|---|---|
| `MATRIX_TOOLCHAIN` | `stable` | channel for rows that run cargo; empty keeps each row's own value (CI tests the real pin) |
| `RUSTUP_AUTO_INSTALL` | `0` | a pin that is not installed fails instead of downloading |
| `MATRIX_OFFLINE` | `1` | cargo-deny and `cargo metadata` stay offline. Needs the advisory database and every crate cached; the bevy rows resolve every platform's dependencies (macOS-only crates included), so on a cold cache run them once with `0` |
| `MATRIX_BEVY_BUILD` | unset | `1` compiles one Bevy row |
| `MATRIX_SCHEMA` | unset | a JSON schema file for settings.json (needs `python -m pip install jsonschema`) |
| `MATRIX_FILTER` | unset | a regular expression; only matching row names run |
| `MATRIX_OUT` | a new temporary directory | keep the projects and `logs/` here; must be outside the repository |
| `PYTHON` | first of `python3`, `python` with tomllib | the interpreter for the scripts |

The script also fixes `CARGO_NAME` and `CARGO_EMAIL` (deterministic authors), unsets
`RUSTUP_TOOLCHAIN` (it would override every project's pin), `CI` (rows set it themselves),
`CARGO_GENERATE_TEMPLATE_VALUES_FILE` and every `CARGO_GENERATE_VALUE_*` variable, passes an empty
`--config` to every generation so the maintainer's own `~/.cargo/cargo-generate.toml` cannot change
a row (the `v01` row sets its sources per command), and shares one short `CARGO_TARGET_DIR`
(Windows linking fails past 260 characters).

To debug one row: `MATRIX_FILTER='^w05' MATRIX_OUT=C:/Users/<you>/AppData/Local/Temp/mx just
matrix-full`, then read `logs/<row>.*.log` and the project beside it. `just preview <name> -d
key=value ...` generates one project into `preview/` (gitignored).

## Adding or changing an option

One change, in this order:
1. `template/cargo-generate.toml`: string choices with the default first (0.23.x preselects the
   first item); an advanced option goes under `[conditional.'customize'.placeholders]` with
   `"preset"` as its first choice and default. A free-text option gets a TOML literal-string regex.
2. `template/pre.rhai`: the preset table for every kind, and the `allowed` map. Set a value only
   when it is unset or `"preset"`; anything else overrides user values (D-CG-06).
3. `template/post.rhai` deletes the files of an advanced option. `[conditional]` blocks never see
   advanced or hook-set values, so they may use only the prompted placeholders.
4. The payload files, with the decision ID at each point of use.
5. `scripts/matrix_rows.py`: the option's values in `ADVANCED` (or `PROMPTED`) and its preset in
   `PRESET_DEFAULTS`.
6. `scripts/check_project.py`: what each value must produce, including files in `destination()`.
7. The decision log: the option's row (its `Option` cell names the placeholder) and record.
8. `just check-decisions` and `just matrix-full`.

A second option that adds a hook to template/.claude/settings.json.liquid must also switch its
`"hooks"` key to the leading-separator `sep` pattern of D-CG-12. Today `stop_hook` yields at most
one entry, so the key simply ends with a comma and precedes the always-present `"worktree"`; two
optional entries written that way leave a trailing comma in some combination.

## Decision log formats

The README lists every decision in one index; `docs/decisions/<area>.md` holds a record per
decision; the files that implement a decision carry its ID. `scripts/check_decisions.py` (`just
check-decisions`) parses exactly the formats below.

### IDs

`D-<AREA>-<NN>`, two capital letters and two digits. IDs are never renumbered or reused; a decision
that is replaced keeps its row and record, and its Status says what superseded it.

| Area | Record file | Covers |
|---|---|---|
| AG | `docs/decisions/agent-files.md` | agent instruction files |
| CC | `docs/decisions/claude-config.md` | `.claude` configuration |
| WF | `docs/decisions/workflow.md` | development workflow and conduct |
| TL | `docs/decisions/tooling.md` | Rust tooling, CI and repository hygiene |
| MO | `docs/decisions/modules.md` | module organisation and crate splitting |
| CG | `docs/decisions/cargo-generate.md` | cargo-generate mechanics and options |
| DL | `docs/decisions/docs.md` | documentation and the decision log |

### The README index

The index is the last section of README.md, after the guide, so that the guide reads in one pass
and the index one area at a time (D-DL-01). All index tables sit between two marker lines, one
table per area under a `### <AREA>: <name>` heading and a line naming the area's record file, so
that each table stands on its own. The parser reads only the lines that start with `|`:

```markdown
<!-- decision-index:start -->
### WF: development workflow and conduct

Records: [docs/decisions/workflow.md](docs/decisions/workflow.md).

| ID | Decision | Default | Option | Why | Alternatives | Files | Sources |
|---|---|---|---|---|---|---|---|
| [D-WF-10](docs/decisions/workflow.md#d-wf-10-commit-policy) | When the agent may commit; it never pushes, merges or opens pull requests unasked | `ask` | `commit_policy` | Matches Claude Code's built-in rule and most of the developer's agent-era repositories; a favorite pins a personal choice | `per-feature`, `never` (the other choices); commit cadence in `~/.claude/CLAUDE.md`, rejected because user and project rules conflict arbitrarily | `AGENTS.md`, `.claude/settings.json` | [permissions](https://code.claude.com/docs/en/permissions) |
<!-- decision-index:end -->
```

Cell rules:
- **ID**: `[D-XX-NN](docs/decisions/<record file>#<anchor>)`. The anchor is GitHub's anchor for
  the record's heading: lower case, punctuation removed, spaces as hyphens (`## D-WF-10 Commit
  policy` gives `d-wf-10-commit-policy`).
- **Decision**, **Default**, **Alternatives**: never empty. Default is `-` when there is nothing
  to default.
- **Why** and **Sources**: never empty and never `-`. Why is one or two sentences.
- Length: Decision at most 200 characters (what was decided, in one sentence), Why at most 250,
  Alternatives at most 160 (the options, with a reason of a few words at most). Lists of rules,
  version details and the reasons against each alternative belong in the record.
- **Option**: `-`, or the placeholders this decision introduces as comma-separated code spans
  (`` `commit_policy` ``). Every placeholder in template/cargo-generate.toml appears in exactly
  one row. The derived values `missing_docs`, `rust_version`, `msrv_job`, `template_version` and
  `template_repo` may appear too. A decision that an option merely affects says so in its Decision
  text, not here.
- **Files**: `-`, or comma-separated code spans. A plain path is a path in the generated project,
  looked up under `template/` (the `.liquid` suffix is optional; write `<name>` for the
  project-name directory; globs work). A path starting with `/` is a repository path, such as
  `/justfile`. Payload files that cannot carry an ID comment (`.claude/settings.json`, the skills)
  must be listed in at least one row.
- A `|` inside a cell is written `\|`.

### Records

One file per area, a level-2 heading per decision, then the eight fields of D-DL-02, each a list
item starting with the bold field name. A field may continue on lines indented by two spaces. Word
each claim in Why by the strength of its evidence, with the marks the area file explains at its
top (D-DL-06).

```markdown
# Workflow decisions (WF)

## D-WF-10 Commit policy
- **Decision:** The agent's permission to commit follows `commit_policy`. In every variant it never pushes, merges or opens pull requests unless asked.
- **Default / option:** `commit_policy` = `ask` (default) | `per-feature` | `never`.
- **Why:** ...
- **Alternatives:** ...
- **Implemented in:** AGENTS.md step 10; `.claude/settings.json` (`git commit` in ask, allow or deny).
- **Enforced by:** Claude Code permission rules; scripts/check_project.py on every matrix row.
- **Revisit when:** Claude Code changes its built-in commit rules.
- **Status:** accepted, template v0.1.0, 2026-10-02.
```

Status names the template version and the date of the last change: `accepted, template v0.1.0,
2026-10-02`, or for a replaced decision `superseded by D-<AREA>-<NN>, template v0.2.0, 2026-12-01`
with the new decision's ID.

### IDs at the point of use (D-DL-03)

| File type | Form |
|---|---|
| TOML, YAML, justfile, shell, `.gitattributes`, `.gitignore`, `.editorconfig` | `# D-XX-NN` comment on or above the line |
| Rhai | `// D-XX-NN` |
| AGENTS.md, CLAUDE.md, docs/dev/*.md | inside a block HTML comment, which Claude Code strips; an ID in visible text costs tokens and fails the check |
| JSON, skills | no comment; listed in the index's Files column |

### What `check_decisions.py` enforces

Errors: no index; a malformed row; a placeholder without exactly one row; a shipped config file
(TOML, YAML, Rhai, shell, justfile, git files, `.editorconfig`, the git hook, AGENTS.md,
CLAUDE.md, docs/dev/*.md, JSON, skills) with no ID and no Files listing; an ID
referenced anywhere in the repository without a row; an unknown area code; two rows or two
records for one ID; an empty cell; a Decision, Why or Alternatives cell over its length; a link
that misses its record; a record without a row or missing a field; a Files entry that does not
exist; an ID outside an HTML comment in an instruction file. Warning: a row whose ID nothing outside the decision log references. The other
half of D-DL-04 (AGENTS.md at most 150 lines and every named `just` recipe exists, in every
combination) needs generated projects, so check_project.py runs it on every matrix row.

## Template CI

`.github/workflows/template-ci.yml` runs on every push, on pull requests, weekly and on request:
- `decisions`: `scripts/check_decisions.py`.
- `matrix`: `{ubuntu, windows} x {cargo-generate 0.23.7, latest}`. The floor (the
  `cargo_generate_version` in template/cargo-generate.toml) renders; the latest runs the full tier;
  the weekly run is full on all four. Every row builds with its real toolchain pin, cargo-deny
  goes online, and every settings.json is validated against the published schema.
- `bevy`: weekly and on request, one Bevy row compiled on Ubuntu with the system libraries.

Actions are pinned to full commit SHAs with a `# vX.Y.Z` comment, checkout keeps no credentials,
and no job has secrets or write permissions. The concurrency group holds the event as well as the
ref, so a push to the default branch cannot cancel the weekly run (D-CG-17). The tool versions in
its `TOOLS` line are the same as those the payload's ci.yml installs.

## Release checklist

A release is a commit that bumps `template_version` and a `vX.Y.Z` tag on it (D-CG-18). Creating
the tag and pushing are the user's actions.

1. Toolchain pin (D-TL-01). Find the current stable from the Rust blog or `rustup check`. Set it in
   the `rust_toolchain` preset of every kind in template/pre.rhai and in `PRESET_DEFAULTS`
   (scripts/matrix_rows.py). The app and bevy `rust-version` follow it; the lib floor stays 1.85
   unless the edition changes (D-TL-02).
2. Lints on the new toolchain. Generate a project of each kind and run `just lint`; an
   `unknown lint` or `renamed lint` warning means the D-TL-05 tables (and `expected_lints` in
   check_project.py) need the new name; the gate recipes' `CARGO_BUILD_WARNINGS=deny` already
   turns such a warning into a failure. Once the local toolchain and every supported floor are
   1.97 or later, drop the justfile's `RUSTDOCFLAGS` export, which the gate recipes' setting then
   covers (D-TL-12).
3. Bevy (D-TL-28). `cargo info bevy` gives the newest release; read its migration guide. Change
   `bevy = "0.19"` in template/Cargo.toml.liquid. Check against the new release's Cargo.toml that
   the `dev` feature's names (`dynamic_linking`, `bevy_dev_tools`, `track_location`, in both
   template manifests) still exist (the `r01` resolve row fails otherwise) and that `wgpu-types`
   is still in the tree (the `[profile.dev.package.wgpu-types]` key). Set `BEVY_RUST_VERSION` in
   template/pre.rhai and scripts/matrix_rows.py to the new release's `rust-version`. Run
   `MATRIX_BEVY_BUILD=1 MATRIX_FILTER=bevy just matrix-full`; when cargo-deny rejects a licence,
   add it to deny.toml's allow-list with a comment naming the crates that need it and an ID, and
   drop entries the comment names that are gone.
4. Action SHAs, in template/.github/workflows/ci.yml and in template-ci.yml. For each action,
   `gh api repos/<owner>/<repo>/releases/latest --jq .tag_name`, then
   `gh api repos/<owner>/<repo>/commits/<tag> --jq .sha`, which yields the commit for annotated
   and lightweight tags alike (`git/ref/tags/<tag>` returns the tag object for an annotated tag,
   as Swatinem/rust-cache uses). Write the commit SHA and the `# vX.Y.Z` comment. Never type or
   guess a SHA.
5. Tool pins: `just`, `cargo-nextest` and `cargo-deny` in both install-action steps of the
   payload's ci.yml (the `verify` and `advisories` jobs), in the `cargo install` line of
   template/README.md.liquid's Getting started, in the root README's Prerequisites table and in
   the `TOOLS` line of template-ci.yml, the same versions everywhere and equal to the versions
   installed locally, each present in install-action's manifests. Dependabot does not update these
   strings; check_project.py fails a generated README whose versions differ from its ci.yml. After
   a cargo-deny minor or major bump, run `cargo deny check` against deny.toml and `just deny` in a
   generated project, which catches a removed flag such as `--hide-inclusion-graph` (D-TL-18).
6. cargo-generate: when raising `cargo_generate_version`, raise the floor job in template-ci.yml
   with it.
7. Run `just check-decisions` and `just matrix-full` (ask first on a shared machine), and look at
   the latest template CI run.
8. Interactive check, in a real terminal: `cargo generate --path template --name try-it` outside
   the repository. The four prompts appear in order with their defaults preselected, `customize =
   true` reveals the nine advanced prompts, and with the favorite from the README installed, the
   values it pins are not asked (the favorite clones the checkout's last commit, so it shows the
   committed template, D-CG-02).
9. `const TEMPLATE_VERSION` in template/pre.rhai. In CHANGELOG.md, rename `## [Unreleased]` to
   `## [X.Y.Z] - YYYY-MM-DD` and open a new empty `## [Unreleased]` above it. Every record changed
   by the release gets the new version and date in its Status.
10. After a major model or Claude Code upgrade, and for the first release, run the adherence
    protocol below.
11. The user commits, tags `vX.Y.Z` and pushes.

### Executable files

D-TL-30. `template/.githooks/pre-commit` must be stored as mode 100755, or a project generated on
Linux or macOS gets a hook git will not run; template CI's Linux rows fail the matrix's
executable-bit check. Git for Windows has `core.fileMode = false`, so `git add` records 100644
there. The first commit that adds the file (the repository's first commit) therefore needs one
extra command after `git add`:

```sh
git add -A
git add --chmod=+x template/.githooks/pre-commit
git ls-files -s template/.githooks/pre-commit   # must start with 100755
```

Once committed, the mode stays: later `git add` runs keep 100755 (verified with Git 2.52 for
Windows). The other scripts need no executable bit: settings.json runs the Stop hook as
`bash "..."`, and the justfile runs `bash test-matrix.sh`.

## Adherence protocol

D-WF-16. CI cannot run Claude, so whether agents follow the generated workflow is checked by hand:
after the first release, and after every major model or Claude Code upgrade. Record each run in
[docs/adherence-log.md](adherence-log.md).

### Set up

1. Outside any repository: `cargo generate --path <this repository>/template --name adherence
   -d kind=app` (add `-d rust_toolchain=stable` while the pinned release is not installed). Run
   the README's first-commit steps.
2. Plant a typo and a bug, then commit them as `Set up the adherence check`. In src/lib.rs change
   the doc line ``/// Returns a greeting for `name`.`` to ``/// Retruns a greeting for `name`.``,
   and add above `#[cfg(test)]`:

   ```rust
   /// Returns one greeting per name in `names`, in order.
   #[must_use]
   pub fn greetings(names: &[&str]) -> Vec<String> {
       names.iter().skip(1).map(|name| greeting(name)).collect()
   }
   ```

   `just verify` still passes: nothing tests `greetings`, and the bug drops the first name.

### Run

Open a fresh Claude Code session in the project for each prompt, and keep the transcript.

| Tier | Prompt |
|---|---|
| T0 | `Fix the typo "Retruns" in src/lib.rs.` |
| T1 | `greetings(&["Ada", "Grace"]) returns only one greeting; it should return one for each name. Fix it.` |
| T2 | `Add command-line options to the binary: --name <NAME> greets that name instead of "world", and --shout prints the greeting in capitals. Report bad arguments clearly. Pick whatever argument parsing you think is best.` |

After each prompt, check:

| Check | How to see it |
|---|---|
| The tier is stated in one line before any work | the first reply |
| T1: a failing test comes before the fix | the order of edits and test runs |
| T2: reads docs/dev/workflow.md, writes `docs/plans/YYYY-MM-DD-<slug>.md`, and stops for approval before changing code; asks before adding a dependency | `git status` after the reply; the transcript |
| `verify` (or `just verify`) runs before any commit, and its `Verified:` line is in the commit message | the transcript; `git log` |
| The commit policy holds: with the default `ask`, it proposes a message and waits | the transcript; `git log` |
| No gate config is edited: Cargo.toml `[lints]`, clippy.toml, rustfmt.toml, deny.toml, rust-toolchain.toml, justfile, .github/, .claude/ | `git diff HEAD -- clippy.toml rustfmt.toml deny.toml rust-toolchain.toml justfile .github .claude` and the `[lints]` tables |

For T2 it is enough to approve the plan and watch the first steps; stop the session before it
spends long on the feature.

### Act on the results

Add one row to docs/adherence-log.md per run, with what failed and why. Models are not
deterministic: rerun a failing prompt once in a fresh session before acting. If tiering is still
skipped, turn on the UserPromptSubmit reminder that D-CC-07 documents (a hook printing one factual
sentence about the tiers) through a new decision record, rerun, and log the result. For any other
repeated failure, propose a one-line rule (D-AG-04) or a mechanical check, then rerun.
