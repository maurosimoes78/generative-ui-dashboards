from typing import Annotated, Literal

import pytest
from pydantic import BaseModel, ConfigDict, Field

from app.codegen.contract import ContractArtifacts
from app.codegen.zod import (
    UnsupportedSchemaError,
    ZodEmitter,
    contract_schema,
    generate_typescript,
    topological_order,
)


class Cat(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["cat"] = "cat"
    lives: int = Field(ge=0, le=9)


class Dog(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["dog"] = "dog"
    name: str | None = None
    tags: dict[str, float | str] = Field(default_factory=dict)


class Shelter(BaseModel):
    """A place with pets."""

    pets: list[Annotated[Cat | Dog, Field(discriminator="kind")]] = Field(min_length=1)
    size: Literal["small", "large"]


@pytest.fixture(scope="module")
def source() -> str:
    return generate_typescript(contract_schema([], [Shelter]), "// header\n")


def test_discriminated_union_and_strict_objects(source: str) -> None:
    assert 'z.discriminatedUnion("kind", [CatSchema, DogSchema])' in source
    assert "}).strict()" in source
    assert 'kind: z.literal("cat")' in source


def test_scalars_records_and_bounds(source: str) -> None:
    assert "lives: z.number().int().min(0).max(9)" in source
    assert "name: z.string().nullable()" in source
    assert "tags: z.record(z.string(), z.union([z.number(), z.string()]))" in source
    assert 'size: z.enum(["small", "large"])' in source
    assert ".min(1)" in source


def test_definitions_are_declared_before_use(source: str) -> None:
    assert source.index("export const CatSchema") < source.index("export const ShelterSchema")
    assert "/** A place with pets. */" in source
    assert "export type Shelter = z.infer<typeof ShelterSchema>;" in source


def test_validation_mode_makes_defaults_optional() -> None:
    source = generate_typescript(contract_schema([Dog], []), "")
    assert "name: z.string().nullable().optional()" in source


def test_unsupported_nodes_fail_loudly() -> None:
    with pytest.raises(UnsupportedSchemaError):
        ZodEmitter().emit({"type": "tuple"})
    with pytest.raises(UnsupportedSchemaError, match="Recursive"):
        topological_order({"A": {"$ref": "#/$defs/A"}})


def test_committed_contract_matches_the_models() -> None:
    """Fails when a model changes without `python -m app.codegen` being run."""
    assert ContractArtifacts.default().stale_files() == []
