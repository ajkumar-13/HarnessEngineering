"""A small validator for part of JSON Schema, enough to check a tool call.

Supports: type (object / array / string / number / integer / boolean / null, or a
list of these), properties, required, enum, additionalProperties (bool), and
items. Returns a list of readable error strings, and an empty list means valid.
Other keywords, such as `minimum`, are ignored without a warning.
"""
from __future__ import annotations

_TYPES = {
    "object": dict, "array": list, "string": str,
    "number": (int, float), "integer": int, "boolean": bool, "null": type(None),
}


def _type_ok(value, expected: str) -> bool:
    # In Python, bool is a subclass of int. Keep the two JSON types apart.
    if expected == "boolean":
        return isinstance(value, bool)
    if expected in ("integer", "number") and isinstance(value, bool):
        return False
    if expected == "integer" and isinstance(value, float):
        return value.is_integer()  # JSON has one kind of number: 3.0 is an integer
    return isinstance(value, _TYPES[expected])  # a misspelt type name raises a KeyError


def _typename(value) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    for name, py in _TYPES.items():
        if name not in ("boolean", "integer", "number") and isinstance(value, py):
            return name
    return type(value).__name__


def validate(instance, schema: dict | bool, path: str = "$") -> list[str]:
    """Return a list of validation errors for `instance` against `schema`."""
    if isinstance(schema, bool):  # JSON Schema: true allows everything, false nothing
        return [] if schema else [f"{path}: no value is allowed here"]
    errors: list[str] = []
    expected = schema.get("type", [])
    names = expected if isinstance(expected, list) else [expected]
    if names and not any(_type_ok(instance, name) for name in names):
        return [f"{path}: expected {' or '.join(names)}, got {_typename(instance)}"]

    # In Python, True == 1. So we check that both are bool, or neither.
    if "enum" in schema and not any(instance == v and isinstance(instance, bool) == isinstance(v, bool)
                                    for v in schema["enum"]):
        errors.append(f"{path}: {instance!r} is not one of {schema['enum']}")

    if isinstance(instance, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{path}: missing required property '{key}'")
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in props:
                    errors.append(f"{path}: unexpected property '{key}'")
        for key, value in instance.items():
            if key in props:
                errors += validate(value, props[key], f"{path}.{key}")

    if isinstance(instance, list) and "items" in schema:
        for i, item in enumerate(instance):
            errors += validate(item, schema["items"], f"{path}[{i}]")

    return errors
