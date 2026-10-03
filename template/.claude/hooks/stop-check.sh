#!/usr/bin/env bash
# Claude Code Stop hook, shipped only when stop_hook = "check" (D-CC-08).
# When the working tree has uncommitted Rust sources or manifests, format them, then block the end
# of the turn once (exit 2; stderr is shown to Claude) when `cargo check` fails; the
# stop_hook_active guard below lets the next stop through. Formatting lives here, not in a second
# Stop handler, because matching hooks run in parallel and two handlers would race on the same files.
# Needs Git Bash on Windows: settings.json runs this in shell form.
set -u
input=$(cat)

# Set when this turn is already continuing because of a Stop hook: let the turn end rather than
# block again on an error the agent could not fix (Claude Code caps blocks at 8 in a row anyway).
[[ $input =~ \"stop_hook_active\"[[:space:]]*:[[:space:]]*true ]] && exit 0

# Run from the root of the cargo workspace that contains Claude's current directory, so the
# pathspecs and --workspace cover every crate. Not the git toplevel: a project generated inside
# another repository has no repository of its own (cargo-generate 0.23.7 reuses the outer one).
# Not CLAUDE_PROJECT_DIR: it stays at the main checkout when Claude enters a worktree, while
# handlers run in Claude's current directory. Outside any workspace, or without cargo, use the
# project root.
if manifest=$(cargo locate-project --workspace --message-format plain 2>/dev/null); then
  cd "$(dirname "$manifest")" || exit 0   # dirname, not ${m%/Cargo.toml}: cargo prints C:\...\Cargo.toml on Windows
else
  cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
fi

# The trigger is the working tree, not the turn: the Stop input names no changed files. Any
# uncommitted .rs or Cargo.toml change, the user's included (and every file before the first
# commit), runs fmt and check; untracked files count (a new module), ignored ones such as target/
# do not. A clean tree, or no git repository, ends the turn at once.
[[ -n $(git status --porcelain -- '*.rs' '*Cargo.toml' 2>/dev/null) ]] || exit 0

if ! command -v cargo >/dev/null 2>&1; then
  echo 'stop-check.sh: cargo is not on PATH, so the cargo check gate did not run' >&2
  exit 1   # non-blocking: the user sees the notice and the turn ends
fi

cargo fmt --all >/dev/null 2>&1
if ! out=$(cargo check --workspace --all-targets --message-format=short --quiet 2>&1); then
  printf '%s\n%s\n' \
    "cargo check failed. Fix the errors in your changes; if they are in changes that aren't yours, say so and end the turn:" \
    "$(printf '%s\n' "$out" | head -n 40)" >&2
  exit 2
fi
exit 0
