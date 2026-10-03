#!/usr/bin/env bash
# The template test matrix (D-CG-16). Generates every row scripts/matrix_rows.py prints, checks each
# project with scripts/check_project.py and, in the full tier, runs the generated project's own
# gates. Runs in Git Bash on Windows and in bash on Linux and macOS.
#
#   bash test-matrix.sh [render|full]
#
#   render  generate every row and run the static checks (well under a minute)
#   full    also, by row mode:
#             build    `just verify`, cargo-deny advisories (reported, never fatal), the lockfile,
#                      negative probes (wrong module style, dead code, broken doc link) and smoke
#                      tests of the Stop hook and the git pre-commit hook
#             lock     the CI=true lockfile behaviour (D-TL-15)
#             resolve  a bevy project's first cargo command creates Cargo.lock, and cargo-deny
#                      checks the dependency tree, without compiling
#
# Needs bash 4.4+ (Git Bash, Linux; macOS ships 3.2), cargo-generate, just and Python 3.11+
# (tomllib); the full tier also cargo-nextest and cargo-deny.
#
# Environment (all optional):
#   MATRIX_TOOLCHAIN=x   channel for the rows that run cargo. Unset: "stable", so a local run never
#                        downloads the template's pinned release. Empty: every row keeps its own
#                        value, which tests the real pin (template CI does this).
#   RUSTUP_AUTO_INSTALL  default 0: a pinned toolchain that is not installed fails instead of
#                        downloading.
#   MATRIX_OFFLINE=0|1   default 1: cargo-deny and dependency resolution do not touch the network.
#   MATRIX_BEVY_BUILD=1  also compile one bevy row (minutes; on Linux it needs the Bevy system
#                        libraries).
#   MATRIX_SCHEMA=file   validate every .claude/settings.json against this JSON schema
#                        (scripts/check_schema.py; needs the jsonschema package).
#   MATRIX_FILTER=regex  only the rows whose name matches.
#   MATRIX_OUT=dir       generate into this directory and keep it (default: a new temporary
#                        directory, deleted on exit). Must be outside this repository.
#   PYTHON=exe           the Python to use (default: the first of python3 and python that has
#                        tomllib).
set -euo pipefail

tier=${1:-render}
case $tier in
  render | full) ;;
  *) printf 'usage: %s [render|full]\n' "$0" >&2; exit 2 ;;
esac

root=$(cd "$(dirname "$0")" && pwd)
template="$root/template"

die() { printf 'test-matrix: %s\n' "$*" >&2; exit 2; }

# Windows' Store aliases answer to `python3` without running Python, so test the interpreter.
py=
for candidate in "${PYTHON:-}" python3 python; do
  if [[ -n $candidate ]] && "$candidate" -c 'import tomllib' >/dev/null 2>&1; then
    py=$candidate
    break
  fi
done
[[ -n $py ]] || die "needs Python 3.11 or later (tomllib); set PYTHON"
command -v just >/dev/null 2>&1 || die "just is not on PATH"
cargo generate --version >/dev/null 2>&1 || die "cargo-generate is not installed"
if [[ $tier == full ]]; then
  cargo nextest --version >/dev/null 2>&1 || die "cargo-nextest is not installed"
  cargo deny --version >/dev/null 2>&1 || die "cargo-deny is not installed"
fi
schema=${MATRIX_SCHEMA:-}
if [[ -n $schema ]]; then
  [[ -f $schema ]] || die "MATRIX_SCHEMA=$schema is not a file"
  "$py" -c 'import jsonschema' >/dev/null 2>&1 ||
    die "MATRIX_SCHEMA needs the jsonschema package: $py -m pip install jsonschema"
fi

# The environment every generation and build sees (D-CG-16).
export CARGO_NAME="Template CI" CARGO_EMAIL="ci@example.invalid" # deterministic {{authors}}
# rustup sets RUSTUP_TOOLCHAIN for everything cargo runs, and it overrides rust-toolchain.toml, so a
# matrix started from a cargo subcommand would build every project with the wrong toolchain.
unset RUSTUP_TOOLCHAIN
export RUSTUP_AUTO_INSTALL=${RUSTUP_AUTO_INSTALL-0}
toolchain=${MATRIX_TOOLCHAIN-stable}
offline=${MATRIX_OFFLINE:-1}
deny_flags=()
cargo_offline=()
if [[ $offline == 1 ]]; then deny_flags=(--offline); cargo_offline=(--offline); fi
# Generated justfiles pass --locked only when CI is set (D-TL-15). GitHub Actions sets it for every
# step, so clear it: rows test local behaviour, and the lock rows set CI themselves.
unset CI

