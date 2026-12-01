#!/usr/bin/env python3
"""Back up one evidence artifact to S3 and restore by digest; use the AWS CLI credential chain."""

import argparse
import hashlib
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit


def transfer(mode, path, bucket, endpoint, expected):
    url = urlsplit(endpoint)
    if url.scheme != "https" or not url.hostname or url.username or url.query or url.fragment:
        raise ValueError("Supply a reviewed HTTPS object store endpoint")
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", bucket):
        raise ValueError("Invalid bucket")

    def checksum(file):
        with file.open("rb") as source:
            return hashlib.file_digest(source, "sha256").hexdigest()

    if mode == "backup":
        expected = checksum(path)
    elif not expected or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Restore requires a SHA-256 digest")
    uri = f"s3://{bucket}/sef/sha256/{expected}"
    argv = ["aws", "--endpoint-url", endpoint, "s3", "cp", "--only-show-errors"]
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        check = Path(temp) / "readback"
        if mode == "backup":
            subprocess.run([*argv, str(path), uri], check=True, timeout=120)
        subprocess.run([*argv, uri, str(check)], check=True, timeout=120)
        if checksum(check) != expected:
            raise ValueError("Remote readback checksum mismatch")
        if mode == "restore":
            os.link(check, path)
    return expected


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["backup", "restore"])
    p.add_argument("path", type=Path)
    p.add_argument("--bucket", required=True)
    p.add_argument("--endpoint", required=True)
    p.add_argument("--digest")
    args = p.parse_args()
    print(transfer(args.action, args.path, args.bucket, args.endpoint, args.digest))
