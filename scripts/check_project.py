"""Static checks on one generated project; nothing is compiled (D-CG-08, D-CG-16).

    python scripts/check_project.py <project_dir> <template_dir> key=value...

The key=value pairs are the resolved options the project was generated with, as
scripts/matrix_rows.py prints them. Every failed check is printed, and the exit code is 1 when
any failed. Validation of settings.json against its JSON schema runs once for all rows, in
scripts/check_schema.py.

Sections, each reported separately:
  hygiene     no Liquid left behind, LF only, no trailing whitespace, no blank-line runs
  provenance  every template file lands where post.rhai puts it, verbatim files byte for byte,
              dropped files are absent, nothing appears that the template does not contain
  syntax      strict JSON and TOML
  files       the files section 4.2 of the spec promises, per option
  manifests   package or workspace shape, the exact lint tables, licence, Bevy deltas, lockfile
  configs     rust-toolchain.toml, rustfmt.toml, clippy.toml, deny.toml, nextest, git files
  justfile    recipes, and the variables with and without CI
  settings    permission rules, Bash/PowerShell mirroring, commit rule, Stop hook, keys
  agents      AGENTS.md, CLAUDE.md and skills: budget, sections, option-dependent text
  recipes     every `just <recipe>` that docs, skills, settings or CI name exists
  ci          ci.yml and dependabot.yml
  baseline    ADR 0001 records every option value

The option-dependent phrases below mirror texts the spec fixes (D-WF-10's step-10 table, section
5.1). When the agent files are reworded on purpose, update them here in the same change.
"""

import argparse
import fnmatch
import json
import os
import pathlib
import re
import subprocess
import sys
import tomllib

OPTIONS = ("kind", "layout", "module_style", "lint_profile", "unsafe_policy", "license",
           "commit_policy", "commit_style", "branch_model", "ci", "stop_hook", "rust_toolchain")
BUILTINS = ("project-name", "crate_name", "crate_type", "authors", "username", "os-arch",
            "is_init", "within_cargo_project")
DERIVED = ("missing_docs", "rust_version", "msrv_job", "template_version", "template_repo")
HOOK_FILES = {"init.rhai", "pre.rhai", "post.rhai", "cargo-generate.toml", ".genignore"}
SKIP_DIRS = {"target", ".git"}
MOVED_TO_MEMBER = ("src", "tests", "benches", "examples", "build.rs")  # D-CG-10

# D-WF-10: the rendered step-10 text per commit policy, and the invariant every variant carries.
COMMIT_POLICY_TEXT = {
    "ask": r"propose the commit message\b.*\bwait",
    "per-feature": r"commit each finished, verified unit\b.*\bwithout asking",
    "never": r"leave (the )?changes in the working tree",
}
NEVER_PUSH = r"never push"

# D-WF-12: the branch model changes step 4 for every model, and step 10 unless commit_policy is
# never (then nothing is committed, so no branch rule applies).
BRANCH_STEP4 = {
    "feature": "4. Prepare: create a `feat/<slug>` branch",
    "dev": "4. Prepare: switch to the `dev` branch",
    "trunk": "4. Prepare: be on the plan's branch",
}
BRANCH_STEP10 = {
    "feature": "On the default branch, make a short-lived branch before the first commit",
    "dev": "Commit only on `dev`, never on the default branch",
    "trunk": "Commit directly on the default branch",
}
# D-WF-12: with `dev`, step 2 (which every tier runs) puts the agent on `dev` before any edit,
# because T0/T1 skip step 4.
BRANCH_STEP2_DEV = "editing anything, be on `dev`"
# D-WF-12: with `trunk`, step 2 puts the agent on the default branch or on the experiment branch
# the task continues, for the same reason.
BRANCH_STEP2_TRUNK = "editing anything, be on the task's branch: the default branch, or the `exp/"
# D-CG-14: step 2 stops on a repository without a first commit, for every option value.
FIRST_COMMIT_RULE = "no commits yet"

# Section 5.1: the headings every AGENTS.md has. `Crates` (workspace) and `Bevy` (kind = bevy)
# depend on options; check_agents tests those.
AGENTS_HEADINGS =("Commands", "How every task runs", "Done means", "Conduct", "Rust", "Tests",
                   "Boundaries", "Where to look", "Known-broken (not gated)", "Gotchas")
AGENTS_MAX_LINES = 150  # D-AG-02
CLAUDE_SECTION_MAX_LINES = 20  # D-AG-02

# D-CC-02 and section 4.4: rules that must be present. Every shell rule is mirrored (D-CC-03).
ALLOW_SHELL = ([f"cargo {v} *" for v in ("check", "clippy", "build", "test", "nextest", "fmt",
                                        "doc", "tree", "metadata", "info", "deny check")]
               + [f"just {r} *" for r in ("verify", "fmt", "fmt-check", "lint", "test",
                                          "test-one", "doc", "deny", "audit", "doctor")]
               + ["just", "git add *", "git mv *", "git switch -c *", "git checkout -b *"])
ALLOW_OTHER = ["Edit(/target/*.log)", "Skill(verify)"] + [f"WebFetch(domain:{d})" for d in (
    "docs.rs", "doc.rust-lang.org", "crates.io", "lib.rs", "rust-lang.github.io", "rustsec.org")]
# Allow pairs that depend on an option: present exactly when the predicate holds.
ALLOW_SHELL_IF = {
    "git switch dev": lambda o: o["branch_model"] == "dev",
    "git switch main": lambda o: o["branch_model"] == "trunk",
    "git switch master": lambda o: o["branch_model"] == "trunk",
    "git switch exp/*": lambda o: o["branch_model"] == "trunk",
    "cargo new crates/*": lambda o: o["layout"] == "workspace",
}
ASK_SHELL = ["git push *", "cargo publish *", "cargo yank *", "cargo owner *", "cargo add *",
             "cargo remove *", "cargo update *", "cargo install *", "cargo run *",
             # The flags that discard work, which the wildcard branch rules would otherwise allow
             "git switch *--discard-changes*", "git switch *--force*", "git switch -f*",
             "git switch * -f*", "git switch * -C*", "git checkout *--force*",
             "git checkout -f*", "git checkout * -f*"]
ASK_SHELL_BEVY = ["just dev *"]  # D-TL-28: a rule matches what Claude writes, not what just runs
ASK_OTHER = [f"Edit({p})" for p in (".github/workflows/**", "clippy.toml", "rustfmt.toml",
                                    "deny.toml", "rust-toolchain.toml", "justfile")]
DENY_OTHER = ["Read(.env)", "Read(.env.*)", "Read(!.env.example)",
              "Read(~/.cargo/credentials.toml)", "Read(~/.cargo/credentials)", "Edit(Cargo.lock)"]
NEVER_RULES = ("cargo bench", "cargo machete", "just check")  # deliberately absent
LAUNCH_RULES = ("cargo run", "just dev")  # only ever in ask (D-CC-02, D-TL-28)
COMMIT_RULE_LIST = {"ask": "ask", "per-feature": "allow", "never": "deny"}
SETTINGS_KEYS = {"$schema", "permissions", "worktree", "extraKnownMarketplaces",
                 "enabledPlugins", "hooks"}  # D-CC-01: nothing personal, no model or mode
SCHEMA_URL = "https://json.schemastore.org/claude-code-settings.json"
# D-CC-08: the script always formats, so it takes no arguments (the prototype's --fmt is gone).
STOP_CHECK_COMMAND = r'bash "\$\{CLAUDE_PROJECT_DIR\}/\.claude/hooks/stop-check\.sh"'

# D-TL-13 and D-TL-14.
RECIPES = {"default", "verify", "fmt", "fmt-check", "lint", "test", "test-one", "doc", "deny",
           "audit", "doctor", "setup", "install-hooks"}

