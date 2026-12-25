"""What the schema validator accepts, and what it rejects."""
from tools.schema import validate

SCHEMA = {
    "type": "object",
    "properties": {
        "command": {"type": "string"},
        "count": {"type": "integer"},
        "mode": {"type": "string", "enum": ["fast", "slow"]},
    },
    "required": ["command"],
    "additionalProperties": False,
}


def test_valid_minimal():
    assert validate({"command": "ls"}, SCHEMA) == []


def test_missing_required():
    errs = validate({}, SCHEMA)
    assert any("missing required property 'command'" in e for e in errs)


def test_wrong_type():
    errs = validate({"command": "ls", "count": "three"}, SCHEMA)
    assert any("expected integer" in e for e in errs)


def test_additional_property_rejected():
    errs = validate({"command": "ls", "extra": 1}, SCHEMA)
    assert any("unexpected property 'extra'" in e for e in errs)


def test_enum_accepts_and_rejects():
    assert validate({"command": "ls", "mode": "fast"}, SCHEMA) == []
    errs = validate({"command": "ls", "mode": "warp"}, SCHEMA)
    assert any("is not one of" in e for e in errs)


def test_bool_is_not_an_integer():
    errs = validate({"command": "ls", "count": True}, SCHEMA)
    assert any("expected integer" in e for e in errs)
    assert validate(True, {"enum": [1, 2]}) != []


def test_a_whole_number_is_an_integer():
    assert validate(3.0, {"type": "integer"}) == []
    assert validate(3.5, {"type": "integer"}) != []


def test_a_field_may_have_two_types():
    schema = {"type": ["string", "null"]}
    assert validate(None, schema) == [] and validate("a", schema) == []
    assert validate(1, schema) == ["$: expected string or null, got integer"]


def test_true_and_false_are_schemas_too():
    assert validate({"a": 1}, {"properties": {"a": True}}) == []
    assert validate({"a": 1}, {"properties": {"a": False}}) != []


def test_a_schema_without_a_type_is_still_checked():
    schema = {k: v for k, v in SCHEMA.items() if k != "type"}
    assert validate({"extra": 1}, schema) != []
    assert validate([1, "two"], {"items": {"type": "integer"}}) != []
