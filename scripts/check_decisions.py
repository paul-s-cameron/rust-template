"""Check the decision log against the template (D-DL-04).

    python scripts/check_decisions.py

Reads the decision index in README.md, the records in docs/decisions/<area>.md and every text file
in the repository. The formats are specified in docs/maintaining.md, "Decision log formats".

Errors (exit code 1):
  - README.md has no decision index, or a row breaks the format;
  - a placeholder in template/cargo-generate.toml is not named in the Option cell of exactly one
    row;
  - a shipped config file under template/ carries no decision ID and is not listed in any row's
    Files cell (JSON, skills and Cargo.lock cannot carry one, so they must be listed);
  - an ID is referenced somewhere but has no row (dangling), has two rows or two records, or uses
    an unknown area code;
  - a Decision, Default, Why, Alternatives or Sources cell is empty, or the ID's link does not
    point at its record;
  - a Decision, Why or Alternatives cell is longer than 200, 250 or 160 characters (MAX_LENGTH);
  - a record lacks a field, or has no row;
  - a Files cell names a path that does not exist;
  - a Markdown instruction file shows an ID outside an HTML comment (D-DL-03).
Warnings: a row's ID that no file outside README.md and docs/decisions/ references (orphan).

The other half of D-DL-04, per generated combination (AGENTS.md at most 150 lines, and every
`just` recipe that AGENTS.md, CLAUDE.md or a skill names exists), needs generated projects, so
scripts/check_project.py runs it on every row of the matrix.
"""

import pathlib
import re
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "template"
README = ROOT / "README.md"
RECORDS = ROOT / "docs" / "decisions"

START, END = "<!-- decision-index:start -->", "<!-- decision-index:end -->"
COLUMNS = ("ID", "Decision", "Default", "Option", "Why", "Alternatives", "Files", "Sources")
NON_EMPTY = ("Decision", "Default", "Why", "Alternatives", "Sources")
NO_DASH = ("Why", "Sources")  # D-DL-04: every decision states its reason and its evidence
# D-DL-01: short rows, so each area table reads on its own; the record holds the detail.
MAX_LENGTH = {"Decision": 200, "Why": 250, "Alternatives": 160}  # characters
FIELDS = ("Decision", "Default / option", "Why", "Alternatives", "Implemented in",
          "Enforced by", "Revisit when", "Status")
AREAS = {  # section 4.1: one record file per area code
    "AG": "agent-files.md", "CC": "claude-config.md", "WF": "workflow.md", "TL": "tooling.md",
    "MO": "modules.md", "CG": "cargo-generate.md", "DL": "docs.md",
}
DERIVED = {"missing_docs", "rust_version", "msrv_job", "template_version",
           "template_repo"}  # set by pre.rhai
ID = re.compile(r"\bD-([A-Z]{2})-(\d{2})\b")
ID_CELL = re.compile(r"\[(D-[A-Z]{2}-\d{2})\]\(docs/decisions/([\w.-]+\.md)#([\w-]+)\)")
SKIP_DIRS = {".git", "preview", "target", "__pycache__", "node_modules"}

# Shipped config files that must carry an ID or be listed in a Files cell (D-DL-03). Paths are
# relative to template/ with `.liquid` stripped.
CONFIG_PATTERNS = ("*.toml", "*.yml", "*.yaml", "*.rhai", "*.sh", "*.json", "justfile",
                   ".gitattributes", ".gitignore", ".editorconfig", ".githooks/*", "Cargo.lock",
                   "AGENTS.md", "CLAUDE.md", "docs/dev/*.md", ".claude/skills/*/SKILL.md")
LIST_ONLY = ("*.json", "Cargo.lock", ".claude/skills/*/SKILL.md")  # no comments possible or wanted
INSTRUCTION_MARKDOWN = ("AGENTS.md", "CLAUDE.md", "docs/dev/*.md")  # IDs only inside comments

errors, warnings = [], []