# D-TL-32: the manifest field each licence uses. Prosperity-3.0.0 is not an SPDX identifier (it is
# absent from SPDX license-list-data 3.29.0, checked 2026-10-02, although the spec says otherwise),
# so Cargo gets `license-file = "LICENSE.md"` for it instead of `license`.
LICENSE_KEY = {"Prosperity-3.0.0": "license-file"}

BEVY_DEV_FEATURE = ["bevy/dynamic_linking", "bevy/bevy_dev_tools", "bevy/track_location"]
BEVY_PROFILES = {  # D-TL-28
    "dev": {"opt-level": 1, "package": {"*": {"opt-level": 3, "debug": "line-tables-only"},
                                        "wgpu-types": {"debug-assertions": False}}},
    "release": {"codegen-units": 1, "lto": "thin"},
    "ci": {"inherits": "dev", "opt-level": 0, "debug": "line-tables-only", "codegen-units": 4,
           "package": {"*": {"opt-level": 0}}},
}
BEVY_APT = ("libasound2-dev", "libudev-dev", "libwayland-dev", "libxkbcommon-dev")


def expected_lints(o):
    """The lint tables of D-TL-05, exactly, for one set of options."""
    kind, strict = o["kind"], o["lint_profile"] == "strict"
    group = {"level": "warn", "priority": -1}
    rust = {"unsafe_code": o["unsafe_policy"]}  # D-TL-10
    if kind == "lib":
        rust["missing_docs"] = "warn"
    rust.update(missing_debug_implementations="warn", unreachable_pub="warn",
                unused_qualifications="warn", unused_lifetimes="warn",
                redundant_lifetimes="warn", rust_2018_idioms=group)
    if kind == "bevy":
        rust["elided_lifetimes_in_paths"] = "allow"  # D-TL-06
    clippy = {}
    if strict:
        clippy.update(pedantic=group, must_use_candidate="allow", similar_names="allow",
                      too_many_lines="allow")
        if kind != "lib":
            clippy.update(missing_errors_doc="allow", missing_panics_doc="allow")
    else:
        clippy.update(wildcard_imports="warn", enum_glob_use="warn")
    for lint in ("dbg_macro", "todo", "unimplemented", "unwrap_used", "print_stdout",
                 "print_stderr", "exit", "allow_attributes", "allow_attributes_without_reason",
                 "undocumented_unsafe_blocks", "unused_result_ok"):
        clippy[lint] = "warn"
    clippy[module_lint(o)] = "warn"  # D-MO-01
    if kind == "bevy":
        clippy.update(too_many_arguments="allow", type_complexity="allow")
        if strict:
            clippy.update(needless_pass_by_value="allow", cast_precision_loss="allow",
                          cast_possible_truncation="allow", cast_sign_loss="allow",
                          cast_possible_wrap="allow")
    return {"rust": rust, "clippy": clippy}


def module_lint(o, other=False):
    mod_rs = (o["module_style"] == "mod_rs") != other
    return "self_named_module_files" if mod_rs else "mod_module_files"


class Project:
    def __init__(self, root, template, opt):
        self.root = root
        self.template = template
        self.o = opt
        self.name = root.name
        self.ws = opt["layout"] == "workspace"
        self.member = f"crates/{self.name}/" if self.ws else ""
        self.errors = []
        self.section = ""

    def fail(self, msg):
        self.errors.append(f"[{self.section}] {msg}")

    def exists(self, rel):
        return (self.root / rel).exists()

    def files(self):
        for p in sorted(self.root.rglob("*")):
            rel = p.relative_to(self.root)
            if p.is_file() and not set(rel.parts) & SKIP_DIRS:
                yield rel.as_posix(), p

    def text(self, rel, required=True):
        p = self.root / rel
        if not p.is_file():
            if required:
                self.fail(f"{rel}: missing")
            return None
        return p.read_bytes().decode("utf-8", errors="replace")

    def toml(self, rel, required=True):
        t = self.text(rel, required)
        if t is None:
            return None
        try:
            return tomllib.loads(t)
        except tomllib.TOMLDecodeError:
            return None  # reported by the syntax section

    def expect(self, cond, msg):
        if not cond:
            self.fail(msg)
        return cond


def lookup(table, dotted):
    for key in dotted.split("."):
        if not isinstance(table, dict) or key not in table:
            return None
        table = table[key]
    return table


def strip_comments(md):
    return re.sub(r"<!--.*?-->", "", md, flags=re.S)


FENCE = re.compile(r"^(```|~~~)[^\n]*\n.*?^\1[ \t]*$", re.S | re.M)


def code_snippets(md):
    """Fenced blocks and inline code spans of a Markdown text."""
    for m in FENCE.finditer(md):
        yield m.group(0)
    for m in re.finditer(r"`([^`\n]+)`", FENCE.sub("", md)):
        yield m.group(1)


def prose(md):
    """Markdown with comments, fenced blocks and code spans removed."""
    return re.sub(r"`[^`\n]*`", "", FENCE.sub("", strip_comments(md)))


def recipes_named(text, code_only=True):
    """`just <recipe>` where `just` is the command, so `cargo install just x` is not a recipe.

    Flags (`just --list`) and placeholders (`just <recipe>`) are skipped.
    """
    command = re.compile(r"(?:^|[;&|(])[ \t]*(?:\$[ \t]+)?just[ \t]+([^\s`)]+)", re.M)
    for snippet in code_snippets(text) if code_only else [text]:
        for m in command.finditer(snippet):
            tok = m.group(1)
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", tok):
                yield tok


# --- hygiene -------------------------------------------------------------------------------------

def check_hygiene(p, template_vars, rendered):
    names = "|".join(re.escape(v) for v in sorted(template_vars, key=len, reverse=True))
    leak = re.compile(r"\{\{-?\s*(" + names + r")\s*(\|[^}]*)?-?\}\}")
    for rel, path in p.files():
        data = path.read_bytes()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if "{%" in text:
            p.fail(f"{rel}: Liquid tag left in the output")
        m = leak.search(text)
        if m:
            p.fail(f"{rel}: unrendered template variable {m.group(0)}")
        if b"\r" in data:
            p.fail(f"{rel}: CR line endings (D-TL-20)")
        bad = [n for n, line in enumerate(text.split("\n"), 1) if line != line.rstrip(" \t")]
        if bad and not rel.split("/")[-1].startswith("LICENSE"):  # licence texts stay verbatim
            p.fail(f"{rel}: trailing whitespace on line(s) {bad[:5]} (often a variable that "
                   "rendered empty)")
        if rel in rendered:
            if text and not text.endswith("\n"):
                p.fail(f"{rel}: no final newline")
            if text.endswith("\n\n"):
                p.fail(f"{rel}: blank line(s) at the end (Liquid whitespace control)")
            if "\n\n\n" in text:
                n = text[: text.index("\n\n\n")].count("\n") + 2
                p.fail(f"{rel}:{n}: two or more blank lines in a row (Liquid whitespace control)")


# --- provenance ----------------------------------------------------------------------------------

def is_rendered(rel, include):
    """gitignore-style match against cargo-generate's include list (D-CG-08)."""
    for pat in include:
        anchored = pat.startswith("/") or "/" in pat.rstrip("/")
        pat = pat.lstrip("/")
        if anchored:
            if fnmatch.fnmatchcase(rel, pat) or rel.startswith(pat.rstrip("/") + "/"):
                return True
        elif any(fnmatch.fnmatchcase(part, pat) for part in rel.split("/")):
            return True
    return False