# Generate outside the repository: cargo would otherwise look for a workspace above the project
# (cargo#9922), and cargo-generate would try to add the project to one (D-CG-01).
if [[ -n ${MATRIX_OUT:-} ]]; then
  # Resolve the path before creating it, so a refused MATRIX_OUT leaves nothing behind: the
  # deepest existing ancestor goes through cd/pwd, the missing rest is appended as written.
  existing=$MATRIX_OUT missing=
  until [[ -d $existing ]]; do
    missing=/$(basename "$existing")$missing
    existing=$(dirname "$existing")
  done
  out=$(cd "$existing" && pwd)$missing
  out=${out//\/\//\/} # an existing root directory ends in / already
else
  out=$(mktemp -d)
  trap 'rm -rf "$out"' EXIT
fi
case "$out/" in "$root/"*) die "MATRIX_OUT must be outside the repository ($root)" ;; esac
mkdir -p "$out"
logs="$out/logs"
mkdir -p "$logs"
# One short target directory for every row: builds share dependencies, and Windows paths stay
# well under MAX_PATH (MSVC link.exe fails past 260 characters; Bevy's blake3 build past ~160).
native() { # the path as native Windows programs see it (unchanged elsewhere)
  if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else printf '%s' "$1"; fi
}
CARGO_TARGET_DIR=$(native "$out/tg")
export CARGO_TARGET_DIR

failures=()
bad() {
  printf 'FAIL %s\n' "$*"
  failures+=("$*")
}
indent() { sed 's/^/    /'; }
run_just() {
  local dir=$1
  shift
  just --justfile "$dir/justfile" --working-directory "$dir" "$@"
}
opt() { tr ';' '\n' <<<"$2" | sed -n "s/^$1=//p"; } # opt <key> <expect field>
src_dir() { # <project> <name>: the package's src/ in either layout
  if [[ -d $1/crates ]]; then printf '%s/crates/%s/src' "$1" "$2"; else printf '%s/src' "$1"; fi
}

# Small Python helpers, kept here so the script stays one file. Each reads its file argument.
# The Stop handler's command and arguments, one per line.
read_stop_hook='
import json, sys
hook = json.load(open(sys.argv[1], encoding="utf-8"))["hooks"]["Stop"][0]["hooks"][0]
print("\n".join([hook["command"]] + hook.get("args", [])))'
# Bump the package version in a manifest, so that Cargo.lock no longer matches it.
bump_version='
import pathlib, sys
path = pathlib.Path(sys.argv[1])
old = path.read_bytes()
new = old.replace(b"version = \"0.1.0\"", b"version = \"0.1.1\"", 1)
assert new != old, "no version line"
path.write_bytes(new)'

# expect_fail <row> <what> <needle> <command...>: the command must fail and print <needle>.
expect_fail() {
  local row=$1 what=$2 needle=$3 log="$logs/$1.must-fail.log"
  shift 3
  if "$@" >"$log" 2>&1; then
    bad "$row: $what passed; it must fail"
  elif ! grep -qF -- "$needle" "$log"; then
    bad "$row: $what failed, but without mentioning '$needle'"
    tail -n 15 "$log" | indent
  fi
}

# Negative probes: the gate must reject what the lints and rustdoc promise to reject (D-MO-01,
# D-TL-04, D-TL-12). Each probe edits a scratch copy's lib.rs and restores it.
probe() {
  local dir=$1 name=$2 style=$3 src lib good wrong lint
  src=$(src_dir "$dir" "$name")
  lib="$src/lib.rs"
  cp "$lib" "$logs/$name.lib.rs"
  if [[ $style == mod_rs ]]; then
    good=probe/mod.rs wrong=probe.rs lint=self_named_module_files
  else
    good=probe.rs wrong=probe/mod.rs lint=mod_module_files
  fi
  printf '\n#[cfg(test)]\nmod probe;\n' >>"$lib"
  mkdir -p "$src/probe"
  printf 'pub(super) fn touch() {}\n' >"$src/probe/inner.rs"
  printf 'mod inner;\n\n#[test]\nfn probe() {\n    inner::touch();\n}\n' >"$src/$wrong"
  expect_fail "$name" "a module in the other file style" "$lint" run_just "$dir" lint
  mv "$src/$wrong" "$src/$good"
  run_just "$dir" lint >"$logs/$name.probe.log" 2>&1 || {
    bad "$name: a module in the configured file style fails just lint"
    tail -n 15 "$logs/$name.probe.log" | indent
  }
  rm -rf "$src/probe" "$src/probe.rs"
  cp "$logs/$name.lib.rs" "$lib"

  printf '\nfn unused_probe() {}\n' >>"$lib"
  expect_fail "$name" "dead code" "unused_probe" run_just "$dir" lint
  cp "$logs/$name.lib.rs" "$lib"

  printf '\n/// Links to [`Missing`].\npub fn doc_probe() {}\n' >>"$lib"
  expect_fail "$name" "a broken intra-doc link" "Missing" run_just "$dir" doc
  cp "$logs/$name.lib.rs" "$lib"
}

