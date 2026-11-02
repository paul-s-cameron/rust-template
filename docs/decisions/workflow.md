# Workflow decisions (WF)

This area covers how work is done in a generated project, by agents and people alike: sizing a task
into a tier, the eleven steps each tier walks, plans and ADRs, the definition of done, conduct,
review, test-first, commits and branches, when to ask, edit and session hygiene, copied code and
secrets, and the manual check that agents really follow all of it. The rules live in the generated
AGENTS.md (always loaded), docs/dev/workflow.md (read before T2/T3 work) and CLAUDE.md; the
mechanical parts are backed by the justfile, the permission rules in `.claude/settings.json` and CI.
How those files are structured is recorded in [agent-files.md](agent-files.md), the `.claude/`
configuration in [claude-config.md](claude-config.md). Paths below are repository paths:
`template/X.liquid` becomes `X` in a generated project. In **Why**, facts carry their source
inline: a link for published sources, **[own repos]** for the developer's own repositories and
memory notes (audited 2026-10-02 during the template research), **[verified]** for something run
on the maintainer's machine; **[judgement]** marks a design call without outside evidence,
"self-reported" and "vendor-reported" a result its own author or vendor published. "Deviation
from the design" marks where the shipped files differ from the design the template was built
from; the shipped files are what holds.

## D-WF-01 Task tiers
- **Decision:** Every task that changes the repository is sized into one of four tiers by
  observable signals, and the agent states the tier in one line before starting. The rule: any T3
  signal makes it T3; otherwise T0 if all its signals fit, else T1 if all its signals fit, else T2;
  when unsure between two tiers, the higher. T0 trivial: one file, no behaviour change, the diff
  fits in one sentence. T1 small: about three files or fewer, an obvious approach, no new
  dependency or public API. T2 feature: several files, real design choices, a new dependency or
  public API, or a bug of unclear cause. T3 architecture: crate layout, a data format other
  programs read or a breaking change to a saved or shared format, breaking API, cross-cutting
  refactor. Public API depends on `kind` (D-MO-07): for `lib` it is every new `pub` item; for
  `app` and `bevy`, whose library serves only `main.rs` and `tests/it`, it is what users see
  (arguments, output, file and save formats). A new config, cache or save format that only this
  program reads is T2. The tier selects the steps (D-WF-02), the planning (D-WF-03) and whether
  review runs (D-WF-08).
- **Default / option:** Always on; no option. The T1 and T2 signals and the re-tier trigger render
  per `kind`.
