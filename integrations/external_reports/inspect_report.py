#!/usr/bin/env python3
"""Inspect an external evaluation report against its expected run identity."""

import argparse
import hashlib
import json
import math
from pathlib import Path


def inspect(data, run, scenario, revision):
    report = json.loads(data)
    if (
        not run.strip()
        or not scenario.strip()
        or report["id"] != run
        or report["scenario_id"] != scenario
        or type(report["revision"]) is not int
        or report["revision"] != revision
    ):
        raise ValueError("Unexpected run, scenario or evaluation revision")
    if not isinstance(report.get("results"), list):
        raise ValueError("Expected a list of observations")
    observations = [
        {
            "step": row["step"],
            "operation": row["operation"],
            "operationVersion": row.get("operation_version", 1),
            "status": row["status"],
            "level": row.get("evidence_level", "unspecified"),
        }
        for row in report["results"]
    ]
    return {
        "run": run,
        "scenario": scenario,
        "revision": revision,
        "reportSHA256": hashlib.sha256(data).hexdigest(),
        "state": report["state"],
        "executionVerdict": report.get("execution_verdict"),
        "cleanup": report.get("cleanup_status", "pending"),
        "started": report["started"],
        "ended": report.get("ended"),
        "environmentSHA256": report.get("environment_sha256"),
        "observations": observations,
        "artifacts": report.get("artifacts", []),
        "source": "external-report",
    }


def passed(result):
    times = (result["started"], result["ended"])
    return (
        result["state"] == result["executionVerdict"] == "passed"
        and all(type(t) is int or type(t) is float and math.isfinite(t) for t in times)
        and times[1] >= times[0]
        and result["cleanup"] == "complete"
        and bool(result["observations"])
        and all(r["status"] == "passed" for r in result["observations"])
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--run", required=True)
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--revision", required=True, type=int)
    parser.add_argument(
        "--require-pass", action="store_true", help="require all observations and cleanup to pass"
    )
    args = parser.parse_args()
    try:
        result = inspect(args.report.read_bytes(), args.run, args.scenario, args.revision)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(2, f"Invalid evaluation report: {error}\n")
    print(json.dumps(result, indent=2))
    if args.require_pass:
        if not passed(result):
            return 1
        print("Observed completed evaluation with confirmed cleanup")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
