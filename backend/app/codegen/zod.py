"""Generates TypeScript + Zod source from the JSON Schema that Pydantic emits.

Only the JSON Schema subset our contract uses is supported, and anything else
raises ``UnsupportedSchemaError`` so the generator can never silently produce a
looser type than the backend enforces. Each schema keyword is handled by its own
small Strategy, tried in order by ``ZodEmitter`` (a Chain of Responsibility).
"""

import json
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from pydantic import BaseModel
from pydantic.json_schema import models_json_schema

Schema = Mapping[str, Any]
REF_PREFIX = "#/$defs/"


class UnsupportedSchemaError(ValueError):
    pass


def schema_name(name: str) -> str:
    return f"{name}Schema"


def _literal(value: Any) -> str:
    return json.dumps(value)


def _bounds(expr: str, schema: Schema, low: str, high: str) -> str:
    if low in schema:
        expr += f".min({schema[low]})"
    if high in schema:
        expr += f".max({schema[high]})"
    return expr


class ZodEmitter:
    """Translates one JSON Schema node into a Zod expression."""

    def __init__(self) -> None:
        self._handlers: Sequence[tuple[Callable[[Schema], bool], Callable[[Schema], str]]] = (
            (lambda s: "$ref" in s, self._ref),
            (lambda s: "const" in s, lambda s: f"z.literal({_literal(s['const'])})"),
            (lambda s: "enum" in s, self._enum),
            (lambda s: "oneOf" in s and "discriminator" in s, self._discriminated_union),
            (lambda s: "anyOf" in s, self._any_of),
            (lambda s: s.get("type") == "string", self._string),
            (lambda s: s.get("type") in ("number", "integer"), self._number),
            (lambda s: s.get("type") == "boolean", lambda s: "z.boolean()"),
            (lambda s: s.get("type") == "null", lambda s: "z.null()"),
            (lambda s: s.get("type") == "array", self._array),
            (lambda s: s.get("type") == "object", self._object),
        )

    def emit(self, schema: Schema) -> str:
        for matches, handle in self._handlers:
            if matches(schema):
                return handle(schema)
        raise UnsupportedSchemaError(f"Unsupported schema node: {schema}")

    def _ref(self, schema: Schema) -> str:
        return schema_name(ref_target(schema["$ref"]))

    def _enum(self, schema: Schema) -> str:
        return f"z.enum([{', '.join(_literal(v) for v in schema['enum'])}])"

    def _discriminated_union(self, schema: Schema) -> str:
        key = schema["discriminator"]["propertyName"]
        options = ", ".join(self.emit(option) for option in schema["oneOf"])
        return f"z.discriminatedUnion({_literal(key)}, [{options}])"

    def _any_of(self, schema: Schema) -> str:
        options = [option for option in schema["anyOf"] if option.get("type") != "null"]
        nullable = len(options) < len(schema["anyOf"])
        if len(options) == 1:
            expr = self.emit(options[0])
        else:
            expr = f"z.union([{', '.join(self.emit(option) for option in options)}])"
        return f"{expr}.nullable()" if nullable else expr

    def _string(self, schema: Schema) -> str:
        return _bounds("z.string()", schema, "minLength", "maxLength")

    def _number(self, schema: Schema) -> str:
        expr = "z.number().int()" if schema["type"] == "integer" else "z.number()"
        expr = _bounds(expr, schema, "minimum", "maximum")
        if "exclusiveMinimum" in schema:
            expr += f".gt({schema['exclusiveMinimum']})"
        if "exclusiveMaximum" in schema:
            expr += f".lt({schema['exclusiveMaximum']})"
        return expr

    def _array(self, schema: Schema) -> str:
        return _bounds(f"z.array({self.emit(schema['items'])})", schema, "minItems", "maxItems")

    def _object(self, schema: Schema) -> str:
        properties: Mapping[str, Schema] = schema.get("properties", {})
        extra = schema.get("additionalProperties")
        if not properties and isinstance(extra, Mapping):
            return f"z.record({self._record_key(schema)}, {self.emit(extra)})"
        required = set(schema.get("required", ()))
        fields = "".join(
            f"\n  {name}: {self.emit(prop)}{'' if name in required else '.optional()'},"
            for name, prop in properties.items()
        )
        strict = ".strict()" if extra is False else ""
        return f"z.object({{{fields}\n}}){strict}"

    def _record_key(self, schema: Schema) -> str:
        names = schema.get("propertyNames")
        return self.emit(names) if names else "z.string()"


def ref_target(ref: str) -> str:
    if not ref.startswith(REF_PREFIX):
        raise UnsupportedSchemaError(f"Unsupported $ref: {ref}")
    return ref[len(REF_PREFIX):]


def _references(node: Any) -> set[str]:
    if isinstance(node, Mapping):
        found = {ref_target(node["$ref"])} if "$ref" in node else set()
        for value in node.values():
            found |= _references(value)
        return found
    if isinstance(node, list):
        return set().union(*(_references(item) for item in node)) if node else set()
    return set()


def topological_order(definitions: Mapping[str, Schema]) -> list[str]:
    """Definitions sorted so each one comes after everything it references."""
    ordered: list[str] = []
    visiting: set[str] = set()

    def visit(name: str) -> None:
        if name in ordered:
            return
        if name in visiting:
            raise UnsupportedSchemaError(f"Recursive schema is not supported: {name}")
        visiting.add(name)
        for dependency in sorted(_references(definitions[name])):
            visit(dependency)
        visiting.discard(name)
        ordered.append(name)

    for name in sorted(definitions):
        visit(name)
    return ordered


def contract_schema(
    validation: Sequence[type[BaseModel]], serialization: Sequence[type[BaseModel]]
) -> dict[str, Any]:
    """One JSON Schema document holding every model under ``$defs``.

    Requests use the validation shape (defaults are optional) and responses the
    serialization shape (every field is present).
    """
    pairs = [(model, "validation") for model in validation]
    pairs += [(model, "serialization") for model in serialization]
    _, document = models_json_schema(pairs, ref_template=REF_PREFIX + "{model}")  # type: ignore[arg-type]
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", **document}


def generate_typescript(document: Schema, header: str) -> str:
    definitions: Mapping[str, Schema] = document["$defs"]
    emitter = ZodEmitter()
    chunks = [header, 'import { z } from "zod";\n']
    for name in topological_order(definitions):
        definition = definitions[name]
        doc = definition.get("description")
        comment = f"/** {' '.join(doc.split())} */\n" if doc else ""
        chunks.append(
            f"{comment}export const {schema_name(name)} = {emitter.emit(definition)};\n"
            f"export type {name} = z.infer<typeof {schema_name(name)}>;\n"
        )
    return "\n".join(chunks)