def error(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def rel(path):
    return path.relative_to(ROOT).as_posix()


def stripped(template_rel):
    return template_rel[: -len(".liquid")] if template_rel.endswith(".liquid") else template_rel


def matches(path, patterns):
    return any(pathlib.PurePosixPath(path).match(p) and (p.count("/") == path.count("/")
               or "/" not in p) for p in patterns)


def strip_comments(md):
    return re.sub(r"<!--.*?-->", "", md, flags=re.S)


def slug(heading):
    """GitHub's anchor for a heading: lower case, punctuation dropped, spaces to hyphens."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def text_files():
    for path in sorted(ROOT.rglob("*")):
        if path.is_file() and not set(path.relative_to(ROOT).parts) & SKIP_DIRS:
            try:
                yield path, path.read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                continue


def split_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip())
    return [c.strip().replace("\\|", "|") for c in cells[1:-1]]


def code_spans(cell):
    """Names in a `-` cell or a comma-separated list of code spans; None when malformed."""
    if cell in ("-", ""):
        return []
    items = [i.strip() for i in cell.split(",")]
    if not all(re.fullmatch(r"`[^`]+`", i) for i in items):
        return None
    return [i[1:-1] for i in items]


def parse_index():
    """Rows of the README index: {id: {"line": n, column: cell}}; None when there is no index."""
    if not README.is_file():
        error("README.md does not exist, so there is no decision index yet")
        return None
    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        error(f"README.md has no decision index: put the tables between {START} and {END}")
        return None
    first = text[: text.index(START)].count("\n") + 1
    body = text[text.index(START): text.index(END)]
    rows, header = {}, None
    for n, line in enumerate(body.splitlines(), first):
        if not line.lstrip().startswith("|"):
            continue
        cells = split_row(line)
        if cells and cells[0] == "ID":
            header = cells
            if tuple(cells) != COLUMNS:
                error(f"README.md:{n}: index columns must be {' | '.join(COLUMNS)}")
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        if header is None or len(cells) != len(COLUMNS):
            error(f"README.md:{n}: not a row of an index table with the columns "
                  f"{', '.join(COLUMNS)}")
            continue
        row = dict(zip(COLUMNS, cells))
        m = ID_CELL.fullmatch(row["ID"])
        if not m:
            error(f"README.md:{n}: the ID cell must be "
                  f"[D-XX-NN](docs/decisions/<area>.md#<anchor>), got {row['ID']!r}")
            continue
        did, row["file"], row["anchor"], row["line"] = m[1], m[2], m[3], n
        if did in rows:
            error(f"README.md:{n}: {did} has a second row (first on line {rows[did]['line']})")
            continue
        rows[did] = row
    if not rows:
        error("README.md: the decision index has no rows")
    return rows


def parse_records():
    """Records in docs/decisions/<area>.md: {id: {"file", "line", "slug", fields...}}."""
    records = {}
    for area, name in AREAS.items():
        path = RECORDS / name
        if not path.is_file():
            error(f"docs/decisions/{name} does not exist (records for area {area})")
            continue
        current = None
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            h = re.match(r"^## (.+?)\s*$", line)
            if h:
                current = None
                m = ID.match(h[1])
                if not m:
                    continue
                did = m[0]
                if m[1] != area:
                    error(f"docs/decisions/{name}:{n}: {did} belongs in docs/decisions/"
                          f"{AREAS.get(m[1], '<unknown area>')}")
                if did in records:
                    error(f"docs/decisions/{name}:{n}: a second record for {did}")
                    continue
                current = records[did] = {"file": name, "line": n, "slug": slug(h[1]),
                                          "fields": {}}
                continue
            if current is None:
                continue
            f = re.match(r"^- \*\*(.+?):\*\*\s*(.*)$", line)
            if f:
                current["fields"][f[1]] = f[2]
                last = f[1]
            elif line.startswith("  ") and line.strip() and current["fields"]:
                current["fields"][last] += " " + line.strip()
    for did, r in records.items():
        where = f"docs/decisions/{r['file']}:{r['line']}"
        for field in FIELDS:
            value = r["fields"].get(field)
            if value is None:
                error(f"{where}: {did} lacks the **{field}:** field")
            elif not value.strip():
                error(f"{where}: {did} has an empty **{field}:** field")
        status = r["fields"].get("Status", "")
        if status and not (re.search(r"\bv\d+\.\d+\.\d+\b", status)
                           and re.search(r"\b\d{4}-\d{2}-\d{2}\b", status)):
            error(f"{where}: {did} Status must name a template version (vX.Y.Z) and a date")
    return records


def placeholders():
    path = TEMPLATE / "cargo-generate.toml"
    try:
        cfg = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as e:
        error(f"template/cargo-generate.toml cannot be read: {e}")
        return set()
    names = set(cfg.get("placeholders", {}))
    for cond in cfg.get("conditional", {}).values():
        names |= set(cond.get("placeholders", {}))
    return names


def config_files():
    """Template-relative paths (as generated) of the shipped config files, with their text."""
    out = {}
    for path in sorted(TEMPLATE.rglob("*")):
        if not path.is_file():
            continue
        name = stripped(path.relative_to(TEMPLATE).as_posix())
        if matches(name, CONFIG_PATTERNS):
            out[name] = (path, path.read_bytes().decode("utf-8", errors="replace"))
    return out


def resolve_files_entry(entry):
    """Template paths (as generated) or repository paths that a Files entry names."""
    entry = entry.replace("<name>", "{{project-name}}")
    if entry.startswith("/"):
        base, pattern = ROOT, entry[1:]
    else:
        base, pattern = TEMPLATE, entry.removeprefix("template/")
    found = set()
    for candidate in (pattern, pattern + ".liquid"):
        if any(c in candidate for c in "*?["):
            hits = base.glob(candidate)
        else:
            hits = [base / candidate] if (base / candidate).exists() else []
        for hit in hits:
            if base == TEMPLATE:
                found.add(("template", stripped(hit.relative_to(TEMPLATE).as_posix())))
            else:
                found.add(("root", rel(hit)))
    return found


def check_rows(rows, records, names):
    """Each index row on its own: cells, link, Option names and Files entries."""
    for did, row in rows.items():
        where = f"README.md:{row['line']}"
        for col in NON_EMPTY:
            if not row[col] or (col in NO_DASH and row[col] in ("-", "—")):
                error(f"{where}: {did} has an empty {col} cell")
        for col, limit in MAX_LENGTH.items():
            if len(row[col]) > limit:
                error(f"{where}: {did} {col} cell has {len(row[col])} characters, more than "
                      f"{limit}; shorten it and leave the detail to the record")
        file = AREAS.get(did[2:4], "?")
        if row["file"] != file:
            error(f"{where}: {did} must link to docs/decisions/{file}")
        record = records.get(did)
        if record is None:
            error(f"{where}: {did} has no record in docs/decisions/{file}")
        elif record["slug"] != row["anchor"]:
            error(f"{where}: {did} links to #{row['anchor']}, but its record's anchor is "
                  f"#{record['slug']}")
        options = code_spans(row["Option"])
        if options is None:
            error(f"{where}: {did} Option cell must be `-` or comma-separated `placeholder` "
                  "names")
        for o in options or []:
            if o not in names and o not in DERIVED:
                error(f"{where}: {did} Option cell names `{o}`, which is no placeholder")
        files = code_spans(row["Files"])
        if files is None:
            error(f"{where}: {did} Files cell must be `-` or comma-separated `path` entries")
        for entry in files or []:
            if not resolve_files_entry(entry):
                error(f"{where}: {did} Files cell names `{entry}`, which does not exist")


def check_coverage(rows, records, names, configs, references):
    """The index against the repository: placeholders, config files, IDs and records."""
    owners = {}
    listed = set()
    for did, row in rows.items():
        for o in code_spans(row["Option"]) or []:
            owners.setdefault(o, []).append(did)
        for entry in code_spans(row["Files"]) or []:
            listed |= {path for scope, path in resolve_files_entry(entry) if scope == "template"}
    for name in sorted(names):
        found = owners.get(name, [])
        if len(found) != 1:
            error(f"placeholder `{name}` must be in the Option cell of exactly one row, found "
                  f"{len(found)}{': ' + ', '.join(found) if found else ''}")
    for name, (path, text) in configs.items():
        if name in listed:
            continue
        if matches(name, LIST_ONLY):
            error(f"{rel(path)}: list `{name}` in the Files cell of its decision (D-DL-03)")
        elif not ID.search(text):
            error(f"{rel(path)}: no decision ID and no Files listing (D-DL-03)")
    for did, files in sorted(references.items()):
        if did not in rows and did[2:4] in AREAS:
            shown = ", ".join(sorted(files)[:3]) + (" ..." if len(files) > 3 else "")
            error(f"{did} is referenced ({shown}) but has no index row")
    for did, record in sorted(records.items()):
        if did not in rows:
            error(f"docs/decisions/{record['file']}:{record['line']}: {did} has no index row")
    for did in sorted(rows):
        outside = {f for f in references.get(did, ())
                   if f != "README.md" and not f.startswith("docs/decisions/")}
        if not outside:
            warn(f"{did} is referenced by no file outside the decision log (orphan)")


def main():
    rows = parse_index()
    records = parse_records() if RECORDS.is_dir() else {}
    if not RECORDS.is_dir():
        error("docs/decisions/ does not exist, so there are no detail records yet")
    names = placeholders()
    configs = config_files()

    references = {}  # id -> files that mention it
    for path, text in text_files():
        for m in ID.finditer(text):
            references.setdefault(m[0], set()).add(rel(path))
            if m[1] not in AREAS:
                error(f"{rel(path)}: {m[0]} uses an unknown area code "
                      f"(known: {', '.join(AREAS)})")

    for path, text in text_files():
        r = rel(path)
        name = stripped(r.removeprefix("template/")) if r.startswith("template/") else r
        if matches(name, INSTRUCTION_MARKDOWN) and r.endswith((".md", ".md.liquid")):
            for did in sorted(set(m[0] for m in ID.finditer(strip_comments(text)))):
                error(f"{r}: {did} outside an HTML comment; IDs in instruction files go inside "
                      "block comments (D-DL-03)")

    print(f"check-decisions: {len(rows or {})} index rows, {len(records)} records, "
          f"{len(names)} placeholders, {len(configs)} shipped config files, "
          f"{len(references)} distinct IDs referenced")

    if rows is None:
        unlisted = [n for n, (_, t) in configs.items()
                    if matches(n, LIST_ONLY) or not ID.search(t)]
        print("  Until the index exists, these cannot be checked:")
        print(f"  - placeholders that need exactly one row: {', '.join(sorted(names))}")
        print(f"  - config files with no ID, which need a Files listing: {', '.join(unlisted)}")
        print(f"  - IDs referenced in the repository: {', '.join(sorted(references))}")
    else:
        check_rows(rows, records, names)
        check_coverage(rows, records, names, configs, references)

    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"FAIL {e}")
    result = f"FAIL ({len(errors)} error(s), {len(warnings)} warning(s))" if errors else \
        f"ok ({len(warnings)} warning(s))"
    print(f"check-decisions: {result}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
