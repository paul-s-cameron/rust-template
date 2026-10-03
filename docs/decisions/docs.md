# Documentation decisions (DL)

This area covers how the template explains itself and how a generated project documents itself:
the template README and its decision index, these detail records, decision IDs at the point of
use, the script that keeps all three in step, the documentation a generated project starts with,
and how strongly claims are worded. The exact formats are specified in `docs/maintaining.md`,
"Decision log formats". Paths below are template repository paths (`template/` is the payload).
In **Why**, [verified] means run on the maintainer's machine (2026-10-02 unless stated),
[documented] means the linked primary source says so, and [judgement] marks a design call.

## D-DL-01 Template README
- **Decision:** `README.md` is the entry point for people and for a fresh agent session. It holds,
  in order: what the template is, with a note on reading the file in parts; a quick start
  (interactive, `--silent -d ...`, and the favorite); the options table; the generated trees; a
  short workflow summary; "Customising", every documented post-generation edit;
  "Embedded / no_std" (D-TL-34); the update path (D-CG-19); "Personal setup" (D-AG-09); a link to
  `docs/maintaining.md`; known limitations; and last the decision index. The index has one table
  per area, each under its own heading with a link to the area's record file, and one row per
  decision with ID, decision, default, option, a one- or two-sentence why, alternatives, files
  and sources, each ID linking to its record. Decision, Why and Alternatives cells stay within
  200, 250 and 160 characters; the record holds the rest. Deviations from the design: the exact
  snippets live in `docs/customising.md` and `docs/embedded.md`, which the README's Customising
  and Embedded / no_std sections summarise and link, because with the steps and checks each edit
  needs they run to over 2,000 lines; and the index comes last instead of after the generated
  trees, because it is most of the file.