def destination(rel, p):
    """Where template file `rel` lands, and why it is dropped (None when kept)."""
    o = p.o
    out = rel[: -len(".liquid")] if rel.endswith(".liquid") else rel
    out = out.replace("{{project-name}}", p.name).replace("{{crate_name}}",
                                                           p.name.replace("-", "_"))
    if p.ws and out.split("/")[0] in MOVED_TO_MEMBER:
        out = p.member + out
    lic = o["license"]
    rules = [
        (out.endswith("src/main.rs") and o["kind"] == "lib",
         "kind = lib has no main.rs (D-MO-09)"),
        (out.startswith("crates/") and not p.ws, "layout = single has no crates/ (D-MO-06)"),
        (out.startswith(".claude/hooks/") and out != ".claude/hooks/stop-check.sh",
         "the only hook script is stop-check.sh (D-CC-08 dropped the per-edit formatter)"),
        (out == ".claude/hooks/stop-check.sh" and o["stop_hook"] != "check",
         f"stop_hook = {o['stop_hook']} (D-CC-08)"),
        (out.startswith(".github/") and o["ci"] == "none", "ci = none (D-TL-24)"),
        (out == "LICENSE-MIT" and lic not in ("MIT", "MIT OR Apache-2.0"),
         f"license = {lic} (D-TL-32)"),
        (out == "LICENSE-APACHE" and lic not in ("Apache-2.0", "MIT OR Apache-2.0"),
         f"license = {lic} (D-TL-32)"),
        (out == "LICENSE-PROSPERITY.md" and lic != "Prosperity-3.0.0",
         f"license = {lic} (D-TL-32)"),
    ]
    for dropped, why in rules:
        if dropped:
            return out, why
    if out == "LICENSE-PROSPERITY.md":
        out = "LICENSE.md"  # post.rhai renames it (section 4.1)
    return out, None


def check_provenance(p, include):
    produced = set()
    for src in sorted(p.template.rglob("*")):
        parts = src.relative_to(p.template).parts
        rel = "/".join(parts)
        if not src.is_file() or rel in HOOK_FILES or set(parts) & SKIP_DIRS:
            continue
        out, dropped = destination(rel, p)
        if dropped:
            if p.exists(out):
                p.fail(f"{out}: present, but {dropped}")
            continue
        produced.add(out)
        if not p.exists(out):
            p.fail(f"{out}: missing (from template/{rel})")
            continue
        raw = rel[: -len(".liquid")] if rel.endswith(".liquid") else rel
        if not is_rendered(raw, include) and (p.root / out).read_bytes() != src.read_bytes():
            p.fail(f"{out}: differs from template/{rel}; files outside `include` are copied "
                   "byte for byte (D-CG-08)")
    for rel, _ in p.files():
        if rel not in produced:
            p.fail(f"{rel}: not from the template (stray file)")


# --- syntax --------------------------------------------------------------------------------------

def check_syntax(p):
    for rel, path in p.files():
        if rel.endswith(".json"):
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except (ValueError, UnicodeDecodeError) as e:
                p.fail(f"{rel}: invalid JSON: {e} (D-CG-12)")
        elif rel.endswith(".toml") or rel == "Cargo.lock":
            try:
                tomllib.loads(path.read_text(encoding="utf-8"))
            except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
                p.fail(f"{rel}: invalid TOML: {e}")


# --- files ---------------------------------------------------------------------------------------

def check_files(p):
    o, m = p.o, p.member
    always = [".claude/settings.json", ".claude/skills/verify/SKILL.md",
              ".claude/skills/feature/SKILL.md", ".config/nextest.toml", ".githooks/pre-commit",
              "docs/dev/workflow.md", "docs/dev/rust-conventions.md",
              "docs/decisions/0001-template-baseline.md", ".editorconfig", ".gitattributes",
              ".gitignore", "AGENTS.md", "CLAUDE.md", "README.md", "CHANGELOG.md", "Cargo.toml",
              "clippy.toml", "deny.toml", "rustfmt.toml", "rust-toolchain.toml", "justfile",
              m + "src/lib.rs", m + "tests/it/main.rs"]
    for rel in always:
        p.expect(p.exists(rel), f"{rel}: missing (section 4.2)")
    want = {
        m + "src/main.rs": o["kind"] != "lib",
        "Cargo.lock": False,  # D-TL-38, D-TL-15: the first cargo command writes it
        ".github/workflows/ci.yml": o["ci"] != "none",
        ".github/dependabot.yml": o["ci"] != "none",
        ".github/ISSUE_TEMPLATE/finding.md": o["ci"] != "none",  # D-WF-19
        ".github": o["ci"] != "none",
        ".claude/hooks/stop-check.sh": o["stop_hook"] == "check",
        ".claude/hooks": o["stop_hook"] == "check",
        "crates": p.ws,
        f"crates/{p.name}/Cargo.toml": p.ws,
        "src": not p.ws,
        "tests": not p.ws,
        "LICENSE-MIT": o["license"] in ("MIT", "MIT OR Apache-2.0"),
        "LICENSE-APACHE": o["license"] in ("Apache-2.0", "MIT OR Apache-2.0"),
        "LICENSE.md": o["license"] == "Prosperity-3.0.0",
    }
    for rel, present in want.items():
        if p.exists(rel) != present:
            p.fail(f"{rel}: {'missing' if present else 'present'}, expected "
                   f"{'present' if present else 'absent'} for these options")
    never = (".claude/hooks/fmt-rust.sh", ".mcp.json", "CLAUDE.local.md",
             ".claude/settings.local.json", ".cargo/config.toml", "LICENSE-PROSPERITY.md")
    for rel in never:
        p.expect(not p.exists(rel), f"{rel}: must never be generated")
    for rel, _ in p.files():
        if rel.endswith((".liquid", ".rhai")) or rel == "cargo-generate.toml":
            p.fail(f"{rel}: template machinery leaked into the project")


# --- manifests -----------------------------------------------------------------------------------

def norm_lint(v):
    if isinstance(v, dict):
        if set(v) == {"level"}:
            return v["level"]
        return {"level": v.get("level"), "priority": v.get("priority", 0)}
    return v


def compare(p, what, got, want):
    for key in sorted(set(got) | set(want)):
        if key not in got:
            p.fail(f"{what}: missing {key} = {want[key]!r}")
        elif key not in want:
            p.fail(f"{what}: unexpected {key} = {got[key]!r}")
        elif got[key] != want[key]:
            p.fail(f"{what}: {key} = {got[key]!r}, expected {want[key]!r}")


