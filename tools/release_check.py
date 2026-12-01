#!/usr/bin/env python3
"""Run distribution invariants without a service or third-party packages."""

import ast
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sef_core.catalog import Catalog
from sef_core.io import read
from sef_core.lifecycle import drift, manifest
from sef_core.quality import scan


def main():
    failures = scan(ROOT)
    if failures:
        raise ValueError(f"Review release paths: {failures}")
    for p in ROOT.rglob("*.py"):
        if ".git" not in p.parts and "state" not in p.parts:
            ast.parse(p.read_bytes(), filename=str(p.relative_to(ROOT)))
    for p in ROOT.rglob("*.json"):
        if ".git" not in p.parts and "state" not in p.parts:
            read(p)
    cat = Catalog(ROOT)
    if drift(ROOT, manifest(ROOT)):
        raise ValueError("Foundation self-baseline drift")
    groups = read(ROOT / "verification/obligations.json")
    if set(groups) != set(cat.cases):
        raise ValueError("Self-qualification cases and obligations disagree")
    names = [n for group in groups.values() for n in group]
    if len(set(names)) != len(names):
        raise ValueError("Repeated release obligation")

    def identities(suite):
        for item in suite:
            if isinstance(item, unittest.TestSuite):
                yield from identities(item)
            else:
                yield item.id()

    discovered = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    if sorted(identities(discovered)) != sorted(names):
        raise ValueError("Named verification obligations differ from discovery")
    for row in read(ROOT / "profiles/registry.json").values():
        if not row["standard"] or not row["security"] or not row["checks"]:
            raise ValueError("Incomplete profile")
    print(
        json.dumps(
            {
                "structuralChecks": "passed",
                "profileCount": len(read(ROOT / "profiles/registry.json")),
                "caseGroups": len(groups),
                "namedTests": len(names),
            }
        )
    )


if __name__ == "__main__":
    main()
