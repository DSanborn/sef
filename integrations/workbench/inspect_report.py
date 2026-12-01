#!/usr/bin/env python3
"""Inspect an exported public Workbench RunReport against an independent identity."""

import argparse
import hashlib
import json
from pathlib import Path
from uuid import UUID


def inspect(data, run, scenario, revision):
    report = json.loads(data)
    if (
        UUID(report["id"]) != UUID(run)
        or UUID(report["scenario_id"]) != UUID(scenario)
        or type(report["revision"]) is not int
        or report["revision"] != revision
    ):
        raise ValueError("Unexpected run, test definition or published revision")
    if not isinstance(report.get("results"), list):
        raise ValueError("Missing step results")
    results = [
        {
            "step": r["step"],
            "operation": r["operation"],
            "operationVersion": r.get("operation_version", 1),
            "status": r["status"],
            "level": r.get("evidence_level", "unspecified"),
        }
        for r in report["results"]
    ]
    return {
        "run": run,
        "scenario": scenario,
        "revision": revision,
        "reportSHA256": hashlib.sha256(data).hexdigest(),
        "state": report["state"],
        "executionVerdict": report.get("execution_verdict"),
        "cleanup": report.get("cleanup_status", "Pending"),
        "started": report["started"],
        "ended": report.get("ended"),
        "environmentSHA256": report.get("environment_sha256"),
        "observations": results,
        "artifacts": report.get("artifacts", []),
        "source": "external-report",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("report", type=Path)
    p.add_argument("--run", required=True)
    p.add_argument("--scenario", required=True)
    p.add_argument("--revision", required=True, type=int)
    p.add_argument(
        "--require-pass",
        action="store_true",
        help="require a finished successful run and known cleanup",
    )
    args = p.parse_args()
    result = inspect(args.report.read_bytes(), args.run, args.scenario, args.revision)
    print(json.dumps(result, indent=2))
    if args.require_pass:
        valid = (
            result["state"] == result["executionVerdict"] == "passed"
            and type(result["started"]) in (int, float)
            and type(result["ended"]) in (int, float)
            and result["ended"] >= result["started"]
            and result["cleanup"] == "Released owned readers and observation leases."
            and bool(result["observations"])
            and all(r["status"] == "passed" for r in result["observations"])
        )
        if not valid:
            raise SystemExit(1)
        print("Observed completed Workbench run with confirmed cleanup")
