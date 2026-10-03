// post hook: runs after rendering and `ignore` removal, in cargo-generate's temporary directory,
// before anything reaches the destination. An abort here leaves no half-written project.
//
// file::rename does not create parent directories, file::delete ignores a missing path, and
// file::listdir returns absolute paths.
//
// D-MO-02: no step converts module files between styles; the skeleton has no module with children.

// 1. D-CG-10: one source tree serves both layouts. In the workspace layout the package's targets
//    move into crates/<name>/, which already exists because the member manifest ships in the
//    template.
if variable::get("layout") == "workspace" {
    let member = "crates/" + variable::get("project-name");
    for item in ["src", "tests", "benches", "examples", "build.rs"] {
        if file::exists(item) {
            file::rename(item, member + "/" + item);
        }
    }
}

// The files of advanced options are dropped here rather than by a [conditional] ignore: an
// advanced option may arrive undeclared (--define or a favorite while customize = false), and
// [conditional] blocks only see declared placeholders (D-CG-06).

// 2. D-CC-08: the Stop-hook script ships only with stop_hook = check. cargo-generate leaves
//    emptied folders behind, so an empty hooks folder goes too.
if variable::get("stop_hook") != "check" {
    file::delete(".claude/hooks/stop-check.sh");
}
if file::exists(".claude/hooks") && file::listdir(".claude/hooks").len() == 0 {
    file::delete(".claude/hooks");
}

// 3. D-TL-24, D-TL-25: no CI means no workflow and no Dependabot configuration.
if variable::get("ci") == "none" {
    file::delete(".github");
}

// 4. D-TL-32: the LICENSE files come from the same value as the manifest's licence field, and
//    proprietary ships none.
let license = variable::get("license");
if license != "MIT OR Apache-2.0" && license != "MIT" {
    file::delete("LICENSE-MIT");
}
if license != "MIT OR Apache-2.0" && license != "Apache-2.0" {
    file::delete("LICENSE-APACHE");
}
if license == "Prosperity-3.0.0" {
    file::rename("LICENSE-PROSPERITY.md", "LICENSE.md");
} else {
    file::delete("LICENSE-PROSPERITY.md");
}