# run_stop <dir> <stop_hook_active> <command> <log>: run the Stop hook the way Claude Code does
# (the command string from settings.json, the event JSON on stdin, CLAUDE_PROJECT_DIR set to the
# native path) and print its exit status.
run_stop() {
  local dir=$1 active=$2 cmd=$3 log=$4 rc=0
  (cd "$dir" && printf '{"hook_event_name":"Stop","stop_hook_active":%s}' "$active" |
    CLAUDE_PROJECT_DIR="$(native "$dir")" bash -c "$cmd") >>"$log" 2>&1 || rc=$?
  printf '%s' "$rc"
}

# Hook smoke tests (D-CC-08, D-TL-30): a hook that silently does nothing is the failure to catch.
hook_smoke() {
  local dir=$1 name=$2 stop_hook=$3 lib rc log="$logs/$2.stop-hook.log"
  lib="$(src_dir "$dir" "$name")/lib.rs"
  cp "$lib" "$logs/$name.lib.rs"
  local -a stop=()
  if [[ $stop_hook != off ]]; then
    mapfile -t stop < <("$py" -c "$read_stop_hook" "$dir/.claude/settings.json" | tr -d '\r')
    if ((${#stop[@]} == 0)); then
      bad "$name: no Stop hook command in .claude/settings.json"
      stop_hook=off
    fi
  fi
  case $stop_hook in
    fmt)
      printf '\npub fn   spaced( ) -> u32 {   1 }\n' >>"$lib"
      (cd "$dir" && "${stop[@]}") >"$log" 2>&1 || bad "$name: the fmt Stop hook exited non-zero"
      grep -q '^pub fn spaced() -> u32 {$' "$lib" ||
        bad "$name: the fmt Stop hook did not format lib.rs"
      cp "$logs/$name.lib.rs" "$lib"
      ;;
    check)
      # A throwaway repository, so the hook can tell changed tracked files from a clean tree.
      if ! { git -C "$dir" init -q && git -C "$dir" add -A &&
        git -C "$dir" -c user.name="Template CI" -c user.email=ci@example.invalid \
          -c commit.gpgsign=false commit -q -m baseline; } >>"$log" 2>&1; then
        bad "$name: could not create the scratch git repository for the Stop hook test"
        rm -rf "$dir/.git"
        return
      fi
      rc=$(run_stop "$dir" false "${stop[0]}" "$log")
      [[ $rc == 0 ]] || bad "$name: the check Stop hook exits $rc on a clean tree; expected 0"
      printf '\npub fn broken() -> u32 {\n    "x"\n}\n' >>"$lib"
      rc=$(run_stop "$dir" false "${stop[0]}" "$log")
      [[ $rc == 2 ]] ||
        bad "$name: the check Stop hook exits $rc on a compile error; expected 2 (blocks the turn)"
      rc=$(run_stop "$dir" true "${stop[0]}" "$log")
      [[ $rc == 0 ]] || bad "$name: the check Stop hook exits $rc with stop_hook_active; expected 0"
      cp "$logs/$name.lib.rs" "$lib"
      rm -rf "$dir/.git"
      ;;
  esac
  if [[ -f $dir/.githooks/pre-commit ]]; then
    # Linux and macOS need the executable bit, which comes from the template's git mode.
    case $(uname -s) in
      MINGW* | MSYS* | CYGWIN*) ;;
      *) [[ -x $dir/.githooks/pre-commit ]] ||
        bad "$name: .githooks/pre-commit is not executable (store it as mode 100755, D-TL-30)" ;;
    esac
    (cd "$dir" && bash .githooks/pre-commit) >"$logs/$name.pre-commit.log" 2>&1 ||
      bad "$name: the pre-commit hook rejects a formatted tree"
    printf '\npub fn   spaced( ) -> u32 {   1 }\n' >>"$lib"
    if (cd "$dir" && bash .githooks/pre-commit) >>"$logs/$name.pre-commit.log" 2>&1; then
      bad "$name: the pre-commit hook accepts unformatted code"
    fi
    cp "$logs/$name.lib.rs" "$lib"
  fi
}