def check_manifests(p):
    o, name = p.o, p.name
    raw = p.text("Cargo.toml")
    root = p.toml("Cargo.toml")
    if root is None:
        return
    member, deps, features, dev_deps = None, {}, {}, {}
    if p.ws:
        ws = root.get("workspace", {})
        p.expect("package" not in root, "Cargo.toml: a workspace root must be virtual (D-MO-06)")
        p.expect(ws.get("resolver") == "3",
                 'Cargo.toml: [workspace] resolver must be "3" (D-TL-03)')
        p.expect(ws.get("members") == ["crates/*"], 'Cargo.toml: members must be ["crates/*"]')
        p.expect("default-members" not in ws,
                 "Cargo.toml: default-members must not be set (D-TL-33)")
        p.expect("default-members" in raw,
                 "Cargo.toml: the commented default-members stanza is missing (D-TL-33)")
        pkg = ws.get("package", {})
        lints = ws.get("lints", {})
        member = p.toml(f"crates/{name}/Cargo.toml")
        if member is not None:
            mp = member.get("package", {})
            p.expect(mp.get("name") == name, f"member manifest: name = {mp.get('name')!r}")
            inherit = ["edition", "rust-version", "publish", "version"]
            license_key = LICENSE_KEY.get(o["license"], "license")
            if o["license"] != "proprietary":
                inherit.append(license_key)
            for key in inherit:
                p.expect(mp.get(key) == {"workspace": True},
                         f"member manifest: {key} must be {{ workspace = true }}")
            for key in {"license", "license-file"} - set(inherit):
                p.expect(key not in mp, f"member manifest: no {key} with license = {o['license']}")
            p.expect(member.get("lints") == {"workspace": True},
                     "member manifest: [lints] must be exactly workspace = true (D-TL-04)")
            p.expect("profile" not in member, "member manifest: profiles belong at the root")
            deps, features = member.get("dependencies", {}), member.get("features", {})
            dev_deps = member.get("dev-dependencies", {})
    else:
        p.expect("workspace" not in root, "Cargo.toml: layout = single has no [workspace]")
        pkg = root.get("package", {})
        lints = root.get("lints", {})
        p.expect(pkg.get("name") == name,
                 f"Cargo.toml: package name {pkg.get('name')!r} != {name!r}")
        deps, features = root.get("dependencies", {}), root.get("features", {})
        dev_deps = root.get("dev-dependencies", {})
    where = "[workspace.package]" if p.ws else "[package]"
    p.expect(pkg.get("edition") == "2024", f"{where}: edition must be 2024 (D-TL-03)")
    p.expect(pkg.get("rust-version") == o["rust_version"],
             f"{where}: rust-version = {pkg.get('rust-version')!r}, expected "
             f"{o['rust_version']!r} (D-TL-02)")
    p.expect(pkg.get("publish") is False, f"{where}: publish must be false (D-TL-31)")
    want = {"license": None, "license-file": None}
    if o["license"] != "proprietary":
        key = LICENSE_KEY.get(o["license"], "license")
        want[key] = "LICENSE.md" if key == "license-file" else o["license"]
    for key, value in want.items():
        p.expect(pkg.get(key) == value,
                 f"{where}: {key} = {pkg.get(key)!r}, expected {value!r} (D-TL-32)")

    p.expect(set(lints) == {"rust", "clippy"},
             f"lints: tables {sorted(lints)}, expected rust and clippy only")
    want = expected_lints(o)
    for group in ("rust", "clippy"):
        got = {k: norm_lint(v) for k, v in lints.get(group, {}).items()}
        expected = {k: norm_lint(v) for k, v in want[group].items()}
        compare(p, f"lints.{group} (D-TL-05)", got, expected)

    if p.ws and member is None:
        return
    # D-TL-36: the binary is declared and never built as a test harness; a library has none.
    bins = (member if p.ws else root).get("bin", [])
    if o["kind"] == "lib":
        p.expect(not bins, "manifest: a library declares no [[bin]] (D-MO-09)")
    else:
        p.expect(bins == [{"name": name, "path": "src/main.rs", "test": False}],
                 f"manifest: [[bin]] must be exactly name = {name!r}, path = \"src/main.rs\", "
                 "test = false (D-TL-36)")
    # D-TL-38: the error crates from the start, bevy for its kind, and nothing else; in a
    # workspace the versions live at the root and the member inherits them (D-MO-06).
    want_deps = {"thiserror"} | ({"anyhow"} if o["kind"] != "lib" else set())
    if o["kind"] == "bevy":
        want_deps.add("bevy")
    p.expect(set(deps) == want_deps,
             f"dependencies {sorted(deps)}, expected {sorted(want_deps)} (D-TL-38, D-TL-28)")
    p.expect(not dev_deps, "the skeleton has no dev-dependencies")
    if p.ws:
        for dep in sorted(want_deps & set(deps)):
            p.expect(deps[dep] == {"workspace": True},
                     f"member manifest: {dep} must be {{ workspace = true }} (D-MO-06)")
            p.expect(lookup(root, f"workspace.dependencies.{dep}") is not None,
                     f"Cargo.toml: no [workspace.dependencies] entry for {dep} (D-MO-06)")
    if o["kind"] == "bevy":
        p.expect(sorted(features.get("dev", [])) == sorted(BEVY_DEV_FEATURE),
                 f"bevy: features.dev = {features.get('dev')!r}, expected {BEVY_DEV_FEATURE}")
        p.expect("dev" not in features.get("default", []),
                 "bevy: the dev feature must stay out of default (D-TL-28)")
        compare(p, "bevy profiles (D-TL-28)", root.get("profile", {}), BEVY_PROFILES)
    else:
        p.expect("profile" not in root, "app and lib use Cargo's default profiles (D-TL-27)")


# --- configs -------------------------------------------------------------------------------------

def check_configs(p):
    o = p.o
    tc = p.toml("rust-toolchain.toml")
    if tc is not None:
        t = tc.get("toolchain", {})
        p.expect(t.get("channel") == o["rust_toolchain"],
                 f"rust-toolchain.toml: channel = {t.get('channel')!r}, expected "
                 f"{o['rust_toolchain']!r} (D-TL-01)")
        p.expect(t.get("profile") == "minimal", "rust-toolchain.toml: profile must be minimal")
        p.expect(sorted(t.get("components", [])) == ["clippy", "rust-analyzer", "rustfmt"],
                 "rust-toolchain.toml: components must be rustfmt, clippy, rust-analyzer")
        extra = sorted(set(t) - {"channel", "profile", "components"})
        p.expect(not extra, f"rust-toolchain.toml: unexpected keys {extra}")
    fmt = p.toml("rustfmt.toml")
    if fmt is not None:
        p.expect(fmt == {"style_edition": "2024"},
                 f'rustfmt.toml must hold only style_edition = "2024" (D-TL-11), got {fmt}')
    clippy = p.toml("clippy.toml")
    if clippy is not None:
        for key in ("allow-unwrap-in-tests", "allow-expect-in-tests", "allow-print-in-tests"):
            p.expect(clippy.get(key) is True, f"clippy.toml: {key} must be true (D-TL-08)")
        for key in ("msrv", "allow-dbg-in-tests"):
            p.expect(key not in clippy, f"clippy.toml: {key} must not be set (D-TL-08)")
    deny = p.toml("deny.toml")
    if deny is not None:
        for dotted, value in (("graph.all-features", True),
                              ("advisories.unmaintained", "workspace"),
                              ("advisories.yanked", "deny"),
                              ("licenses.private.ignore", True),
                              ("licenses.unused-allowed-license", "allow"),
                              ("licenses.confidence-threshold", 0.93),
                              ("bans.multiple-versions", "warn"),
                              ("bans.wildcards", "deny"),
                              ("bans.allow-wildcard-paths", True),
                              ("sources.unknown-registry", "deny"),
                              ("sources.unknown-git", "deny")):
            got = lookup(deny, dotted)
            p.expect(got == value,
                     f"deny.toml: {dotted} = {got!r}, expected {value!r} (D-TL-18)")
    nextest = p.toml(".config/nextest.toml")
    if nextest is not None:
        p.expect(lookup(nextest, "profile.ci.fail-fast") is False,
                 "nextest: [profile.ci] fail-fast must be false (D-TL-16)")
        p.expect(lookup(nextest, "profile.ci.failure-output") == "immediate-final",
                 'nextest: [profile.ci] failure-output must be "immediate-final" (D-TL-16)')
        p.expect("nextest-version" not in nextest, "nextest: no nextest-version key (D-TL-16)")
        p.expect(lookup(nextest, "profile.default.junit.path") == "junit.xml",
                 'nextest: [profile.default.junit] path must be "junit.xml" (D-TL-16)')
        p.expect(lookup(nextest, "profile.ci.slow-timeout")
                 == {"period": "60s", "terminate-after": 5},
                 "nextest: [profile.ci] slow-timeout must end a hung test (D-TL-16, D-TL-24)")
    attrs = p.text(".gitattributes")
    if attrs is not None:
        lines = set(attrs.splitlines())
        for line in ("* text=auto eol=lf", "*.rs diff=rust", "*.cmd text eol=crlf",
                     "*.bat text eol=crlf"):
            p.expect(line in lines, f".gitattributes: missing `{line}` (D-TL-20)")
    ignore = p.text(".gitignore")
    if ignore is not None:
        lines = {line.strip() for line in ignore.splitlines()}
        p.expect(lines & {"/target", "/target/"}, ".gitignore: missing /target (D-TL-22)")
        for line in ("**/.claude/settings.local.json", "CLAUDE.local.md", ".claude/worktrees/",
                     ".claude/agent-memory-local/", ".claude/scheduled_tasks.json",
                     ".claude/scheduled_tasks.lock"):
            p.expect(line in lines, f".gitignore: missing {line} (D-CC-13)")
        p.expect(not lines & {"Cargo.lock", "/Cargo.lock"},
                 ".gitignore: Cargo.lock is committed (D-TL-22)")
    ec = p.text(".editorconfig")
    if ec is not None:
        p.expect(re.search(r"^root\s*=\s*true\s*$", ec, re.M),
                 ".editorconfig: root = true (D-TL-21)")
    hook = p.text(".githooks/pre-commit")
    if hook is not None:
        p.expect("cargo fmt --all --check" in hook,
                 ".githooks/pre-commit must run cargo fmt --all --check (D-TL-30)")
    changelog = p.text("CHANGELOG.md")
    if changelog is not None:
        p.expect("## [Unreleased]" in changelog, "CHANGELOG.md: no ## [Unreleased] (D-TL-31)")


