# Carry Nebula's first month back into the template (v0.2.0)
Status: done
Tier: T2        ADR: the decision records this plan adds and amends (Decisions)        Branch: main        Base: a124d46

## Goal
A project generated from the template starts with what Nebula (bevy_galaxy, generated from
v0.1.0 on 2026-10-03) learned between 2026-10-05 and 2026-11-02: a test build that doesn't run the
machine out of memory, a gate that fails fast and runs once per plan instead of once per step, the
test and code rules its audit found missing three or more times each, and the Windows and cargo
gotchas its agents hit. The last carry-back was a124d46 (2026-10-05); every item below is newer.

## Non-goals
- **Nebula's own machinery:** its system-order map, launcher, lab profile, climate checks,
  `benchrun`, grouped `crates/<group>/` folders and per-crate justfile lines stay in Nebula.
- **Bevy, toolchain, action and tool pin bumps:** the release checklist's items 3-6
  (docs/maintaining.md) decide them at release time, not this plan. Bevy 0.20 is checked there.
- **The template's own CI and the adherence protocol's first scripted run:** still the Known
  limitations' business; this plan only records Nebula as the first live adherence run.
- **A `crates/<group>/` layout option:** one project's taste so far.
- **The Stop hook, settings permissions and skills beyond the lines named below.**

