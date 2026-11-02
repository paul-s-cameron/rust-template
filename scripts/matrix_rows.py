"""Print the template test matrix for test-matrix.sh, one row per line (D-CG-16).

    python scripts/matrix_rows.py [--tier render|full] [--toolchain CHANNEL] [--bevy-build]

Row format: `<mode>|<name>|<flags>|<defines>|<expect>|<replay>`
    mode     what test-matrix.sh does after generating the project (see MODES)
    name     project name, unique; it is also the directory name
    flags    extra cargo-generate flags, separated by spaces (`--lib` or `--force`)
    defines  `k=v;k=v`, one `--define k=v` each; values may contain spaces
    expect   `k=v;k=v`, every option as the generated project must show it, resolved through the
             preset table; for abort rows, `error=<text>`, a phrase of the error message that the
             failed generation must print after its `Error` line
    replay   `replay` when test-matrix.sh also regenerates the project from ADR 0001's [values]
             block with --values-file and requires an identical tree (D-CG-18, D-CG-19); else empty

Fields are separated by `|` and `;` because option values never contain them, and because
`IFS=$'\\t' read` would collapse an empty flags field (tab is IFS whitespace).

Rows (D-CG-16):
  p  every combination of the prompted options with customize=false and no advanced value, so
     pre.rhai's preset expansion is checked against PRESET_DEFAULTS (12 rows);
  w  a greedy pairwise array over all 13 options: every pair of values of any two options appears
     in at least one row. customize=false rows pass advanced values that are then undeclared
     placeholders, which cargo-generate neither validates nor shows to [conditional] (D-CG-06).
     Each is also replayed from its ADR 0001 values block;
  s  every combination of commit_policy and stop_hook, the two options that shape
     .claude/settings.json and CLAUDE.md (9 rows, render only);
  e  edge cases: --lib, a 56-character name, a snake_case name, customize=true with every
     advanced option left at "preset", toolchain spellings;
  v  every value source of cargo-generate in one generation (mode `sources`): user [values], a
     favorite, the values-file variable, CARGO_GENERATE_VALUE_*, --values-file and --define, each
     beating the one before (D-CG-15); test-matrix.sh writes the files, SOURCES_EXPECT below is
     what must win;
  l  the lockfile policy of D-TL-15: a local just lint writes the lock (no kind ships one,
     D-TL-38); under CI=true it is used as is and a stale lock fails, while without CI cargo
     updates it;
  r  a bevy project resolved without compiling: the first cargo command creates Cargo.lock, and
     cargo-deny checks the licences of the real dependency tree;
  x  values that must abort generation: bad option values, toolchains and rust-versions below the
     floor (D-TL-01, D-TL-02), and project names that are no valid crate name (D-CG-13). A name row
     is named by the bad name itself.

Bevy rows only render unless --bevy-build is given, which compiles exactly one of them.
"""

import argparse
import itertools
import re

# The four prompts, default first (D-CG-04, D-CG-05).
PROMPTED = {
    "kind": ["app", "lib", "bevy"],
    "layout": ["single", "workspace"],
    "module_style": ["self_named", "mod_rs"],
}
CUSTOMIZE = ["false", "true"]

# The eight advanced options, without the "preset" sentinel (section 3.1). rust_toolchain is free
# text; "preset" (the pinned release) and "stable" are the two values that compile in CI. The
# other spellings get render-only edge rows.
ADVANCED = {
    "lint_profile": ["strict", "standard"],
    "unsafe_policy": ["forbid", "deny"],
    "license": ["proprietary", "MIT OR Apache-2.0", "MIT", "Apache-2.0"],
    "commit_policy": ["ask", "per-feature", "never"],
    "branch_model": ["feature", "trunk"],
    "ci": ["linux", "linux+windows", "none"],
    "stop_hook": ["off", "fmt"],
    "rust_toolchain": ["preset", "stable"],
}