# --- justfile ------------------------------------------------------------------------------------

def run_just(p, *args, ci=False):
    env = {k: v for k, v in os.environ.items() if k != "CI"}
    if ci:
        env["CI"] = "true"
    return subprocess.run(["just", "--justfile", str(p.root / "justfile"),
                           "--working-directory", str(p.root), *args],
                          capture_output=True, text=True, env=env, check=False)


def just_recipes(p):
    r = run_just(p, "--summary")
    if r.returncode != 0:
        p.fail(f"justfile: `just --summary` failed: {r.stderr.strip()[:300]}")
        return None
    return set(r.stdout.split())


def check_justfile(p, recipes):
    o = p.o
    text = p.text("justfile")
    if text is None or recipes is None:
        return
    want = RECIPES | ({"dev"} if o["kind"] == "bevy" else set())
    for r in sorted(want - recipes):
        p.fail(f"justfile: no `{r}` recipe (D-TL-13)")
    p.expect("check" not in recipes, "justfile: there is no `check` recipe (D-TL-14)")
    p.expect(o["kind"] == "bevy" or "dev" not in recipes, "justfile: `dev` is a bevy recipe")
    p.expect("powershell.exe" in text,
             "justfile: the [windows] PowerShell shell is missing (D-TL-13)")
    # D-TL-12: the gate recipes deny warnings through build.warnings, the exploratory ones do not.
    # `just --evaluate` does not show attributes, so the text is checked.
    deny_env = '[env("CARGO_BUILD_WARNINGS", "deny")]'
    for recipe in ("lint", "test", "doc", "test-one", "dev"):
        if recipe not in recipes:
            continue
        has = re.search(rf"^{re.escape(deny_env)}\n{re.escape(recipe)}(?:[ \t][^:\n]*)?:", text,
                        re.M)
        want = recipe in ("lint", "test", "doc")
        p.expect(bool(has) == want,
                 f"justfile: `{recipe}` {'lacks' if want else 'carries'} {deny_env} (D-TL-12)")
    p.expect(re.search(r"^verify: fmt-check lint doc deny test$", text, re.M),
             "justfile: `verify` must run fmt-check lint doc deny test, the tests last (D-TL-14)")
    for n, line in enumerate(text.splitlines(), 1):
        if re.match(r"\s+cargo nextest run\b", line) and "--tests" not in line:
            p.fail(f"justfile:{n}: `cargo nextest run` without --tests (D-TL-36)")
    p.expect("--hide-inclusion-graph" in text,
             "justfile: `deny` must hide cargo-deny's inclusion graphs (D-TL-18)")
    p.expect(not re.search(r"\bRUSTFLAGS\b", text), "justfile: never RUSTFLAGS (D-TL-12)")
    gate = re.compile(r"\s+cargo (clippy|nextest run|test|doc|check)\b")
    for n, line in enumerate(text.splitlines(), 1):
        if gate.match(line) and "--workspace" not in line:
            p.fail(f"justfile:{n}: cargo command without --workspace (D-TL-33)")
    bevy = o["kind"] == "bevy"
    expected = {
        False: {"locked": "", "RUSTDOCFLAGS": "-D warnings", "lint_features": "--all-features",
                "test_features": "" if bevy else "--all-features"},
        True: {"locked": "--locked"},
    }
    if bevy:
        expected[False].update(cargo_profile="", nextest_profile="")
        expected[True].update(cargo_profile="--profile ci", nextest_profile="--cargo-profile ci")
    for ci, values in expected.items():
        r = run_just(p, "--evaluate", ci=ci)
        if not p.expect(r.returncode == 0,
                        f"justfile: `just --evaluate` failed: {r.stderr.strip()[:200]}"):
            continue
        # One `name := "value"` line per variable; the values here contain no quotes or escapes.
        got = dict(re.findall(r'^(\S+)\s*:=\s*"(.*)"\s*$', r.stdout, re.M))
        for var, want_value in values.items():
            p.expect(got.get(var) == want_value,
                     f"justfile: {var} = {got.get(var)!r} with CI {'set' if ci else 'unset'}, "
                     f"expected {want_value!r} (D-TL-12, D-TL-15, D-WF-06)")


# --- settings ------------------------------------------------------------------------------------

