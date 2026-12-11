"""Regenerates the shared contract: ``python -m app.codegen [--check]``.

Writes the JSON Schema to ``schema/contract.schema.json`` and the Zod/TypeScript
module to ``frontend/src/generated/contract.ts``. With ``--check`` nothing is
written and the exit code says whether the committed files are up to date.
"""

import sys

from app.codegen.contract import ContractArtifacts


def main(argv: list[str]) -> int:
    artifacts = ContractArtifacts.default()
    if "--check" in argv:
        stale = artifacts.stale_files()
        for path in stale:
            print(f"Out of date: {path}. Run `python -m app.codegen`.", file=sys.stderr)
        return 1 if stale else 0
    for path in artifacts.write():
        print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
