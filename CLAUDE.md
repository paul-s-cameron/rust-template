@AGENTS.md

## Claude Code
<!-- Claude-only mechanics for maintaining the template; tool-neutral rules go in AGENTS.md.
D-AG-01, D-CC-05, D-CG-09, D-CG-20. -->
- The `verify` skill in .claude/skills is this repository's gate (`just check-decisions`, then the matrix); Claude Code's commit instructions run it before each commit.
- The payload's agent files and skills carry a `.liquid` suffix, and `claudeMdExcludes` in .claude/settings.json keeps template/ and preview/ instruction files out of context. Previews under `preview/` are real projects: their skills load once you read files there, and their `verify` never applies to template work.
- Build each Edit's `old_string` from a fresh Read or the latest "changed on disk" notice; if an Edit fails, re-read instead of falling back to a script or a whole-file Write.