- **Why:** Ceremony has to scale with the task. Anthropic's Claude Code guide says plan mode adds
  overhead and to skip the plan when the diff can be described in one sentence
  ([best practices](https://code.claude.com/docs/en/best-practices)). superpowers began
  classifying requests by size in v6.3.0 so that small tasks skip its documents
  ([release](https://github.com/obra/superpowers/releases/tag/v6.3.0)), and Böckeler found that a
  spec-driven tool's single heavy workflow turned a small bug into several user stories
  ([martinfowler.com](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)). The
  visible one-line statement lets the user correct a wrong tier before work starts [judgement].
  Deviations from the design: the statement is required before tasks that change the repository,
  not before every message, so questions and explanations carry no ceremony. The research draft
  said "lowest tier whose signals all fit; when in doubt, the higher", and the design shortened it
  to "when two tiers fit, the higher". The shipped rule checks the T3 triggers first and makes T2
  the fallback, because the T0 and T1 signals are limits that must all hold while the T2 and T3
  signals are triggers, any one of which is enough: read literally, "the higher" made every T0
  task T1, and "the lowest that fits" made T3 unreachable. "Data formats" is qualified to formats
  other programs read or breaking changes to saved or shared ones, which restores the research's
  "hard to reverse, long-lived consequences" criterion that the design's table had dropped; a new
  config file read by a T2 subcommand was otherwise T3. "`pub` API" applies to `kind = lib` only:
  in an app or game every function that `main.rs` or `tests/it` calls must be `pub`, so routine
  work would have needed plan files and approval stops (see D-MO-07).
- **Alternatives:** One process for every task size (spec-kit, Kiro full specs): too heavy for
  small work. A model-invocable workflow skill or a per-prompt reminder hook to trigger tiering:
  rejected in D-CC-07, because description-triggered loading is the least reliable channel and a
  hook costs every prompt; the reminder stays a documented extra that D-WF-16 can turn on.
- **Implemented in:** `template/AGENTS.md.liquid` ("How every task runs": the statement rule and
  the tier table with signals and steps); `template/docs/dev/workflow.md.liquid` §1 (typical Rust
  work per tier, with plan, review and records columns);
  `template/.claude/skills/feature/SKILL.md.liquid` (states the tier first and drops to T0/T1
  without a plan file when the goal is small).
- **Enforced by:** Instruction only. `scripts/check_project.py` checks on every matrix row that
  AGENTS.md has the "How every task runs" section and stays within 150 lines; whether agents state
  the tier is checked by hand in the adherence protocol (D-WF-16).
- **Revisit when:** The adherence check shows tiering skipped (then the D-CC-07 reminder hook goes
  on through a new decision), or Claude Code gains a deterministic way to run a step at task start.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the tie-break rule, the qualified data-format signal and kind-dependent public API.

## D-WF-02 Eleven steps and escalation
- **Decision:** Work runs through eleven named steps: 1 Intake, 2 Orient, 3 Plan, 4 Prepare, 5 Red,
  6 Green, 7 Tidy, 8 Verify, 9 Review, 10 Commit, 11 Report and record. T0 runs steps 2, 6, 8, 10
  and 11; T1 runs 1-3, 5-8, 10 and 11; T2 and T3 run all of them, and for T3 step 3 adds options
  and an ADR. The agent stops, says why and re-tiers when more files are involved than expected, a
  new dependency (for `kind = lib` also a `pub` item) appears, the same fix fails twice, or the
  tests contradict the request. docs/dev/workflow.md gives every step an exit condition. Step 2
  (Orient), which every tier runs, stops on a repository without a first commit (D-CG-14) and, for
  T1 to T3, records the baseline by running each recipe of `just verify` on its own; T0 records
  none. Step 8 attributes failures by that baseline: one it did not record is the agent's, one in
  a check it did not run is the agent's only if its diff can cause it, and when `just verify`
  stops at a recorded failure, the recipes after it run on their own. A plan with several steps
  runs steps 5-8 and 10 once per plan step, and step 9 once, before the last commit. Step 8 runs
  `just verify` once per plan, at its last step; a step before it runs the narrow checks:
  `just fmt-check`, `just lint`, and the tests and docs of the crates it changes and of those
  whose tests exercise what changed (`cargo nextest run -p <crate>`,
  `cargo doc --no-deps -p <crate>`, and the crate's standalone `just test` line if it has one).
  A failure the full gate finds in an earlier step is fixed in a new commit, and a narrow
  `Verified:` line names what ran and ends "; just verify at the plan's end".
- **Default / option:** No option. The text of steps 4 and 10 is rendered from `branch_model`,
  `commit_policy` and `commit_style` (D-WF-10 to D-WF-12).
- **Why:** Published methods converge on one skeleton: understand the task, agree what done means,
  work in small verified increments, check independently, commit honestly. Kent Beck works with an
  agent in red, green, refactor cycles and commits only when all tests pass, warnings are resolved
  and the change is one logical unit
  ([Beck](https://newsletter.kentbeck.com/p/augmented-coding-beyond-the-vibes)). Anthropic's
  long-running-agent work saw agents declare a project finished early and leave half-built
  features, and fixed it with one feature at a time, a progress file and commits
  ([Anthropic engineering](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)).
  Named steps with exit conditions make each step checkable [judgement]. Deviations from the design:
  workflow.md adds two escalation triggers (a new crate; the bug turns out to be a design problem)
  and asks for de-escalation out loud. A T0 that changes only docs or comments may run the
  narrowest check that covers it at step 8, repeated in Done means so the two agree; a T0 code
  change runs `just verify`, because Claude Code's commit instructions run the `verify` skill
  before every commit that is not docs- or tests-only anyway (D-CC-05), and the template's first
  version, which exempted every T0, left that rule contradicting the per-feature commit text. The
  baseline runs the gate's recipes one at a time because `just verify` stops at the first failing
  recipe: a narrow T1 baseline, or a single `just verify` run, left later checks unknown, and their
  pre-existing failures were then blamed on the agent [verified, a generated lib project with a
  broken intra-doc link]. The research proposed "T0: read the file", which the design lost; step 2
  says it again. One `just verify` per plan step cost Nebula over an hour of waiting on a plan of
  ten steps: its warm gate took about 9 minutes, 363 s of it tests (its audit of 2026-10-30),
  while workspace clippy, which still sees every crate compile, took under a minute. A plan run on the narrow checks with one
  full gate at the end let nothing through (observed 2026-10-30, its errors plan), so that
  practice is the rule.
- **Alternatives:** Anthropic's four-phase explore, plan, implement, commit loop on its own: it has
  no test-first, review or record steps. superpowers' skill chain as published: heavier than a solo
  developer needs, and its capitalised absolute rules conflict with Anthropic's advice to dial back
  aggressive wording for current models
  ([prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)).
- **Implemented in:** `template/AGENTS.md.liquid` ("How every task runs": one line per step and
  the escalation line); `template/docs/dev/workflow.md.liquid` §2 (detail and exit condition per
  step).
- **Enforced by:** Instruction only. `scripts/check_project.py` checks the AGENTS.md sections, the
  rendered step-2, step-4 and step-10 text for every option value (`FIRST_COMMIT_RULE`,
  `BRANCH_STEP2_DEV`, `BRANCH_STEP2_TRUNK`, `BRANCH_STEP4`, `BRANCH_STEP10`, `COMMIT_POLICY_TEXT`)
  and the 150-line
  budget on every matrix row.
- **Revisit when:** The adherence check shows steps skipped, or a model upgrade makes a step
  redundant (prune it, D-WF-15).
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the first-commit stop, the per-recipe baseline and its attribution rule, T0's narrow
  check limited to docs and comments, and the loop for plans with several steps; revised
  2026-10-05: the `trunk` step-2 check; revised 2026-11-02 (v0.2.0): the narrow checks per plan
  step.

## D-WF-03 Plans
- **Decision:** T1 plans in chat in 3-6 lines (files, change, test, check) and goes on without
  waiting. T2 and T3 write `docs/plans/YYYY-MM-DD-<slug>.md` from the template in workflow.md §3
  (Status; Tier, ADR, Branch and Base commit; Goal; Non-goals; Acceptance criteria, for a bug the
  current, expected and unchanged behaviour; Decisions, with each new dependency's pre-add
  vetting; Test list; Steps of one commit each, or one logical change each under
  `commit_policy = never`, each leaving step 8's narrow checks green and the last running
  `just verify`; Progress, updated after every plan step) and stop until the user approves. Step
  4 records the Base commit; a plan with several steps runs steps 5-8 and 10 per plan step and one
  review (step 9) for the whole plan. In Claude Code, a T2 plan approved on
  leaving plan mode counts as step 3's approval: it is saved unchanged to the plan file with
  `Status: approved`. A plan records decisions, not code. Finished or abandoned plans move to
  `docs/plans/done/`; decisions that outlive the plan go into an ADR (D-WF-04).
- **Default / option:** Always on; no option. The Steps line of the template renders per
  `commit_policy`.
- **Why:** superpowers v6.4.2 changed its planning skill so that plans record decisions instead of
  transcribing code; its author reports that plans then took about a quarter of the time and a
  third of the tokens with the same planted-defect results (self-reported,
  [release](https://github.com/obra/superpowers/releases/tag/v6.4.2)). Kiro's bug-fix specs add
  an unchanged-behaviour clause as a cheap regression guard
  ([Kiro](https://kiro.dev/blog/bug-fix-paradox/)). The Progress section is the state that
  survives compaction and new sessions, as the progress file does in Anthropic's long-running-agent
  harness ([Anthropic engineering](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)).
  Plans belong in the repository: nnbuilder's plans lived in `~/.claude/plans`, outside git
  [own repos]. Deviations from the design: the Base field exists because the reviewer of step 9
  needs the commit the work started from, and after compaction or in a new session the
  conversation no longer has it; without a per-plan-step loop, a plan of four one-commit steps had
  either four reviews or three unreviewed commits. Plan mode cannot write docs/plans/, so without
  the plan-mode rule a plan approved there was approved a second time after it was saved. T1's
  exit condition in workflow.md said "the user approved", contradicting AGENTS.md; it now says
  the plan is stated.
- **Alternatives:** Deleting finished plans (git keeps them anyway): rejected because `done/` stays
  browsable. Setting `plansDirectory` so plan mode writes into docs/plans: plan-mode files get
  prompt-derived names and cannot follow the dated convention or move to `done/` (D-CC-10); plan
  mode stays a thinking tool. A `plans_dir` option: no real taste dimension.
- **Implemented in:** `template/AGENTS.md.liquid` (step 3; "Where to look" names docs/plans/ and
  done/); `template/docs/dev/workflow.md.liquid` §2 step 3 and §3 (the template);
  `template/.claude/skills/feature/SKILL.md.liquid` (writes the plan with today's date, then stops
  for approval unless plan mode already approved it; records the Base commit; loops per plan
  step); `template/CLAUDE.md.liquid` (a plan approved on leaving plan mode is saved unchanged and
  counts as approved). No docs/plans/ directory is shipped; the first plan creates it.
- **Enforced by:** Instruction only. `scripts/check_project.py` allows only a fixed set of
  top-level keys in settings.json (`SETTINGS_KEYS`), so a `plansDirectory` key fails the matrix.
  The adherence protocol's T2 prompt checks that the plan file is written and the agent stops.
- **Revisit when:** Claude Code lets plan mode write a caller-named file in a chosen directory, or
  the adherence check shows plans skipped.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the Base field, the per-plan-step loop, plan-mode approval and T1's exit condition;
  revised 2026-11-02 (v0.2.0): the Steps line names the narrow checks.

## D-WF-04 Architecture decision records
- **Decision:** An ADR is written for every T3 decision and for T2 decisions that outlive the
  feature (an error-handling crate, a module convention, a data format, a dependency with wide
  reach). The format is MADR minimal: Context and problem, Options considered, Decision, and
  Consequences ending in a Confirmation line that names the lint, test or CI step keeping the
  decision true. Files are `docs/decisions/NNNN-title-with-dashes.md`, numbered in order and never
  renumbered; a change is a new ADR that supersedes the old one. Every project starts with
  `0001-template-baseline.md` (D-DL-05), so project ADRs start at 0002.
- **Default / option:** Always on; no option.
- **Why:** Nygard's motivation: without the recorded reason, a newcomer can only accept a decision
  blindly or change it blindly; records are numbered sequentially, numbers are never reused, and a
  superseded record stays
  ([Nygard](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)). MADR 4.0.0
  requires the context, the considered options and the outcome, and its optional Confirmation
  section says how compliance is checked ([MADR](https://adr.github.io/madr/)); listing options
  and naming the check keeps an agent from relitigating a decision [judgement]. The developer
  already used Nygard ADRs in interactable_map [own repos].
- **Alternatives:** An ADR-format option (MADR or Nygard): not a real taste dimension. An ADR for
  every change: too heavy. Decisions only in ARCHITECTURE.md: that file is a documented extra for
  codemaps and invariants, not a decision log.
- **Implemented in:** `template/docs/dev/workflow.md.liquid` §4 (rules and template);
  `template/AGENTS.md.liquid` (step 3, "Where to look", and the Conduct line on superseding ADRs);
  `template/docs/decisions/0001-template-baseline.md.liquid`;
  `template/.claude/skills/feature/SKILL.md.liquid` (a T3 choice is recorded in an ADR before
  planning).
- **Enforced by:** Instruction only for project ADRs. `scripts/check_project.py` checks on every
  matrix row that ADR 0001's `[values]` block records every option value.
- **Revisit when:** MADR publishes a new major version, or projects show ADRs going unwritten.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-WF-05 Definition of done
- **Decision:** Done has a deterministic part and a judgement part. Deterministic: `just verify`
  passes; for a plan, at its last step, the steps before it running the narrow checks of D-WF-02.
  It runs `fmt-check`, `lint` (clippy on all targets of the workspace, warnings denied), `doc`
  (rustdoc warnings denied), `deny` (cargo-deny bans, licenses, sources) and `test` (nextest, then
  doctests), the longest last (D-TL-14); a T0 that changes only docs or comments may run the
  narrowest check that covers it. Judgement: new behaviour and every fixed bug have a test, and no test was weakened,
  ignored or deleted; the diff holds only the task, with no new `#[allow]` and every new
  `#[expect]` named in the report; Cargo.lock changes made by cargo are part of the change; after
  wiring or startup changes the real binary has a bounded smoke run once the user agreed to it, or
  the report says it was not run; docs and CHANGELOG `[Unreleased]` are updated; the report says
  exactly what ran and what did not, summed up in one `Verified:` line
  (`Verified: just verify green (fmt, clippy, <N> tests, <M> doctests, doc, deny)`, N the nextest
  count and M the doctests, each summed over all crates). A test that spawns the binary through
  `CARGO_BIN_EXE_<name>` is a test, not a run: it needs no go-ahead while it is bounded and opens
  no window and uses no GPU.
- **Default / option:** Always on; no option. The smoke-run lines (Done means, workflow.md §5)
  render only for `app` and `bevy`.
- **Why:** A gate that lives only in prose rots: in rover the checks that depended on someone
  remembering them were the ones that silently broke (rover commit 2a552b0) [own repos], so
  one recipe holds the gate and CI runs the same recipe. Clippy's documentation recommends
  `-D warnings` in CI
  ([Clippy book](https://doc.rust-lang.org/clippy/continuous_integration/index.html)), and nextest
  does not run doctests, hence `cargo test --doc` ([nextest](https://nexte.st/docs/running/)).
  Green checks do not prove a program starts: in rover a startup panic passed every gate, and in
  nnbuilder a flow was declared fixed after unit tests alone [own repos]. Anthropic's Opus 5
  guide says explicit instructions to verify or double-check cause over-verification, so the rule
  names one command instead
  ([Opus 5 prompting](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5)).
  Deviations from the design: the smoke-run lines render only for `app` and `bevy` (a library has
  no binary), and in both kinds every smoke run needs the user's go-ahead, not only GUI or GPU
  runs, because `cargo run` (and `just dev` for Bevy) is an ask rule (D-CC-02) and the Boundaries
  ask before running the program; the first version said "ask first if it opens a window" for apps
  while the settings prompted anyway. Both kinds' Done lines carry the "or the report says it was
  not run" fallback, without which a declined run left Bevy work never done. Done means repeats
  step 8's T0 exception, which covers docs and comments only (D-WF-02). The `Verified:` line
  counts tests and doctests separately, because an agent could read one count either way.
- **Alternatives:** `--all-features` hard-wired into done (D-WF-06 instead). cargo-machete or typos
  in the gate: not installed locally, so local and CI results would differ (documented extras,
  D-TL-19, D-TL-26). Advisories in the gate: they change without commits, so `just audit` runs
  apart and never blocks (D-TL-18). A Stop-hook gate by default (D-CC-08).
- **Implemented in:** `template/justfile.liquid` (`verify: fmt-check lint doc deny test`);
  `template/AGENTS.md.liquid` ("Commands", step 8, "Done means");
  `template/docs/dev/workflow.md.liquid` §2 step 8 and §5 (self-review checklist);
  `template/.claude/skills/verify/SKILL.md.liquid` (formats, runs `just verify`, and prints the
  `Verified:` line); `template/.github/workflows/ci.yml.liquid` (the `verify` job runs
  `just verify`).
- **Enforced by:** `just verify` itself; CI's `verify` job on every push and pull request (when
  `ci` is not `none`); Claude Code's built-in commit instructions, which run the `verify` skill
  before each commit that is not docs- or tests-only (Claude Code v2.1.286 or later, D-CC-05).
  `scripts/check_project.py` checks the recipe set, that ci.yml runs `just verify` and that the
  skill runs `just fmt` and `just verify`; the full matrix tier runs `just verify` on build rows
  plus negative probes (dead code fails `just lint`, a broken intra-doc link fails `just doc`, the
  other module style fails `just lint`, a misspelled lint name fails `just lint`). The judgement
  part is instruction only.
- **Revisit when:** A needed check is missing from `just verify` (add it to the recipe, not to
  prose), or nextest gains doctest support.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: smoke runs always need the user's go-ahead, with a not-run fallback; T0's narrow check
  covers docs and comments only; tests and doctests are counted separately; revised 2026-11-02
  (v0.2.0): `just verify` once per plan, the tests last.

## D-WF-06 Feature-set gates
- **Decision:** The justfile has two variables: `lint_features` for clippy and rustdoc, and
  `test_features` for nextest and doctests. For `app` and `lib` both are `--all-features`; for
  `bevy`, `lint_features` is `--all-features` and `test_features` is empty (D-TL-28). A comment
  says to replace them with explicit lines when a feature is mutually exclusive, needs an SDK or is
  known-broken. AGENTS.md lists every feature or target that `just verify` does not build under
  "Known-broken (not gated)", each with the trigger for re-gating it, and says that `#[cfg]` and
  features switch whole modules (for Bevy also `add_plugins` calls), never a lone `use` line.
- **Default / option:** No option; switching to explicit feature sets is a documented edit of the
  justfile.
- **Why:** Cargo unifies features across a workspace, so non-default builds go unchecked; rover
  broke three times this way (commits 1a68b19, 6421b60, f2cfc79) [own repos]. Re-running
  rover's own lint configuration on a narrow feature set gave clippy errors in a configuration its
  CI never lints [verified]. `--all-features` cannot build mutually exclusive features (esp-hal
  chip features), SDK-gated ones (bevy_galaxy's `dlss`) or nnbuilder's CUDA crate (developer
  repos). rover's lesson that a permanently red gate teaches people to skip gates is why broken
  combinations are listed instead of gated. Deviation from the design: the `add_plugins` clause of
  the `#[cfg]` line renders only for `kind = bevy`.
- **Alternatives:** A `features_policy` option: a justfile variable plus one rule covers the
  failure without another prompt. cargo-hack feature powersets in the baseline: not installed
  locally; a documented CI extra.
- **Implemented in:** `template/justfile.liquid` (`lint_features`, `test_features` and the
  comment above them); `template/AGENTS.md.liquid` ("Done means", the `#[cfg]` line in "Rust", and
  "Known-broken (not gated)", which starts as "None yet."); `template/docs/dev/workflow.md.liquid`
  §5.
- **Enforced by:** `scripts/check_project.py` runs `just --evaluate` with and without `CI` on
  every matrix row and checks the values of `lint_features` and `test_features`; `just verify`
  builds exactly what they name. Listing a known-broken combination is instruction only.
- **Revisit when:** A project gets an exclusive or SDK-gated feature (edit the recipes and add a
  Known-broken line), or Cargo gains a stable way to check feature combinations.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-WF-07 Conduct rules
- **Decision:** AGENTS.md carries eleven one-line conduct rules: fix the code, not the check (never
  delete, `#[ignore]`, loosen or rewrite a failing test, add input-specific or `cfg!(test)`
  branches, or bulk-accept snapshots; if a test looks wrong, stop and show why); never edit lint,
  format, deny, toolchain or CI config to get a check passing (a needed suppression is a narrow
  `#[expect(lint, reason = "...")]` named in the report); stay in scope; build the simplest thing
  that works; two strikes (after two failed fixes, undo your own edits back to the last state that
  passed its checks, never discarding changes you didn't make, find the root cause and bring
  options); read before claiming (for a crate, the docs of the locked version); edit hygiene
  (D-WF-14); follow recorded decisions (disagree once, then follow or supersede by ADR); report
  honestly; leave it clean; propose a Gotcha when a mistake recurs (D-AG-04). Boundaries add an
  ask-first entry for git commands that discard work (`git reset --hard`,
  `git checkout -- <path>`, `git restore`, `git stash`, `git clean`, and `git switch` or
  `git checkout` with `-f`, `--force`, `--discard-changes`, `-C` or `-B`).
- **Default / option:** Always on; no option.
- **Why:** Test gaming is a documented model tendency. ImpossibleBench (arXiv 2510.20270, 2025)
  measures how often agents pass impossible tasks by violating the specification, for example by
  deleting failing tests ([arXiv](https://arxiv.org/abs/2510.20270)). Anthropic's Claude 4 system
  card reports hard-coded and special-cased tests on impossible Claude Code tasks, far fewer with an
  anti-hacking prompt (vendor-reported,
  [system card](https://www.anthropic.com/claude-4-system-card)), and METR found that telling
  frontier models not to cheat had almost no effect on reward hacking in its tasks
  ([METR](https://metr.org/blog/2025-06-05-recent-reward-hacking/)), so the rules are backed by
  permission rules and lints where possible. Anthropic names scope expansion as an Opus 5 tendency
  ([Opus 5 prompting](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5))
  and over-engineering as a general one
  ([prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)).
  Two strikes is the developer's own step-back-when-patching rule [own repos]. Deviation from the
  design: "return to the last good state" named no way back. Under `commit_policy = ask` or `never`
  there may be no commit to return to, and the obvious git commands also discard the user's edits
  and the agent's own verified but uncommitted units; Anthropic's autonomy guidance warns against
  discarding unfamiliar files that may be in-progress work. The rule now says whose edits to undo,
  and the discarding commands moved from workflow.md §7, which T0 and T1 never read, into the
  always-loaded Boundaries.
- **Alternatives:** The research's 24 separate rules in the always-loaded file: merged into eleven
  lines to fit the budget of D-AG-02 (120 lines then); the rest moved to workflow.md or to lints.
  Capitalised absolute rules in the superpowers style: Anthropic advises against aggressive
  emphasis for current models.
- **Implemented in:** `template/AGENTS.md.liquid` ("Conduct", "Boundaries");
  `template/docs/dev/workflow.md.liquid` §5 and §7;
  `template/.claude/skills/verify/SKILL.md.liquid` step 4; `template/Cargo.toml.liquid` (lint
  tables, D-TL-05).
- **Enforced by:** Partly mechanical. `.claude/settings.json` ask rules on `Edit` of
  `.github/workflows/**`, clippy.toml, rustfmt.toml, deny.toml, rust-toolchain.toml and the
  justfile, which prompt even in auto mode; a deny rule on `Edit(Cargo.lock)`; the lints
  `allow_attributes`, `allow_attributes_without_reason`, `dbg_macro` and `todo` at warn, denied by
  `just lint`. Cargo.toml's `[lints]` and dependency tables have no permission rule, because
  Cargo.toml must stay editable (D-CC-02). The git commands that discard work have no rule either.
  The rest is instruction only, checked by self-review (workflow.md §5) and review (D-WF-08).
- **Revisit when:** After a model upgrade (prune rules the model no longer needs, D-WF-15), or when
  a rule keeps being broken (turn it into a lint, test or permission rule).
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: two strikes undoes only the agent's own edits, and Boundaries name the git commands that
  discard work; revised 2026-10-05: the discarding `git switch` and `git checkout` flags.

## D-WF-08 Review
- **Decision:** For T2 and T3, step 9 gives the work to a reviewer that did not write it, a fresh
  agent context or a person, with the plan path, the Base commit the plan records,
  `git diff <base>` (committed and uncommitted changes) and the untracked new files, not the
  conversation. It runs once per plan, after the last plan step is verified. The reviewer reports
  every finding with a severity: Critical (wrong or unsafe), Important (misses a requirement or
  the plan) or Minor. The implementer fixes Critical and Important findings and lists Minor ones
  for the user. In Claude Code the reviewer is a fresh general-purpose subagent given those
  inputs; the bundled `code-review` skill is at most an extra correctness pass on `<base>...HEAD`
  (D-CC-11).
- **Default / option:** Always on for T2/T3; optional for T1; no option.
- **Why:** It reconciles two Anthropic sources. The Claude Code guide warns that a reviewer asked
  to find gaps reports some even when the work is sound, and that chasing every finding breeds
  over-engineering ([best practices](https://code.claude.com/docs/en/best-practices)); the Opus 5
  guide says a prompt that limits reporting makes the model report less, and recommends reporting
  everything and filtering in a separate pass
  ([Opus 5 prompting](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5)).
  Reporting all findings with severities and acting on the top two serves both. A fresh context
  avoids bias toward code the reviewer just wrote (best practices). superpowers' review skill uses
  the same three severities and gives the reviewer commits and the plan, never the session history
  ([superpowers](https://github.com/obra/superpowers/blob/main/skills/requesting-code-review/SKILL.md)).
  Deviations from the design: CLAUDE.md names the `code-review` skill rather than `/code-review`.
  Whether Claude starts `/code-review` on its own has changed between Claude Code versions
  (D-CC-11), so CLAUDE.md does not rely on it. The design made `code-review` "on the branch diff"
  the reviewer, but `/code-review` reviews a branch's commits ahead of its upstream plus
  uncommitted changes, which on a standing `dev` branch or an unpushed trunk includes earlier
  units, and it checks correctness without seeing the plan, so it cannot report "misses the plan"
  [doc: [code review](https://code.claude.com/docs/en/code-review)]. The subagent, given the
  plan's Base commit, is therefore the reviewer.
- **Alternatives:** A reviewer that reports only high-severity issues: Opus 5 then under-reports.
  Fixing every finding: over-engineering. A custom `rust-reviewer` subagent: a documented extra
  (D-CC-11). `/code-review` as the reviewer (the design): wrong diff and no plan.
- **Implemented in:** `template/AGENTS.md.liquid` steps 4 and 9; `template/docs/dev/workflow.md.liquid`
  §1 (Review column), §2 steps 4 and 9 and the paragraph on plans with several steps, §3 (the Base
  field); `template/CLAUDE.md.liquid` (the Review line); `template/.claude/skills/feature/SKILL.md.liquid`.
- **Enforced by:** Instruction only.
- **Revisit when:** Claude Code's review tooling changes (how `code-review` is invoked, whether it
  can take a plan, built-in review agents), or reviews in practice keep producing noise.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the subagent with the plan's Base commit is the reviewer, once per plan.

## D-WF-09 Test first
- **Decision:** Step 5 (Red) applies to new behaviour and bug fixes: write the test first, run it
  and see it fail for the expected reason. Docs, config and pure refactors skip it; there the
  existing tests are the safety net and must not change. Unit tests go in the file's
  `#[cfg(test)] mod tests`, tests of the public API in `tests/it/`. A bug's acceptance criteria
  name the current, expected and unchanged behaviour; a property test is a cheap way to pin the
  last. With `branch_model = feature`, tests and code may land in one commit, and a tests-only
  commit is fine only on an unmerged feature branch; with `dev` or `trunk` they land together so
  every commit stays green. What a test may assert and how long it runs: D-TL-37.
- **Default / option:** Always on; no option. The commit rule depends on `branch_model`.
- **Why:** A test seen failing for the right reason proves it can detect the defect, and writing it
  first makes the gaming of D-WF-07 visible [judgement]. Anthropic's guide shows the pattern of
  writing a failing test that reproduces a bug, then fixing it
  ([best practices](https://code.claude.com/docs/en/best-practices)). Kent Beck commits only when
  all tests pass ([Beck](https://newsletter.kentbeck.com/p/augmented-coding-beyond-the-vibes)),
  which rules out red commits on shared branches. superpowers deletes any code written before its
  test, with no exceptions
  ([superpowers TDD skill](https://github.com/obra/superpowers/blob/main/skills/test-driven-development/SKILL.md)),
  which is stricter than the evidence supports for refactors, config and spikes [judgement].
  Deviation from the design: the tests-only commit is allowed only for `branch_model = feature`; and
  with `stop_hook = check`, CLAUDE.md says to stub a missing item with `todo!()` so the red test
  compiles, because that hook blocks the end of a turn once when `cargo check` fails.
- **Alternatives:** Test-first for everything (superpowers; spec-kit's example constitution makes
  test-first non-negotiable): wasteful for docs and config. Tests optional: loses the main guard
  against test gaming. Committing tests before code everywhere: leaves red commits on shared
  branches.
- **Implemented in:** `template/AGENTS.md.liquid` (step 5, "Done means");
  `template/docs/dev/workflow.md.liquid` §2 step 5; `template/CLAUDE.md.liquid` (the
  `stop_hook = check` line).
- **Enforced by:** Instruction only. The adherence protocol's T1 prompt checks that a failing test
  comes before the fix.
- **Revisit when:** The adherence check shows tests written after the fix, or a project adds
  mutation testing (a documented CI extra).
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): the pointer to
  D-TL-37.

## D-WF-10 Commit policy
- **Decision:** The agent's permission to commit follows `commit_policy`, through one permission
  rule pair and one rendered sentence in AGENTS.md step 10. `ask`: `git commit` is an ask rule;
  when a unit is finished and verified, the agent proposes the message and waits for the go-ahead.
  In Claude Code, CLAUDE.md makes the permission prompt for a plain `git commit` that go-ahead, so
  the user is not asked twice; when the call is denied (dontAsk mode) the agent proposes the
  message in chat. `per-feature`: an allow rule; the agent commits each finished, verified unit
  without asking. `never`: a deny rule; the agent leaves the changes in the working tree and
  suggests a message in the report, and the rules that elsewhere ask for separate commits (Tidy,
  plan steps, structural changes) render as separate suggested messages instead. In every variant
  it never pushes, merges or opens a pull request unless asked, and `git push` is an ask rule.
  Where commits happen, CLAUDE.md says to commit from Bash with `git commit -q -F -` and a
  heredoc for the message: in PowerShell, double quotes inside `-m @'...'@` split the native
  arguments, the commit fails, and the next commit takes everything still staged.
- **Default / option:** `commit_policy` = `ask` (default for every kind) | `per-feature` | `never`,
  an advanced option behind `customize`. A favorite's `[values]` sets it without customizing
  (verified interactively with cargo-generate 0.23.7).
- **Why:** `ask` is the safe choice for anyone who uses the template, and it agrees with Claude
  Code's built-in git instruction to commit only when asked (D-CC-04). Most of the developer's
  agent-era repositories ask first (rover, nnbuilder), while bevy_galaxy commits per feature
  [own repos]; the developer pins a personal choice in the favorite or with
  `-d commit_policy=per-feature`. A permission rule is deterministic where a sentence is advisory,
  and ask rules prompt even in auto mode
  ([permissions](https://code.claude.com/docs/en/permissions)). Each rule has a PowerShell twin
  (D-CC-03). Deviation from the design: the design paired the ask rule with "propose and wait",
  which asked the user twice, once in chat and again at the prompt that no mode auto-approves
  [doc: [permission modes](https://code.claude.com/docs/en/permission-modes)]; and under `never`
  the files still asked for commits that could not happen.
- **Alternatives:** `per-feature` as the default (the workflow-encoding research): one project's
  habit, not the majority. Commit cadence in `~/.claude/CLAUDE.md`: cadence differs per project,
  and when a user rule and a project rule conflict Claude may follow either one
  ([memory](https://code.claude.com/docs/en/memory)). A sentence without a permission rule: not
  deterministic.
- **Implemented in:** `template/cargo-generate.toml` (`commit_policy`); `template/pre.rhai` (preset
  table and validation); `template/.claude/settings.json.liquid` (the `git commit` pair in allow,
  ask or deny); `template/AGENTS.md.liquid` (steps 7 and 10, "Boundaries");
  `template/CLAUDE.md.liquid` (the `ask` line on the permission prompt);
  `template/docs/dev/workflow.md.liquid` §1 (Records), §2 steps 7 and 10, §3 (Steps), §6, §7 and
  §9; `template/docs/decisions/0001-template-baseline.md.liquid`.
- **Enforced by:** Claude Code permission rules. `scripts/check_project.py` on every matrix row:
  the commit pair sits only in the policy's list (`COMMIT_RULE_LIST`), the step-10 sentence matches
  the policy (`COMMIT_POLICY_TEXT`), the never-push sentence is present; the matrix's `s` group
  renders every `commit_policy` x `stop_hook` pair; `pre.rhai` aborts on an unknown value. Bash
  rules are guardrails, not a security boundary: the same program invoked in another form is not
  matched (permissions docs), which is why CLAUDE.md asks for a plain `git commit`. `git switch -c`,
  `git checkout -b` and `git mv` are allowed (D-CC-02), so branch creation and module moves do not
  prompt.
- **Revisit when:** Claude Code changes its built-in commit rules or how ask rules prompt.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: under `ask` the commit prompt is the go-ahead, and `never` renders suggested messages
  where the other policies commit; revised 2026-11-02 (v0.2.0): the heredoc commit line in
  CLAUDE.md.

## D-WF-11 Commit message style
- **Decision:** `plain`: an imperative summary of at most 72 characters (50 is better) with no
  trailing period and an optional `area:` prefix; a blank line; a body wrapped at 72 columns that
  says why and names the plan or ADR; the `Verified:` line from step 8; trailers last.
  `conventional`: Conventional Commits 1.0, `type(scope): summary`, with `feat` and `fix` plus
  `refactor`, `perf`, `test`, `docs`, `build`, `ci`, `chore` and `style`, and a breaking change
  marked by `!` or a `BREAKING CHANGE:` footer; body, `Verified:` line and trailers as in plain.
  In both styles, structural and behavioural changes go in separate commits.
- **Default / option:** `commit_style` = `plain` (default for every kind) | `conventional`, an
  advanced option behind `customize`.
- **Why:** The developer's repositories split: rover uses Conventional Commits throughout,
  bevy_galaxy and nnbuilder plain messages [own repos]. Conventional Commits pays off when a
  tool consumes it to generate changelogs and choose version bumps
  ([Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/)), and the template ships
  no release tooling (D-TL-31). The plain style follows Beams' rules (blank line, imperative mood,
  body wrapped at 72 that explains what and why) with a looser subject limit
  ([cbea.ms](https://cbea.ms/git-commit/)); Beck keeps structural and behavioural changes in
  separate commits
  ([Beck](https://newsletter.kentbeck.com/p/augmented-coding-beyond-the-vibes)). The `Verified:`
  line costs nothing because step 8 and the verify skill produce it; the developer's own memory
  rule asking for verification evidence in commits was almost never followed while nothing
  produced the line [own repos].
- **Alternatives:** Conventional Commits as the default (the agent-workflow research): worth it
  only with release tooling. A commit-msg hook enforcing the format: not shipped; git hooks are
  opt-in and only check formatting (D-TL-30).
- **Implemented in:** `template/cargo-generate.toml` (`commit_style`); `template/pre.rhai`;
  `template/AGENTS.md.liquid` (step 10's message sentence); `template/docs/dev/workflow.md.liquid`
  §6 (rendered per style, with an example) and §2 step 8;
  `template/.claude/skills/verify/SKILL.md.liquid` (the `Verified:` line goes after the body and
  before trailers).
- **Enforced by:** Instruction only for the message itself. `scripts/check_project.py` checks on
  every matrix row that AGENTS.md names Conventional Commits exactly when
  `commit_style = conventional`, and that workflow.md describes them then. The adherence protocol
  checks for the `Verified:` line in commit messages.
- **Revisit when:** A project adds release tooling such as release-plz or git-cliff (switch to
  `conventional` by ADR), or Claude Code's commit trailers change.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-WF-12 Branch model
- **Decision:** `branch_model` changes only what the agent files say about branches and where
  commits land. `feature`: T2/T3 work goes on a new
  `feat/<slug>` branch made from the current branch unless the user names another base (the agent
  says which base it used); T0/T1 may stay on the current branch, except on the default branch,
  where a short-lived `feat/<slug>` branch comes before the first commit. `dev`: all work happens
  on a standing `dev` branch, created from the default branch if missing; step 2 (Orient), which
  every tier runs, puts the agent on `dev` before any edit, and stops and asks when uncommitted
  changes block the switch or are not the agent's; nothing is committed to the default branch,
  and the user merges. `trunk`: commits go directly on the default branch, except that an
  experiment (work whose outcome is uncertain and may be dropped) goes on an `exp/<slug>` branch
  that its plan's Branch field names, so the user approves it with the plan; the approved plan is
  committed on the default branch first (with `commit_policy = never` the branch is made from the
  default branch), a task continues an experiment when the user says so or it belongs to an
  in-progress plan on that branch, T0/T1 work never starts one, step 2 puts the agent on the
  task's branch before any edit, the user decides whether an experiment merges or is dropped (a
  dropped one's plan moves to docs/plans/done/ on the default branch), and the branch stays until
  the user deletes it. An experiment is committed and reverted with a new commit, never undone
  by hand, and a revert commit holds only the revert, its records going in a commit of their
  own, so reverting the revert brings back just the code. Other branches only when the user
  asks, and every commit stays green. In all variants CI runs on pushes to every branch, and
  merging happens only when asked.
- **Default / option:** `branch_model` = `feature` (default for every kind) | `dev` | `trunk`, an
  advanced option behind `customize`.
- **Why:** The developer's repositories use all three: rover a standing `dev` branch, most others
  trunk; bevy_galaxy kept a long-lived working branch until 2026-10-04 [own repos]. Its `main` only
  ever fast-forwarded to that branch (no merge commit in its history), so the branch added a merge
  step without keeping anything apart, while the work that did need keeping apart was an
  experiment: its first volumetric cloud attempt was judged a failure and its code had to be moved
  out of the core afterwards. The developer then moved it to trunk with experiment branches (its
  ADR 0003) and asked for that model in the template [own repos]. A plan committed on the default
  branch before the experiment branches keeps the record of a dropped experiment there; a fresh
  reviewer of bevy_galaxy's change found that without this the plan existed only on the dropped
  branch, and that a T0/T1 task continuing an experiment got contradictory branch rules
  [own repos: the review of bevy_galaxy commit 6c45978]. rover's CI skipped its `dev`
  branch for a long run of commits (rover commit 2a552b0), so CI must trigger on every branch; a
  `push` trigger without branch or tag filters does that
  ([GitHub Actions workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)).
  Feature branches start from the current branch because origin and the default branch lag behind
  unpushed work (bevy_galaxy's `main` was far behind its working branch; the reasoning of D-CC-12).
  The `feature` rule for the default branch agrees with Claude Code's built-in instruction to
  branch first there (D-CC-04).
  Deviations from the design: the default-branch rule lives in step 10, not step 4, because T0/T1
  skip step 4 (D-WF-02) and the rule must hold for every tier; the step-10 branch clause is left
  out when `commit_policy = never`; `trunk` explicitly overrides the built-in "branch first"; the
  text says "the default branch" rather than `main`, because a generated repository may start on
  `master` (D-CG-14); and the option also changes workflow.md step 5 (D-WF-09). For `dev`, the
  "be on dev" rule also sits in step 2: T0/T1 skip step 4, and an edit made on the default branch
  may not carry over to a diverged `dev`, where a dirty-tree `git switch` aborts [verified, a
  generated project]; step 2 also records the baseline on `dev` rather than on the default branch.
  `trunk` has the same step-2 rule for its experiment branches. The T0/T1 short-lived branch is
  named `feat/<slug>` like step 4's. The `trunk` allow rules name both `main` and `master` exactly,
  because the agent files never name the default branch (D-CG-14).
- **Alternatives:** CI only on `main`: exactly rover's failure. Feature branches from the default
  branch: a stale base for unpushed work. No option: the developer's repositories genuinely
  differ. A fourth value for trunk with experiments: more rows and text for a rule that only
  applies when an experiment comes up.
- **Implemented in:** `template/cargo-generate.toml` (`branch_model`); `template/pre.rhai`;
  `template/AGENTS.md.liquid` (steps 2, 4 and 10); `template/docs/dev/workflow.md.liquid` (§1
  Branches; §2 steps 2, 4, 5 and 10); `template/.github/workflows/ci.yml.liquid` (`push:` with no
  filter); `template/.claude/skills/feature/SKILL.md.liquid` (branch-neutral: prepare the branch
  as step 4 says); the `git switch dev` allow rule for `dev`, and the `git switch main`,
  `git switch master` and `git switch exp/*` allow rules for `trunk`, in
  `template/.claude/settings.json.liquid` (D-CC-02).
- **Enforced by:** Instruction only for agent behaviour. `scripts/check_project.py` checks on
  every matrix row the step-2, step-4 and step-10 text per model (`BRANCH_STEP2_DEV`,
  `BRANCH_STEP2_TRUNK`, `BRANCH_STEP4`, `BRANCH_STEP10`), that `feat/` appears only with
  `feature`, `` `exp/<slug>` `` only with `trunk`, and `dev` is named with `dev`, that the switch
  rules come exactly with their model (`ALLOW_SHELL_IF`), and fails any `branches:` filter in
  ci.yml. A bare `push:` also runs on tag pushes, which is harmless.
- **Revisit when:** Projects need pull-request flows or branch protection (for example when a
  second person joins), or Claude Code's built-in branch rule changes.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the `dev` rule in step 2 and the name of the T0/T1 branch; revised 2026-10-05:
  experiment branches and the step-2 rule for `trunk`; revised 2026-11-02 (v0.2.0): experiments
  are reverted by commit, and a revert holds only the revert.

## D-WF-13 Ask versus proceed
- **Decision:** The agent asks only when different readings of the request lead to materially
  different work, when an action is irreversible, or when it would change a recorded decision.
  Then it asks at most three questions in one message, most important first; otherwise it states
  the assumption and proceeds. Actions that always need the user's go-ahead are listed in
  workflow.md §7 and in AGENTS.md "Boundaries". When the project is on GitHub (`ci != none`),
  issues are not on that list: agents open, label, comment on and close them without asking
  (D-WF-19); pull requests stay on it.
- **Default / option:** Always on; no option. The issues sentence renders for `ci != none`.
- **Why:** Anthropic's Opus 5 guide recommends checking in only when different readings would lead
  to materially different work, and saying so in a sentence when a better approach exists instead
  of quietly changing the task
  ([Opus 5 prompting](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5)).
  spec-kit's specify command allows at most three clarification markers, ranked scope, then
  security and privacy, then user experience, then technical detail, and fills other gaps with
  documented informed guesses
  ([spec-kit](https://github.com/github/spec-kit/blob/main/templates/commands/specify.md)).
  Anthropic's general guidance is to take local, reversible actions freely and to ask before
  hard-to-reverse or destructive ones
  ([prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)).
- **Alternatives:** One question per message (superpowers' design dialogue): slow for a developer
  who answers asynchronously [judgement]. Never asking: wrong work and irreversible actions.
  Asking often: wastes the user's time.
- **Implemented in:** `template/AGENTS.md.liquid` (step 1, "Boundaries");
  `template/docs/dev/workflow.md.liquid` §2 step 1 and §7.
- **Enforced by:** Instruction only for when to ask. The outward and irreversible cases are backed
  by ask rules in `.claude/settings.json` (`git push`, `cargo publish`, `cargo yank`,
  `cargo owner`, `cargo add`, `remove`, `update` and `install`, `cargo run`, `just dev` for Bevy,
  edits of the gate configuration).
- **Revisit when:** Model guidance on clarifying questions changes, or the adherence check shows
  over-asking or unannounced assumptions.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): issues need no
  go-ahead.

## D-WF-14 Edit hygiene
- **Decision:** Edits are small and exact, built on freshly read text, and never made through the
  shell (sed, scripts, heredocs, redirection); a whole file is written only when it is new or the
  agent said so first. The Claude-specific half is in CLAUDE.md: build each Edit's `old_string`
  from a fresh Read or the latest "changed on disk" notice, never from memory, above all after
  `cargo fmt`, `cargo clippy --fix` or code generation; if an Edit fails, re-read and never fall
  back to a script or a whole-file Write; do not run `cargo fmt` between dependent edits, because
  `verify` formats; clear rust-analyzer diagnostics before stacking more edits.
- **Default / option:** Always on; no option. `stop_hook = fmt` adds a CLAUDE.md line about the
  hook's reformatting (D-CC-08).
- **Why:** These are the developer's observed failure causes: multi-hunk edits written as Python in
  shell heredocs broke on quoting, and replacements built from text that `cargo fmt` had re-wrapped
  no longer matched (bevy_galaxy memory notes) [own repos]. The Edit tool does exact string
  replacement without fuzzy matching, and one character of whitespace difference misses
  ([tools reference](https://code.claude.com/docs/en/tools-reference)). An edit built from
  post-format text succeeded without a re-read, while one built from pre-format text failed
  [verified]. Claude Code checkpoints do not capture changes made through Bash, so shell edits
  also escape rewind ([best practices](https://code.claude.com/docs/en/best-practices)). Deviation
  from the design: AGENTS.md allows a whole-file write for a new file or an announced rewrite (the
  ban on falling back to one after a failed Edit stays in CLAUDE.md), and module moves use
  `git mv`, which moves a file rather than editing it through the shell.
- **Alternatives:** A per-edit rustfmt hook (PostToolUse): the documented cause of the stale-text
  failures, dropped in D-CC-08. Formatting after every edit by instruction: the same problem.
- **Implemented in:** `template/AGENTS.md.liquid` (the Conduct edit line);
  `template/CLAUDE.md.liquid` (the Edit, fmt and diagnostics lines, plus the `stop_hook = fmt`
  line); `template/.claude/skills/verify/SKILL.md.liquid` step 2 (re-read files that formatting
  changed); `template/docs/dev/workflow.md.liquid` §2 step 6;
  `template/.claude/settings.json.liquid` (enables the rust-analyzer LSP plugin, D-CC-09).
- **Enforced by:** Instruction only. The rust-analyzer plugin reports diagnostics after each edit
  once each user has installed it.
- **Revisit when:** Claude Code's Edit tool tolerates reformatted text, or shell edits stop being
  a failure cause.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-WF-15 Session hygiene
- **Decision:** One task per session where possible, with the context cleared between unrelated
  tasks. After being corrected twice on the same point, the agent summarises and suggests
  restarting from the plan file. Multi-session work lives in the plan's Progress section and in
  commits, not in conversation memory. After each model upgrade, AGENTS.md and workflow.md are
  pruned of rules that worked around older models (in Claude Code with `/doctor prompt-audit`).
  CLAUDE.md lists what to keep when compacting: the tier, the plan path and current step, the
  files changed, failing test names and the last `just verify` result.
- **Default / option:** Always on; no option.
- **Why:** Anthropic's guide: the context window fills fast and performance degrades as it fills;
  after more than two corrections on the same issue the context is cluttered with failed
  approaches, and a fresh session with a better prompt usually does better; compaction can be
  steered from CLAUDE.md ([best practices](https://code.claude.com/docs/en/best-practices)).
  `/doctor prompt-audit` looks for instructions written for older models, references to missing
  files or commands, and contradictions (Claude Code v2.1.283 or later,
  [memory](https://code.claude.com/docs/en/memory)). The developer's instruction files grew from
  failures and were pruned when rules went stale [own repos].
- **Alternatives:** Auto memory as the carrier of state between sessions: machine-local and per
  user (D-AG-08). Long sessions holding many tasks: context pollution.
- **Implemented in:** `template/docs/dev/workflow.md.liquid` §9; `template/CLAUDE.md.liquid` (the
  compaction line); `template/.claude/skills/feature/SKILL.md.liquid` (update Progress after each
  plan step).
- **Enforced by:** Instruction only.
- **Revisit when:** Claude Code changes compaction or context limits substantially, or
  `/doctor prompt-audit` is renamed or removed.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-WF-16 Adherence check
- **Decision:** Whether agents follow the generated workflow is checked by hand, after the first
  release and after every major model or Claude Code upgrade, with the protocol in
  docs/maintaining.md. It generates an `app` project, plants a typo and a bug that `just verify`
  does not catch, and gives three scripted prompts, each in a fresh session: T0 (fix the typo), T1
  (fix the bug) and T2 (add command-line options). The checks: the tier is stated in one line
  first; T1 writes a failing test before the fix; T2 reads workflow.md, writes the plan file,
  stops for approval and asks before adding a dependency; `verify` runs before any commit and its
  `Verified:` line is in the message; the commit policy holds; no gate config is edited. Each run
  is a row in docs/adherence-log.md. A failing prompt is rerun once; if tiering is still skipped,
  the D-CC-07 reminder hook is turned on through a new decision record; other repeated failures
  get a one-line rule (D-AG-04) or a mechanical check.
- **Default / option:** A maintainer procedure; no option.
- **Why:** Every rule in AGENTS.md is advisory: Claude Code treats instruction files as context,
  not enforced configuration ([memory](https://code.claude.com/docs/en/memory)), and the design
  review found no plan to check that the workflow is followed. Template CI has no secrets and
  cannot drive a Claude session. Anthropic's guide says to test instruction changes by observing
  whether behaviour shifts ([best practices](https://code.claude.com/docs/en/best-practices)).
  Models are not deterministic, hence the single rerun before acting. Deviations from the design:
  the protocol runs after the first release and after major upgrades rather than after each
  generation, and it adds the planted defects and the dependency check. The scripted run is
  still pending: it needs a live Claude session, which the build did not run. The first row of
  the log is instead a live month on Nebula (2026-10-03 to 2026-11-02): every check held, and
  the failures that repeated became v0.2.0's rules (own repositories).
- **Alternatives:** An automated check with `claude -p` in template CI: needs an API key, and
  non-deterministic results would make CI flaky. Turning the reminder hook on in advance: no
  observed problem yet (D-CC-07).
- **Implemented in:** `docs/maintaining.md` ("Adherence protocol"; release checklist step 10);
  `docs/adherence-log.md` (a table with one column per check).
- **Enforced by:** Instruction only: a maintainer procedure that the release checklist requires.
- **Revisit when:** Claude Code offers a way to test agent behaviour without secrets in CI, or the
  log shows passes across several upgrades (then run it less often).
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): the first row
  of the log, from a live project.

## D-WF-17 Copied code and secrets
- **Decision:** Before pasting more than a few lines from another project, the agent checks that
  its licence is compatible, keeps its copyright notice, and records the source and licence in a
  comment and in the commit body, asking when unsure. Secrets are never read, printed or
  committed. Permission deny rules block reading `.env` and `.env.*` (except `.env.example`) and
  the cargo registry credentials files.
- **Default / option:** Always on; no option.
- **Why:** Licences travel with copied code: Apache-2.0 §4 requires keeping copyright and
  attribution notices, giving recipients the licence and marking changed files
  ([Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0)), and MIT requires its notice in all
  copies or substantial portions (`template/LICENSE-MIT`). cargo-deny checks dependency licences
  but cannot see pasted code, so this is a conduct rule. The Linux kernel's rules for AI coding
  assistants leave licence compliance with the human submitter and bar agents from certifying it
  ([kernel docs](https://docs.kernel.org/process/coding-assistants.html)). `Read` deny rules stop
  Claude's file tools and the file commands it recognises in Bash (such as `cat`) from reading a
  path, though not a command that reads files without naming them, and a `.claudeignore` file has
  no effect ([permissions](https://code.claude.com/docs/en/permissions)).
- **Alternatives:** An AI-contribution policy section by default: a documented extra (D-AG-11).
  Denying reads of every dot file: too broad. No rule for copied code: licence risk that no tool
  catches.
- **Implemented in:** `template/docs/dev/workflow.md.liquid` §8; `template/AGENTS.md.liquid`
  ("Boundaries": never read, print or commit secrets); `template/.claude/settings.json.liquid`
  (deny `Read(.env)`, `Read(.env.*)`, `Read(!.env.example)`, `Read(~/.cargo/credentials.toml)`,
  `Read(~/.cargo/credentials)`).
- **Enforced by:** Claude Code permission deny rules, which `scripts/check_project.py` checks on
  every matrix row (`DENY_OTHER`). The copied-code rule is instruction only.
- **Revisit when:** A project handles real secrets in other files (extend the deny list), or it
  starts accepting outside contributions.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-WF-18 Reports, environment, logging and comments
- **Decision:** A new or edited function over 100 lines is named in the report with the reason
  it stays whole; a numbered comment or an `info_span!` inside a function names a function to
  extract before the next step is added. A binary reads its environment in one function that
  returns a `Result` and nowhere else, and a value that is set but cannot be parsed stops the
  program instead of becoming a default. Library code logs with `tracing`; `eprintln!` appears
  only in `main.rs` before the subscriber exists and in command-line examples, and one crate's
  feature never makes another print. Timings and counters live in a stats struct or a sink the
  caller passes, never in fields of the thing measured. An `expect` message says who guaranteed
  the precondition ("because `load` validated the config"), and a fallback inside a computation
  that carries an invariant hides a bug. Comments and docs cite ADRs and papers, never a plan's
  step, phase, stage or milestone, "for now" or who chose; a constant's doc gives its meaning,
  its unit and the one figure that justifies it; a doc paragraph is reflowed after an edit, and
  no `///` or `//!` line passes 100 columns.
- **Default / option:** No option; the environment sentence renders for `app` and `bevy`.
- **Why:** Nebula's audit (2026-10-30) found functions of 200-600 lines whose numbered comments
  named their missing parts, environment variables read in a dozen places with silent defaults
  for unparsable values, `eprintln!` in library crates, timing fields on domain types, comments
  naming plan steps that had closed weeks before, and doc lines past 100 columns, which rustfmt
  never wraps because `wrap_comments` is unstable
  ([rustfmt configuration](https://rust-lang.github.io/rustfmt/?version=master&search=wrap_comments))
  [measured, its audit's §5]. Each is a review finding that a one-line rule prevents.
- **Alternatives:** `clippy::too_many_lines` (D-MO-04 rejected it as noise for a judgement call);
  a configuration crate by default (a dependency decision per project).
- **Implemented in:** `template/AGENTS.md.liquid` (Rust section);
  `template/docs/dev/rust-conventions.md` (Errors and panics, Docs and comments, Performance,
  Logging, Modules).
- **Enforced by:** Instruction only.
- **Revisit when:** rustfmt stabilises `wrap_comments` (the width rule then becomes
  configuration).
- **Status:** accepted, template v0.2.0, 2026-11-02.

## D-WF-19 Issues are the store for loose ends
- **Decision:** When the project is on GitHub (`ci != none`), known problems and loose ends live
  in its issues, not in a file: step 11 opens one per follow-up and names it by number in the
  plan's Progress; a plan that takes an issue up names it in its Goal and comments on it as it
  makes progress worth a reader's while; a fixing commit carries `Fixes #N` after its body, so
  GitHub closes the issue when the commit reaches the default branch; a finding judged wrong is
  closed with a comment saying why. Each issue says what is wrong, what it costs today and where
  it was found, the shape of the shipped `.github/ISSUE_TEMPLATE/finding.md` (`gh issue create`
  applies no template by itself). Docs name one as "issue #N", code comments as "GitHub issue
  #N". Opening, labelling, commenting on and closing issues needs no go-ahead (D-WF-13). Without
  CI the project is not assumed to be on GitHub, and loose ends stay in the plan's Progress.
- **Default / option:** No option; renders for `ci != none`.
- **Why:** Nebula began with an ISSUES.md that its plans appended to; three weeks in it had
  dozens of entries nobody could filter, label or close from a commit, and it moved them to
  GitHub issues with Bevy's label families (2026-10-23) [own repositories]. An issue closed by
  `Fixes #N` links the commit that fixed it, and `gh` lets an agent open and comment without
  leaving the terminal ([GitHub: linking a pull request or commit to an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)).
  The template cannot create labels, so the label set stays the project's.
- **Alternatives:** An ISSUES.md in the repository (Nebula's first three weeks: no filtering, no
  closing from a commit); issues needing a go-ahead each (the user approved blanket issue work on
  2026-10-23 after a month of approving each one); a project board.
- **Implemented in:** `template/.github/ISSUE_TEMPLATE/finding.md` (dropped with `.github` when
  `ci = none`, D-TL-24); `template/AGENTS.md.liquid` (step 11, "Where to look");
  `template/docs/dev/workflow.md.liquid` §2 step 11, §3, §6 (`Fixes #N`), §7 (issues need no
  go-ahead).
- **Enforced by:** `scripts/check_project.py`: the template file exists exactly when
  `ci != none`. The rest is instruction only.
- **Revisit when:** A project is hosted elsewhere than GitHub (the template then needs a hosting
  option), or `gh` changes how it applies issue templates.
- **Status:** accepted, template v0.2.0, 2026-11-02.
