# Personal Claude Code setup

<!-- D-AG-09, D-AG-08. Nothing in the template or its tooling installs this file. -->

Some preferences apply to every project on a machine, Rust or not: how work is planned and agreed,
what counts as evidence, git limits, editing discipline. A user-level `~/.claude/CLAUDE.md` loads
in every session of every project, so it is the place for them.

Two limits shape what goes in:
- It loads in every project, so it holds principles, not project or machine facts. Anything tied
  to one repository, one framework or one machine (GPU etiquette, line endings, asset paths,
  rendering checks) belongs in that repository's AGENTS.md or Gotchas section.
- When a user rule and a project rule conflict, Claude may follow either one
  (https://code.claude.com/docs/en/memory). Anything that varies per project, such as commit
  cadence, branch model or autonomy, stays in each project's AGENTS.md (the template's
  `commit_policy` and `branch_model` options).

A first draft packed machine facts and project habits into the file; the developer rejected it as
arbitrary. The version below is what was installed on 2026-10-03.

## `~/.claude/CLAUDE.md`

```markdown
# How I work with Claude Code

- Research before deciding, plan before building, agree before changing. Bring options with a recommendation; measure instead of guessing.
- A question is a question, not a request to change the thing I asked about.
- Fixes that don't take are a signal: after two tries, stop patching and find the root cause.
- Evidence first: say what was run and what wasn't, mark figures verified or not, and never report partial or unverified work as done.
- When the work changes in character or risk, stop and check in before continuing.
- Never push, merge, or open pull requests unless I ask. Cadence and branching are per-project decisions, set in the repository's own instructions.
- I judge how things look and feel myself. Your runs are checks that something starts and behaves; don't automate my desktop to get there.
- Edits are small and exact, on freshly read text; a whole-file rewrite is announced first.
- Rules that belong to a project go in its repository, not in memory and not here.
```

Each line is a principle that holds in any language or project, and each replaced notes that had
lived only in individual projects' auto memory (step-back-when-patching, visual-verification,
edit-reliability, git-commit-not-push, discuss-before-editing and similar), where new projects
could not see them.

## Deliberately left out

- A path-scoped `~/.claude/rules/rust.md`: every project generated from this template already
  carries the Rust rules in AGENTS.md and docs/dev/rust-conventions.md. Older repositories that
  need a caveat (for example, not `cargo fmt`-clean) keep it in their own memory or Gotchas.
- Machine facts: Git Bash versus WSL, `core.autocrlf`, shared GPU and training runs. The
  template's `.gitattributes` and justfile handle the shell and line-ending ones; GPU etiquette is
  a Gotchas line in the projects that have a GPU.
- Commit cadence, project goals, plans and domain notes: per project (D-AG-08).

## Related

The `autoMode.environment` text in `~/.claude/settings.json` names one repository (rover) as the
only trusted repository and primary use, so projects generated from this template are not covered
by it. Whether and how to generalise it is the developer's call.
