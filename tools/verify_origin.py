#!/usr/bin/env python3
"""Optional read-only provenance check against a separately supplied source checkout."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("checkout", type=Path)
source = p.parse_args().checkout
assessment = json.loads((ROOT / "provenance/source-assessment.json").read_bytes())
commit = assessment["revision"]
checked = {}
for row in assessment["capabilities"]:
    checked.update(row["sources"])
    for receipt in row["historicalEvidence"]:
        if identity := receipt["historicalReceipt"]:
            checked["requirements/evidence/" + identity + ".json"] = identity
for path, expected in checked.items():
    data = subprocess.check_output(["git", "show", commit + ":" + path], cwd=source, timeout=10)
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit("Source mismatch in " + path)
print(json.dumps({"revision": commit, "verifiedSourceObjects": len(checked)}))
