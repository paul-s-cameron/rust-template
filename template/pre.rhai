// pre hook: runs after every placeholder is resolved and before files are ignored or rendered.
//
// 1. Fill each advanced option that is unset or "preset" from the preset table of the chosen
//    kind (D-CG-04). The guard is essential (D-CG-06): an unconditional variable::set would
//    silently beat every value the user supplied, whether by --define, CARGO_GENERATE_VALUE_*,
//    --values-file or a favorite's [values] (verified on cargo-generate 0.23.7).
// 2. Validate every option and abort() on a bad value. cargo-generate checks `choices` and
//    `regex` only for declared placeholders, and the advanced ones are undeclared while
//    customize = false.
// 3. Derive the values that are never prompted: rust_version (D-TL-02) and template_version
//    (D-CG-18).
//
// Variables set here reach Liquid and post.rhai, but not the [conditional] blocks, which were
// evaluated before this hook ran.
//
// Rhai gotchas: string methods such as trim() change the string in place and return (), and a
// script function cannot see variables declared outside it.

// D-CG-18: bumped by the release checklist (docs/maintaining.md in the template repository).
const TEMPLATE_VERSION = "0.1.0";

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

// The kind selects the table, so it is checked first.
let kind = variable::get("kind");
if !allowed.kind.contains(kind) {
    abort(`kind must be one of ${allowed.kind}, got "${kind}"`);
}

// 1. Fill from the preset table.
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
let channel = variable::get("rust_toolchain");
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
let rust_version = variable::get("rust_version");
if !is_version(rust_version) {
    abort(`rust_version must be a version such as 1.85, got "${rust_version}"`);
}

// D-CG-18: set unconditionally, unlike everything above. It describes the template that renders
// the project, so replaying an older project's recorded [values] must not carry its number over.
variable::set("template_version", TEMPLATE_VERSION);