- **Default / option:** Not an option.
- **Why:** The developer asked that the README list and explain every decision, so that a new
  thread or a person understands what was built and why. The whole file is longer than one read
  by an agent: in the pre-release review a fresh session was shown only the part before the index,
  and its next read, part of the index, was refused as too large [verified, 2026-10-03]. So the
  guide comes first and reads in one pass, and the index follows in per-area tables that each
  read on their own, with the depth one click away in the records (D-DL-02). The length limits
  keep the rows from growing back. Of the templates studied, jonhoo's rust-ci-conf explains its
  choices only in comments beside the configuration,
  with no index [documented: [DOCS.md](https://github.com/jonhoo/rust-ci-conf/blob/main/.github/DOCS.md)],
  and bevy_new_2d's design notes pair each pattern with its reasoning but carry no IDs,
  alternatives or sources [documented:
  [design.md](https://github.com/TheBevyFlock/bevy_new_2d/blob/main/docs/design.md)].
- **Alternatives:** Everything in the README inside `<details>` blocks (about 1,000 lines);
  comments only, as in rust-ci-conf; prose only, as in bevy_new_2d. The index split into per-area
  files behind a short README, which this record's first Revisit-when trigger proposed: the
  developer wants every decision listed and explained in the README itself. Dropping the
  Alternatives and Sources columns from the README: the rows would no longer show what was
  rejected or on what evidence, and the D-DL-06 labels sit in Sources.
- **Implemented in:** `README.md`, with the index tables between `<!-- decision-index:start -->`
  and `<!-- decision-index:end -->` in the format of `docs/maintaining.md`; `docs/customising.md`
  and `docs/embedded.md` for the snippets.
- **Enforced by:** `scripts/check_decisions.py` (`just check-decisions`, template CI's `decisions`
  job): the index exists and parses, every cell rule holds, cell lengths included, every
  placeholder has exactly one row, and every ID link reaches its record. The section order and
  the other sections are instruction only.
- **Revisit when:** The guide no longer reads in one pass, or one area table no longer reads on
  its own; then shorten that area's rows or split the area.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the index moved to the end, each area table links its record file, and cells have
  length limits.

## D-DL-02 Detail records
- **Decision:** Each decision has a record in `docs/decisions/<area>.md`, one file per area code,
  under a level-2 heading that starts with its ID. A record has eight fields: Decision, Default /
  option, Why (evidence marked, sources inline), Alternatives, Implemented in, Enforced by,
  Revisit when, and Status with the template version and date. IDs are never renumbered or reused;
  a replaced decision keeps its record, and its Status names the successor.
- **Default / option:** Not an option.
- **Why:** The index row says what and why in a sentence; the record carries what someone needs
  before changing a decision: the evidence, the options rejected, the files and checks involved.
  The fields follow the shape of MADR (context, options, outcome, consequences, confirmation)
  [documented: [MADR](https://adr.github.io/madr/)], adding "Implemented in" and "Enforced by" so a
  reader can go from a decision to its files and checks, and "Revisit when" so a decision is
  re-examined on a named trigger rather than by taste. Stable IDs keep the comments in config files
  valid (D-DL-03).
- **Alternatives:** One MADR file per decision, about a hundred files; the records inside the
  README (D-DL-01).
- **Implemented in:** `docs/decisions/agent-files.md`, `claude-config.md`, `workflow.md`,
  `tooling.md`, `modules.md`, `cargo-generate.md` and `docs.md`; the format in
  `docs/maintaining.md`, "Records".
- **Enforced by:** `scripts/check_decisions.py`: every record has all eight fields, none empty;
  Status names a `vX.Y.Z` version and a date; every record has an index row and every row a
  record; each row links to its record's heading anchor; no ID has two records or sits in the wrong
  area file.
- **Revisit when:** The fields stop answering the questions maintainers actually ask.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-DL-03 Decision IDs at the point of use
- **Decision:** A file that implements a decision carries its ID where it applies: `# D-XX-NN` in
  TOML, YAML, justfiles, shell and git files and `.editorconfig`; `// D-XX-NN` in Rhai; inside block
  HTML comments in `AGENTS.md`, `CLAUDE.md` and `docs/dev/*.md`; inside Liquid comment blocks in
  `settings.json.liquid`. Files that cannot carry a comment (the rendered settings.json, the skills,
  `Cargo.lock`, the licence texts) are listed in the index's Files column instead.
- **Default / option:** Not an option.
- **Why:** "Why is this line here?" should have an answer in place, and a search for an ID should
  find every point of use, so section comments list IDs one by one. Claude Code strips block-level
  HTML comments from CLAUDE.md before they reach the model [documented:
  [memory](https://code.claude.com/docs/en/memory)], so IDs there cost no tokens, while an ID in
  visible text would. Strict JSON has no comments, a comment would make Cargo rewrite
  `Cargo.lock` and would alter a licence text, and in skills it would cost tokens on every load.
  `just --list` shows only a recipe's last comment line, so in justfiles the ID goes on the line
  above the description [verified, just 1.58.0].
- **Alternatives:** IDs only in the README, with no way back from a config line to its reason; IDs
  in the visible text of instruction files, which costs tokens on every turn.
- **Implemented in:** The payload and maintainer files, for example `template/Cargo.toml.liquid`,
  `template/justfile.liquid`, `template/pre.rhai`, `template/AGENTS.md.liquid`,
  `template/.claude/settings.json.liquid`, `justfile`, `test-matrix.sh`; the table in
  `docs/maintaining.md`, "IDs at the point of use".
- **Enforced by:** `scripts/check_decisions.py`: every shipped config file under `template/` carries
  an ID or is listed in a Files cell (JSON, skills and `Cargo.lock` must be listed); every
  referenced ID has an index row; an ID outside an HTML comment in an instruction file fails.
  `scripts/check_project.py` on every matrix row: no ID in the visible text of the generated
  AGENTS.md, CLAUDE.md, skills and docs/dev files, and every HTML comment is block-level so Claude
  Code strips it.
- **Revisit when:** Claude Code stops stripping block comments, or starts stripping them in skills.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-DL-04 Decision log check
- **Decision:** `scripts/check_decisions.py` checks the README index and the records against the
  repository. It fails on: no index or a malformed row; a placeholder that is not in the Option
  cell of exactly one row; a shipped config file with neither an ID nor a Files listing; an ID that
  is referenced but has no row, has two rows or records, or uses an unknown area; an empty
  Decision, Default, Alternatives, Why or Sources cell, or `-` in Why or Sources; a Decision, Why
  or Alternatives cell longer than 200, 250 or 160 characters (D-DL-01); a link that misses its
  record; a record that lacks a field or a row; a Files entry that does not exist; an
  ID in the visible text of an instruction file. An ID that nothing outside the log references is
  a warning. The per-combination half (generated AGENTS.md at most 120 lines; every `just` recipe
  named in docs, skills, settings or CI exists) runs in `scripts/check_project.py` on every matrix
  row.
- **Default / option:** Not an option.
- **Why:** None of the templates studied has anything that stops code, placeholders and
  documentation from drifting apart [judgement, from the templates compared for D-DL-01]. The
  script is stdlib Python with `tomllib` rather than the bash first proposed, because nested
  `[conditional.*.placeholders]` tables need a real TOML parser and the matrix scripts are Python
  already. It was mutation-tested on a copy of the repository with a synthetic index: all 14
  injected defects were caught [verified]. The spec's list of failures was extended (empty
  Decision, Default and Alternatives cells, broken links, missing record fields, missing Files
  paths, visible IDs, and since the pre-release review over-long cells) because each is a way for
  the log to rot unnoticed. The length check was seen failing on a copy with one Why cell
  lengthened past its limit [verified, 2026-10-03].
- **Alternatives:** A bash script; an xtask, ruled out with any root crate (D-CG-01); no check.
- **Implemented in:** `scripts/check_decisions.py`; the root `justfile` (`check-decisions`);
  `.github/workflows/template-ci.yml`, job `decisions`; `scripts/check_project.py` (agents and
  recipes sections); `docs/maintaining.md`, "What check_decisions.py enforces".
- **Enforced by:** Template CI's `decisions` job and the maintainer `verify` skill, which runs
  `just check-decisions` before each commit (D-CG-20).
- **Revisit when:** The formats in `docs/maintaining.md` change; change the script in the same
  commit.
- **Status:** accepted, template v0.1.0, 2026-10-03; revised 2026-10-03 after the pre-release
  review: the cell length check.

## D-DL-05 Documentation in a generated project
- **Decision:** A generated project starts with: `README.md` (a TODO description, prerequisites
  including Git for Windows, `just setup`, `just doctor` and `just verify`, the first-commit
  commands, Bevy notes, a Conventions section naming the template version and the prompted
  options, and a License section matching the licence); `CHANGELOG.md` in Keep a Changelog form;
  `docs/dev/workflow.md` and `docs/dev/rust-conventions.md`; and
  `docs/decisions/0001-template-baseline.md`, an ADR recording every option value with its
  decision IDs and a `[values]` block. Project ADRs continue from 0002 and supersede parts of
  0001. The template's own decision log is not copied.
- **Default / option:** Not an option.
- **Why:** A project needs its starting conventions on record in its own repository, where agents
  look (AGENTS.md points to `docs/decisions/`), without the noise of the template's whole log;
  ADR 0001's IDs lead to the template records for anyone who wants the reasons. Later ADRs use
  MADR's minimal form [documented: [MADR](https://adr.github.io/madr/)]. ADR 0001 names the records
  by repository path (`docs/decisions/<area>.md`, anchored by ID) instead of linking them, because
  the template has no hosting URL yet (D-CG-02); until it has one, ADR 0001 points the reader to a
  local checkout, such as the one the favorite `rust` names, and the template README's Known
  limitations say that a generated project alone cannot reach the records. A machine-local
  absolute path is not rendered: it would put the user's name on the front page of every project
  and lead nowhere on another machine. Its date is the generation date in UTC, from Liquid's `now`
  [verified, cargo-generate 0.23.7].
- **Alternatives:** Copying the template's decision log into each project; no ADR, which loses the
  option values after generation.
- **Implemented in:** `template/README.md.liquid`; `template/CHANGELOG.md`;
  `template/docs/dev/workflow.md.liquid` (section 4, the ADR template);
  `template/docs/dev/rust-conventions.md`;
  `template/docs/decisions/0001-template-baseline.md.liquid`.
- **Enforced by:** `scripts/check_project.py`: the files exist for each option, the `[values]`
  block equals the resolved options, every `just` recipe named in any generated Markdown file
  exists, and the hygiene checks pass. The content of the prose is instruction only.
- **Revisit when:** The template gets a hosting URL: add a `TEMPLATE_REPO` constant to pre.rhai,
  set unconditionally like `template_version`, render version-exact links
  (`<repo>/blob/v<version>/docs/decisions/<area>.md`) into ADR 0001, add the variable to the
  derived lists of the two check scripts and docs/maintaining.md, and drop the Known limitations
  entry.
- **Status:** accepted, template v0.1.0, 2026-10-03.

## D-DL-06 Calibrated claims
- **Decision:** The README and these records word evidence by its strength. Counts from surveys of
  other projects and templates are given without precise figures ("most", "a majority"); counts
  of the developer's own repositories, a small known set, may be exact and are marked as
  own-repository evidence. 2026 arXiv results are labelled preprints. Vercel's
  AGENTS.md-versus-skills result is labelled
  single-vendor, and the superpowers plugin's results self-reported. Supply-chain rules rest on
  general grounds, with the 2026 arrayref compromise and the Miri cache leak as illustrations
  only. Facts about Rust 1.97 to 1.100 are marked as dated, taken from changelogs, and nothing
  structural depends on 1.100.
- **Default / option:** Not an option.
- **Why:** A review of the research behind the template found claims stated more firmly than their
  evidence. Survey counts depend on the counting method and the repositories chosen, while a
  count of the developer's own repositories can be checked against a known list; the 2026
  studies of agent instruction files are recent, small and not peer reviewed (for example
  [arXiv 2602.11988](https://arxiv.org/abs/2602.11988)); a vendor's own evaluation
  ([Vercel](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals)) and an
  author's own numbers ([superpowers](https://github.com/obra/superpowers)) cannot be checked; and
  a single incident ([arrayref](https://blog.rust-lang.org/2026/08/20/supply-chain-attack-on-arrayref/))
  illustrates a risk without measuring it. A maintainer acting on an overstated claim would defend
  a decision for the wrong reason [judgement].
- **Alternatives:** Quoting figures as found; leaving weak evidence out, although it still points
  somewhere useful.
- **Implemented in:** `README.md` and `docs/decisions/*.md`, where each record's Why marks the
  kind of evidence behind each claim.
- **Enforced by:** Instruction only; review of each change to the decision log.
- **Revisit when:** A cited preprint is published in a reviewed venue, or a dated Rust release
  ships (then check the fact and drop the "dated" mark).
- **Status:** accepted, template v0.1.0, 2026-10-03.