def check_settings(p):
    o = p.o
    t = p.text(".claude/settings.json")
    if t is None:
        return
    try:
        s = json.loads(t)
    except ValueError:
        return  # reported by the syntax section
    p.expect(s.get("$schema") == SCHEMA_URL, f"settings: $schema must be {SCHEMA_URL}")
    extra = set(s) - SETTINGS_KEYS
    p.expect(not extra, f"settings: unexpected keys {sorted(extra)} (D-CC-01)")
    p.expect(s.get("worktree") == {"baseRef": "head"},
             'settings: worktree.baseRef must be "head" (D-CC-12)')
    p.expect(lookup(s, "enabledPlugins") == {"rust-analyzer-lsp@claude-plugins-official": True},
             "settings: enabledPlugins must enable rust-analyzer-lsp@claude-plugins-official "
             "(D-CC-01)")
    p.expect(lookup(s, "extraKnownMarketplaces.claude-plugins-official.source")
             == {"source": "github", "repo": "anthropics/claude-plugins-official"},
             "settings: extraKnownMarketplaces must name the official marketplace (D-CC-01)")
    perms = s.get("permissions", {})
    lists = {k: perms.get(k, []) for k in ("allow", "ask", "deny")}
    p.expect(set(perms) <= {"allow", "ask", "deny"},
             f"settings: unexpected permissions keys {sorted(perms)}")
    for kind, rules in lists.items():
        bash = {r[5:-1] for r in rules if r.startswith("Bash(")}
        ps = {r[11:-1] for r in rules if r.startswith("PowerShell(")}
        for c in sorted(bash - ps):
            p.fail(f"settings: {kind} has Bash({c}) without PowerShell({c}) (D-CC-03)")
        for c in sorted(ps - bash):
            p.fail(f"settings: {kind} has PowerShell({c}) without Bash({c}) (D-CC-03)")
        for rule in rules:
            content = rule.partition("(")[2].rstrip(")")
            for never in NEVER_RULES:
                if content.startswith(never):
                    p.fail(f"settings: {rule} must not be listed (D-CC-02)")
    ask_shell = ASK_SHELL + (ASK_SHELL_BEVY if o["kind"] == "bevy" else [])
    required = {"allow": [f"Bash({c})" for c in ALLOW_SHELL] + ALLOW_OTHER,
                "ask": [f"Bash({c})" for c in ask_shell] + ASK_OTHER,
                "deny": DENY_OTHER}
    for kind, rules in required.items():
        for rule in rules:
            p.expect(rule in lists[kind], f"settings: {kind} lacks {rule} (D-CC-02)")
    for command, wanted in ALLOW_SHELL_IF.items():
        has = f"Bash({command})" in lists["allow"]
        p.expect(has == wanted(o),
                 f"settings: allow {'has' if has else 'lacks'} Bash({command}) with these options "
                 "(D-CC-02)")
    for kind in ("allow", "deny"):
        for rule in lists[kind]:
            content = rule.partition("(")[2].rstrip(")")
            if content.startswith(LAUNCH_RULES):
                p.fail(f"settings: {rule} in {kind}; launching the program is only ever an ask "
                       "rule (D-CC-02, D-TL-28)")
    target = COMMIT_RULE_LIST[o["commit_policy"]]
    for kind, rules in lists.items():
        has = "Bash(git commit *)" in rules and "PowerShell(git commit *)" in rules
        if has != (kind == target):
            p.fail(f"settings: git commit rule {'in' if has else 'not in'} {kind}; commit_policy = "
                   f"{o['commit_policy']} puts it in {target} only (D-WF-10)")

    hooks = s.get("hooks")
    if o["stop_hook"] == "off":
        p.expect(hooks is None, 'settings: stop_hook = off omits the "hooks" key (section 4.4)')
    elif p.expect(isinstance(hooks, dict) and set(hooks) == {"Stop"},
                  f"settings: hooks must hold exactly one Stop entry, got {hooks!r} (D-CC-08)"):
        groups = hooks["Stop"]
        handler = None
        if p.expect(isinstance(groups, list) and len(groups) == 1 and set(groups[0]) == {"hooks"}
                    and len(groups[0]["hooks"]) == 1,
                    "settings: exactly one Stop handler, because matching hooks run in parallel "
                    "(D-CC-08)"):
            handler = groups[0]["hooks"][0]
        if handler is not None and o["stop_hook"] == "fmt":
            p.expect(handler.get("type") == "command" and handler.get("command") == "cargo"
                     and handler.get("args") == ["fmt", "--all"],
                     "settings: stop_hook = fmt is the exec-form handler cargo [fmt, --all] "
                     "(D-CC-08)")
        elif handler is not None:
            p.expect(handler.get("type") == "command" and "args" not in handler
                     and re.fullmatch(STOP_CHECK_COMMAND, handler.get("command", "")),
                     'settings: stop_hook = check runs bash "${CLAUDE_PROJECT_DIR}/.claude/hooks/'
                     f'stop-check.sh", got {handler.get("command")!r} (D-CC-08)')


# --- agent files ---------------------------------------------------------------------------------

def frontmatter(md):
    m = re.match(r"---\n(.*?)\n---\n", md, re.S)
    if not m:
        return None
    fields = {}
    for line in m.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            fields[key.strip()] = value.strip().strip('"')
    return fields


def check_block_comments(p, rel, md):
    """Claude Code strips only block-level HTML comments (D-AG-05)."""
    for m in re.finditer(r"<!--.*?-->", md, re.S):
        start = md.rfind("\n", 0, m.start()) + 1
        end = md.find("\n", m.end())
        end = len(md) if end < 0 else end
        if md[start:m.start()].strip() or md[m.end():end].strip():
            line = md.count("\n", 0, m.start()) + 1
            p.fail(f"{rel}:{line}: an HTML comment must stand on its own lines, or Claude reads it")


def check_visible_text(p, rel, md, skip_first_line=False):
    body = md.split("\n", 1)[1] if skip_first_line and "\n" in md else md
    for mention in re.findall(r"(?:^|\s)(@[^\s]+)", prose(body)):
        p.fail(f"{rel}: bare {mention} outside backticks is read as an import (section 6.4)")
    for did in sorted(set(re.findall(r"\bD-[A-Z]{2}-\d{2}\b", strip_comments(md)))):
        p.fail(f"{rel}: decision ID {did} outside an HTML comment costs tokens (D-DL-03)")


