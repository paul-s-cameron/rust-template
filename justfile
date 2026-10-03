# Maintainer recipes for the template repository (D-CG-20). Never shipped: generated projects get
# template/justfile.liquid.
#
# The recipes run bash. On Windows `bash` on PowerShell's PATH is the WSL launcher, so Git for
# Windows' bash is named explicitly; the [windows]/[unix] pair is needed because two plain
# `set shell` lines are an error.
[windows]
set shell := ["C:/Program Files/Git/bin/bash.exe", "-cu"]
[unix]
set shell := ["bash", "-cu"]

# The scripts need Python 3.11+ (tomllib). Windows installs `python`; Linux and macOS `python3`.
python := if os_family() == "windows" { "python" } else { "python3" }

# List the recipes
default:
    @just --list

# D-CG-16. Each recipe's last comment line is its `just --list` description.
# Render every matrix row and run the static checks (about a minute)
matrix:
    bash test-matrix.sh render

# D-CG-16
# Also build, test and probe the generated projects (several minutes, all cores)
matrix-full:
    bash test-matrix.sh full

# D-CG-01: projects are generated inside the repository only under the gitignored preview/.
# Generate one project into preview/<name>, e.g. `just preview demo -d kind=bevy`
[positional-arguments]
preview name *defines:
    [[ "$1" =~ ^[A-Za-z][A-Za-z0-9_-]*$ ]] || \
        { echo "preview: '$1' is not a crate name" >&2; exit 2; }
    rm -rf "preview/$1"
    mkdir -p preview
    cargo generate --path template --name "$1" --destination preview \
        --silent --vcs none --no-workspace "${@:2}"

# D-DL-04
# Check the decision index and records against the template
check-decisions:
    {{python}} scripts/check_decisions.py