build_row() {
  local dir=$1 name=$2 expect=$3 log="$logs/$2.build.log" t0=$SECONDS had_lock=
  if [[ -f $dir/Cargo.lock ]]; then cp "$dir/Cargo.lock" "$logs/$name.lock"; had_lock=1; fi
  if ! run_just "$dir" verify >"$log" 2>&1; then
    bad "$name: just verify"
    tail -n 30 "$log" | indent
    return
  fi
  if ! (cd "$dir" && cargo deny "${deny_flags[@]}" check advisories) >>"$log" 2>&1; then
    # Advisories change without any commit; the generated CI runs them non-blocking (D-TL-18).
    printf 'note %s: cargo-deny advisories reported problems (not a template failure)\n' "$name"
  fi
  if [[ -n $had_lock ]]; then
    cmp -s "$logs/$name.lock" "$dir/Cargo.lock" ||
      bad "$name: the build rewrote Cargo.lock: the rendered lock differs from cargo's (D-TL-15)"
  else
    [[ -f $dir/Cargo.lock ]] || bad "$name: no Cargo.lock after the first build (D-TL-15)"
  fi
  probe "$dir" "$name" "$(opt module_style "$expect")"
  hook_smoke "$dir" "$name" "$(opt stop_hook "$expect")"
  printf '     %s: verify, probes and hooks in %s s\n' "$name" $((SECONDS - t0))
}

# D-TL-15: under CI=true the rendered lock is used as is and a stale one fails; without CI, cargo
# brings the lock up to date (so `cargo new crates/x` needs no extra step locally).
lock_row() {
  local dir=$1 name=$2 expect=$3 log="$logs/$2.lock.log"
  cp "$dir/Cargo.lock" "$logs/$name.lock"
  if ! CI=true just --justfile "$dir/justfile" --working-directory "$dir" lint >"$log" 2>&1; then
    bad "$name: CI=true just lint fails on a fresh project"
    tail -n 20 "$log" | indent
    return
  fi
  cmp -s "$logs/$name.lock" "$dir/Cargo.lock" || bad "$name: CI=true just lint changed Cargo.lock"
  # Make the lock stale the two ways it happens: a new workspace member, a manifest edit.
  if [[ $(opt layout "$expect") == workspace ]]; then
    (cd "$dir" && cargo new --vcs none --lib crates/stale_probe) >>"$log" 2>&1 ||
      { bad "$name: cargo new crates/stale_probe failed"; return; }
  else
    "$py" -c "$bump_version" "$dir/Cargo.toml" >>"$log" 2>&1 ||
      { bad "$name: could not bump the package version"; return; }
  fi
  expect_fail "$name" "CI=true just lint with a stale Cargo.lock" "--locked" \
    env CI=true just --justfile "$dir/justfile" --working-directory "$dir" lint
  if ! run_just "$dir" lint >>"$log" 2>&1; then
    bad "$name: just lint without CI does not bring a stale Cargo.lock up to date"
    tail -n 20 "$log" | indent
  elif cmp -s "$logs/$name.lock" "$dir/Cargo.lock"; then
    bad "$name: just lint without CI left the stale Cargo.lock unchanged"
  fi
}

# D-TL-15, D-TL-18: a bevy project has no lock until its first cargo command, and its real
# dependency tree must pass the shipped deny.toml (bans, licences, sources). No compiling.
resolve_row() {
  local dir=$1 name=$2 log="$logs/$2.resolve.log"
  if ! (cd "$dir" && cargo metadata --format-version 1 "${cargo_offline[@]}" >/dev/null) \
    >"$log" 2>&1; then
    bad "$name: cargo metadata cannot resolve the dependencies"
    tail -n 20 "$log" | indent
    return
  fi
  grep -q '^name = "bevy"$' "$dir/Cargo.lock" 2>/dev/null ||
    bad "$name: the first cargo command did not write a Cargo.lock with bevy"
  if ! (cd "$dir" && cargo deny "${deny_flags[@]}" check bans licenses sources) >>"$log" 2>&1; then
    bad "$name: cargo-deny rejects the bevy dependency tree; extend deny.toml (section 6.6)"
    grep -E '^(error|warning)\[' "$log" | sort | uniq -c | head -n 20 | indent
  fi
}

rows_args=(--tier "$tier")
[[ -n $toolchain ]] && rows_args+=(--toolchain "$toolchain")
[[ ${MATRIX_BEVY_BUILD:-} == 1 ]] && rows_args+=(--bevy-build)

