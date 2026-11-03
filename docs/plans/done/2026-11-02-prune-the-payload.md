# Prune what a generated project never uses
Status: done
Tier: T3 (section 2 amends the option architecture, D-CG-04, and breaks saved `[values]` blocks; the records amended below are this repository's ADR)        Branch: main        Base: df08357

## Goal
A project generated from the template gets only files, recipes and rules it will use. Four
things Nebula never touched in a month leave the payload (the opt-in git hook, the
`/run-skill-generator` step, the `feature` skill, workflow.md's sessions section), and four
option values nobody chooses leave the option machinery (`branch_model = dev`,
`commit_style = conventional`, `license = Prosperity-3.0.0`, `stop_hook = check`), with the
Liquid branches, matrix rows and docs they carried.

## Non-goals
- **AGENTS.md's length** (103-120 lines): each line came from a repeated mistake; it stays.
- **Cargo.toml's comments**, the decision-ID comments, `.editorconfig`, `.gitattributes`,
  nextest's config, CI, Dependabot, ADR 0001, the skeleton code and tests: kept.
- **The maintainer side** (`docs/customising.md`, `docs/embedded.md`, the README's length): it
  never reaches a project. Only mentions of the removed things change there.
- **Other option values** (`ci`, `unsafe_policy`, `lint_profile`, `stop_hook = fmt`, the four
  remaining licences): kept.
- **Renumbering or deleting decision IDs:** never (D-DL-02). A withdrawn decision keeps its row
  and record and says what it became, as D-TL-35 ("No tidy test") already does.

## Acceptance criteria
- **Section 1, gone from every generated project:** `.githooks/pre-commit`, the `install-hooks`
  recipe, the README's `git add --chmod=+x` step and hook paragraph; the README's
  `/run-skill-generator` paragraph and the verify skill's search for `.claude/skills/run-*`
  (its step 5 keeps one sentence: say in the report when the program wasn't run);
  `.claude/skills/feature/` and CLAUDE.md's `/feature` line; workflow.md §9. The matrix no
  longer checks the hook's executable bit or smoke-tests it.
- **Section 2, gone from the option machinery:** `branch_model` offers `feature` and `trunk`;
  `commit_style` is no longer an option (every project uses plain messages); `license` offers
  four values; `stop_hook` offers `off` and `fmt`, so `.claude/hooks/stop-check.sh` and the
  `.claude/hooks/` directory never ship. `cargo-generate.toml`, `pre.rhai`, `post.rhai`, the
  matrix's option lists and oracle, `check_project.py`'s expectations, ADR 0001's table and
  `[values]` block, the README's option and preset tables and the eight-places list in
  docs/maintaining.md all agree. A `-d` or `[values]` naming a removed value aborts with
  `pre.rhai`'s message naming it, as any invalid value does (D-CG-06).
- **The payload shrinks:** four files fewer (`pre-commit`, `feature/SKILL.md`,
  `stop-check.sh`, `LICENSE-PROSPERITY.md`), and the Liquid branches in AGENTS.md and
  workflow.md fall by about a third; the plan's Progress records the counts before and after.
- **Nebula still replays:** its ADR 0001 `[values]` block (`trunk`, `plain`, `proprietary`,
  `off`) regenerates to the same tree; its block loses the `commit_style` line, which the
  regeneration ignores or the user drops.
- **The gates:** `just check-decisions` and `just matrix` green at every step; `just matrix-full`
  at the last (asked first), the hook and stop-hook smoke tests gone from it.
- **Records:** D-TL-30, D-CC-06 and D-WF-15 say what they became; D-CC-05, D-WF-11, D-WF-12,
  D-TL-32, D-CC-08, D-CG-04, D-CG-15 (the value-source row) and D-CG-16 (the matrix) are
  revised; the README's index rows follow; CHANGELOG `[0.2.0]` gains a Removed list naming the
  values and the `[values]` incompatibility.

## Decisions
- **Removed, not kept behind a flag.** Each item is a file or branch that only exists for a
  choice nobody makes; a flag would keep the cost.
- **`commit_style` goes as an option; `branch_model`, `license` and `stop_hook` lose a value.**
  An option with one value is a prompt that asks nothing; the other three keep two or more real
  choices. Rejected: keeping `commit_style` with `plain` alone.
- **`stop_hook` keeps `fmt`.** Three lines of JSON, exec form, no Git Bash; `check` was a
  45-line script, nine matrix rows and the one piece that needed a shell. Rejected: dropping the
  option (`fmt` costs nothing to keep; D-CC-08 keeps its reason for `off` as the default).
  Your call if you'd rather drop it whole.
- **The value-source row (D-CG-15) keeps ten precedence levels** with the remaining options:
  `branch_model`'s slot takes `trunk`, and `commit_style`'s slot (`CARGO_GENERATE_VALUE_*`)
  takes `rust_toolchain`, the one option the row doesn't yet use.
- **Withdrawn decisions become "No X" records:** D-TL-30 "No git hook" (the verify skill formats
  before every commit, so the hook guarded nothing; Nebula never enabled it), D-CC-06 "No
  feature skill" (workflow.md is the entry point; the user-only skill restated it and went
  unused), D-WF-15 "No sessions section" (its one lasting rule, that multi-session work lives in
  the plan's Progress, is D-WF-03's). Their rows stay with a one-line reason. The verify skill's
  step 5 shrinks under D-CC-05.
- **Versioning: this folds into v0.2.0.** The template's rule calls a removed option value a
  major change, because a saved `[values]` block can stop replaying; the only generated project
  is Nebula, whose values survive, and no v0.2.0 tag exists yet. The `v0.2.0` tag then goes on
  this plan's last commit instead of df08357, and `[0.2.0]`'s Removed section says which values
  went and what a block naming one must change. Rejected: v1.0.0 for a change no project feels;
  v0.3.0 (two releases a day apart with nothing between them). Your call.
- **`SOURCES_EXPECT`, `PRESET_DEFAULTS`, `ADVANCED` and `OPTIONS`** in the scripts follow
  docs/maintaining.md's eight-places list; the plan touches nothing the list doesn't name, and
  the list itself gains nothing.

## Test list
The matrix is the test suite. Each item is a change in `scripts/check_project.py`,
`scripts/matrix_rows.py` or `test-matrix.sh`, run by `just matrix` unless marked full.
1. No `.githooks/`, no `install-hooks` recipe (removed from `RECIPES` and the `always` list);
   the hook's executable-bit and smoke checks are gone from test-matrix.sh. Full: the build rows
   still pass.
2. The verify skill names no `run-` skill; the README names no `/run-skill-generator`.
3. No `.claude/skills/feature/`; CLAUDE.md names no `/feature`; the skills loop checks `verify`
   alone.
4. workflow.md has no "9. Sessions" heading.
5. `branch_model = dev` aborts generation naming the value (a new `x` row); `BRANCH_STEP*` and
   the step-2 checks cover `feature` and `trunk`; settings never allow `git switch dev`.
6. No `commit_style` placeholder: `OPTIONS` has twelve entries, the placeholder count the
   decision check prints falls to twelve, ADR 0001 has no `commit_style` row or line, AGENTS.md
   and workflow.md never say "Conventional Commits"; a `-d commit_style=...` is an unknown
   variable, which cargo-generate accepts and nothing reads (recorded in D-WF-11).
7. `license = Prosperity-3.0.0` aborts naming the value; no `LICENSE-PROSPERITY.md` or
   `LICENSE.md` is ever generated; `LICENSE_KEY` is gone.
8. `stop_hook = check` aborts naming the value; `.claude/hooks/` never exists; the `s` group is
   `commit_policy` x `stop_hook` with `off` and `fmt` (six rows); the Stop-hook smoke test covers
   `fmt`'s exec form only.
9. The value-source row resolves with `trunk` and `rust_toolchain` in the two reassigned slots.
10. `just check-decisions`: every revised record's Status names v0.2.0; the three "No X" records
    keep their rows; every index row stays within its cell limits.
11. The replay rows, and Nebula's ADR 0001 `[values]` block without its `commit_style` line,
    regenerate to the same tree apart from the Date line.

## Steps
Each step is one commit with `just matrix` and `just check-decisions` green; the last runs
`just matrix-full` (asked first). The user approved the plan as a whole, so commits follow
without a further ask; the tags and the push stay the user's.
1. **Plan:** this file, committed on `main`.
2. **The hook and the run-skill step:** `.githooks/pre-commit`, `install-hooks`, the README's
   hook and `/run-skill-generator` paragraphs, the verify skill's step 5, the matrix's hook
   checks; D-TL-30 withdrawn, D-CC-05 revised (tests 1-2).
3. **The feature skill and §9:** the skill, CLAUDE.md's line, workflow.md §9; D-CC-06 and
   D-WF-15 withdrawn, D-WF-03's Implemented-in (tests 3-4).
4. **`branch_model` without `dev`:** the choices, `allowed`, the Liquid branches in AGENTS.md,
   workflow.md and settings.json, the scripts' dicts and lists, a new abort row; D-WF-12 revised
   (test 5).
5. **No `commit_style`:** the placeholder, the preset tables, the Liquid branches, ADR 0001, the
   scripts' option lists, the value-source row's slot; D-WF-11 and D-CG-15 revised (tests 6, 9).
6. **`license` without Prosperity and `stop_hook` without `check`:** the two files, the choices,
   `post.rhai`, the manifests' and README's branches, settings.json, CLAUDE.md, the scripts, the
   `s` group and the smoke tests; D-TL-32, D-CC-08 and D-CG-16 revised (tests 7-8).
7. **Records and the release:** D-CG-04 (twelve options, the new combination count), the
   README's option and preset tables and index rows, docs/maintaining.md's mentions,
   `docs/customising.md`'s mentions, CHANGELOG `[0.2.0]`'s Removed list; the counts before and
   after in Progress; `just matrix-full`; the plan to `done/`. The user tags `v0.1.0` on a124d46
   and `v0.2.0` on this commit, and pushes.

## Progress
- 2026-11-02: drafted from a reading of every payload file against what Nebula used in its first
  month (its `core.hooksPath` unset, no `run-*` skill, no `/feature` in its history, `trunk`,
  `plain`, `proprietary` and `off` throughout), and a grep of where each removed thing is named:
  the hook in 12 files, `check` in 11, Prosperity in 14, `conventional` in 11, `dev` in 9.
  Nothing was changed but this file.
- 2026-11-02, approved as drafted; base df08357 (the plan is 1d60b7d).
- 2026-11-02, step 2: `.githooks/pre-commit`, the `install-hooks` recipe, the README's `--chmod`
  step and hook sentence, the `/run-skill-generator` paragraph; the verify skill's step 5 defers
  to the project's docs; `check_project.py` requires no `.githooks/` and drops the recipe;
  `test-matrix.sh` loses the hook's bit and smoke checks; maintaining.md loses "Executable
  files"; the README's quick start, tree, gates table and Known limitations follow. Records:
  D-TL-30 withdrawn ("No git hook"), D-CC-05, D-CC-09, D-CG-14, D-CG-16, D-CG-17, D-TL-13
  revised. `just matrix` (render) PASS, 65 rows. **Mistake:** committed (33b30aa) with
  `just check-decisions` red, which I misread as green: D-CC-09's index row still named
  `.githooks/pre-commit` in Files. Fixed in step 3's commit.
- 2026-11-02, step 3: the `feature` skill, CLAUDE.md's `/feature` line and workflow.md §9 are
  gone; `check_project.py` requires no `.claude/skills/feature` and no sessions section;
  D-CC-06 ("No feature skill") and D-WF-15 ("No sessions section") withdrawn; D-WF-01, D-WF-03,
  D-WF-04, D-WF-08, D-WF-12, D-CC-10, D-AG-06, D-AG-10 lose the skill from Implemented-in.
  `just check-decisions` ok; `just matrix` (render) PASS, 65 rows.
- 2026-11-02, step 4: `branch_model` offers `feature` and `trunk`: the choices, `allowed`, the
  `dev` branches of AGENTS.md, workflow.md and settings.json, `check_project.py`'s dicts and the
  `dev` checks (now: `dev` never named), the matrix's option list, the value-source row's slot
  (`trunk`), a new abort row `x07-dropped-branch-model`, ADR 0001's choices; D-WF-12 revised,
  D-WF-02, D-WF-08, D-WF-09, D-CC-02, D-CC-04 and maintaining.md lose their `dev` mentions.
  `just check-decisions` ok; `just matrix` (render) PASS, 65 rows (the pairwise set shrank by one
  as `x07` was added), `x07` aborting as expected.
- 2026-11-02, step 5: `commit_style` is gone: the placeholder, `pre.rhai`'s presets and
  `allowed`, the conventional branches of AGENTS.md step 10 and workflow.md §6, ADR 0001's row,
  `check_project.py`'s OPTIONS (eleven entries, not the twelve test 6 said: `customize` is a
  placeholder, not an option) with a check that "conventional commits" is named nowhere, the
  matrix's option lists and the value-source row's slot (`rust_toolchain`); D-WF-11 revised,
  D-WF-02, D-AG-06 and customising.md follow. `just check-decisions` ok (12 placeholders);
  `just matrix` (render) PASS, 64 rows.
- 2026-11-02, step 6: `LICENSE-PROSPERITY.md` and `.claude/hooks/stop-check.sh` are gone with
  their choices, `pre.rhai` lists, `post.rhai` blocks, the manifests' `license-file` branches, the
  README's Prosperity section, settings.json's shell-form handler and CLAUDE.md's `check` line;
  `check_project.py` requires `license` only, no `.claude/hooks/` and no `LICENSE.md`;
  `test-matrix.sh` keeps only the `fmt` smoke test and its favorite says `fmt`; new abort rows
  `x08-dropped-license` and `x09-dropped-stop-hook`. D-TL-32, D-CC-08 and D-CG-16 revised;
  D-CG-06, D-CG-08, D-CG-14, D-WF-09, maintaining.md and customising.md lose their mentions.
  `just check-decisions` ok; `just matrix` (render) PASS, 60 rows (the `s` group is six rows),
  `x08` and `x09` aborting as expected.
- 2026-11-02, step 7: D-CG-04 (eight options, 6,912 combinations against about 39,000) and
  D-CG-16 (18 pairwise rows, 6 settings rows, 13 abort rows, 60 in all) revised; the README's
  prompt text, option table and index rows, maintaining.md's groups table and interactive check,
  matrix_rows.py's docstring and CHANGELOG `[0.2.0]`'s Removed list follow. Counts, base
  df08357 against this commit: payload files 36 to 32 (`git ls-tree -r template | wc -l`),
  `git diff --stat` over template/ 32 insertions and 274 deletions; Liquid branch tags (`if`,
  `elsif`, `unless`) in AGENTS.md.liquid 36 to 35 and in workflow.md.liquid 39 to 31. The
  acceptance criterion's "about a third" held for workflow.md (a fifth) only in direction:
  AGENTS.md's branches are nearly all `kind`, `layout`, `ci` and `commit_policy`, which stay.
  The plan moves to done/. Full tier: see the line below.
- 2026-11-02, step 5: no `commit_style`: the placeholder, the preset tables, `allowed`, the
  step-10 sentence and §6 collapse to the plain style, ADR 0001's row and `[values]` line,
  `OPTIONS` and the matrix's lists, the value-source row's slot (`rust_toolchain`: an env-file
  1.98.0 beaten by `CARGO_GENERATE_VALUE_RUST_TOOLCHAIN=1.99.0`); the checker requires that
  neither AGENTS.md nor workflow.md names Conventional Commits. D-WF-11 revised (one style);
  D-WF-02, D-AG-06, the README's tables and customising's release-plz note follow. Deviation
  from the plan's test 6: `OPTIONS` has eleven entries, not twelve (`customize` is a placeholder,
  not an option); the placeholder count falls to twelve as written.
