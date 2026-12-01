
"""Load and validate the four persisted message contracts."""

from functools import cache
from importlib.resources import files
import json

from jsonschema import Draft202012Validator


@cache
def validator(name: str) -> Draft202012Validator:
    path = files(__package__) / "schemas" / (name + ".json")
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def checked(name: str, value: dict) -> dict:
    validator(name).validate(value)
    return value


def canonical(value: dict) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))
