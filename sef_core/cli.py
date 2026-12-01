"""Public command interface. All results are JSON except the optional status table."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import VERSION
from .admin import MockAdmin, bootstrap
from .catalog import Catalog
from .cycle import cycle
from .evidence import coverage, run_cases
from .io import HOME, Problem, digest, encode, lock, read, safe
from .lifecycle import install, manifest, migrate
from .project_fields import configure
from .quality import assess, doctor, gates
from .relations import MockLinks, relationships
from .tracker import Mock, Rest, reconcile


def parser():
    p = argparse.ArgumentParser(
        prog="sef", description="Portable requirements, verification and engineering lifecycle"
    )
    p.add_argument("--version", action="version", version=VERSION)
    p.add_argument(
        "--project",
        type=Path,
        default=Path.cwd(),
        help="consumer root (default: working directory)",
    )
    sub = p.add_subparsers(dest="action", required=True)
    for name in ("init", "adopt"):
        s = sub.add_parser(name, help="create an isolated .sef project namespace")
        s.add_argument("directory", type=Path, nargs="?")
        s.add_argument("--name")
        s.add_argument("--profile", action="append", default=[])
        s.add_argument("--dry-run", action="store_true")
    for name in ("doctor", "validate", "audit", "gates"):
        sub.add_parser(name)
    report = sub.add_parser("report")
    report.add_argument("--format", choices=["json", "markdown"], default="json")
    verify = sub.add_parser("verify")
    verify.add_argument("--run", action="store_true", help="execute reviewed project case commands")
    verify.add_argument("--case", action="append", default=[], help="select cases for execution")
    for name in ("upgrade", "rollback"):
        sub.add_parser(name).add_argument("--dry-run", action="store_true")
    for name in ("trace", "impact"):
        sub.add_parser(name).add_argument("identity")
    for name in ("sync", "bootstrap", "relations", "project-fields"):
        s = sub.add_parser(name)
        s.add_argument("--apply", metavar="PLAN_SHA256", help="apply a matching reviewed preview")
        if name in ("bootstrap", "project-fields"):
            s.add_argument(
                "--template",
                type=Path,
                default=HOME / "integrations/youtrack/project-template.json",
            )
    s = sub.add_parser("cycle")
    s.add_argument("operation", choices=["claim", "attempt", "handoff", "status", "release"])
    s.add_argument("requirement")
    s.add_argument("--actor", default="operator")
    s.add_argument("--attempts", type=int, default=3)
    s.add_argument("--minutes", type=int, default=60)
    return p


def dispatch(args):
    action = args.action
    raw = getattr(args, "directory", None) or args.project
    if raw.is_symlink():
        raise Problem("Select the actual project directory")
    root = raw.resolve()
    if action in ("init", "adopt"):
        return install(root, action, args.name, args.profile, args.dry_run), True
    m = manifest(root)
    if action in ("upgrade", "rollback"):
        return migrate(root, action, args.dry_run), True
    if action == "doctor":
        status = doctor(root, m)
        return status, status["ok"]
    if action == "cycle" and args.operation in ("status", "release", "attempt"):
        return cycle(
            root, None, args.operation, args.requirement, args.actor, args.attempts, args.minutes
        ), True
    catalog = Catalog(root)
    if action == "validate":
        return {
            "valid": True,
            "requirements": len(catalog.requirements),
            "criteria": len(catalog.criteria),
            "cases": len(catalog.cases),
        }, True
    if action == "trace":
        return {
            "id": args.identity,
            "upstream": catalog.related(args.identity),
            "downstream": catalog.related(args.identity, True),
        }, True
    if action == "impact":
        return {"input": args.identity, "affected": catalog.impact(args.identity)}, True
    if action == "cycle":
        return cycle(
            root, catalog, args.operation, args.requirement, args.actor, args.attempts, args.minutes
        ), True
    capability = {
        "audit": "assessments",
        "sync": "tracker",
        "bootstrap": "tracker",
        "relations": "tracker",
        "project-fields": "tracker",
        "verify": "verification",
        "gates": "verification",
    }
    if action in capability and capability[action] not in m["capabilities"]:
        raise Problem(f"Enable {capability[action]} for this project")
    if action in ("verify", "report"):
        if action == "verify" and args.case and not args.run:
            raise Problem("--case selects execution and requires --run")
        if action == "verify" and args.run:
            run_cases(root, catalog, list(dict.fromkeys(args.case or catalog.cases)))
        result = coverage(root, catalog)
        if action == "report" and args.format == "markdown":
            rows = [
                "# Engineering status",
                "",
                f"{result['verifiedCriteria']} of {result['approvedCriteria']} approved criteria verified.",
                "",
                "| Requirement | Criterion | Approval | Cases | Verified |",
                "|---|---|---|---|---|",
            ]
            for r in result["matrix"]:
                states = ", ".join(k + " (" + result["cases"][k]["state"] + ")" for k in r["cases"])
                rows.append(
                    f"| {r['requirement']} | {r['criterion']} | {r['status']} | {states} | {r['verified']} |"
                )
            return "\n".join(rows), True
        if action == "report":
            return result, True
        selected = args.case or catalog.cases
        executed_ok = not args.run or all(result["cases"][k]["state"] == "passed" for k in selected)
        return result, result["complete"] and executed_ok
    if action == "gates":
        with lock(safe(root, ".sef/state/project.lock")):
            result = gates(root, m, catalog)
        return result, result["ok"]
    if action == "audit":
        return assess(root, m, catalog), True
    cfg = m["integrations"].get("youtrack")
    if not cfg:
        raise Problem("Configure integrations.youtrack in the project manifest")
    if action == "relations":
        key = cfg["project"]
        token = digest(encode([cfg["mode"], cfg.get("endpoint", ""), key]))[:24]
        folder = f".sef/state/tracker/{token}/"
        api = (
            MockLinks(
                Mock(safe(root, folder + "mock.json"), key), safe(root, folder + "links.json")
            )
            if cfg["mode"] == "mock"
            else Rest(cfg)
        )
        if args.apply:
            with lock(safe(root, ".sef/state/project.lock")):
                return relationships(api, cfg, catalog, args.apply), True
        return relationships(api, cfg, catalog, None), True
    if action in ("bootstrap", "project-fields"):
        spec = read(args.template)
        if spec["key"] != cfg["project"]:
            raise Problem("Template key must match the selected tracker project")
        token = digest(encode([cfg["mode"], cfg.get("endpoint", ""), cfg["project"]]))[:24]
        folder = f".sef/state/tracker/{token}/"
        api = (
            MockAdmin(
                safe(root, folder + "admin.json"),
                Mock(safe(root, folder + "mock.json"), cfg["project"]),
            )
            if cfg["mode"] == "mock"
            else Rest(cfg)
        )
        provision = bootstrap if action == "bootstrap" else configure
        dest = [cfg["mode"], cfg.get("endpoint", ""), cfg["project"]]
        if args.apply:
            with lock(safe(root, ".sef/state/project.lock")):
                return provision(api, spec, dest, args.apply), True
        return provision(api, spec, dest), True
    result = reconcile(root, cfg, catalog, coverage(root, catalog)["cases"], args.apply)
    return result, not result["conflicts"]


def main(argv=None):
    try:
        result, good = dispatch(parser().parse_args(argv))
        print(result if isinstance(result, str) else json.dumps(result, indent=2, sort_keys=True))
        return 0 if good else 1
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as err:
        print(json.dumps({"error": str(err)}), file=sys.stderr)
        return 2
