// init hook: runs before any prompt. It sees the built-ins (crate_type, authors, os-arch, is_init)
// but not --define or any other supplied value.
//
// D-CG-07: `cargo generate --lib` is a shortcut for `kind = lib`. A variable set here is never
// prompted for and does feed the [conditional] blocks, so the library's main.rs is dropped as
// usual. Because this hook runs before supplied values are applied, `--lib` also wins over
// `-d kind=...`. `--bin` cannot be told apart from the default (crate_type is "bin" either way),
// so it changes nothing.
if variable::get("crate_type") == "lib" {
    variable::set("kind", "lib");
}