def check_agents(p):
    o = p.o
    agents = p.text("AGENTS.md")
    if agents is not None:
        n = len(agents.splitlines())
        p.expect(n <= AGENTS_MAX_LINES,
                 f"AGENTS.md: {n} lines, budget {AGENTS_MAX_LINES} (D-AG-02)")
        headings = set(re.findall(r"^## (.+?)\s*$", agents, re.M))
        for h in sorted(set(AGENTS_HEADINGS) - headings):
            p.fail(f"AGENTS.md: no `## {h}` section (section 5.1)")
        for h, on in {"Crates": p.ws, "Bevy": o["kind"] == "bevy"}.items():
            if (h in headings) != on:
                p.fail(f"AGENTS.md: `## {h}` section {'missing' if on else 'present'} "
                       "(section 5.1)")
        text = strip_comments(agents)
        low = text.lower()
        p.expect(module_lint(o) in text,
                 f"AGENTS.md: does not name the {module_lint(o)} lint (D-MO-01)")
        p.expect(module_lint(o, other=True) not in text,
                 f"AGENTS.md: names {module_lint(o, other=True)}, the other style's lint")
        for policy, pattern in COMMIT_POLICY_TEXT.items():
            if bool(re.search(pattern, low)) != (policy == o["commit_policy"]):
                p.fail(f"AGENTS.md: step-10 text for commit_policy = {policy} "
                       f"{'missing' if policy == o['commit_policy'] else 'present'} (D-WF-10)")
        p.expect(re.search(NEVER_PUSH, low),
                 "AGENTS.md: the never-push invariant is missing (D-WF-10)")
        branch = o["branch_model"]
        p.expect(("feat/" in text) == (branch == "feature"),
                 "AGENTS.md: `feat/<slug>` branches belong to branch_model = feature (D-WF-12)")
        if branch == "dev":
            p.expect("`dev`" in text,
                     "AGENTS.md: branch_model = dev must name the `dev` branch (D-WF-12)")
        # The default branch is never named: on a machine with init.defaultBranch unset it is
        # master (D-CG-14).
        for model, needle in BRANCH_STEP4.items():
            if (needle in text) != (model == branch):
                p.fail(f"AGENTS.md: step 4 for branch_model = {model} "
                       f"{'missing' if model == branch else 'present'} (D-WF-12)")
        for model, needle in BRANCH_STEP10.items():
            want = model == branch and o["commit_policy"] != "never"
            if (needle in text) != want:
                p.fail(f"AGENTS.md: step-10 branch rule for branch_model = {model} "
                       f"{'missing' if want else 'present'} with commit_policy = "
                       f"{o['commit_policy']} (D-WF-12)")
        p.expect((BRANCH_STEP2_DEV in text) == (branch == "dev"),
                 "AGENTS.md: the step-2 rule to be on `dev` before editing belongs to "
                 "branch_model = dev, for every commit_policy (D-WF-12)")
        p.expect((BRANCH_STEP2_TRUNK in text) == (branch == "trunk"),
                 "AGENTS.md: the step-2 rule to be on the task's branch before editing belongs "
                 "to branch_model = trunk, for every commit_policy (D-WF-12)")
        p.expect(("`exp/<slug>`" in text) == (branch == "trunk"),
                 "AGENTS.md: `exp/<slug>` experiment branches belong to branch_model = trunk "
                 "(D-WF-12)")
        want = branch == "trunk" and o["commit_policy"] != "never"
        p.expect(("commit the approved plan on the default branch" in text) == want,
                 "AGENTS.md: step 4's plan commit before an experiment belongs to branch_model = "
                 f"trunk without commit_policy = never, not {branch} with "
                 f"{o['commit_policy']} (D-WF-12)")
        p.expect(FIRST_COMMIT_RULE in text,
                 "AGENTS.md: step 2 must stop on a repository with no commits yet (D-CG-14)")
        conventional = "conventional commits" in low
        p.expect(conventional == (o["commit_style"] == "conventional"),
                 f"AGENTS.md: Conventional Commits {'named' if conventional else 'not named'} "
                 f"with commit_style = {o['commit_style']} (D-WF-11)")
        deny_unsafe = o["unsafe_policy"] == "deny"
        p.expect(("expect(unsafe_code" in text) == deny_unsafe,
                 "AGENTS.md: the #[expect(unsafe_code, ...)] rule belongs to unsafe_policy = "
                 "deny only (D-TL-10)")
        if deny_unsafe:
            p.expect("SAFETY" in text,
                     "AGENTS.md: unsafe_policy = deny needs the // SAFETY: rule (D-TL-10)")
        p.expect(("After `cargo remove`" in text) == (o["kind"] == "bevy"),
                 "AGENTS.md: the `cargo remove` check of the profile overrides belongs to "
                 "kind = bevy (D-TL-28)")
        p.expect(("cargo new crates/" in text) == p.ws,
                 "AGENTS.md: the `cargo new crates/<name> --lib` line belongs to the workspace "
                 "layout (D-MO-06)")
        check_block_comments(p, "AGENTS.md", agents)
        check_visible_text(p, "AGENTS.md", agents)

    claude = p.text("CLAUDE.md")
    if claude is not None:
        p.expect(claude.startswith("@AGENTS.md\n"),
                 "CLAUDE.md: must start with the @AGENTS.md import (D-AG-01)")
        section = [line for line in strip_comments(claude).splitlines()[1:] if line.strip()]
        p.expect(len(section) <= CLAUDE_SECTION_MAX_LINES,
                 f"CLAUDE.md: {len(section)} lines after the import, budget "
                 f"{CLAUDE_SECTION_MAX_LINES} (D-AG-02)")
        mentions_hook = "stop hook" in strip_comments(claude).lower()
        p.expect(mentions_hook == (o["stop_hook"] != "off"),
                 f"CLAUDE.md: Stop hook line {'present' if mentions_hook else 'missing'} with "
                 f"stop_hook = {o['stop_hook']} (D-CC-08)")
        check_block_comments(p, "CLAUDE.md", claude)
        check_visible_text(p, "CLAUDE.md", claude, skip_first_line=True)

    for skill, model_invocable in (("verify", True), ("feature", False)):
        rel = f".claude/skills/{skill}/SKILL.md"
        md = p.text(rel)
        if md is None:
            continue
        fm = frontmatter(md)
        if not p.expect(fm is not None, f"{rel}: no YAML frontmatter"):
            continue
        p.expect(fm.get("name") == skill, f"{rel}: name must be {skill}")
        p.expect(bool(fm.get("description")), f"{rel}: description is empty")
        p.expect("allowed-tools" not in fm, f"{rel}: no allowed-tools (D-CC-05)")
        invocable = fm.get("disable-model-invocation", "false").lower() != "true"
        p.expect(invocable == model_invocable,
                 f"{rel}: must {'' if model_invocable else 'not '}be model-invocable "
                 "(D-CC-05, D-CC-06)")
        check_visible_text(p, rel, md)
    verify = p.text(".claude/skills/verify/SKILL.md", required=False) or ""
    for cmd in ("just fmt", "just verify"):
        p.expect(cmd in verify, f".claude/skills/verify/SKILL.md: does not run `{cmd}` (D-CC-05)")
    for rel in ("docs/dev/workflow.md", "docs/dev/rust-conventions.md"):
        md = p.text(rel, required=False)
        if md is not None:
            check_visible_text(p, rel, md)
    workflow = (p.text("docs/dev/workflow.md", required=False) or "").lower()
    if o["commit_style"] == "conventional":
        p.expect("conventional commits" in workflow,
                 "docs/dev/workflow.md: commit_style = conventional must describe Conventional "
                 "Commits (D-WF-11)")


def check_recipes_named(p, recipes):
    if recipes is None:
        return
    for rel in [rel for rel, _ in p.files() if rel.endswith(".md")]:
        for r in sorted(set(recipes_named(p.text(rel)))):
            p.expect(r in recipes,
                     f"{rel}: names `just {r}`, which the justfile does not have (D-DL-04)")
    settings = p.text(".claude/settings.json", required=False) or ""
    for r in sorted(set(re.findall(r'"(?:Bash|PowerShell)\(just ([A-Za-z0-9_-]+)', settings))):
        p.expect(r in recipes,
                 f".claude/settings.json: a rule names `just {r}`, which does not exist")
    ci = p.text(".github/workflows/ci.yml", required=False) or ""
    for r in sorted(set(recipes_named(run_scripts(ci), code_only=False))):
        p.expect(r in recipes, f".github/workflows/ci.yml: runs `just {r}`, which does not exist")


def run_scripts(workflow):
    """The text of every `run:` step of a GitHub workflow, block scalars included."""
    out, block_indent = [], None
    for line in workflow.splitlines():
        indent = len(line) - len(line.lstrip())
        if block_indent is not None:
            if line.strip() and indent <= block_indent:
                block_indent = None
            else:
                out.append(line)
                continue
        m = re.match(r"(\s*)(?:-\s*)?run:\s*(.*)$", line)
        if m:
            if m[2] in ("|", ">", "|-", ">-"):
                block_indent = indent
            else:
                out.append(m[2])
    return "\n".join(out)


# --- ci ------------------------------------------------------------------------------------------

# Phrases that say a CI workflow exists. Generic mentions ("CI config", "the CI variable") are fine
# with ci = none; these are claims about a workflow the project then lacks.
CI_CLAIM = re.compile(r"\bCI (?:runs|builds|checks|job)\b|\bEverything CI\b|\bin CI\b|\band CI\)")


