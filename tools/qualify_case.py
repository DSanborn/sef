#!/usr/bin/env python3
"""Require all named unittest observations and emit one case-specific positive marker."""

import argparse
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]


def require_suite(names):
    if not names or len(set(names)) != len(names):
        raise ValueError("Expected distinct named obligations")
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)

    def flatten(tests):
        for item in tests:
            if isinstance(item, unittest.TestSuite):
                yield from flatten(item)
            else:
                yield item.id()

    if sorted(flatten(suite)) != sorted(names):
        raise ValueError("Resolved test identities differ from the reviewed obligations")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return (
        result.testsRun == len(names)
        and result.wasSuccessful()
        and not result.skipped
        and not result.expectedFailures
        and not result.unexpectedSuccesses
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("case")
    key = p.parse_args().case
    groups = json.loads((ROOT / "verification/obligations.json").read_bytes())
    if not require_suite(groups[key]):
        raise SystemExit(1)
    print("Qualified " + key)