# The oracle: what pre.rhai must produce for an option that is unset or "preset" (section 3.2).
# A second, independent copy of the preset table on purpose; when the two disagree, the matrix
# fails and someone decides which one is wrong.
PRESET_DEFAULTS = {
    "app": {
        "lint_profile": "strict", "unsafe_policy": "forbid", "license": "proprietary",
        "commit_policy": "ask", "branch_model": "feature",
        "ci": "linux", "stop_hook": "off", "rust_toolchain": "1.99.0",
    },
    "lib": {
        "lint_profile": "strict", "unsafe_policy": "forbid", "license": "MIT OR Apache-2.0",
        "commit_policy": "ask", "branch_model": "feature",
        "ci": "linux+windows", "stop_hook": "off", "rust_toolchain": "1.99.0",
    },
    "bevy": {
        "lint_profile": "standard", "unsafe_policy": "forbid", "license": "proprietary",
        "commit_policy": "ask", "branch_model": "feature",
        "ci": "linux", "stop_hook": "off", "rust_toolchain": "1.99.0",
    },
}

EDITION_2024_FLOOR = "1.85"  # D-TL-02: lib MSRV, and app's fallback when the channel is no version
BEVY_RUST_VERSION = "1.95"  # D-TL-28: Bevy 0.19's rust-version, bevy's fallback (pre.rhai's copy)

# What test-matrix.sh does with a row after generating it. In the render tier every mode except
# abort and sources is demoted to render, because the others run cargo.
MODES = {
    "render": "static checks only",
    "build": "just verify, cargo-deny advisories, lockfile, negative probes, hook smoke tests",
    "lock": "CI=true lockfile behaviour (D-TL-15)",
    "resolve": "create Cargo.lock and run cargo-deny without compiling",
    "sources": "generate from every value source at once, then static checks (both tiers)",
    "abort": "generation must fail and print the expected phrase in its error",
}
RUNS_CARGO = {"build", "lock", "resolve"}
KEEP_IN_RENDER = {"abort", "sources"}  # modes that run the same in both tiers

# D-CG-15: what the `sources` row must resolve to. test-matrix.sh (gen_sources) writes the value
# files; each pair below names the two adjacent sources that compete for the option.
SOURCES_EXPECT = {
    "kind": "app", "layout": "single",           # --define
    "module_style": "mod_rs",                    # the favorite's values, nothing above
    "commit_policy": "per-feature",              # favorite beats user [values] (never)
    "license": "MIT",                            # user [values] beats the preset
    "branch_model": "trunk",                     # values-file variable beats the default
    "rust_toolchain": "1.99.0",                  # CARGO_GENERATE_VALUE_* beats the variable's file
    "unsafe_policy": "deny",                     # --values-file beats CARGO_GENERATE_VALUE_*
    "stop_hook": "off",                          # --values-file beats the favorite (fmt)
    "ci": "linux+windows",                       # --define beats --values-file (none)
    "lint_profile": "strict",                    # CARGO_GENERATE_TEMPLATE_VALUES does nothing
}

# The one bevy row that compiles when --bevy-build is given: the preset a new Bevy project gets.
BEVY_BUILD_ROW = {"kind": "bevy", "layout": "single", "module_style": "self_named"}

LONG_NAME = "e03-a-very-long-project-name-to-check-rustfmt-wrapping-x"  # D-CG-13
SNAKE_NAME = "e04_snake_name"  # D-MO-10: cargo-generate keeps a snake_case name as typed


def rust_version(kind, toolchain):
    """D-TL-02: lib states the edition floor; app and bevy track the pinned major.minor.

    A channel name has no number: app then falls back to the edition floor, bevy to the oldest
    Rust that builds Bevy.
    """
    if kind == "lib":
        return EDITION_2024_FLOOR
    m = re.fullmatch(r"(\d+)\.(\d+)(\.\d+)?", toolchain)
    if m:
        return f"{m[1]}.{m[2]}"
    return BEVY_RUST_VERSION if kind == "bevy" else EDITION_2024_FLOOR


def resolve(row):
    """Every option and derived value the project generated from `row` must show."""
    kind = row["kind"]
    out = {k: row[k] for k in PROMPTED}
    for name, default in PRESET_DEFAULTS[kind].items():
        value = row.get(name, "preset")
        out[name] = default if value == "preset" else value
    out["missing_docs"] = "warn" if kind == "lib" else "allow"
    out["msrv_job"] = "on" if kind == "lib" else "off"
    out["rust_version"] = rust_version(kind, out["rust_toolchain"])
    return out


