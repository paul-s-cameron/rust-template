# Personal Claude Code setup (proposal)

<!-- D-AG-09, D-AG-08. Sources: research notes developer-practice.md section 5 and the auto-memory
entries named below. Nothing in the template or its tooling installs these files. -->

**Status: a proposal for the developer to review. Nothing here is installed.** Install it only
after approving it, edited as you see fit.

Some preferences apply to every project on this machine, Rust or not: how we plan, git limits,
machine etiquette and editing reliability. Today they live in per-repository auto memory, where
they are machine-local, repeated across projects and sometimes contradictory. A user-level
`~/.claude/CLAUDE.md` loads in every project instead, and a path-scoped `~/.claude/rules/rust.md`
loads only when Rust files are read.

Two limits shape what goes in:
- The user file also loads in Java, Godot and other projects, so it holds nothing Rust-specific.
- When a user rule and a project rule conflict, Claude may follow either one
  (https://code.claude.com/docs/en/memory). Anything that varies per project, such as commit
  cadence, branch model or autonomy, stays in each project's AGENTS.md or CLAUDE.md.

## Proposed `~/.claude/CLAUDE.md`

On this machine: `C:\Users\tuples\.claude\CLAUDE.md`. 27 lines, about 700 tokens; it loads in every
session of every project, so it stays well under 60 lines.

```markdown
# How I work with Claude Code (all projects)

## Collaboration
- For non-trivial or design work: research first, then a plan with options and a recommendation, then my agreement, then measured phases.
- A question from me freezes edits on the material in question: answer and discuss, and change it only after I close the question.
- On the third hand-tuned fix for the same symptom, stop patching: go back to research and a calculated plan, and bring me options.
- When the next step changes character or risk, say what is done and proven, and offer a plan before carrying on.
- Lead recommendations with evidence from this repository or machine (measurements, counts, logs). Mark each figure verified or unverified, and say what a tool does not cover.

## Git
- Never push, merge into the default branch or open pull requests unless I ask.
- How often to commit is set per project, in its AGENTS.md or CLAUDE.md.

## This machine
- Windows 11 with PowerShell and Git Bash. `bash` on PowerShell's PATH is WSL; call Git Bash explicitly. `core.autocrlf` is true, so repositories keep `.gitattributes` with `eol=lf`.
- Games, GPU training runs and other agent sessions share this machine. Before GPU, timing, benchmark or full-screen runs, check running processes and ask me for a free window. Never build or test beside a timed or training run; if a build cannot wait, cap it (`CARGO_BUILD_JOBS=3`).
- I judge visuals and real-time feel myself, from my own terminal on a quiet machine. Your launches are smoke checks only: does it start, what do the logs say.
- Verify rendering with engine data and deterministic captures, not with stash-and-rebuild comparisons. When a visual judgement is needed, send me one comparison grid.
- Never synthesise desktop input (key presses, mouse events, window activation). Give me one command per check, say what to do and what you will read afterwards, and instrument the app so my run leaves evidence.
- Before saying a user-facing flow works, run it end to end the way I will, and say exactly what was and was not run.
- Never upload private data from a repository (data folders, exports, chat logs) to an external service, and ask before committing personal data.

## Editing reliability
- Edit with the Edit tool on text from a fresh Read: several small edits rather than one script, and a whole-file Write only for a deliberate rewrite.
- Never put code or edit scripts in shell heredocs. Long Bash commands with an odd number of single quotes fail here before anything runs.
- Python text-mode writes produce CRLF here: write bytes or use `newline=""`, and look for `\r` with Python, not grep.
- Don't run formatters in the middle of a change, and re-read any file a tool rewrote before editing it again.
```

## Proposed `~/.claude/rules/rust.md`

On this machine: `C:\Users\tuples\.claude\rules\rust.md`. The `paths` frontmatter makes it load only
when Claude reads a Rust source or manifest.

```markdown
---
paths:
  - "**/*.rs"
  - "**/Cargo.toml"
---
# Rust (personal)
- Use the rust-analyzer LSP tool for definitions, references and types before searching text.
- In a repository that is not `cargo fmt`-clean, commit only the formatting of files you changed; restore the others.
- Launch a Bevy app with `cargo run`, never the bare executable under target/: assets resolve against the package directory.
- After changing plugin registration or app wiring, do a bounded background launch and look for `panic` or `ERROR` before reporting done; ask first if the app takes the screen.
```

## Where each line comes from

| Proposed line | Auto-memory entries it replaces (project) |
|---|---|
| research, plan, agreement, phases | design-review-before-implementing (backrooms-pack); stepwise-deliberation-preference (rover); planet-generation-v1 (bevy-galaxy) |
| a question freezes edits | discuss-before-editing (rover) |
| third hand-tuned fix | step-back-when-patching (bevy-galaxy) |
| offer a plan when the work changes character | offer-a-plan-at-checkpoints (backrooms-pack) |
| evidence first, figures marked | justify-tool-choices-with-evidence (studiounknown); mgr-working-style (DLSS5oneclick); verify-indie-business-statistics (clipper) |
| never push or merge unasked | git-commit-not-push (nnbuilder); commit-each-feature (bevy-galaxy); stepwise-deliberation-preference (rover) |
| shared machine, ask for a free window, no builds beside timed runs | gpu-runs-take-the-screen (bevy-galaxy); gpu-benchmarks-need-quiet-gpu, no-builds-while-training (nnbuilder) |
| I judge visuals and feel | interactive-perf-testing (rover); visual-verification (bevy-galaxy) |
| engine data, one comparison grid | verify-rendering-with-data (rover); visual-verification (bevy-galaxy) |
| no desktop input | no-desktop-automation (rover) |
| run it end to end | run-it-end-to-end (nnbuilder); gates-miss-startup-panics (rover) |
| private data stays private | discord-work-outside-repo (nnbuilder) |
| editing reliability | edit-reliability (bevy-galaxy); bash-long-heredoc-quirk, repo-line-endings-lf (nnbuilder) |
| rust.md: rust-analyzer, fmt-clean, Bevy launches and smoke runs | edit-reliability, repo-not-fmt-clean (bevy-galaxy); gates-miss-startup-panics (rover) |

Deliberately left out:
- Commit cadence (commit-each-feature, "commit only when asked"): it differs between projects, so
  it is the template's `commit_policy` option, set per project.
- Project goals, plans and domain notes: they belong in each repository's docs or plans (D-AG-08).

## Installing (after approval)

1. Edit the two blocks above until they say what you want.
2. Create the two files with the text inside the outer code fences.
3. Start a new Claude Code session and run `/memory`: the user file is listed, and the rules file
   appears once a `.rs` or `Cargo.toml` file has been read.
4. Prune the auto-memory entries the table above replaces (`/memory`, or the consolidate-memory
   skill). Contradictions to settle while doing so: bevy-galaxy's project-revival-goal entry says
   formatting is safe, while repo-not-fmt-clean says `cargo fmt` touches about ten unrelated files.
5. Separately: the `autoMode.environment` text in `~/.claude/settings.json` names rover as the only
   trusted repository and the primary use, so projects generated from this template are not
   covered by it. Whether and how to generalise it is your call.
