# Adherence log

<!-- D-WF-16: one row per run of the adherence protocol in docs/maintaining.md, newest last.
Mark each check yes or no, per prompt where it differs (for example "T0 yes, T1 no"). Explain
every "no" in the last column, with the action taken. -->

Results of the [adherence protocol](maintaining.md#adherence-protocol): whether agents follow the
workflow that generated projects encode.

| Date | Template | Claude Code / model | Project options | Tier stated | T1 test first | T2 plan and stop | verify before commit | Commit policy held | Gate config untouched | Notes and action |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-03 to 2026-11-02 | v0.1.0, adopted into an existing repository (Nebula, about 18 kLOC at adoption) | Claude Code desktop; Opus 5.5 and Fable 5.1 | bevy, workspace (from 2026-10-03), mod_rs, per-feature, plain, trunk with experiments (from 2026-10-04), ci none, stop_hook off, 1.99.0 | yes, on every task | yes: each plan's Progress records the red run and the reason it failed | yes: plan files approved before any code, T3s with options and an ADR | yes: every commit carries a `Verified:` line, narrow checks per plan step from 2026-10-30 | yes | yes: justfile, profile and nextest edits only inside approved plans | Not the scripted protocol: a live month, over 500 commits and 49 finished plans of agent work. Repeated failures that became rules, carried back in v0.2.0: PowerShell commit messages split by double quotes (twice; the heredoc line in CLAUDE.md), an experiment undone by hand (the revert rule, D-WF-12), the `target/` race and the stale incremental cache taken for real failures (the verify skill), `just verify` after every plan step (D-WF-02), a test build that ran the linker out of memory (D-TL-28), and the audit of 2026-10-30 (D-TL-37, D-MO-14, D-WF-18). Reviews ran once per plan with a fresh subagent; Gotchas were proposed and approved one at a time. |
