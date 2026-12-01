#!/usr/bin/env python3
"""Record and verify committed inputs from a project of your choice."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath


def git(checkout, *args):
    return subprocess.check_output(
        ["git", "-C", str(checkout), *args], stderr=subprocess.PIPE, timeout=15
    )


def manifest(checkout, revision, paths):
    if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", revision):
        raise ValueError("Expected a full Git commit ID")
    if not paths or len(set(paths)) != len(paths):
        raise ValueError("Supply one or more distinct repository-relative file paths")
    if git(checkout, "cat-file", "-t", revision).strip() != b"commit":
        raise ValueError("Revision must identify a commit")
    files = {}
    for path in sorted(paths):
        name = PurePosixPath(path)
        if not name.parts or name.is_absolute() or ".." in name.parts or name.as_posix() != path:
            raise ValueError(f"Invalid repository path: {path}")
        rows = git(
            checkout, "--literal-pathspecs", "ls-tree", "--full-tree", "-z", revision, "--", path
        )
        header, _, raw_name = rows.partition(b"\t")
        if raw_name != path.encode() + b"\0":
            raise ValueError(f"File not present in the selected commit: {path}")
        mode, kind, oid = header.decode("ascii").split()
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError(f"Expected a regular source file: {path}")
        content = git(checkout, "cat-file", "blob", oid)
        files[path] = hashlib.sha256(content).hexdigest()
    return {"schemaVersion": 1, "revision": revision, "files": files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="Git repository containing the inputs")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--record", nargs="+", metavar="PATH", help="record files from HEAD")
    mode.add_argument("--manifest", type=Path, help="verify files at the recorded commit")
    args = parser.parse_args()
    try:
        if args.record:
            head = git(args.checkout, "rev-parse", "--verify", "HEAD").decode().strip()
            result = manifest(args.checkout, head, args.record)
        else:
            expected = json.loads(args.manifest.read_bytes())
            if (
                not isinstance(expected, dict)
                or type(expected.get("schemaVersion")) is not int
                or not isinstance(expected.get("files"), dict)
            ):
                raise ValueError("Invalid provenance manifest")
            actual = manifest(args.checkout, expected["revision"], expected["files"])
            if expected != actual:
                raise ValueError("Recorded inputs differ from the committed files")
            result = {"revision": actual["revision"], "verifiedFiles": len(actual["files"])}
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Provenance check failed: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
