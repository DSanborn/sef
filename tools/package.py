#!/usr/bin/env python3
"""Create a deterministic, source-only ZIP from a reviewed commit. Refuse existing output."""

import argparse
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sef_core.io import digest
from sef_core.quality import BAD_NAME, SECRET

EXCLUDE = {
    ".git",
    ".env",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".terraform",
    "dist",
    "build",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    ".cache",
    ".ci-out",
}


def package(root, output):
    dirty = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=all"], cwd=root
    )
    if dirty:
        raise ValueError("Commit or resolve all source changes before packaging")
    tree = subprocess.check_output(["git", "ls-tree", "-rz", "HEAD"], cwd=root)
    with tempfile.NamedTemporaryFile(
        dir=output.parent, prefix=".sef-release-", delete=False
    ) as tmp:
        temp = Path(tmp.name)
    try:
        count = 0
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as zipout:
            for item in tree.split(b"\0"):
                if not item:
                    continue
                meta, raw = item.split(b"\t", 1)
                mode, kind, oid = meta.decode().split()
                name = raw.decode()
                path = Path(name)
                if (
                    kind != "blob"
                    or mode not in ("100644", "100755")
                    or any(p in EXCLUDE for p in path.parts)
                    or BAD_NAME.fullmatch(path.name)
                    or path.suffix in (".pyc", ".zip", ".pem", ".log")
                    or name.startswith(".sef/state/")
                ):
                    raise ValueError(f"Unshippable tracked entry {name}")
                data = subprocess.check_output(["git", "cat-file", "blob", oid], cwd=root)
                if SECRET.search(data):
                    raise ValueError(f"Credential pattern in {name}")
                info = zipfile.ZipInfo("sef/" + name, (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = int(mode, 8) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                zipout.writestr(info, data)
                count += 1
        with zipfile.ZipFile(temp) as result:
            if result.testzip() or len(result.namelist()) != count:
                raise ValueError("ZIP integrity check failed")
        os.link(temp, output)
        return {"files": count, "sha256": digest(temp.read_bytes())}
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    import json

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    print(json.dumps(package(ROOT, p.parse_args().output)))
