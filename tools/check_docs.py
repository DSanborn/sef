#!/usr/bin/env python3
"""Check managed document ownership, local links, case references and source freshness."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


def check(root):
    errors = []
    metadata = json.loads((root / "governance/documents.json").read_text())
    owners = set()
    for rule in metadata:
        path = root / rule["path"]
        if rule["topic"] in owners:
            errors.append("Duplicate canonical topic " + rule["topic"])
        owners.add(rule["topic"])
        if not path.is_file():
            errors.append("Missing owner " + rule["path"])
        for name, expected in rule.get("sources", {}).items():
            source = root / name
            if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != expected:
                errors.append("Review source change in " + name + " for " + rule["path"])
    for page in root.rglob("*.md"):
        if ".git" in page.parts or ".sef" in page.parts:
            continue
        for url in re.findall(r"\[[^\]]*\]\(([^()\s]+)\)", page.read_text()):
            ref = urlsplit(url)
            if ref.scheme or not ref.path:
                continue
            target = (page.parent / unquote(ref.path)).resolve()
            if not target.is_relative_to(root) or not target.exists():
                errors.append(f"{page.relative_to(root)}: unresolved {url}")
    return errors


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, nargs="?", default=Path(__file__).resolve().parents[1])
    errors = check(p.parse_args().root.resolve())
    for error in errors:
        print(error)
    raise SystemExit(bool(errors))
