# Claude Code configuration decisions (CC)

This area covers what a generated project ships for Claude Code under `.claude/`: the shared
`settings.json` (permissions, the optional Stop hook, the worktree base, the rust-analyzer plugin),
the `verify` and `feature` skills, the Stop-hook script, and the gitignore lines for personal Claude
files, together with the gates they add up to. The instruction files themselves are recorded in
[agent-files.md](agent-files.md). Strict JSON and skills cannot carry ID comments, so the index's
Files column lists them (D-DL-03); the Liquid source of `settings.json` keeps its IDs in
`{% comment %}` blocks, which render to nothing. Paths are repository paths: `template/X.liquid`
becomes `X` in a generated project. Evidence marks: **[doc]** primary documentation, linked;
**[changelog]** an entry in Claude Code's [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md);
**[binary]** read by the researchers in the Claude Code 2.1.286 bundle, not documented;
**[verified]** checked on the maintainer's machine; **[own repos]** observed in the developer's own
repositories; **[single vendor]** one vendor's evaluation of its own scenario; **[judgement]** a
design call without outside evidence.

## D-CC-01 A small shared settings file
- **Decision:** Every project ships a checked-in `.claude/settings.json` holding `$schema`,
  `permissions`, at most one Stop hook (only when `stop_hook` is not `off`), `worktree.baseRef`,
  the official plugin marketplace and the `rust-analyzer-lsp` plugin, enabled. It sets no `model`,
  `defaultMode`, `attribution`, `includeGitInstructions` or `plansDirectory`, and the template ships
  no `.mcp.json`.
- **Default / option:** Not an option; `stop_hook` (D-CC-08) and `commit_policy` (D-WF-10) change
  parts of the file.