def pairwise(params):
    """A greedy covering array: every value pair of every two parameters, in few rows.

    Deterministic: each new row starts from the smallest uncovered pair, then gives every other
    parameter the value that covers the most still-uncovered pairs (first value on ties).
    """
    names = list(params)
    uncovered = {((a, va), (b, vb))
                 for a, b in itertools.combinations(names, 2)
                 for va in params[a] for vb in params[b]}
    rows = []
    while uncovered:
        (a, va), (b, vb) = min(uncovered)
        row = {a: va, b: vb}
        for n in names:
            if n in row:
                continue

            def gain(v, n=n, row=row):
                return sum(((n, v), (m, row[m])) in uncovered or ((m, row[m]), (n, v)) in uncovered
                           for m in row)

            row[n] = max(params[n], key=gain)
        rows.append({n: row[n] for n in names})
        uncovered -= {((x, row[x]), (y, row[y])) for x, y in itertools.combinations(names, 2)}
    return rows


def short(row):
    layout = "ws" if row["layout"] == "workspace" else "si"
    style = "mr" if row["module_style"] == "mod_rs" else "sn"
    return f"{row['kind']}-{layout}-{style}"


class Emitter:
    def __init__(self, tier, toolchain, bevy_build):
        self.tier = tier
        self.toolchain = toolchain
        self.bevy_build = bevy_build
        self.names = set()

    def row(self, mode, name, defines, flags="", expect=None, replay=False):
        assert mode in MODES, mode
        assert name not in self.names, f"duplicate row name {name}"
        self.names.add(name)
        if mode not in KEEP_IN_RENDER and self.tier == "render":
            mode = "render"
        defines = dict(defines)
        if mode in RUNS_CARGO and self.toolchain:
            # A row that runs cargo must name a toolchain that is installed: locally `stable`, so
            # the 1.99.0 pin never triggers a download. Render rows keep their own value, so the
            # pin itself is still rendered and checked.
            defines["rust_toolchain"] = self.toolchain
        if expect is None:
            given = {k: v for k, v in defines.items() if k != "customize"}
            if "kind" not in given:
                given["kind"] = "lib" if "--lib" in flags.split() else "app"
            expect = resolve({**{k: v[0] for k, v in PROMPTED.items()}, **given})
        d = ";".join(f"{k}={v}" for k, v in defines.items())
        e = ";".join(f"{k}={v}" for k, v in expect.items())
        print(f"{mode}|{name}|{flags}|{d}|{e}|{'replay' if replay else ''}")

    def compiles(self, row):
        """Mode for a row that could compile: bevy rows only when --bevy-build picks them."""
        if row["kind"] != "bevy":
            return "build"
        if self.bevy_build and all(row[k] == v for k, v in BEVY_BUILD_ROW.items()):
            return "build"
        return "render"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tier", choices=["render", "full"], default="render")
    ap.add_argument("--toolchain", default="",
                    help="channel for rows that run cargo (empty: each row keeps its own)")
    ap.add_argument("--bevy-build", action="store_true", help="compile one bevy row")
    args = ap.parse_args()
    em = Emitter(args.tier, args.toolchain, args.bevy_build)

    # p: the prompted product with customize=false; the preset table supplies everything else.
    for i, combo in enumerate(itertools.product(*PROMPTED.values()), 1):
        row = dict(zip(PROMPTED, combo))
        em.row(em.compiles(row), f"p{i:02}-{short(row)}", row)

    # w: pairwise over all 13 options, each replayed from its ADR 0001 values block.
    space = {**PROMPTED, "customize": CUSTOMIZE, **ADVANCED}
    for i, row in enumerate(pairwise(space), 1):
        mode = "build" if row["kind"] != "bevy" else "render"
        em.row(mode, f"w{i:02}-{short(row)}", row, replay=True)

    # s: every settings.json and CLAUDE.md variant (render only; nothing here compiles differently).
    base = {"kind": "app", "layout": "single", "module_style": "self_named"}
    for i, (policy, hook) in enumerate(itertools.product(ADVANCED["commit_policy"],
                                                         ADVANCED["stop_hook"]), 1):
        em.row("render", f"s{i:02}-{policy}-{hook}",
               {**base, "customize": "true", "commit_policy": policy, "stop_hook": hook})

    # e: edge cases.
    no_kind = {"layout": "single", "module_style": "self_named"}
    em.row("render", "e01-lib-flag", no_kind, flags="--lib", replay=True)  # D-CG-07
    em.row("render", "e02-lib-flag-beats-define", {**no_kind, "kind": "app"}, flags="--lib",
           expect=resolve({**no_kind, "kind": "lib"}),  # init.rhai runs before --define is applied
           replay=True)
    em.row("build", LONG_NAME, base)  # single layout: a workspace repeats the name in the path
    em.row("build", SNAKE_NAME, base)
    em.row("render", "e05-customize-defaults", {**base, "customize": "true"})
    em.row("render", "e06-toolchain-major-minor", {**base, "rust_toolchain": "1.97"}, replay=True)
    em.row("render", "e07-toolchain-nightly",
           {**base, "kind": "bevy", "rust_toolchain": "nightly-2026-06-10"}, replay=True)

    # v: every value source at once (D-CG-15); test-matrix.sh adds the favorite and value files.
    em.row("sources", "v01-value-sources", {"kind": "app", "layout": "single", "ci": "linux+windows"},
           expect=resolve({**SOURCES_EXPECT}))

    # l, r: lockfile policy (D-TL-15).
    em.row("lock", "l01-lock-single", base)
    em.row("lock", "l02-lock-workspace", {**base, "layout": "workspace"})
    em.row("resolve", "r01-bevy-resolve", {**base, "kind": "bevy"})

    # x: invalid values must abort with a message that names them (D-CG-06). The expected text is
    # a phrase of the error message, searched after the log's `Error` line, because cargo-generate
    # echoes every supplied value before it fails.
    em.row("abort", "x01-bad-advanced-undeclared", {**base, "commit_policy": "always"},
           expect={"error": 'got "always"'})  # undeclared: only pre.rhai can reject it
    em.row("abort", "x02-bad-prompted", {**base, "kind": "game"}, expect={"error": '"game"'})
    # Values v0.2.0 dropped abort like any other invalid value (D-WF-12, D-TL-32, D-CC-08).
    em.row("abort", "x07-dropped-branch-model", {**base, "branch_model": "dev"},
           expect={"error": 'got "dev"'})
    em.row("abort", "x08-dropped-license", {**base, "license": "Prosperity-3.0.0"},
           expect={"error": 'got "Prosperity-3.0.0"'})
    em.row("abort", "x09-dropped-stop-hook", {**base, "stop_hook": "check"},
           expect={"error": 'got "check"'})
    # cargo-generate applies the rust_toolchain regex only to a declared placeholder.
    em.row("abort", "x03-bad-toolchain-undeclared", {**base, "rust_toolchain": "latest"},
           expect={"error": 'got "latest"'})
    # D-TL-01, D-TL-02: nothing older than the floor can build the project.
    em.row("abort", "x04-toolchain-below-edition", {**base, "rust_toolchain": "1.84"},
           expect={"error": "older than 1.85"})
    em.row("abort", "x05-bevy-toolchain-below-bevy",
           {**base, "kind": "bevy", "rust_toolchain": "1.94.1"},
           expect={"error": f"older than {BEVY_RUST_VERSION}"})
    em.row("abort", "x06-rust-version-below-edition",
           {**base, "rust_toolchain": "stable", "rust_version": "1.80"},
           expect={"error": "older than 1.85"})
    # D-CG-13: names that are no valid crate name; each row is named by the bad name itself.
    em.row("abort", "match", base, expect={"error": "is a Rust keyword"})
    em.row("abort", "2048-game", base, expect={"error": "cannot start with a digit"})
    em.row("abort", "MyApp", base, flags="--force", expect={"error": 'import it as "my_app"'})
    em.row("abort", "build", {**base, "kind": "lib"},
           expect={"error": "reserved by Rust, Cargo or Windows"})


if __name__ == "__main__":
    main()
