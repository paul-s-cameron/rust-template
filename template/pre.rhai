// pre hook: runs after every placeholder is resolved and before files are ignored or rendered.
//
// 0. Reject a project name that is not a valid crate name, or that `--force` would keep in a form
//    other than cargo-generate's crate_name, which the generated `use` lines import (D-CG-13).
//    A rejected generation leaves its empty destination folder behind (cargo-generate behaviour).
// 1. Fill each advanced option that is unset or "preset" from the preset table of the chosen
//    kind (D-CG-04). The guard is essential (D-CG-06): an unconditional variable::set would
//    silently beat every value the user supplied, whether by --define, CARGO_GENERATE_VALUE_*,
//    --values-file or a favorite's [values] (verified on cargo-generate 0.23.7).
// 2. Validate every option and abort() on a bad value. cargo-generate checks `choices` and
//    `regex` only for declared placeholders, and the advanced ones are undeclared while
//    customize = false.
// 3. Derive the values that are never prompted: rust_version (D-TL-02), template_version
//    (D-CG-18) and template_repo (D-CG-02, D-DL-05), and reject a pin or rust_version older than
//    the oldest Rust that can build the project (D-TL-01, D-TL-02).
//
// Variables set here reach Liquid and post.rhai, but not the [conditional] blocks, which were
// evaluated before this hook ran.
//
// Rhai gotchas: string methods such as trim() change the string in place and return (), and a
// script function cannot see variables declared outside it.

// D-CG-18: bumped by the release checklist (docs/maintaining.md in the template repository).
const TEMPLATE_VERSION = "0.1.0";

// D-CG-02, D-DL-05: where the template lives; ADR 0001 links the decision records at
// `<repo>/blob/v<version>/docs/decisions/<area>.md`, so a release tag is `v` and the version.
const TEMPLATE_REPO = "https://github.com/paul-s-cameron/rust-template";

// D-TL-02, D-TL-28: the rust-version of the Bevy release that Cargo.toml.liquid depends on. A
// Bevy project pinned to a channel name declares it, because no older compiler can build Bevy.
// Raise it with the Bevy minor (release checklist), together with its copy in
// scripts/matrix_rows.py.
const BEVY_RUST_VERSION = "1.95";

// The preset table: the only copy of the defaults (section 3.2 of the design). The template
// matrix keeps an oracle copy, PRESET_DEFAULTS in scripts/matrix_rows.py; change both together.
//
// Decision IDs: lint_profile D-TL-05, unsafe_policy D-TL-10, license D-TL-32,
// commit_policy D-WF-10, commit_style D-WF-11, branch_model D-WF-12, ci D-TL-24,
// stop_hook D-CC-08, rust_toolchain D-TL-01, missing_docs D-TL-05, rust_version and
// msrv_job D-TL-02. rust_version "toolchain" means "derive it from rust_toolchain" (step 3).
let presets = #{
    app: #{
        lint_profile: "strict", unsafe_policy: "forbid", license: "proprietary",
        commit_policy: "ask", commit_style: "plain", branch_model: "feature",
        ci: "linux", stop_hook: "off", rust_toolchain: "1.99.0",
        missing_docs: "allow", rust_version: "toolchain", msrv_job: "off",
    },
    lib: #{
        lint_profile: "strict", unsafe_policy: "forbid", license: "MIT OR Apache-2.0",
        commit_policy: "ask", commit_style: "plain", branch_model: "feature",
        ci: "linux+windows", stop_hook: "off", rust_toolchain: "1.99.0",
        missing_docs: "warn", rust_version: "1.85", msrv_job: "on",
    },
    bevy: #{
        lint_profile: "standard", unsafe_policy: "forbid", license: "proprietary",
        commit_policy: "ask", commit_style: "plain", branch_model: "feature",
        ci: "linux", stop_hook: "off", rust_toolchain: "1.99.0",
        missing_docs: "allow", rust_version: "toolchain", msrv_job: "off",
    },
};

