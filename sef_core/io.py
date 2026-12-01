"""Shared file boundary, strict JSON reader and atomic writes."""

import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

HOME = Path(__file__).resolve().parents[1]


class Problem(ValueError):
    pass


def utc():
    return datetime.now(timezone.utc).isoformat()


def encode(obj):
    return (
        json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise Problem(f"Duplicate JSON key {key}")
        obj[key] = value
    return obj


def parse(data):
    def invalid(value):
        raise Problem(f"Invalid JSON number {value}")

    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid)


def read(path):
    return parse(path.read_bytes())


def safe(root, name):
    if not isinstance(name, str) or not name or "\\" in name or re.match(r"^[A-Za-z]:", name):
        raise Problem(f"Invalid project path {name!r}")
    parts = name.split("/")
    if PurePosixPath(name).is_absolute() or any(p in {"", ".", "..", ".git"} for p in parts):
        raise Problem(f"Invalid project path {name!r}")
    target = root
    for part in parts:
        target /= part
        if target.is_symlink():
            raise Problem(f"Symlink requires operator review: {name}")
    return target


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def save(path, obj):
    write(path, encode(obj))


@contextmanager
def lock(path):
    # Advisory OS lock also releases on process death. Keep a stable lock inode.
    import fcntl

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Problem("Another SEF operation holds the project lock") from None
        yield


def validate(value, schema, path="$"):
    """Evaluate the closed subset of JSON Schema used by the shipped contracts."""
    kinds = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool}
    kind = schema.get("type")
    if kind and type(value) is not kinds[kind]:
        raise Problem(f"{path}: expected {kind}")
    if "const" in schema and value != schema["const"]:
        raise Problem(f"{path}: expected {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        raise Problem(f"{path}: expected one of {schema['enum']}")
    if isinstance(value, dict):
        missing = set(schema.get("required", ())) - value.keys()
        if missing:
            raise Problem(f"{path}: missing {sorted(missing)}")
        for key, item in value.items():
            subschema = schema.get("properties", {}).get(
                key, schema.get("additionalProperties", True)
            )
            if subschema is False:
                raise Problem(f"{path}: unknown field {key}")
            if isinstance(subschema, dict):
                validate(item, subschema, f"{path}.{key}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            raise Problem(f"{path}: too few items")
        if schema.get("uniqueItems") and len(set(map(encode, value))) != len(value):
            raise Problem(f"{path}: duplicate items")
        for index, item in enumerate(value):
            validate(item, schema["items"], f"{path}[{index}]")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0) or not re.search(
            schema.get("pattern", ""), value
        ):
            raise Problem(f"{path}: invalid text")
    if type(value) is int and not schema.get("minimum", value) <= value <= schema.get(
        "maximum", value
    ):
        raise Problem(f"{path}: integer outside limits")


def contract(name, value):
    validate(value, read(HOME / "schemas" / (name + ".json")))
    return value
