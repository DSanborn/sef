#!/usr/bin/env python3
"""Fail closed on missing or unapproved CycloneDX component licenses."""

import argparse
import json
from pathlib import Path


def findings(bom, policy):
    if bom.get("bomFormat") != "CycloneDX" or not isinstance(bom.get("components"), list):
        raise ValueError("Expected a CycloneDX component inventory")
    allowed = set(policy["allowed"])

    def walk(items):
        for item in items:
            yield item
            yield from walk(item.get("components", []))

    problems = []
    for component in walk(bom["components"]):
        entries = component.get("licenses", [])
        identifiers = [
            entry.get("expression") or entry.get("license", {}).get("id") for entry in entries
        ]
        if not identifiers or any(value not in allowed for value in identifiers):
            problems.append(component.get("bom-ref") or component["name"])
    return problems


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bom", type=Path)
    parser.add_argument("policy", type=Path)
    args = parser.parse_args()
    rows = findings(json.loads(args.bom.read_bytes()), json.loads(args.policy.read_bytes()))
    print(json.dumps({"requiresReview": rows}))
    raise SystemExit(bool(rows))