- **Why:** Rust repositories that check in Claude Code settings keep them to permissions and a few
  hooks, with no model or mode ([anthropics/buffa](https://github.com/anthropics/buffa/tree/main/.claude),
  [nextest](https://github.com/nextest-rs/nextest/blob/main/.claude/settings.json),
  [oxidecomputer/iddqd](https://github.com/oxidecomputer/iddqd/tree/main/.claude)). Project
  settings cannot start sessions in `auto` or `bypassPermissions` [doc:
  [permission modes](https://code.claude.com/docs/en/permission-modes)], and model and attribution
  are personal; `attribution: false` also fails the published schema, which allows only an object
  [verified against [the schema](https://json.schemastore.org/claude-code-settings.json),
  2026-10-02]. The plugin gives Claude rust-analyzer diagnostics after each edit; enabling it in
  project settings does not install it [doc: [code intelligence](https://code.claude.com/docs/en/plugins/code-intelligence)].
- **Alternatives:** Personal keys in the project file. A `.mcp.json` (adds tool definitions to
  context; the LSP plugin covers code intelligence). No settings file (loses the permission
  guardrails of D-CC-02).
- **Implemented in:** `template/.claude/settings.json.liquid`, rendered: each optional entry ends
  with its own comma and comes before an always-present one, so no option value leaves a trailing
  comma (D-CG-12). `template/rust-toolchain.toml.liquid` installs the `rust-analyzer` component the
  plugin runs. Each user still installs the plugin once (`/plugin install
  rust-analyzer-lsp@claude-plugins-official`).
- **Enforced by:** scripts/check_project.py (`syntax` and `settings` sections) on every matrix row:
  strict JSON, exactly the allowed top-level keys, the `$schema`, plugin and marketplace values.
  On Windows, test-matrix.sh also parses every rendered variant with Windows PowerShell 5.1's
  `ConvertFrom-Json`, and scripts/check_schema.py validates each against the published schema
  (always in template CI, locally with `MATRIX_SCHEMA`).
- **Revisit when:** Claude Code adds a project-level setting the workflow needs, or the published
  schema changes.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CC-02 Permission sets
- **Decision:** Allow: `cargo` check, clippy, build, test, nextest, fmt, doc, tree, metadata, info
  and `deny check`; the `just` recipes verify, fmt, fmt-check, lint, test, test-one, doc, deny,
  audit and doctor, and plain `just` (the recipe list); `git add`, `git mv`, `git switch -c` and
  `git checkout -b`; `Edit(/target/*.log)`, so that an output redirect into target/ passes;
  `Skill(verify)`; WebFetch for docs.rs, doc.rust-lang.org, crates.io, lib.rs, rust-lang.github.io
  and rustsec.org. Ask: `git push`; `cargo publish`, `yank`, `owner`; `cargo add`, `remove`,
  `update`, `install`; `cargo run`, and `just dev` when `kind = bevy`; edits to
  `.github/workflows/**`, `clippy.toml`, `rustfmt.toml`, `deny.toml`, `rust-toolchain.toml` and
  the `justfile`. Deny: reading `.env` and `.env.*` (except `.env.example`) and
  `~/.cargo/credentials` with or without `.toml`, and editing `Cargo.lock`. Ask also for
  `git switch` with `--discard-changes`, `--force`, `-f` or a `-C` after another argument, and
  `git checkout` with `--force` or `-f`. Everything else, `cargo bench` included, has no rule and falls to the session's mode.
  `AGENTS.md`'s Boundaries ask first before running the program in any form (`cargo run`,
  `just dev`, the built binary) and before git commands that discard work (`git reset --hard`,
  `git checkout -- <path>`, `git restore`, `git stash`, `git clean`, and `git switch` or
  `git checkout` with `-f`, `--force`, `--discard-changes`, `-C` or `-B`); workflow.md section 7
  has the same list.
- **Default / option:** Not an option. `commit_policy` (D-WF-10) puts the `git commit` rules in
  allow (`per-feature`), ask (`ask`, the default) or deny (`never`); `branch_model = dev` adds
  `git switch dev` to allow, `branch_model = trunk` adds `git switch main`, `git switch master`
  and `git switch exp/*` (D-WF-12), `layout = workspace` adds `cargo new crates/*` to allow, and
  `kind = bevy` adds `just dev` to ask.
- **Why:** An ask rule prompts even in auto mode [doc: [permissions](https://code.claude.com/docs/en/permissions)],
  which is the starting mode of interactive sessions since 2.1.283 [doc:
  [permission modes](https://code.claude.com/docs/en/permission-modes)]. That backs the rules in
  `AGENTS.md`: ask before `cargo add` and its siblings, launch the program only after the user
  agrees (a GPU app takes the screen [own repos]), never edit gate config to get green. A rule
  matches the command text Claude writes, after compound splitting and wrapper stripping, so
  `cargo run *` does not cover `just dev`, and a command no rule names goes to the auto-mode
  classifier rather than to a prompt [doc: permissions, "What a Bash rule doesn't match";
  permission modes]; hence the `just dev` ask rule. An output redirect (`> file`) is checked as an
  Edit of its target, so `just verify > target/verify.log` prompted in Manual mode until the
  `Edit(/target/*.log)` rule; the narrow pattern keeps Claude's file tools out of the rest of
  target/ [doc: permissions, Redirections]. The branch rules name a creating flag (`-c`, `-b`) or
  a branch (`dev`; `main`, `master` and `exp/*` for `trunk`), never `git switch *`, which would
  also allow `--discard-changes`, `-f` and `-C`, which throw away work that step 2 says to leave
  alone. That alone does not keep those flags out: a `*` matches any text, spaces included, so
  `git switch -c *`, `git checkout -b *` and `git switch exp/*` also match
  `git switch -c x --discard-changes`, and git reads options after the branch name too
  (`git switch exp/x -C main` resets `main`) [doc: permissions, Wildcard patterns]. Rules are
  checked deny, then ask, then allow, and an ask rule wins over a more specific allow rule [doc:
  permissions, Manage permissions]. Hence the ask rules for `--discard-changes`, `--force`, `-f`
  and a `-C` after another argument (` -f*` and ` -C*` with a leading space, so a branch name such
  as `x-fix` does not match). PowerShell rules match without regard to case [doc: permissions,
  PowerShell; the docs' one sentence, not tested here], so there `-c *` also allows a `-C` written
  first and `-b *` a `-B`, which reset an existing branch, and no ask rule can single those out
  without also catching `-c` and `-b`; the Boundaries text and workflow.md section 7 name them for
  that reason [own repos: bevy_galaxy's settings, 2026-10-05]. Git also accepts unique prefixes of
  long options (`--disc`), which pass these rules: they are guardrails, as below. Plain `just` is
  allowed exactly, because `just *` would allow `just dev`. Read-only git commands need no rule; a
  project's allow rules apply only after the workspace trust dialog, while deny and ask rules
  apply at once [doc: permissions]. `.claude`
  (except `.claude/worktrees`) and `.cargo` are protected paths: allow rules never pre-approve
  writes there, and Manual and acceptEdits mode prompt for each one, but auto mode, and plan mode
  when auto mode is available, hand them to the classifier, which can approve them without asking
  unless the session was started with `--restricted` [doc: permission modes, Protected paths]. The
  classifier's default rules include an auto-mode-bypass block [doc:
  [auto mode config](https://code.claude.com/docs/en/auto-mode-config)], but that is a model's
  judgement, not a rule. The dependency boundary is only partly mechanical: a hand edit of
  `[dependencies]`, `[workspace.dependencies]` or `[lints]` in any Cargo.toml is an ordinary
  working-directory edit, which auto mode and acceptEdits approve without a prompt; the next
  allowed build downloads and compiles the crate, running its build script and proc macros, and
  cargo-deny checks licences, wildcards and sources only afterwards. Cargo.toml has no rule
  because it also holds ordinary edits and a path rule cannot single out tables, so AGENTS.md's
  Boundaries line is the control there. The rules are guardrails, not a security boundary:
  another spelling of a command can escape a pattern [doc: permissions]. The `Cargo.lock` deny
  stops Claude's file tools; cargo still writes the lock. Deviations from the design: the spec
  left `just dev` unlisted on the premise that an absent command prompts, which holds only in
  Manual mode; and it left the branch, move, redirect and `cargo new` commands that the agent files
  name to prompt.
- **Alternatives:** Allowing `cargo run` (a window or GPU run takes the screen while the developer
  may be gaming or timing). Denying it (bounded smoke runs are wanted after wiring changes,
  D-WF-05). Leaving `just dev` unlisted (the spec's choice; in auto mode the classifier, not the
  user, would decide). Allowing `git commit` in every project (the `commit_policy` option
  instead). `cargo machete` in the allow list (the tool is not part of the baseline).
  `git switch *` and `just *` (too broad, above). An `Edit(Cargo.toml)` ask rule (every manifest
  edit would prompt, ordinary ones included). Ask rules for the other discarding git commands
  (not shipped: no allow rule matches them, so they fall to the session's mode, and the
  Boundaries line covers them). Dropping the PowerShell twins of the branch rules to close the
  `-C` gap (branch creation would prompt in PowerShell every time, for a flag an agent has no
  reason to use).
- **Implemented in:** `template/.claude/settings.json.liquid`; the `## Boundaries` and `## Bevy`
  sections of `template/AGENTS.md.liquid`; section 7 of `template/docs/dev/workflow.md.liquid`.
- **Enforced by:** Claude Code's permission system, for Claude only; other agents get the Boundaries
  text. scripts/check_project.py on every matrix row: each required rule is in its list
  (`ALLOW_SHELL`, `ALLOW_OTHER`, `ASK_SHELL`, `ASK_OTHER`, `DENY_OTHER`), the branch-switch and
  `cargo new crates/*` pairs are present exactly with their option (`ALLOW_SHELL_IF`), a Bevy
  project has the `just dev` ask pair (`ASK_SHELL_BEVY`), no rule names `cargo bench`,
  `cargo machete` or `just check`, `cargo run` and `just dev` are never allowed or denied, the
  `git commit` rules sit only in the list `commit_policy` names, and every `just` recipe a rule
  names exists.
- **Revisit when:** Prompts get in the way, Claude Code changes how ask rules behave in auto mode
  or how auto mode treats protected paths, or a project wants the dependency boundary mechanical:
  Cargo.toml's `[lints]` and dependency tables cannot be singled out by a path rule, so only the
  Boundaries and Conduct lines cover them.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: allow rules for the branch, move, redirect, recipe-list and `cargo new` commands the
  agent files name; the `just dev` ask rule; the Boundaries entries for running the program and
  discarding work; corrected statements on protected paths and Cargo.toml edits; revised
  2026-10-05: ask rules for the discarding `git switch` and `git checkout` flags, the PowerShell
  case gap, and the `trunk` switch rules.

## D-CC-03 PowerShell twins for every shell rule
- **Decision:** Every `Bash(...)` rule has a `PowerShell(...)` twin with the same content, in the
  same list and on the same source line.
- **Default / option:** Not an option.
- **Why:** Bash and PowerShell rules are separate rule sets [doc:
  [permissions](https://code.claude.com/docs/en/permissions)]. On Windows the PowerShell tool is on
  by default for claude.ai and Console accounts even with Git Bash installed, and then it is the
  primary shell; on Linux and macOS it is opt-in [doc: [tools reference](https://code.claude.com/docs/en/tools-reference)].
  On Windows, a settings file that denies Bash commands and names no PowerShell rule turns the
  PowerShell tool off [binary]; 2.1.287 added a startup warning for this case [changelog]. On
  macOS and Linux the PowerShell rules simply never match and raise no warning, because PowerShell
  is a known tool name [binary].
- **Alternatives:** Telling Windows users to set `CLAUDE_CODE_USE_POWERSHELL_TOOL=0` (setup work for
  every user). Bash rules only (they would not apply to the shell Claude uses on Windows).
- **Implemented in:** `template/.claude/settings.json.liquid`.
- **Enforced by:** scripts/check_project.py fails any list holding a Bash rule without its
  PowerShell twin, or the reverse. During the build, deleting one twin
  (`PowerShell(cargo run *)`) was caught on every affected row.
- **Revisit when:** Claude Code applies one rule set to both shells.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CC-04 Built-in git instructions stay on
- **Decision:** `includeGitInstructions` keeps its default, `true`. The project's rules agree with
  Claude Code's built-in git instructions instead of switching them off.
- **Default / option:** Not an option.
- **Why:** `false` removes the built-in commit and PR instructions [doc:
  [settings reference](https://code.claude.com/docs/en/settings-reference)], and with them the
  instruction to run the `verify` skill before each commit [doc: [skills](https://code.claude.com/docs/en/skills),
  "Run your checks before each commit"]; it also drops the git status snapshot at session start
  [binary]. The built-in rule "Commit or push only when the user asks. If on the default branch,
  branch first." matches `AGENTS.md` step 10 under the defaults; for other option values
  `AGENTS.md` is the user's standing instruction, and `branch_model = trunk` says outright to commit
  on the default branch, or on the experiment's `exp/<slug>` branch. The branch clause sits in
  step 10, not step 4, because T0 and T1 tasks skip step 4; with `branch_model = dev` step 2 also
  puts the agent on `dev` before any edit, and with `trunk` on the task's branch (D-WF-12).
- **Alternatives:** `includeGitInstructions: false` with the project's own commit rules (proposed by
  one researcher): it switches off the verify-before-commit instruction of D-CC-05.
- **Implemented in:** The key's absence from `template/.claude/settings.json.liquid` (its comment
  says why); step 10 of `template/AGENTS.md.liquid`.
- **Enforced by:** scripts/check_project.py rejects any `settings.json` key outside the allowed set,
  `includeGitInstructions` included.
- **Revisit when:** Claude Code changes or drops its built-in commit instructions or the `verify`
  hook-in. Note the gap meanwhile: on Windows without Git Bash, Claude runs shell commands through
  the PowerShell tool, whose description has no verify line [binary], so `AGENTS.md` step 8 is the
  binding rule there; the generated README lists Git for Windows as a prerequisite.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-05: `trunk`'s experiment
  branch and step-2 rule.

## D-CC-05 Project verify skill
- **Decision:** Every project ships a model-invocable `verify` skill at the repository root, with no
  `allowed-tools`. In order it: reuses the `Verified:` line of a green run in the same session
  when nothing changed since (no edit of the agent's, and `git status --short` lists the same
  files); formats with `just fmt`,
  unless the user has uncommitted `.rs` changes, in which case it runs `just fmt-check` first and
  asks before reformatting their files (declined: `rustfmt --edition 2024` on the agent's own
  files, then the gate's other recipes one by one); runs `just verify`, with long output
  redirected once to `target/verify.log` after the first build has created target/ (a PowerShell
  5.1 log starting with a `NativeCommandError` block is not a failure); attributes failures by the
  baseline of workflow step 2, and runs the recipes after a failure that baseline recorded on
  their own, since `just verify` stops there; checks behaviour by following a recorded
  `.claude/skills/run-<name>/` skill when one exists, after asking the user, and otherwise reports
  that behaviour was not run; and reports one `Verified:` line, with tests and doctests counted
  separately, which also goes into the commit message after the body and before any trailers.
  On failure it names two false alarms before the agent investigates: a test build failing with
  "only metadata stub found" or missing crates is a `target/` race with rust-analyzer, re-run; a
  link error naming undefined `.llvm.<number>` symbols of one of the project's crates is a stale
  incremental cache, which re-running reuses, so the agent asks the user to
  `cargo clean -p <crate>`.
- **Default / option:** Not an option.
- **Why:** Since 2.1.286, when a session starts with a project skill named `verify` that Claude may
  invoke, Claude Code's commit instructions tell Claude to run it right before each commit, except
  for docs-only or tests-only changes [doc: [skills](https://code.claude.com/docs/en/skills);
  changelog]. A project skill replaces the bundled `/verify`, which checks the change against the
  running app [doc: [best practices](https://code.claude.com/docs/en/best-practices)], so the slot
  carries the static gate and leaves the behaviour check to each project. `allowed-tools` grants
  are not gated by workspace trust [doc: skills], and a skill that has them prompts unless allowed
  [binary]; `Skill(verify)` is allowed anyway, because skipping the prompt for a skill without
  `allowed-tools` is undocumented. A skill in a nested `.claude/skills/` loads only once Claude
  reads files there [doc: skills], too late for the commit instruction. `/run-skill-generator`
  records its recipe as a separate `run-<name>` skill and never edits verify/SKILL.md, and the
  bundled `/verify`, the only skill that writes verify/SKILL.md, is replaced by this one [doc:
  skills, "Run and verify your app"]. Deviations from the design: the design had a fill-in
  sentence for the behaviour check, on the premise (from the research) that
  `/run-skill-generator` writes into verify/SKILL.md; it does not, so a recorded recipe would
  have left the step saying "no recipe is recorded yet", and an owner TODO inside a skill the
  model runs before every commit invited it to edit the skill. Reusing a green run follows from
  the built-in commit instruction: under `commit_policy = ask` step 8 ran the gate, and the commit
  instruction ran it again with nothing changed. Formatting asks first because `cargo fmt --all`
  rewrites the user's uncommitted work, against AGENTS.md step 2 and the Conduct rule against
  drive-by reformatting, the reason D-CC-08 gives against a Stop `fmt` hook by default; rustfmt
  formats every out-of-line module a file declares, so formatting single files is no full escape
  [verified, rustfmt 1.10.0-stable]. A redirect fails in both shells before target/ exists and
  nothing runs [verified, Git Bash and Windows PowerShell 5.1], and PowerShell 5.1 wraps the
  stderr lines that just and cargo write in error records. The two false alarms each cost Nebula
  an investigation more than once before they became its Gotchas (2026-10-07 and 2026-10-14,
  own repositories); they are facts about cargo on Windows, not about one project, so they sit
  in the skill every project runs.
- **Alternatives:** `allowed-tools` in the frontmatter (prompts and bypasses workspace trust). A
  user-only `verify` (loses the commit instruction). Nested `verify` skills (never drive it). An
  owner-filled behaviour step (goes stale). `rustfmt --config skip_children=true` for the user's
  files (an unstable option).
- **Implemented in:** `template/.claude/skills/verify/SKILL.md.liquid`, copied verbatim for every
  option value (the `.liquid` suffix only keeps it inert in the template repository); its text is
  kind-neutral (a library has no program, so its tests are the behaviour check). Its
  description drops "test the project", so a plain request to run the tests does not pull in the
  whole gate. `Skill(verify)` and `Edit(/target/*.log)` in `template/.claude/settings.json.liquid`;
  the step-8 line of `template/CLAUDE.md.liquid`; the redirect line in Commands of
  `template/AGENTS.md.liquid`; the `/run-skill-generator` note in Getting started of
  `template/README.md.liquid` (app and bevy). The template repository has its own
  `.claude/skills/verify/SKILL.md` using the same mechanism for its maintainer gate.
- **Enforced by:** Claude Code's built-in commit instructions (Claude only).
  scripts/check_project.py: the skill is byte-identical to its source, names `verify`, has a
  description, has no `allowed-tools`, is model-invocable, runs `just fmt` and `just verify`, and
  every recipe it names exists.
- **Revisit when:** Claude Code changes the conditions for the `verify` hook-in, or changes where
  `/run-skill-generator` records recipes.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: reuse of a green run, formatting that asks before touching the user's files, the
  redirect caveats, a behaviour check that follows recorded run skills, and separate test counts;
  revised 2026-11-02 (v0.2.0): the plan's last step, and the two false alarms.

## D-CC-06 User-only feature skill
- **Decision:** Every project ships a `feature` skill with `disable-model-invocation: true`. It asks
  for the goal if none was given, reads `docs/dev/workflow.md`, states the tier, offers options and
  an ADR for T3, writes the dated plan file and stops for approval (unless plan mode already
  approved it); then it prepares the branch and records the Base commit as step 4 says, runs
  steps 5-8 and 10 for each plan step, step 9 once before the last plan step's commit, then step
  11, updating the plan's Progress section after each plan step.
- **Default / option:** Not an option.
- **Why:** A user-only skill costs no context until the user types `/feature` [doc:
  [skills](https://code.claude.com/docs/en/skills)]; a prompt typed again and again to start a task
  is what a user-invocable skill is for [doc: [features overview](https://code.claude.com/docs/en/features-overview)].
  The procedure stays in workflow.md, its one source. The name `plan` would collide with the
  built-in `/plan`.
- **Alternatives:** The full procedure inside the skill (duplicates workflow.md). A model-invocable
  workflow skill (D-CC-07).
- **Implemented in:** `template/.claude/skills/feature/SKILL.md.liquid`, copied verbatim and neutral
  about the branch model; the T2/T3 line of `template/CLAUDE.md.liquid`.
- **Enforced by:** scripts/check_project.py: the skill is byte-identical to its source, is not
  model-invocable and has no `allowed-tools`.
- **Revisit when:** The adherence log shows T2 work starting without a plan even when `/feature` is
  used.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the per-plan-step loop, the Base commit and plan-mode approval (D-WF-03).

## D-CC-07 No workflow skill or prompt reminder hook
- **Decision:** Projects ship no model-invocable workflow skill and no UserPromptSubmit hook that
  reminds the agent of the tiers on every prompt. The always-loaded tier table in `AGENTS.md`
  carries the workflow. The reminder hook is a documented fallback for when tiering is observed to
  be skipped.
- **Default / option:** Not an option.
- **Why:** Anthropic places "always do X" rules in `CLAUDE.md` [doc:
  [features overview](https://code.claude.com/docs/en/features-overview)], and the hooks docs say
  "For instructions that never change, prefer CLAUDE.md" [doc: [hooks](https://code.claude.com/docs/en/hooks)].
  Loading by description match is the weakest channel: a skill went unused in 56% of cases in
  [Vercel's evaluations](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals)
  [single vendor]. A reminder hook costs a process start and tokens on every prompt [judgement].
- **Alternatives:** A `prompt_reminder` option (one more option for a problem nobody has observed).
  A model-invocable `workflow` skill (duplicates the table and may not load).
- **Implemented in:** The tier table and steps in `template/AGENTS.md.liquid`; docs/maintaining.md,
  "Adherence protocol", says to turn the reminder on through a new decision record if tiering is
  still skipped after a rerun.
- **Enforced by:** scripts/check_project.py: settings hold no hook except the one Stop handler of
  D-CC-08, and the provenance check fails on any skill the template does not contain.
- **Revisit when:** The adherence log (docs/adherence-log.md) shows tiering skipped.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CC-08 Stop hook option
- **Decision:** Projects have no hooks by default. The advanced option `stop_hook` adds exactly one
  Stop handler: `fmt` runs `cargo fmt --all` in exec form (no shell, so it works without Git Bash);
  `check` runs `.claude/hooks/stop-check.sh` in shell form, which formats, then runs `cargo check
  --workspace --all-targets` and blocks the end of the turn once, with exit 2, when it fails; its
  message tells the agent to fix errors in its own changes and to name, not fix, errors in changes
  that are not its own. The script runs only while `.rs` or `Cargo.toml` files differ from git
  (untracked, unignored files count, so a new module triggers it), the user's uncommitted edits
  included. It works from the root of the cargo workspace that contains Claude's current directory
  (falling back to `CLAUDE_PROJECT_DIR`), so a project inside another repository and a worktree
  session are both checked correctly; it lets the turn end when `stop_hook_active` is set, exits 0
  outside a git repository, and exits 1 (a notice, not a block) when cargo is missing. No per-edit
  formatting hook.
- **Default / option:** `stop_hook` = `off` (preset for every kind) | `fmt` | `check`, behind
  `customize` with `preset` as the first choice.
- **Why:** All matching hooks run in parallel [doc: [hooks](https://code.claude.com/docs/en/hooks)],
  so two Stop handlers would race on the same files; formatting therefore lives inside the check
  script. Only exit 2 blocks, and a script that cannot start fails without blocking [doc: hooks].
  Claude Code overrides a Stop hook that blocks eight times in a row, and a hook should exit early
  when `stop_hook_active` is true [doc: [hooks guide](https://code.claude.com/docs/en/hooks-guide)].
  Shell form runs in Git Bash on Windows [doc: hooks], whereas exec form would look `bash` up on
  the Windows PATH, which can be the WSL launcher [verified]. A per-edit formatter rewrites files
  between Claude's edits; formatting in the middle of a change is what caused the stale
  `old_string` failures the developer hit [own repos]. A Stop `fmt` duplicates `verify` and CI
  and reformats the user's hand edits every turn; a Stop `check` blocks the deliberate red step of
  test-first work and costs minutes per turn on a Bevy-scale crate [judgement]. The Stop input
  carries no list of the files a turn changed [doc: hooks], so the trigger is the working tree:
  the user's uncommitted Rust edits are formatted and checked too, which is accepted because the
  option is opt-in and off by default. The script locates the workspace with
  `cargo locate-project --workspace` because cargo-generate 0.23.7 creates no repository for a
  project generated inside another one, so the git toplevel is the outer repository, and
  because `CLAUDE_PROJECT_DIR` stays at the main checkout in a worktree session while hooks run in
  Claude's current directory [doc: hooks]; both earlier forms failed in a test (a bogus
  "could not find Cargo.toml" block, and a silent pass on a worktree compile error) [verified].
  Deviation from the design: the design worked from the git toplevel and described the block as
  lasting while the check fails.
- **Alternatives:** A Stop `fmt` hook on by default. A per-edit (PostToolUse) rustfmt hook. Separate
  `format_hook` and `stop_gate` options, merged here into one option with three values. A
  turn-start snapshot to check only the turn's own changes (needs a UserPromptSubmit hook, which
  D-CC-07 rules out).
- **Implemented in:** `template/cargo-generate.toml` (the `stop_hook` placeholder);
  `template/pre.rhai` (preset `off`); `template/post.rhai` (deletes the script unless `check`);
  `template/.claude/settings.json.liquid` (the `hooks` key, omitted when `off`);
  `template/.claude/hooks/stop-check.sh`; `template/CLAUDE.md.liquid` (one line per hook value,
  telling the agent under `check` to stub missing items with `todo!()` so a red test compiles).
- **Enforced by:** scripts/check_project.py: no `hooks` key when `off`, otherwise exactly one Stop
  handler of the exact shape, the script present only with `check`, and the `CLAUDE.md` hook line
  present only when a hook is on. In the full tier test-matrix.sh runs the handler exactly as
  settings.json states it: `fmt` must format; `check` must exit 0 on a clean tree, 2 on a compile
  error and 0 with `stop_hook_active`; inside a parent repository it must exit 0 on a valid edit
  and 2 with the compiler's E0308 on a compile error; in a worktree whose main checkout is clean
  it must exit 2 on a compile error.
- **Revisit when:** Claude Code runs matching hooks in sequence, passes the changed files to Stop
  hooks, or a second hook option is added (switch the `hooks` key to the leading-separator pattern
  of D-CG-12).
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the script works from the cargo workspace, blocks once, and tells the agent what to do
  with errors that are not its own.

## D-CC-09 Default gate set
- **Decision:** The default gates are: the `[lints.rust]` table on every build; the
  `[lints.clippy]` table and clippy.toml at `just lint`; rustfmt.toml at `just fmt` and
  `just fmt-check`; the rust-analyzer LSP plugin after every edit; the `verify` skill before each
  commit that is not docs- or tests-only, and on request;
  CI running `just verify` on every push (unless `ci = none`). Opt-in additions: a git pre-commit
  hook running `cargo fmt --all --check`, enabled by `just install-hooks` (D-TL-30), and
  `stop_hook` (D-CC-08).
- **Default / option:** Not an option beyond `stop_hook` and `ci` (D-TL-24).
- **Why:** CI is the only gate that people and every agent share and cannot skip [judgement]. The
  `verify` skill puts the same check at the commit boundary at no per-turn cost [doc:
  [skills](https://code.claude.com/docs/en/skills)], and the LSP plugin reports errors after each
  edit [doc: [code intelligence](https://code.claude.com/docs/en/plugins/code-intelligence)].
  Anthropic's best practices open with giving Claude a check it can run [doc:
  [best practices](https://code.claude.com/docs/en/best-practices)]. Per-turn hooks have the costs
  given in D-CC-08.
- **Alternatives:** An opt-in pre-commit hook running clippy as well (slow hooks get bypassed).
  A Stop gate on by default.
- **Implemented in:** `template/.github/workflows/ci.yml.liquid` (`just verify`);
  `template/justfile.liquid` (`verify`, `install-hooks`); `template/.githooks/pre-commit`; the
  `enabledPlugins` entry in `template/.claude/settings.json.liquid`; the `verify` skill.
- **Enforced by:** CI itself. scripts/check_project.py checks that ci.yml runs only recipes that
  exist; test-matrix.sh checks in the full tier that the pre-commit hook accepts a formatted tree
  and rejects unformatted code.
- **Revisit when:** A gate is observed to be skipped or bypassed, or Claude Code adds a cheaper
  per-edit check.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CC-10 Plans written by the workflow, not plan mode
- **Decision:** `plansDirectory` stays unset. Step 3 of the workflow writes the approved plan to
  `docs/plans/YYYY-MM-DD-<slug>.md` itself; finished or abandoned plans move to `docs/plans/done/`.
  Plan mode remains a tool for exploring; a T2 plan presented in plan mode in the workflow.md §3
  format and approved on leaving it is saved unchanged to that file with `Status: approved` and
  counts as step 3's approval.
- **Default / option:** Not an option.
- **Why:** `plansDirectory` only chooses where plan mode writes its files [doc:
  [settings reference](https://code.claude.com/docs/en/settings-reference)]. Since 2.1.111 those
  files are named after the prompt plus random words, such as `fix-auth-race-snug-otter.md`
  [changelog]; one appears per plan-mode use, with a `.workshop.md` companion [binary]. They
  cannot follow the dated naming or move to `done/` while Claude Code tracks them. Plan mode does
  not edit the project's files until its plan is approved [doc: permission modes], so without the
  saving rule a plan approved there was approved a second time once step 3 wrote the file.
- **Alternatives:** A `plans_in_repo` or `plans_dir` option that sets `plansDirectory` (proposed by
  two researchers).
- **Implemented in:** Step 3 of `template/AGENTS.md.liquid`; section 3 of
  `template/docs/dev/workflow.md.liquid`; the plan-mode line of `template/CLAUDE.md.liquid`; the
  `feature` skill.
- **Enforced by:** scripts/check_project.py rejects a `plansDirectory` key (allowed-key set). Where
  plans are written is instruction only.
- **Revisit when:** Plan mode can write to a chosen file name.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: a plan approved in plan mode counts as approved.

## D-CC-11 No custom subagents
- **Decision:** Projects ship no `.claude/agents/`. The step-9 review is a fresh general-purpose
  subagent given the plan path, the plan's Base commit, `git diff <base>` and the untracked new
  files, and asked for every finding with a severity. The bundled `code-review` skill is at most
  an extra correctness pass, with the target `<base>...HEAD`. A reviewer agent and a test-runner
  agent are optional extras.
- **Default / option:** Not an option.
- **Why:** A review against a plan needs only a prompt naming the plan [doc:
  [best practices](https://code.claude.com/docs/en/best-practices), "Add an adversarial review
  step"], which a general-purpose subagent takes. Locally, `/code-review` reviews a branch's
  commits ahead of its upstream plus uncommitted changes, takes as target only a path, a PR, a
  branch or a ref range, and reports correctness bugs and cleanups; without `ultra` it takes no
  note [doc: [code review](https://code.claude.com/docs/en/code-review)]. On a standing `dev`
  branch or an unpushed trunk its default diff includes earlier units, and it cannot see the plan.
  Whether Claude starts `/code-review` on its own has changed between versions (2.1.215 stopped
  it; 2.1.246 lets it start the skill on more providers) [changelog], so `CLAUDE.md` names the
  route explicitly. Shipping less is the default [judgement]. Deviation from the design: the
  design made `code-review` "on the branch diff" the first route and the subagent the fallback.
- **Alternatives:** A project `rust-reviewer` agent in the style of anthropics/buffa's reviewer
  agents. A `test-runner` agent that returns only failures, useful when Bevy output is long.
  `/code-review` as the reviewer (the design's first route: wrong diff, no plan).
- **Implemented in:** The review line of `template/CLAUDE.md.liquid`; step 9 of
  `template/AGENTS.md.liquid` and of `template/docs/dev/workflow.md.liquid` (inputs and
  severities; fix Critical and Important findings); the Base field of the plan template
  (workflow.md §3).
- **Enforced by:** Instruction only. The provenance check in scripts/check_project.py fails on any
  generated file the template does not contain, so no agent file appears by accident.
- **Revisit when:** The adherence protocol shows step 9 skipped, or the bundled review changes, for
  example so that it can take a plan.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the subagent is the reviewer and `code-review` an optional extra pass.

## D-CC-12 Worktrees branch from local HEAD
- **Decision:** Every project sets `worktree.baseRef` to `"head"`, so worktree sessions and
  worktree subagents start from local `HEAD`. Feature branches also start from the current branch
  unless the user names another base (workflow.md section 1).
- **Default / option:** Not an option.
- **Why:** By default (`"fresh"`) new worktrees branch from the remote's default branch; `"head"`
  carries unpushed commits and feature-branch state [doc: [worktrees](https://code.claude.com/docs/en/worktrees)].
  The setting arrived in 2.1.133 with that default [changelog]. The developer rarely pushes, so the
  remote lags: in bevy_galaxy the default branch is dozens of commits behind the working branch
  [own repos].
- **Alternatives:** Setting it only for non-trunk branch models (an option dependency for no gain).
  Keeping the default (worktree sessions would start from stale code).
- **Implemented in:** `template/.claude/settings.json.liquid` (`worktree`);
  `template/docs/dev/workflow.md.liquid` section 1 (branch base). The template repository's own
  `.claude/settings.json` sets the same.
- **Enforced by:** scripts/check_project.py requires `worktree` to equal `{"baseRef": "head"}`;
  scripts/check_schema.py validates the value.
- **Revisit when:** `worktree.baseRef` accepts a branch name, or the developer's branch habits
  change.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-CC-13 Gitignore personal Claude Code files
- **Decision:** The generated `.gitignore` ignores only the personal, machine-local Claude Code
  files: `**/.claude/settings.local.json`, `CLAUDE.local.md`, `.claude/worktrees/`,
  `.claude/agent-memory-local/`, `.claude/scheduled_tasks.json` and `.claude/scheduled_tasks.lock`.
  `.claude/settings.json`, the skills and the hook script are committed.
- **Default / option:** Not an option.
- **Why:** The memory docs say to add `CLAUDE.local.md` to `.gitignore` [doc:
  [memory](https://code.claude.com/docs/en/memory)], and the worktree docs say the same of
  `.claude/worktrees/` [doc: [worktrees](https://code.claude.com/docs/en/worktrees)].
  `settings.local.json` holds each person's "don't ask again" approvals [doc:
  [permissions](https://code.claude.com/docs/en/permissions)]. `.claude/scheduled_tasks.json` holds
  the scheduled tasks kept across sessions when feature-flag fetching is off, and they run only in
  the folder that created them [doc:
  [scheduled tasks](https://code.claude.com/docs/en/scheduled-tasks), Limitations]; its `.lock`
  companion appeared in bevy_galaxy's `.claude/` [own repos]. Ignoring all of `.claude/`, as one
  of the developer's repositories does, would hide the shared settings and skills [own repos].
- **Alternatives:** Ignoring the whole `.claude/` directory. Ignoring nothing.
- **Implemented in:** `template/.gitignore`. The template repository's root `.gitignore` ignores the
  same files, anchored at the root.
- **Enforced by:** scripts/check_project.py (`configs` section) requires the six lines in every
  generated `.gitignore`.
- **Revisit when:** Claude Code adds or moves personal files.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-05: the scheduled-task
  files.