// Every option with a fixed set of values. The first entry of each list is not special here; the
// defaults come from the preset table above.
let allowed = #{
    kind: ["app", "lib", "bevy"],
    layout: ["single", "workspace"],
    module_style: ["self_named", "mod_rs"],
    lint_profile: ["strict", "standard"],
    unsafe_policy: ["forbid", "deny"],
    license: ["proprietary", "MIT OR Apache-2.0", "MIT", "Apache-2.0", "Prosperity-3.0.0"],
    commit_policy: ["ask", "per-feature", "never"],
    commit_style: ["plain", "conventional"],
    branch_model: ["feature", "dev", "trunk"],
    ci: ["linux", "linux+windows", "none"],
    stop_hook: ["off", "fmt", "check"],
    missing_docs: ["allow", "warn"],
    msrv_job: ["off", "on"],
};

fn is_number(text) {
    if text.len() == 0 {
        return false;
    }
    for c in text {
        if c < '0' || c > '9' {
            return false;
        }
    }
    true
}

// D-TL-01: the same rule as the rust_toolchain placeholder's regex: stable, beta,
// nightly[-YYYY-MM-DD] or x.y[.z].
fn is_toolchain(channel) {
    if channel == "stable" || channel == "beta" || channel == "nightly" {
        return true;
    }
    if channel.starts_with("nightly-") {
        let date = channel.split("-");
        return date.len() == 4
            && date[1].len() == 4 && is_number(date[1])
            && date[2].len() == 2 && is_number(date[2])
            && date[3].len() == 2 && is_number(date[3]);
    }
    is_version(channel)
}

// x.y or x.y.z, every part a number.
fn is_version(text) {
    let parts = text.split(".");
    if parts.len() < 2 || parts.len() > 3 {
        return false;
    }
    for part in parts {
        if !is_number(part) {
            return false;
        }
    }
    true
}

// True when version (x.y or x.y.z) is older than floor (x.y). Only major.minor count, compared as
// numbers, so 1.100 is newer than 1.85.
fn older_than(version, floor) {
    let v = version.split(".");
    let f = floor.split(".");
    let major = parse_int(v[0]);
    let floor_major = parse_int(f[0]);
    if major != floor_major {
        return major < floor_major;
    }
    parse_int(v[1]) < parse_int(f[1])
}

// The kind selects the table, so it is checked first.
let kind = variable::get("kind");
if !allowed.kind.contains(kind) {
    abort(`kind must be one of ${allowed.kind}, got "${kind}"`);
}

