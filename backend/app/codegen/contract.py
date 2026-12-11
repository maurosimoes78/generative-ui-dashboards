"""The frontend contract: which models are exported and where the files go."""

import json
from dataclasses import dataclass
from pathlib import Path

from app.codegen.zod import contract_schema, generate_typescript
from app.schemas.api import AskRequest, AskResponse, ExploreRequest, Suggestions

REPO_ROOT = Path(__file__).resolve().parents[3]

HEADER = """\
// This file is generated from the Pydantic models by `python -m app.codegen`.
// Do not edit it by hand: change the models and regenerate.
"""


@dataclass(frozen=True)
class ContractArtifacts:
    schema_path: Path
    typescript_path: Path

    @classmethod
    def default(cls) -> "ContractArtifacts":
        return cls(
            schema_path=REPO_ROOT / "schema" / "contract.schema.json",
            typescript_path=REPO_ROOT / "frontend" / "src" / "generated" / "contract.ts",
        )

    def render(self) -> dict[Path, str]:
        document = contract_schema(
            validation=[AskRequest, ExploreRequest], serialization=[AskResponse, Suggestions]
        )
        return {
            self.schema_path: json.dumps(document, indent=2) + "\n",
            self.typescript_path: generate_typescript(document, HEADER),
        }

    def write(self) -> list[Path]:
        written = []
        for path, content in self.render().items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
            written.append(path)
        return written

    def stale_files(self) -> list[Path]:
        return [
            path
            for path, content in self.render().items()
            if not path.exists() or path.read_text(encoding="utf-8") != content
        ]
