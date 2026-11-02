# Agent instruction file decisions (AG)

This area covers the instruction files that a generated project gives coding agents:
`AGENTS.md`, `CLAUDE.md`, and the two detail documents `docs/dev/workflow.md` and
`docs/dev/rust-conventions.md`, plus the personal Claude Code setup the template repository
proposes but does not ship. The workflow those files encode (tiers, steps, conduct) is recorded in
[workflow.md](workflow.md); the `.claude/` configuration (settings, skills, hooks) in
[claude-config.md](claude-config.md). Paths are repository paths: `template/X.liquid` becomes `X`
in a generated project. Evidence marks: **[doc]** primary documentation, linked; **[binary]** read
by the researchers in the Claude Code 2.1.286 bundle, not documented; **[verified]** checked on the
maintainer's machine; **[own repos]** observed in the developer's own repositories; **[preprint]**
an arXiv paper, not peer reviewed; **[single vendor]** one vendor's evaluation of its own scenario;
**[judgement]** a design call without outside evidence.

## D-AG-01 AGENTS.md is canonical and CLAUDE.md imports it
- **Decision:** Every generated project has one tool-neutral instruction file, `AGENTS.md`, and a
  `CLAUDE.md` whose first line is `@AGENTS.md`, followed by a short `## Claude Code` section that
  holds only Claude-specific mechanics. There is no symlink and no generated copy.