// 0. D-CG-13: the name must give a crate name that the generated `use` lines can import. The first
//    check also covers `--force` names that cargo-generate's crate_name would change (MyApp, _x,
//    a__b), so no separate rule for upper case is needed. The lists mirror `cargo new`'s checks;
//    core, alloc and proc_macro build in this template but `cargo new` warns about them.
let project = variable::get("project-name");
let ident = project;
ident.replace("-", "_");
let crate_given = variable::get("crate_name");
if ident != crate_given {
    abort(`"${project}" cannot be a crate name here: the generated code would import it as `
        + `"${crate_given}". Use lowercase letters, digits, "-" and "_", with no "_" or "-" at `
        + `either end or twice in a row`);
}
if ident.len() == 0 {
    abort(`the project name is empty`);
}
for c in ident {
    if !((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_') {
        abort(`"${project}" is not a valid crate name: use ASCII letters, digits, "-" and "_"`);
    }
}
let first = ident[0];
if first >= '0' && first <= '9' {
    abort(`"${project}" is not a valid crate name: it cannot start with a digit`);
}
// Strict and reserved keywords of editions 2015 to 2024, `gen` included; weak keywords (union,
// macro_rules, raw, safe) are valid names.
let keywords = ["as", "break", "const", "continue", "crate", "else", "enum", "extern", "false",
    "fn", "for", "if", "impl", "in", "let", "loop", "match", "mod", "move", "mut", "pub", "ref",
    "return", "self", "static", "struct", "super", "trait", "true", "type", "unsafe", "use",
    "where", "while", "async", "await", "dyn", "abstract", "become", "box", "do", "final", "macro",
    "override", "priv", "typeof", "unsized", "virtual", "yield", "try", "gen"];
if keywords.contains(ident) {
    abort(`"${project}" is not a valid crate name: it is a Rust keyword`);
}
// Crates every build links (test, std, core, alloc, proc_macro), Cargo's build-directory names
// (a binary target with them is rejected) and Windows device names.
let reserved = ["test", "std", "core", "alloc", "proc_macro", "build", "deps", "examples",
    "incremental", "con", "prn", "aux", "nul", "com1", "com2", "com3", "com4", "com5", "com6",
    "com7", "com8", "com9", "lpt1", "lpt2", "lpt3", "lpt4", "lpt5", "lpt6", "lpt7", "lpt8",
    "lpt9"];
if reserved.contains(ident) {
    abort(`"${project}" is not a valid crate name: it is reserved by Rust, Cargo or Windows`);
}

// 1. Fill from the preset table. D-CG-06, D-CG-15: the guard lets a supplied value, such as a
//    favorite's, win.
let table = presets[kind];
for name in table.keys() {
    if !variable::is_set(name) || variable::get(name) == "preset" {
        variable::set(name, table[name]);
    }
}

// 2. Validate.
for name in allowed.keys() {
    let value = variable::get(name);
    if !allowed[name].contains(value) {
        abort(`${name} must be one of ${allowed[name]}, got "${value}"`);
    }
}
// to_string(): a TOML boolean in a values file or favorite arrives as a Rhai bool, which the string
// checks below cannot take; as a string it reaches the abort message.
let channel = variable::get("rust_toolchain").to_string();
if !is_toolchain(channel) {
    abort(`rust_toolchain must be stable, beta, nightly, nightly-YYYY-MM-DD or a version such `
        + `as 1.99.0, got "${channel}"`);
}

// 3. Derive. D-TL-02: an app or game declares the major.minor of its pinned toolchain, because
//    with resolver 3 a lower rust-version only makes Cargo pick older dependencies. A channel
//    name (stable, beta, nightly) has no number, so it falls back to the oldest Rust that can
//    build the project: Bevy's rust-version for a game, else 1.85, the edition-2024 floor.
if variable::get("rust_version") == "toolchain" {
    let parts = channel.split(".");
    let derived = "1.85";
    if kind == "bevy" {
        derived = BEVY_RUST_VERSION;
    }
    if parts.len() >= 2 && is_number(parts[0]) && is_number(parts[1]) {
        derived = parts[0] + "." + parts[1];
    }
    variable::set("rust_version", derived);
}
let rust_version = variable::get("rust_version").to_string();
if !is_version(rust_version) {
    abort(`rust_version must be a version such as 1.85, got "${rust_version}"`);
}

// D-TL-01, D-TL-02: no Rust older than the floor can build the project: 1.85 for edition 2024, or
// the Bevy release's rust-version for a game. A rust-version below 1.85 is also a Cargo error. A
// dated nightly (nightly-YYYY-MM-DD) is not compared: there is no date-to-version table here.
let floor = "1.85";
let floor_why = "the oldest Rust that supports edition 2024";
if kind == "bevy" {
    floor = BEVY_RUST_VERSION;
    floor_why = "the rust-version of the Bevy release in Cargo.toml";
}
if is_version(channel) && older_than(channel, floor) {
    abort(`rust_toolchain ${channel} is older than ${floor}, ${floor_why}`);
}
if older_than(rust_version, floor) {
    abort(`rust_version ${rust_version} is older than ${floor}, ${floor_why}`);
}
if is_version(channel) && older_than(channel, rust_version) {
    abort(`rust_toolchain ${channel} is older than rust_version ${rust_version}; the pinned `
        + `compiler could not build the project`);
}

// D-CG-18: set unconditionally, unlike everything above. It describes the template that renders
// the project, so replaying an older project's recorded [values] must not carry its number over.
variable::set("template_version", TEMPLATE_VERSION);
// D-CG-02: likewise.
variable::set("template_repo", TEMPLATE_REPO);