def check_ci(p):
    o = p.o
    if o["ci"] == "none":
        for rel, path in p.files():
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if rel.endswith(".md"):
                text = strip_comments(text)  # maintainer notes may mention the template's own CI
            m = CI_CLAIM.search(text)
            if m:
                p.fail(f"{rel}: says `{m[0]}`, but ci = none generates no workflow (D-TL-24)")
        return
    ci = p.text(".github/workflows/ci.yml")
    if ci is not None:
        for n, line in enumerate(ci.splitlines(), 1):
            m = re.match(r"\s*(?:-\s*)?uses:\s*(\S+)(.*)$", line)
            if m and not (re.fullmatch(r"[^@\s]+@[0-9a-f]{40}", m[1])
                          and re.search(r"#\s*v\d", m[2])):
                p.fail(f"ci.yml:{n}: `uses: {m[1]}` must be pinned to a full commit SHA with a "
                       "`# vX.Y.Z` comment (D-TL-24)")
            if re.match(r"\s*branches(-ignore)?\s*:", line):
                p.fail(f"ci.yml:{n}: CI runs on pushes to every branch; no branch filter (D-WF-12)")
        checkouts = len(re.findall(r"uses:\s*actions/checkout@", ci))
        p.expect(ci.count("persist-credentials: false") >= checkouts,
                 "ci.yml: every checkout needs persist-credentials: false (D-TL-24)")
        p.expect(re.search(r"^permissions:\s*\n\s+contents:\s*read\s*$", ci, re.M),
                 "ci.yml: top-level permissions must be contents: read (D-TL-24)")
        for needle, why in (("workflow_dispatch", "D-TL-24"), ("schedule:", "D-TL-18"),
                            ("pull_request", "D-TL-24"), ("concurrency:", "D-TL-24"),
                            ("group: ${{ github.workflow }}-${{ github.event_name }}-"
                             "${{ github.ref }}", "D-TL-24"),
                            ("CARGO_BUILD_WARNINGS: deny", "D-TL-12"),
                            ("NEXTEST_PROFILE: ci", "D-TL-16"), ("CARGO_TERM_COLOR", "D-TL-24"),
                            ("RUST_BACKTRACE", "D-TL-24"), ("just verify", "D-TL-24"),
                            ("just audit", "D-TL-18"),
                            ("continue-on-error: ${{ github.event_name != 'schedule' }}",
                             "D-TL-18"),
                            ("rustup toolchain install", "D-TL-24"),
                            ("ubuntu-latest", "D-TL-24")):
            p.expect(needle in ci, f"ci.yml: `{needle}` missing ({why})")
        p.expect("continue-on-error: true" not in ci,
                 "ci.yml: the weekly advisories run must be able to fail (D-TL-18)")
        # D-TL-24: every job ends a hung run long before GitHub's 360-minute default.
        jobs = re.findall(r"^  ([A-Za-z0-9_-]+):\s*$", ci.split("\njobs:\n", 1)[-1], re.M)
        timeouts = re.findall(r"^    timeout-minutes: \d+\s*$", ci, re.M)
        p.expect(len(timeouts) == len(jobs),
                 f"ci.yml: {len(jobs)} job(s) but {len(timeouts)} timeout-minutes line(s) (D-TL-24)")
        # D-TL-29: the README's install line installs the versions CI pins.
        readme = p.text("README.md", required=False) or ""
        installed = re.search(r"cargo install --locked (just@\S+ cargo-nextest@\S+ cargo-deny@\S+)",
                              readme)
        pinned = re.search(r"tool: (just@[^,\s]+),(cargo-nextest@[^,\s]+),(cargo-deny@\S+)", ci)
        p.expect(bool(installed and pinned) and installed[1].split() == list(pinned.groups()),
                 "README.md: the `cargo install` line must install the tool versions ci.yml pins "
                 "(D-TL-29)")
        p.expect(not re.search(r"\$\{\{\s*\}\}", ci),
                 "ci.yml: an empty ${{ }} expression (Liquid ate it)")
        p.expect("${{" in ci, "ci.yml: no GitHub expressions left; were the raw blocks rendered?")
        p.expect(not re.search(r"\$\{\{[^}]*\bsecrets\.", ci),
                 "ci.yml: no secrets in any job (D-TL-24)")
        p.expect("--features dev" not in ci, "ci.yml: never --features dev in CI (D-TL-28)")
        windows = "windows-latest" in ci
        p.expect(windows == (o["ci"] == "linux+windows"),
                 f"ci.yml: windows-latest {'present' if windows else 'missing'} with "
                 f"ci = {o['ci']} (D-TL-24)")
        msrv = bool(re.search(r"^\s+msrv:\s*$", ci, re.M))
        p.expect(msrv == (o["msrv_job"] == "on"),
                 f"ci.yml: msrv job {'present' if msrv else 'missing'} with kind = {o['kind']} "
                 "(D-TL-02)")
        if msrv:
            p.expect(f"+{o['rust_version']}" in ci,
                     f"ci.yml: the msrv job must use +{o['rust_version']}")
        bevy = o["kind"] == "bevy"
        for pkg in BEVY_APT:
            p.expect((pkg in ci) == bevy,
                     f"ci.yml: apt package {pkg} belongs to kind = bevy only (D-TL-28)")
        p.expect(("timeout-minutes: 40" in ci) == bevy,
                 "ci.yml: timeout-minutes: 40 belongs to kind = bevy (D-TL-28)")
    dep = p.text(".github/dependabot.yml")
    if dep is not None:
        for eco in ("cargo", "github-actions", "rust-toolchain"):
            p.expect(re.search(rf"package-ecosystem:\s*[\"']?{eco}[\"']?\s*$", dep, re.M),
                     f"dependabot.yml: no {eco} ecosystem (D-TL-25)")
        for needle in ("cooldown", "monthly", "groups"):
            p.expect(needle in dep, f"dependabot.yml: `{needle}` missing (D-TL-25)")


# --- baseline ADR --------------------------------------------------------------------------------

def check_baseline(p):
    rel = "docs/decisions/0001-template-baseline.md"
    md = p.text(rel)
    if md is None:
        return
    blocks = [m.group(1) for m in re.finditer(r"^```toml\n(.*?)^```", md, re.S | re.M)
              if re.search(r"^\[values\]", m.group(1), re.M)]
    if not p.expect(len(blocks) == 1,
                    f"{rel}: needs exactly one ```toml block with [values] (D-CG-18)"):
        return
    try:
        values = tomllib.loads(blocks[0]).get("values", {})
    except tomllib.TOMLDecodeError as e:
        p.fail(f"{rel}: the [values] block is not valid TOML: {e}")
        return
    for key in OPTIONS:
        p.expect(values.get(key) == p.o[key],
                 f"{rel}: [values] {key} = {values.get(key)!r}, expected {p.o[key]!r} (D-CG-18)")


# --- main ----------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", type=pathlib.Path)
    ap.add_argument("template", type=pathlib.Path)
    ap.add_argument("expect", nargs="*", metavar="key=value")
    args = ap.parse_args()
    opt = dict(kv.split("=", 1) for kv in args.expect)
    missing = [k for k in OPTIONS if k not in opt]
    if missing:
        ap.error(f"missing expected values for {missing}")
    p = Project(args.project.resolve(), args.template.resolve(), opt)

    cfg = tomllib.loads((p.template / "cargo-generate.toml").read_text(encoding="utf-8"))
    include = cfg.get("template", {}).get("include", [])
    placeholders = set(cfg.get("placeholders", {}))
    for cond in cfg.get("conditional", {}).values():
        placeholders |= set(cond.get("placeholders", {}))
    template_vars = placeholders | set(BUILTINS) | set(DERIVED)
    rendered = set()  # output paths of the files that go through Liquid
    for src in p.template.rglob("*"):
        rel = src.relative_to(p.template).as_posix()
        raw = rel[: -len(".liquid")] if rel.endswith(".liquid") else rel
        if src.is_file() and is_rendered(raw, include):
            rendered.add(destination(rel, p)[0])

    p.section = "justfile"
    recipes = just_recipes(p) if p.exists("justfile") else None
    sections = [
        ("hygiene", lambda: check_hygiene(p, template_vars, rendered)),
        ("provenance", lambda: check_provenance(p, include)),
        ("syntax", lambda: check_syntax(p)),
        ("files", lambda: check_files(p)),
        ("manifests", lambda: check_manifests(p)),
        ("configs", lambda: check_configs(p)),
        ("justfile", lambda: check_justfile(p, recipes)),
        ("settings", lambda: check_settings(p)),
        ("agents", lambda: check_agents(p)),
        ("recipes", lambda: check_recipes_named(p, recipes)),
        ("ci", lambda: check_ci(p)),
        ("baseline", lambda: check_baseline(p)),
    ]
    for section, run in sections:
        p.section = section
        try:
            run()
        except Exception as e:  # noqa: BLE001 - report and carry on with the other sections
            p.fail(f"checker error: {type(e).__name__}: {e}")

    if p.errors:
        print(f"FAIL {p.name}: {len(p.errors)} problem(s)")
        for e in p.errors:
            print(f"  - {e}")
        sys.exit(1)
    print(f"ok   {p.name}")


if __name__ == "__main__":
    main()