- **Default / option:** Not an option; every project gets this shape.
- **Why:** Claude Code reads `AGENTS.md` by itself only from v2.1.277, and by default only when no
  `CLAUDE.md` or `CLAUDE.local.md` exists in the working directory or above, so one personal
  `CLAUDE.local.md` silently stops it; a `CLAUDE.md` that imports `AGENTS.md` works in every
  version and never reads it twice [doc: [memory](https://code.claude.com/docs/en/memory),
  "AGENTS.md"]. Other agents read `AGENTS.md`, not `CLAUDE.md` ([agents.md](https://agents.md/));
  the developer uses Codex as well as Claude [own repos]. [astral-sh/ruff](https://github.com/astral-sh/ruff/blob/main/CLAUDE.md)
  and [rust-lang/rust](https://github.com/rust-lang/rust/blob/main/CLAUDE.md) use the same
  shape: their `CLAUDE.md` is exactly `@AGENTS.md` [verified 2026-10-03].
- **Alternatives:** A `CLAUDE.md` symlink to `AGENTS.md`: the memory docs recommend the import on
  Windows, where symlinks need admin rights or Developer Mode and git checks them out as one-line
  text files unless `core.symlinks` is on (it is off on the developer's machine [verified]).
  `AGENTS.md` alone: depends on the Claude Code version and breaks with `CLAUDE.local.md`.
  `CLAUDE.md` alone: other agents never see it. A generated copy plus a sync check (gfx-rs/wgpu's
  approach): needs sync tooling. An `agent_files` option offering these shapes: withdrawn, because
  one shape keeps the test matrix small.
- **Implemented in:** `template/AGENTS.md.liquid`; `template/CLAUDE.md.liquid` (the import, then
  eight or nine bullets under `## Claude Code`). The template repository uses the same shape for
  its maintainers: `AGENTS.md` and `CLAUDE.md` at the root.
- **Enforced by:** scripts/check_project.py (`agents` section) fails any matrix row whose
  `CLAUDE.md` does not start with the `@AGENTS.md` line.
- **Revisit when:** Claude Code reads `AGENTS.md` regardless of `CLAUDE.md` files by default, or the
  AGENTS.md convention gains an import mechanism.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-AG-02 Size budget for the instruction files
- **Decision:** A rendered `AGENTS.md` has at most 150 lines and about 4k tokens in every option
  combination. The `CLAUDE.md` section after the import has at most 20 lines. Detail goes to the
  two documents of D-AG-06.
- **Default / option:** Not an option.
- **Why:** Anthropic targets under 200 lines per `CLAUDE.md`, because longer files use more context
  and reduce adherence; imports do not reduce the cost [doc: [memory](https://code.claude.com/docs/en/memory)].
  Adherence falls as the number of instructions grows, and earlier instructions are followed
  better ([IFScale, arXiv 2507.11538](https://arxiv.org/abs/2507.11538) [preprint], a synthetic
  task). Context files raised agents' inference cost by over 20% on average without generally
  raising success rates ([Gloaguen et al., arXiv 2602.11988](https://arxiv.org/abs/2602.11988)
  [preprint, 2026]). The lines here are long (about 90 characters), so a token budget matters as
  much as a line count; the budget leaves room for Gotchas [judgement]. The first budget was 120:
  Nebula's AGENTS.md reached 170 lines in its fourth week, 33 of them its Crates and Gotchas,
  and every rule it added came from a mistake made twice or an audit finding; v0.2.0 carries
  those rules back (D-TL-37, D-MO-14, D-WF-18), about 24 lines on the longest variant. 150
  still reads in one pass, at about 4k tokens, and the alternative was cutting rules that each
  had earned their line [judgement, 2026-11-02].
- **Alternatives:** A 200-line ceiling alone, which ignores the token cost of long lines. No
  budget: instruction files sprawl, and one of the developer's repositories has an `AGENTS.md` of
  several hundred lines [own repos]. Keeping 120 by moving the Crates section to an imported
  file: two files to keep in step, and agents other than Claude Code don't follow imports.
- **Implemented in:** The maintainer comment at the top of `template/AGENTS.md.liquid` states the
  budget, and the Gotchas comment says to prune near 150 lines; the comment in
  `template/CLAUDE.md.liquid` states the 20-line limit. Measured at build time for v0.1.0: 96 to
  111 lines across every combination of the options that change `AGENTS.md`, and 98 lines for
  the default project, about 2.5k tokens once Claude Code strips the comments (about 2.1k before
  the pre-release review added first-commit, branch, baseline and run rules inside existing
  lines); for v0.2.0, 101 lines (lib, single) to 120 (bevy, workspace, trunk, per-feature, CI,
  `unsafe_policy = deny`), 103 for the default project at about 4.3k tokens (17.1k characters
  with comments, 20.4k for the longest). The `CLAUDE.md` section has at most fifteen non-blank
  lines. Token figures are character-based estimates, not tokenizer counts.
- **Enforced by:** scripts/check_project.py (`agents` section) on every matrix row, in `just matrix`
  and template CI: `AGENTS.md` over 150 lines or a `CLAUDE.md` section over 20 non-blank lines
  fails. The token budget is not checked mechanically.
- **Revisit when:** Anthropic's length guidance changes, or Gotchas bring `AGENTS.md` near 150 lines
  (prune before raising the limit).
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-11-02 (v0.2.0): the budget is
  150 lines.

## D-AG-03 Only non-derivable actionable lines
- **Decision:** The agent files hold only lines an agent could not derive from the code and that
  change what it does: exact commands, tier rules, conduct tied to known failure modes, Rust
  judgement calls, boundaries, pointers and gotchas. They contain no persona, directory tree,
  dependency list, lint rules restated in prose, "write clean code" or "double-check your work",
  and no ALL-CAPS emphasis. A reason is given inline only where it changes behaviour.
- **Default / option:** Not an option.
- **Why:** Anthropic's include and exclude lists put commands Claude cannot guess, non-default style
  rules and gotchas in, and leave out what Claude can work out from the code and self-evident
  advice [doc: [best practices](https://code.claude.com/docs/en/best-practices)]. Repository
  overviews did not help agents, while instructions in context files were followed
  ([arXiv 2602.11988](https://arxiv.org/abs/2602.11988) [preprint]). Explicit "verify" or
  "double-check" instructions make Opus 5 over-verify [doc: [prompting Claude Opus 5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5)],
  and aggressive wording such as "CRITICAL: You MUST" makes recent models overtrigger [doc:
  [prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)].
  Zed's rules file states the same aim: rules are "traps to avoid, not maps to follow"
  ([zed .rules](https://github.com/zed-industries/zed/blob/main/.rules)).
- **Alternatives:** An architecture overview in the instruction file (evidence against it; see
  D-AG-07). An absolutist tone of "iron laws" (obra/superpowers), which overtriggers on current
  models. Lint rules restated in prose (the lint tables are the rule, D-TL-05).
- **Implemented in:** `template/AGENTS.md.liquid`: Commands, How every task runs, Done means,
  Conduct, Rust, Bevy (kind = bevy), Boundaries, Where to look, Crates (workspace), Known-broken
  and Gotchas, following section 5.1 of the design plus one line it did not list, "`main.rs` stays
  thin" for app and bevy (D-MO-09), because it prevents a common agent mistake. Its maintainer
  comment says to prefer a lint, test, permission rule or `just` recipe over prose.
  `template/docs/dev/rust-conventions.md` states that it does not restate the mechanical rules.
- **Enforced by:** Instruction only (the maintainer comment and review). scripts/check_project.py
  checks the sections and option-dependent lines, not the quality of the content.
- **Revisit when:** After each model upgrade (prune, for example with `/doctor prompt-audit`), or
  when the adherence protocol (D-WF-16) shows a missing rule.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-AG-04 Rules grow from observed failures
- **Decision:** A new rule enters `AGENTS.md` only after an observed failure: when a mistake recurs
  or something behaves surprisingly, the agent proposes a one-line Gotcha and the user decides.
  Feature sets or targets that `just verify` does not build are listed under Known-broken with the
  trigger for gating them again. Rules are pruned after model upgrades.
- **Default / option:** Not an option.
- **Why:** Every rule added to the developer's rover `CLAUDE.md` after its first day came from a
  breakage or a pruning; none was speculative [own repos]. Anthropic's trigger for a new
  `CLAUDE.md` line is Claude getting something wrong twice [doc: [features overview](https://code.claude.com/docs/en/features-overview)].
  In a study of rule files and a developer survey, most surveyed developers said they change rules
  mainly to correct AI errors, and measured compliance rose from about 49% to about 72% after rule
  updates ([Cai et al., arXiv 2606.12231](https://arxiv.org/abs/2606.12231) [preprint, 2026]);
  guidance refined against observed failures beat static guidance
  ([Shepard and Albrecht, arXiv 2606.20512](https://arxiv.org/abs/2606.20512) [preprint, 2026]).
- **Alternatives:** Pre-filling speculative rules, which cost tokens every turn with no evidence
  that they help. Agents adding rules on their own, which leaves the user no say.
- **Implemented in:** `template/AGENTS.md.liquid`: the last Conduct line, and the
  `## Known-broken (not gated)` and `## Gotchas` sections, which start with "None yet." so that an
  agent sees an explicit empty state once the comments are stripped; the maintainer comment's
  criterion ("got something wrong twice or a review caught it"). `template/CLAUDE.md.liquid`
  (propose rules as Gotchas, not auto memory). `template/docs/dev/workflow.md.liquid` step 11 and
  section 9 (prune after each model upgrade). docs/maintaining.md, "Adherence protocol": a
  repeated failure leads to a one-line rule or a mechanical check.
- **Enforced by:** Instruction only. scripts/check_project.py requires both sections in every
  generated `AGENTS.md`.
- **Revisit when:** The adherence log shows agents never proposing Gotchas, or proposing them for
  one-off slips.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-AG-05 Maintainer notes in HTML comments
- **Decision:** Notes for maintainers (the budget, the criteria for adding a rule, decision IDs) go
  in block-level HTML comments, each standing on its own lines and kept short. Section comments
  spell IDs out one by one, so a search for an ID finds every point of use.
- **Default / option:** Not an option.
- **Why:** Claude Code strips block-level HTML comments from `CLAUDE.md` files before injecting
  them, so the notes cost no tokens; comments inline in a paragraph or inside code blocks stay [doc:
  [memory](https://code.claude.com/docs/en/memory); changelog 2.1.72 in [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)].
  An imported `AGENTS.md` goes through the same loader, so its comments are stripped too [binary].
  Other agents read the comments as text, hence short.
- **Alternatives:** Maintainer notes as prose, which costs tokens on every turn. Notes only in the
  template's decision log, which a maintainer of a generated project does not see at the point of
  use.
- **Implemented in:** `template/AGENTS.md.liquid` (a header comment and one per section),
  `template/CLAUDE.md.liquid`, `template/docs/dev/workflow.md.liquid`,
  `template/docs/dev/rust-conventions.md`.
- **Enforced by:** scripts/check_project.py on every matrix row: an HTML comment that shares a line
  with text fails, as does a decision ID or a bare `@word` (which Claude Code would treat as an
  import) outside a comment. scripts/check_decisions.py fails an ID outside an HTML comment in
  these files in the template itself (D-DL-03).
- **Revisit when:** Claude Code stops stripping comments from imported files, or the other agents
  in use start stripping them as well.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-AG-06 Two pointer docs with read triggers
- **Decision:** Detail lives in two documents that `AGENTS.md` names with an explicit trigger:
  `docs/dev/workflow.md` ("Read it before any T2/T3 task") and `docs/dev/rust-conventions.md`
  ("Read it before adding a module folder, crate or dependency"). The template ships no
  `.claude/rules/` directory.
- **Default / option:** Not an option.
- **Why:** Text that is always loaded is the dependable channel; in Vercel's evaluations an index in
  `AGENTS.md` beat a skill that the agent had to decide to load, which went unused in 56% of cases
  ([Vercel](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals) [single
  vendor: Next.js API knowledge, not process], used only as directional support). Path-scoped
  rules are Claude-only and load only when Claude reads or edits a matching file [doc:
  [memory](https://code.claude.com/docs/en/memory)], so a rule for `Cargo.toml` never loads when
  an agent runs `cargo add` in a shell.
- **Alternatives:** Five or more pointer documents (more routing decisions for the agent).
  `.claude/rules/rust.md` (Claude-only and blind to shell commands). Everything inline in
  `AGENTS.md` (breaks D-AG-02).
- **Implemented in:** `template/AGENTS.md.liquid` (`## Where to look`, and the Modules line in
  `## Rust`); `template/docs/dev/workflow.md.liquid` (rendered for `branch_model`, `commit_style`
  and `ci`); `template/docs/dev/rust-conventions.md` (copied verbatim, so nothing in it depends on
  an option); the `feature` skill reads workflow.md first (D-CC-06).
- **Enforced by:** Instruction only. The adherence protocol in docs/maintaining.md checks by hand
  that a T2 task reads workflow.md.
- **Revisit when:** Path-scoped rules also trigger on shell commands, or the adherence log shows the
  triggers being ignored.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-AG-07 Crates section for workspaces
- **Decision:** With `layout = workspace`, `AGENTS.md` gains `## Crates`: one line per crate giving
  its job and its invariants (for example "no I/O"). There is no directory tree and no
  `ARCHITECTURE.md` at generation.
- **Default / option:** Follows `layout` (D-MO-06); no option of its own.
- **Why:** Invariants cannot be derived from the code, and they are often the absence of something
  ([matklad, ARCHITECTURE.md](https://matklad.github.io/2021/02/06/ARCHITECTURE.md.html)); a tree
  can be derived, and `/doctor` proposes cutting derivable content from instruction files [doc:
  [best practices](https://code.claude.com/docs/en/best-practices)]. Overviews did not help agents
  ([arXiv 2602.11988](https://arxiv.org/abs/2602.11988) [preprint]). matklad recommends a separate
  `ARCHITECTURE.md` for projects of roughly 10k to 200k lines, which a new project is not.
- **Alternatives:** Architecture content inside the instruction file (evidence against it). An
  `ARCHITECTURE.md` at generation (nothing to describe yet; add it once there are several crates).
- **Implemented in:** `template/AGENTS.md.liquid` (`## Crates`, workspace only, with a
  `TODO(owner)` line for the first crate); `template/docs/dev/rust-conventions.md` (a boundary the
  compiler enforces is "written as an invariant in AGENTS.md", and the single-to-workspace move
  adds the Crates lines).
- **Enforced by:** scripts/check_project.py: `## Crates` is present exactly when the layout is
  `workspace`. Its content is instruction only.
- **Revisit when:** A workspace grows to several crates: then add an `ARCHITECTURE.md` and point to
  it.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-AG-08 Durable rules live in the repository
- **Decision:** Workflow rules, plans and durable decisions are committed to the repository
  (`AGENTS.md`, `docs/dev/`, `docs/plans/`, `docs/decisions/`). An agent's personal auto memory
  holds only machine-local notes; project rules are proposed as `AGENTS.md` Gotchas.
- **Default / option:** Not an option.
- **Why:** Auto memory is machine-local and not shared across machines [doc:
  [memory](https://code.claude.com/docs/en/memory)]. In the developer's two most active Claude
  projects, every rule lived only in auto memory and the plans in `~/.claude/plans`, two memory
  notes contradicted each other, and a memory rule asking for a verification line in commits was
  followed in none of 30 sampled commits [own repos].
- **Alternatives:** Leaving rules in auto memory. Keeping plans where plan mode writes them
  (D-CC-10).
- **Implemented in:** `template/AGENTS.md.liquid` (last line of `## Where to look`);
  `template/CLAUDE.md.liquid` (last line); `template/docs/dev/workflow.md.liquid` sections 3 and 9
  (plan files in `docs/plans/`; multi-session work lives in the plan and in commits).
- **Enforced by:** Instruction only.
- **Revisit when:** Claude Code can keep auto memory in the repository and share it.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-AG-09 Personal setup stays out of the payload
- **Decision:** Preferences that hold in every project (research and a plan before design work,
  evidence first, never push or merge unasked, editing discipline) belong in a user-level
  `~/.claude/CLAUDE.md` of principles, not in generated projects. Machine facts, framework habits
  and anything that varies per project, such as commit cadence or branch model, never go in the
  user file: they belong in the repository they concern. The template repository carries the text;
  nothing installs it.
- **Default / option:** Not an option.
- **Why:** The user file loads in every project, Java and Godot ones included, so it can hold
  nothing Rust-specific; and when a user rule and a project rule conflict, "Claude may follow
  either one" [doc: [memory](https://code.claude.com/docs/en/memory)], so per-project choices must
  live only in the project.
- **Alternatives:** Copying personal rules into every generated `AGENTS.md` (duplicated, goes
  stale, makes the template personal). Commit cadence in the user file (conflicts with
  `commit_policy`, D-WF-10). A first draft of 27 lines plus a path-scoped `~/.claude/rules/rust.md`
  that packed machine facts (shared GPU, line endings) and framework habits (Bevy launches,
  rendering checks) into the user file; the developer rejected it as project detail in a global
  file, and generated projects already carry the Rust rules in `AGENTS.md`.
- **Implemented in:** docs/personal-setup.md in the template repository (never shipped): the
  nine-line user file as installed, with what was left out and why; the template repository's
  `AGENTS.md` points to it.
- **Enforced by:** Nothing; installing the file is the developer's decision.
- **Revisit when:** The developer edits the installed file, or a rule turns out to be project-specific.
- **Status:** revised 2026-10-03, template v0.1.0: the principled version replaced the draft and the developer installed it.

## D-AG-10 Agent files speak of the user
- **Decision:** Generated agent files and skills refer to "the user", never "me" or "I".
- **Default / option:** Not an option.
- **Why:** The template should work for any owner and stay shareable; a personal voice belongs in
  the user-level file of D-AG-09 [judgement].
- **Alternatives:** Instructions written in the developer's first person.
- **Implemented in:** `template/AGENTS.md.liquid`, `template/CLAUDE.md.liquid`,
  `template/docs/dev/workflow.md.liquid`, `template/.claude/skills/verify/SKILL.md.liquid`,
  `template/.claude/skills/feature/SKILL.md.liquid`.
- **Enforced by:** Instruction only (review); no check.
- **Revisit when:** The template is shared with other people, to confirm the wording still fits.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-AG-11 No AI contribution policy by default
- **Decision:** Generated projects ship no AI-contribution policy: no `AI_POLICY.md` and no rules
  for outside contributors who use agents.
- **Default / option:** Not an option; a project that goes public adds one by hand.
- **Why:** Such policies govern outside contributions to public, multi-contributor projects, as in
  [ripgrep's AI_POLICY.md](https://github.com/BurntSushi/ripgrep/blob/master/AI_POLICY.md) and
  [wasmtime's AGENTS.md](https://github.com/bytecodealliance/wasmtime/blob/main/AGENTS.md);
  projects generated from this template start personal or private [judgement].
- **Alternatives:** Shipping an `AI_POLICY.md` in every project (noise for a one-person project).
- **Implemented in:** No file: the template contains no policy.
- **Enforced by:** Nothing to enforce. scripts/check_project.py's provenance check fails on any
  generated file the template does not contain, so none appears by accident.
- **Revisit when:** A generated project starts taking outside contributions.
- **Status:** accepted, template v0.1.0, 2026-10-03.
