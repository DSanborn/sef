"""Observe the producer's public output from another process."""

import json
import subprocess
import sys
from pathlib import Path

producer = Path(__file__).with_name("produce.py")
actual = subprocess.check_output([sys.executable, str(producer)], timeout=5)
value = json.loads(actual)
if value != {"format": 1} or type(value["format"]) is not int:
    raise SystemExit("Delivered artifact violates format 1")
print("Observed format 1 in delivered JSON")