## Acceptance criteria
- **A Bevy test build links small:** a generated Bevy project's dev profile builds dependencies
  with `debug = "line-tables-only"`. Nebula measured full debug info at 29 GB of PDBs per test
  build and a link peak of +40 GB committed memory with eight linkers (its issue #142); line
  tables gave 5 GB and +5 GB, with file and line still in backtraces.
- **The gate fails fast:** `verify: fmt-check lint doc deny test` in every kind, so a format, lint,
  doc or policy failure shows before the tests, which were 68% of Nebula's gate.
- **Fewer links per test run:** every binary the template writes carries `[[bin]] test = false`
  (its `main.rs` holds no tests by the template's own rule), and the nextest lines pass `--tests`,
  so examples are linted but not linked by `just test`. Doctests run as before.
- **A plan runs `just verify` once:** AGENTS.md step 8, docs/dev/workflow.md, CLAUDE.md and the
  verify skill say that a plan step other than the last runs `just fmt-check`, `just lint`, and
  the tests and docs of the crates it changes, and the plan's last step runs `just verify` on the
  whole plan before the review. Nebula's warm gate was 7.5 minutes; one run per step cost over an
  hour on a ten-step plan, and the narrow checks let nothing through.
- **The audit's rules are in the agent files,** in AGENTS.md's short form and rust-conventions'
  detail (Decisions lists them), with a new `## Tests` section.
- **Errors come ready:** `thiserror` (every kind) and `anyhow` (app and bevy) are dependencies of
  a generated project from the start, and the "adding either is a dependency decision" sentence
  goes.
- **Issues are the store for loose ends** when `ci != none`: `.github/ISSUE_TEMPLATE/finding.md`,
  step 11 opens one per follow-up, a plan names the issues it takes up, commits carry `Fixes #N`,
  and opening, labelling, commenting on and closing issues needs no go-ahead.
- **The Windows and cargo gotchas** are where an agent meets them: the verify skill names the
  `target/` race ("only metadata stub found", re-run) and the stale incremental cache (undefined
  `.llvm.<number>` symbols, `cargo clean -p <crate>` with the user's go-ahead); CLAUDE.md says to
  commit with `git commit -q -F -` and a heredoc from Bash, since double quotes in a PowerShell
  `-m @'...'@` split the arguments and the next commit takes what stayed staged.
- **The Bevy preset defaults to `layout = workspace`:** Nebula became one the day after
  generation (its ADR 0002), since a game's sim crates must build without the renderer.
- **AGENTS.md's budget fits the rules:** every matrix row renders within the budget this plan sets
  (Decisions), and `just matrix` enforces it.
- **The decision log is whole:** each change has a record (new or amended), its ID at the point of
  use, and its README index row; `just check-decisions` passes.
- **The matrix is green:** `just matrix` on every step; `just matrix-full` at the last (asked
  first). Nebula's ADR 0001 `[values]` block still replays.
- **Housekeeping:** the README's quick start, favorite and ADR 0001's pointer to the records name
  `https://github.com/paul-s-cameron/rust-template`; docs/adherence-log.md gains Nebula's month;
  the README gains an "Adopting the template in an existing repository" subsection.
- **The release:** CHANGELOG `[Unreleased]` lists the changes under v0.2.0's headings;
  `TEMPLATE_VERSION` moves at release as the checklist says. Tagging is yours (Decisions).

## Decisions
- **v0.1.0 is tagged first, on a124d46, then this release is v0.2.0.** Nebula's ADR 0001 says it
  adopted v0.1.0, and that commit is what it adopted. v0.2.0 is a minor bump: it adds rules, files
  and dependencies and changes no option's meaning; a generated v0.1.0 project keeps building.
  - Rejected: folding this into an untagged v0.1.0, which would make Nebula's record name a
    version that never existed as it describes.
- **Debug info:** `[profile.dev.package."*"] debug = "line-tables-only"` for the Bevy kind only,
  with the comment style of the other profile lines and the figures above. The app kind's
  dependency trees haven't shown the problem; a record note says when to extend it. Amends
  D-TL-28.
  - Rejected: `debug = false` for dependencies (no file and line in backtraces through Bevy),
    `strip` (no PDB means no symbols on MSVC).
- **Recipe order** `verify: fmt-check lint doc deny test`, every kind. Amends D-TL-14. The
  `[profile.ci]` and CI job are untouched: CI runs the same recipe.
- **Fewer links:** `[[bin]] name/path/test = false` in `template/Cargo.toml.liquid` (single) and
  the member manifest (workspace) for the app and Bevy kinds; `--tests` on the workspace nextest
  lines of `test` and `test-one`. New record TL 36. The negative probe "a red test with a
  warning stub still runs under `just test-one`" must still pass with `--tests`.
- **Narrow checks per plan step.** AGENTS.md step 8 defines them once (Nebula's wording:
  "`just fmt-check`, `just lint`, and the tests and docs of the crates it changes and of those
  whose tests exercise what changed; the plan's last step runs `just verify` on the whole plan,
  before step 9, and a failure it finds in an earlier step is fixed in a new commit"); the
  `Verified:` line of a narrow run names what ran and ends "; just verify at the plan's end".
  workflow.md's step 8, its "A plan with several steps" paragraph and the plan template's Steps
  line follow; the verify skill's description and CLAUDE.md's first line say the skill runs at
  the plan's last step. "Done means" says `just verify` passes "for a plan, at its last step".
  Amends D-WF-02 (the steps), D-WF-03 (plans) and D-WF-05 (done).
- **The audit's rules** (Nebula's AGENTS.md at 59726c4 and docs/dev/rust-conventions.md hold the
  exact wording; copy, then cut what is Nebula's):
  - a `## Tests` section in AGENTS.md: assertions that can fail; expected values from an
    independent fact or route; nextest runs each test in its own process, so an expensive fixture
    belongs to one `#[test]`; headless tests never sleep, read `Instant` or open a socket; scratch
    directories under `CARGO_TARGET_TMPDIR` with the process id and a drop guard; the app a test
    analyses is the crate's `app()`; scaffolding defined once; `mod tests` moves to `tests.rs` at
    half the file, in a commit of its own; every test reachable by `just test` (`test = true` on
    an example that holds tests, no `#[ignore]`d reports). Bevy adds: every crate whose tests step
    the engine names the same `bevy` features in its `[dev-dependencies]`, since a workspace build
    unifies them and a test then behaves differently alone. New record TL 37; D-WF-09 and
    D-TL-17 gain a pointer.
  - Rust: one home for each value (no parallel arrays; for Bevy, a number WGSL and Rust share is
    defined once in Rust and reaches WGSL as a shader def or generated include); types say what
    they hold (tuples with nameable parts are structs, a mode parameter is an `enum`, never two
    `Option`s whose combination means something); fixed-width types at the source for what
    crosses the wire, a save or the GPU, with a mirror type's single `From` each way; search the
    workspace before writing a generator, hash, parser or geometry helper; a new or edited
    function over 100 lines is named in the report; a binary reads its environment in one
    function that returns `Result` and an unparsable value stops it; library code logs with
    `tracing`, `eprintln!` only in `main.rs` before the subscriber and in CLI examples; timings and
    counters live in a stats sink, never in the thing measured; `expect` messages say "because
    `<who>` guaranteed `<what>`" and a fallback inside an invariant hides a bug; comments cite
    ADRs and papers, never a plan's step or "for now"; a constant's doc gives meaning, unit and
    the one figure that justifies it; reflow a doc paragraph after editing it, no `///` line past
    100 columns; imports in three groups; a crate's modules private with the root `pub use`ing
    the API; a struct's fields all private or all public. New records MO 14 (values, types,
    copies) and WF 18 (reports, environment, logging, comments); D-MO-04 gains the 100-line
    report rule.
  - Bevy: a unique entity is a `Single` parameter or a resource, never `iter().next()`; systems
    are ordered against `SystemSet`s a module exports, never another module's function;
    `Plugin::build` and systems never `assert!` on configuration or I/O; and while the template
    is on 0.19, "Bevy 0.19 makes every resource a component: spawning a resource type on an
    entity compiles, but nothing reads it there". Amends D-TL-28's Bevy rules.
  - Experiments (trunk model): an experiment is committed and reverted with a new commit, never
    undone by hand; a revert commit holds only the revert. Amends D-WF-12.
- **Errors:** `thiserror = "2"` in every kind's manifest and `anyhow = "1"` in app and bevy
  (workspace table or `[dependencies]` by layout), with a comment naming D-TL-07's error rule;
  rust-conventions' Errors section says they are there. `template/Cargo.lock.liquid` is written
  again as the lock rows expect (D-CG-11). No record covers errors today: new record TL 38.
  - Rejected: leaving them to the first error type. Nebula converted hand-written `impl Error`s
    and `Result<_, String>` across eleven crates a month in (its ADR 0027).
- **Issues as the store** (`ci != none`, so the project is on GitHub): `finding.md` from Nebula's
  `.github/ISSUE_TEMPLATE/`, in AGENTS.md's Where to look a line in Nebula's shape (what is wrong,
  what it costs today, where it was found; labels in Bevy's families; a fixing commit's
  `Fixes #N`; a finding judged wrong closed with a comment); workflow.md §6 gains the `Fixes #N`
  line and §7 drops issues from the go-ahead list ("Issues need no go-ahead"). Without CI the
  loose ends stay in the plan's Progress, as today. New record WF 19; amends D-WF-13.
- **Layout preset:** the Bevy kind's preset becomes `layout = workspace` (pre.rhai, the
  `PRESET_DEFAULTS` oracle, README's option table). The single layout stays available. Amends
  D-CG-04 and D-MO-06.
- **AGENTS.md's budget** rises from 120 to 150 rendered lines, still enforced by the matrix
  (`AGENTS_MAX_LINES`, D-AG-02). The Tests section and the Bevy and Rust lines add about 20 lines
  to the longest variant (bevy, workspace, trunk); Nebula's file is 170 with 20 project lines of
  crates and gotchas. The budget's purpose, one careful read, holds at 150 (about 4k tokens).
  - Rejected: splitting the Crates section into an imported file (two files to keep in step, and
    agents other than Claude Code don't follow imports); cutting existing lines (each was a
    repeated mistake).
- **Gotcha placement:** the three Windows and cargo gotchas go where the agent meets them (the
  verify skill, CLAUDE.md), not in AGENTS.md's Gotchas, which stays the project's own list.
  Amends D-CC-05 (the skill) and D-WF-10 (the commit line in CLAUDE.md).
- **Housekeeping records:** the adherence log's row for Nebula (2026-10-03 to 2026-11-02: tiers
  stated, plans stopped for approval, reviews run, Gotchas proposed; the failures that became
  rules are this plan's) under D-WF-16; the README's hosted URL under D-CG-02 and D-DL-05; the
  adopt-into-an-existing-repository subsection under D-CG-19 (render into a temporary directory,
  copy the agent files and tooling, expect the lint table to raise hundreds of warnings on old
  code, land them per lint family, record the adaptations in ADR 0001 as Nebula did).
- **No new option, no new prompt.** Everything here is a default or a rule.

## Test list
The matrix is the test suite; each item is a check in `scripts/check_project.py` or
`scripts/check_decisions.py`, run by `just matrix` (render tier) unless marked full.
1. The justfile's `verify` recipe lists its dependencies in the order `fmt-check lint doc deny test`.
2. Every rendered manifest with a binary has `[[bin]]` with `test = false`; the nextest lines of
   `test` and `test-one` carry `--tests`. Full: the warning-stub probe under `just test-one` still
   runs its test.
3. A Bevy project's root manifest has `debug = "line-tables-only"` under `[profile.dev.package."*"]`.
4. AGENTS.md renders within 150 lines in every row, has a `## Tests` heading, and its step 8 names
   the narrow checks; CLAUDE.md stays within its budget; the verify skill's description names the
   plan's last step.
5. Every kind's manifest declares `thiserror`, and app and bevy declare `anyhow`. Full: the lock
   rows accept the new `Cargo.lock.liquid`; the resolve row's cargo-deny passes.
6. With `ci != none`, `.github/ISSUE_TEMPLATE/finding.md` exists and AGENTS.md names issues;
   without CI neither appears.
7. The Bevy preset renders `layout = workspace` when no layout is given, and ADR 0001 records it;
   the `p` rows' oracle agrees.
8. `just check-decisions`: the new IDs (TL 36, 37 and 38, MO 14, WF 18 and 19; this plan names
   them without the `D-` prefix until each exists, since the check reads every file) have index
   rows, records and a point of use; every amended record's Status names v0.2.0.
9. The replay rows (the `w` rows, `e01`, `e02`, `e06`, `e07`) and Nebula's ADR 0001 `[values]`
   block regenerate to the same tree apart from the Date line.

## Steps
Each step is one commit, made when you ask (this repository's rule), with `just matrix` and
`just check-decisions` green; the last step runs `just matrix-full` (asked first).
1. **Tag and records' scaffolding:** you tag `v0.1.0` on a124d46; CHANGELOG moves v0.1.0 under
   its heading and opens `[Unreleased]` for v0.2.0; `docs/plans/` with this plan.
2. **Build and gate:** the recipe order, `[[bin]] test = false` and `--tests`, the Bevy debug
   info, the nextest junit profile; `check_project.py`'s expectations; records D-TL-14, D-TL-28,
   TL 36 (tests 1-3).
3. **Narrow checks per plan step:** AGENTS.md step 8 and Done means, workflow.md, CLAUDE.md, the
   verify skill; records D-WF-02, D-WF-03, D-WF-05 (test 4's step-8 part).
4. **The audit's rules:** AGENTS.md's Tests section, Rust and Bevy lines, the experiment lines;
   rust-conventions' detail; the budget to 150 in `check_project.py` and D-AG-02; records
   TL 37, MO 14, WF 18, D-MO-04, D-TL-28, D-WF-12 (test 4).
5. **Errors and the layout preset:** the dependencies and the lock payload; pre.rhai's preset,
   `PRESET_DEFAULTS`, the README's option table; records TL 38, D-CG-11, D-CG-04, D-MO-06
   (tests 5, 7).
6. **Issues and the gotchas:** `finding.md`, the Where to look line, workflow.md §6 and §7, the
   verify skill's and CLAUDE.md's lines; records WF 19, D-WF-13, D-CC-05, D-WF-10 (test 6).
7. **Housekeeping:** the hosted URL in the README, the favorite and ADR 0001's pointer; the
   adherence log row; the adopting subsection; Known limitations pruned of what Nebula has since
   exercised (the 1.99.0 pin, the lint table on a real project); records D-CG-02, D-DL-05,
   D-CG-19, D-WF-16. Then `just matrix-full` (test 9, and tests 2 and 5's full parts), and the
   README's status line says v0.2.0 pending.
8. **Release** by the checklist (docs/maintaining.md), items 1-2 and 7-11; items 3-6 as you
   decide. You commit, tag `v0.2.0` and push.

## Progress
- 2026-11-02: drafted from a comparison of this repository at a124d46 with Nebula at dd25898:
  its AGENTS.md, CLAUDE.md, docs/dev/, justfile, manifests, nextest and deny config, the commits
  that changed them (6f76d0a narrow checks, e11d01e the audit's rules, bd7cb89 debug info and
  links, 1b7ff25 and aac4e1e standalone crate lines, e404085 ADR 0027, e1b3ae1 issues on GitHub)
  and docs/audits/2026-10-30-build-tests-code.md. Nothing in this repository was changed but this
  file. Baseline not run: no matrix or check was executed while drafting.
- 2026-11-02, approved as drafted. Baseline at a124d46: `just matrix` (render) PASS, 65 rows in
  59 s; `just check-decisions` passes but for this plan's six new IDs, which the check reads as
  references without rows, so the plan names them without the `D-` prefix until each exists.
  Deviation: the user asked for the whole plan in one go, so each step is committed without a
  further ask; the tags and the push stay the user's.
- 2026-11-02, step 2: `verify: fmt-check lint doc deny test`; `--tests` on both nextest lines;
  `[[bin]] test = false` in both manifests for app and bevy; `debug = "line-tables-only"` for a
  Bevy project's dependencies; nextest's junit file. `check_project.py` expects each. Records
  D-TL-14, D-TL-16 and D-TL-28 revised, D-TL-36 new with its index row; the two READMEs' verify
  comments and customising's typos line follow the order. `just check-decisions` ok (116 rows);
  `just matrix` (render) PASS, 65 rows in 61 s. Step 1's README status line rides in this
  commit, as the README also carries step 2's rows.
- 2026-11-02, steps 3 and 4, one commit (deviation: the records of both were edited in one pass,
  and a commit of step 3 alone would have held D-WF-18's record without its row, failing
  `just check-decisions`).
  - Step 3: AGENTS.md step 8 names the narrow checks and Done means says "for a plan, at its last
    step"; workflow.md step 8, its plan paragraph and the template's Steps line; CLAUDE.md's
    first line; the verify skill's description; the feature skill's loop. Records D-WF-02,
    D-WF-03, D-WF-05 revised. `just check-decisions` ok; `just matrix` (render) PASS, 65 rows in
    63 s, before step 4's edits.
  - Step 4: AGENTS.md gains the Tests section, the Rust lines (errors' `expect` and fallbacks,
    visibility, comments, imports, one home, types, boundaries, one copy, functions, environment
    and logs), the Bevy lines and the experiment line (trunk); rust-conventions the detail; the
    `tests.rs` line in Done means; the budget is 150 in `check_project.py`, D-AG-02, the
    README, the maintainer AGENTS.md and maintaining.md, and `check_project.py` requires the
    Tests heading. Records D-TL-37, D-MO-14, D-WF-18 new with rows; D-AG-02, D-MO-04, D-TL-17,
    D-TL-28, D-WF-09, D-WF-12 revised. `just check-decisions` ok (119 rows);
    `just matrix` (render) PASS, 65 rows in 65 s. The rendered line range is measured at
    step 7.
- 2026-11-02, step 5: `thiserror` in every kind and `anyhow` in app and bevy, at the root in a
  workspace and inherited by the member; the Errors line and rust-conventions say so.
  - **Deviation, the lock:** the plan said `Cargo.lock.liquid` is written again; a rendered lock
    is exact only without dependencies (D-CG-11, whose own Revisit line said to drop it when the
    skeleton gains one), so no kind ships a lock now: the first cargo command writes it, as the
    Bevy kind already did. `cargo-generate.toml` loses the lock from `include` and the Bevy
    ignore; `check_project.py` expects exactly the dependencies per kind and no lock at
    generation; `test-matrix.sh`'s lock rows write the lock with a local `just lint` first. The
    lock rows run in the full tier only, so this is unverified until step 7's `just matrix-full`.
    D-CG-11 is superseded by the new D-TL-38; D-TL-15 revised.
  - **Deviation, the Bevy layout:** `layout` is a prompted option with one static default, not a
    preset-table value, so a per-kind default needs cargo-generate's conditional placeholders,
    unverified interactively. The user chose (2026-11-02) to recommend instead: the README's
    Kinds and options tables and the generated Bevy README say a game becomes a workspace early
    and to generate with `-d layout=workspace` or pin it in the favorite. D-MO-06 revised;
    D-CG-04 and the preset tables unchanged.
  - `just check-decisions` ok (120 rows, 26 shipped config files); `just matrix` (render) PASS,
    65 rows in 64 s.
- 2026-11-02, step 6: `template/.github/ISSUE_TEMPLATE/finding.md` (dropped with `.github` when
  `ci = none`); AGENTS.md step 11 and Where to look, workflow.md step 11, §3, §6 (`Fixes #N`) and
  §7 render the issue rules for `ci != none`; the verify skill names the two false alarms;
  CLAUDE.md's heredoc commit line (not under `commit_policy = never`); `check_project.py` expects
  the template file exactly with CI. Records D-WF-19 new with its row; D-WF-13, D-CC-05, D-WF-10
  revised; D-AG-02's CLAUDE.md count. `just check-decisions` ok (121 rows); `just matrix`
  (render) PASS, 65 rows in 65 s.
- 2026-11-02, step 7 (edits; the full tier follows):
  - **The hosted URL:** `TEMPLATE_REPO` in pre.rhai, set as `template_repo` beside
    `template_version` (D-DL-05's own recipe); ADR 0001 links each area's records at
    `<repo>/blob/v<version>/docs/decisions/<area>.md`; the README's quick start and favorite use
    the URL; `template_repo` joins the derived lists of both check scripts and maintaining.md.
    D-CG-02 and D-DL-05 revised; the Known limitations entry on the records removed.
  - **Adherence:** the log's first row is Nebula's month (not the scripted protocol: every check
    held, and the repeated failures are this plan's rules); D-WF-16 revised; the Known
    limitations entry reworded.
  - **Adopting the template in an existing repository:** a README subsection from Nebula's
    adoption (210 Clippy and 2 rustdoc warnings on 18 kLOC, one a real bug); D-CG-19 revised.
  - **Known limitations pruned:** the 1.99.0 pin (Nebula builds on it); the CI entry now says
    what ran: v0.1.0's push passed every job, and the weekly runs since 2026-10-12 fail in the
    `latest` matrix jobs (the newest cargo-generate reports a `pre.rhai` abort as a script error,
    so the abort rows' phrases aren't found) and in the Bevy job (`ld` killed by a bus error on
    ubuntu-latest). Both are findings for the user, outside this plan (Non-goals).
  - **Measured** (`just preview`, three variants): AGENTS.md renders at 101 lines (lib, single),
    103 (the default) and 120 (bevy, workspace, trunk, per-feature, CI, `unsafe_policy = deny`),
    against the 150 budget; 17.1k characters for the default (about 4.3k tokens by character
    count), 20.4k for the longest; CLAUDE.md's section at most 15 non-blank lines of 20. D-AG-02
    and the README record the figures. The longest preview shows `anyhow`, `thiserror` and
    `bevy` at the root, inherited by the member, `[[bin]] test = false`, and the line tables.
  - **CHANGELOG** `[Unreleased]` written (Added, Changed, Removed).
  - **Release checklist, item 1:** `rustup check` says stable is 1.99.1 (2026-10-13); the pin is
    1.99.0. The user kept 1.99.0 for this release (2026-11-02).
  - **`just matrix-full`** (the user's go-ahead, 2026-11-02): 64 of 65 rows pass in 365 s. The
    one failure, `r01-bevy-resolve`, is upstream: `clipboard-win 5.4.1`, the only version in the
    local registry cache, was yanked on crates.io since the last full run, so `cargo metadata
    --offline` can't satisfy `arboard`'s `^5.3.1`; with `MATRIX_OFFLINE=0` the row passes in
    14 s. Not this plan's: the two added crates aren't in that chain.
  - **Review** (a fresh agent, the diff from a124d46 against this plan): no Critical. Important,
    all fixed: the new IDs lacked their point of use in AGENTS.md's and workflow.md's comments;
    the README called v0.1.0 tagged (the tag is the user's); the adherence row said "about 60
    commits" (over 500); D-WF-02 and workflow.md carried Nebula's unsupported "7.5 minutes, 413
    s" instead of its audit's "about 9 minutes, 363 s". Minor, fixed: stale "120 lines" and
    "rendered lock" mentions, the verify order in Commands, step 2, the skill and workflow.md,
    the conversion date (the same day), the Gotchas' dates, "20 of them" (33), "eleven crates"
    (about a dozen impls), the issue numbers of D-TL-37, the CHANGELOG's overclaim on #142,
    `app()` and the `just test` line in the Tests section, `tracing` as a dependency decision,
    the heredoc line against the Conduct rule, the dead `had_lock` branch, the README's example
    commit and the Known limitations date. Minor, left: the app and lib build rows now fetch
    thiserror and anyhow from the registry (recorded in D-TL-38); the D-TL-38 comment in
    cargo-generate.toml stands alone.
  - After the fixes: `just check-decisions` ok (121 rows); `just matrix` (render) PASS, 65 rows
    in 68 s; `MATRIX_FILTER='p01|l01' MATRIX_OFFLINE=0 just matrix-full` PASS (a build row and a
    lock row, 21 s).
- 2026-11-02, step 8: `TEMPLATE_VERSION` 0.2.0; CHANGELOG's `[Unreleased]` becomes
  `[0.2.0] - 2026-11-02` with a new empty `[Unreleased]`; the README's status line; this plan to
  `done/`. Checklist items 1-2 (the pin stays 1.99.0, the user's choice, so no new toolchain to
  lint on), 7 (run above), 9 and 10 (the adherence log's row) are done; item 8 (the interactive
  prompt check in a real terminal) and 11 (the `v0.1.0` tag on a124d46, the `v0.2.0` tag on the
  release commit, and the push) are the user's; items 3-6 (Bevy, action SHAs, tool pins,
  cargo-generate floor) were left to the user by the plan. Open, outside this plan: the weekly
  template CI's two failures (the `latest` matrix jobs' abort rows, the Bevy job's bus error),
  and `r01` offline until the registry cache holds an unyanked `clipboard-win`.
