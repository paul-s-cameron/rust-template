"""Validate JSON files against one JSON schema (D-CG-17).

    python scripts/check_schema.py <schema.json> <file.json>...

test-matrix.sh passes every rendered .claude/settings.json with the schema Claude Code's settings
point at (https://json.schemastore.org/claude-code-settings.json). One process for all files,
because importing jsonschema costs about a second on Windows. Needs the jsonschema package.
Exit code 1 when any file is invalid.
"""

import json
import pathlib
import sys

try:
    import jsonschema
except ImportError:
    sys.exit("check_schema.py needs the jsonschema package: python -m pip install jsonschema")


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    schema = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    validator = jsonschema.validators.validator_for(schema)(schema)
    failed = 0
    for name in sys.argv[2:]:
        path = pathlib.Path(name)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"FAIL {path}: {e}")
            failed += 1
            continue
        errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
        if errors:
            failed += 1
            print(f"FAIL {path}:")
            for e in errors[:10]:
                print(f"  - {'/'.join(map(str, e.path)) or '(root)'}: {e.message}")
    print(f"schema: {len(sys.argv) - 2 - failed} of {len(sys.argv) - 2} file(s) valid")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