json_files=()
count=0
start=$SECONDS
printf 'matrix (%s): toolchain for cargo rows: %s; offline: %s; output: %s\n' \
  "$tier" "${toolchain:-the value of each row}" "$offline" "$out"
# The rows come from Python; Windows Python writes CRLF to a pipe, hence the tr.
while IFS='|' read -r mode name flags defines expect; do
  [[ -n ${MATRIX_FILTER:-} && ! $name =~ $MATRIX_FILTER ]] && continue
  count=$((count + 1))
  args=()
  IFS=';' read -ra kvs <<<"$defines"
  for kv in "${kvs[@]}"; do args+=(-d "$kv"); done
  rm -rf "${out:?}/$name"
  gen_ok=1
  # shellcheck disable=SC2086 # $flags is a list of words on purpose
  cargo generate --path "$template" --name "$name" --destination "$out" --silent --vcs none \
    --no-workspace $flags "${args[@]}" >"$logs/$name.gen.log" 2>&1 || gen_ok=

  if [[ $mode == abort ]]; then
    want=$(opt error "$expect")
    if [[ -n $gen_ok ]]; then
      bad "$name: generation succeeded; it must abort"
    elif ! grep -qF -- "$want" "$logs/$name.gen.log"; then # no -i: MSYS grep -i aborts on emoji
      bad "$name: generation aborted without naming '$want'"
      tail -n 5 "$logs/$name.gen.log" | indent
    else
      printf 'ok   %s (aborted as expected)\n' "$name"
    fi
    rm -rf "${out:?}/$name" # a failed generation leaves an empty directory behind
    continue
  fi
  if [[ -z $gen_ok ]]; then
    bad "$name: generation failed"
    indent <"$logs/$name.gen.log"
    continue
  fi
  dir="$out/$name"
  IFS=';' read -ra exp <<<"$expect"
  "$py" "$root/scripts/check_project.py" "$dir" "$template" "${exp[@]}" ||
    failures+=("$name: static checks")
  if [[ -f $dir/.claude/settings.json ]]; then json_files+=("$dir/.claude/settings.json"); fi
  case $mode in
    build) build_row "$dir" "$name" "$expect" ;;
    lock) lock_row "$dir" "$name" "$expect" ;;
    resolve) resolve_row "$dir" "$name" ;;
  esac
done < <("$py" "$root/scripts/matrix_rows.py" "${rows_args[@]}" | tr -d '\r')
((count > 0)) || bad "no row matches MATRIX_FILTER=${MATRIX_FILTER:-}"

# D-CG-12: Windows PowerShell 5.1 parses JSON strictly (PowerShell 7 accepts comments), a second
# opinion beside Python on the file Claude Code reads.
if command -v powershell.exe >/dev/null 2>&1 && command -v cygpath >/dev/null 2>&1 &&
  ((${#json_files[@]})); then
  list="$logs/settings-files.txt"
  cygpath -w "${json_files[@]}" >"$list"
  # Single quotes: PowerShell, not bash, expands these variables.
  ps_check='$bad = 0
foreach ($f in Get-Content $env:MATRIX_JSON_LIST) {
  try { Get-Content -Raw $f | ConvertFrom-Json | Out-Null }
  catch { Write-Output "FAIL ConvertFrom-Json $f"; $bad = 1 }
}
exit $bad'
  MATRIX_JSON_LIST=$(cygpath -w "$list") powershell.exe -NoProfile -NonInteractive \
    -Command "$ps_check" || failures+=("settings.json: Windows PowerShell 5.1 ConvertFrom-Json")
fi
# D-CG-17: the schema Claude Code's settings declare, once for all rows (jsonschema loads slowly).
if [[ -z $schema ]]; then
  printf 'note: settings.json was not checked against its schema (set MATRIX_SCHEMA)\n'
elif ((${#json_files[@]})); then
  "$py" "$root/scripts/check_schema.py" "$schema" "${json_files[@]}" ||
    failures+=("settings.json: JSON schema")
fi

elapsed=$((SECONDS - start))
if ((${#failures[@]})); then
  printf '\nmatrix (%s): FAIL, %d row(s) in %d s. Failures:\n' "$tier" "$count" "$elapsed"
  printf '  - %s\n' "${failures[@]}"
  [[ -n ${MATRIX_OUT:-} ]] ||
    printf 'Rerun with MATRIX_OUT=<dir outside the repository> to keep the projects and logs.\n'
  exit 1
fi
printf '\nmatrix (%s): PASS, %d row(s) in %d s\n' "$tier" "$count" "$elapsed"
