#!/usr/bin/env bash
# Claude Code Stop hook, shipped only when stop_hook = "check" (D-CC-08).
# When Rust sources or manifests changed, format them, then keep Claude working (exit 2; stderr is
# shown to Claude) while `cargo check` fails. Formatting lives here, not in a second Stop handler,
# because matching hooks run in parallel and two handlers would race on the same files.
# Needs Git Bash on Windows: settings.json runs this in shell form.
set -u
input=$(cat)

# Set when this turn is already continuing because of a Stop hook: let the turn end rather than
# block again on an error the agent could not fix (Claude Code caps blocks at 8 in a row anyway).
[[ $input =~ \"stop_hook_active\"[[:space:]]*:[[:space:]]*true ]] && exit 0

# Run from the repository root, so the pathspecs and --workspace cover every crate.
root=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0
cd "$root" || exit 0

# A turn that changed no Rust file (a question, a docs edit) ends at once. Untracked files count
# (a new module); ignored ones such as target/ do not.
[[ -n $(git status --porcelain -- '*.rs' '*Cargo.toml' 2>/dev/null) ]] || exit 0

if ! command -v cargo >/dev/null 2>&1; then
  echo 'stop-check.sh: cargo is not on PATH, so the cargo check gate did not run' >&2
  exit 1   # non-blocking: the user sees the notice and the turn ends
fi

cargo fmt --all >/dev/null 2>&1
if ! out=$(cargo check --workspace --all-targets --message-format=short --quiet 2>&1); then
  printf 'cargo check failed; fix these errors before ending the turn:\n%s\n' \
    "$(printf '%s\n' "$out" | head -n 40)" >&2
  exit 2
fi
exit 0
