"""Independent project controls and evidence-scoped engineering assessments."""

import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

from .evidence import coverage, execute, retain
from .io import HOME, Problem, encode, read, safe, save, utc
from .lifecycle import drift, profiles

BAD_NAME = re.compile(
    r"^(?:\.env(?:\.(?!example$|sample$).+)?|id_(?:rsa|ed25519)|credentials\.json|.*\.(?:key|p12|pfx))$",
    re.I,
)
SECRET = re.compile(
    rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|\b(?:gh[pousr]_[0-9A-Za-z]{30,}|AKIA[0-9A-Z]{16})\b"
)
OMIT = {".git", "node_modules", "__pycache__", ".venv", ".terraform", "dist", "build"}


def scan(root, names=None):
    if names is None:
        result = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
            ],
            capture_output=True,
            timeout=20,
        )
        top = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if not result.returncode and not top.returncode and Path(top.stdout.strip()) == root:
            names = [os.fsdecode(n) for n in result.stdout.split(b"\0") if n]
        else:
            names = []
            for parent, dirs, files in os.walk(root):
                base = Path(parent)
                dirs[:] = [
                    d for d in dirs if d not in OMIT and not (base.name == ".sef" and d == "state")
                ]
                names.extend((base / f).relative_to(root).as_posix() for f in files)
    findings = []
    for name in names:
        if name.startswith(".sef/state/"):
            continue
        path = safe(root, name)
        if not path.exists():
            continue
        if not path.is_file():
            raise Problem(f"Cannot inspect non-file {name}")
        if BAD_NAME.fullmatch(path.name):
            findings.append(name)
            continue
        with path.open("rb") as stream:
            overlap = b""
            for block in iter(lambda: stream.read(65536), b""):
                if SECRET.search(overlap + block):
                    findings.append(name)
                    break
                overlap = block[-128:]
    return sorted(set(findings))


def checks(m):
    registry = profiles()
    return {
        p + "." + k: m["overrides"].get(p + "." + k, cmd)
        for p in m["profiles"]
        for k, cmd in registry[p]["checks"].items()
    }


def doctor(root, m):
    commands = checks(m)
    missing = []
    for name, cmd in commands.items():
        exe = cmd[0]
        if exe.startswith("@") or exe == "{python}":
            continue
        available = os.access(root / exe, os.X_OK) if "/" in exe else bool(shutil.which(exe))
        if not available:
            missing.append({"check": name, "executable": exe})
    if not shutil.which("git"):
        missing.append({"check": "foundation", "executable": "git"})
    changes = drift(root, m)
    return {
        "python": sys.version.split()[0],
        "platform": sys.platform,
        "missing": missing,
        "drift": changes,
        "ok": not changes and not missing and os.name == "posix" and sys.version_info >= (3, 11),
    }


def gates(root, m, catalog):
    results = []
    for name, argv in checks(m).items():
        if argv == ["@catalog"]:
            state, data = "passed", b"Resolved schema, paths and graph"
        elif argv == ["@evidence"]:
            ok = coverage(root, catalog)["complete"]
            state, data = ("passed" if ok else "failed"), b"See criterion matrix"
        elif argv == ["@baseline"]:
            diff = drift(root, m)
            state, data = ("failed" if diff else "passed"), encode(diff)
        elif argv == ["@secrets"]:
            findings = scan(root)
            state, data = ("failed" if findings else "passed"), encode(findings)
        else:
            state, _, data = execute(root, argv, 300)
        results.append(
            {"check": name, "command": argv, "outcome": state, "log": retain(root, "logs", data)}
        )
    report = {
        "time": utc(),
        "checks": results,
        "ok": all(r["outcome"] == "passed" for r in results),
    }
    save(safe(root, ".sef/state/gates.json"), report)
    return report


def assess(root, m, catalog):
    report = coverage(root, catalog)
    rubrics = read(HOME / "quality/rubric.json")
    binding = safe(root, ".sef/assessment.json")
    assigned = read(binding) if binding.exists() else {}
    if assigned.keys() - rubrics.keys():
        raise Problem("Unknown assessment dimension")
    rows = {}
    for domain, rubric in rubrics.items():
        method = rubric["method"]
        keys = assigned.get(domain, [])
        if not isinstance(keys, list) or any(k not in catalog.cases for k in keys):
            raise Problem(f"Unknown assessment case for {domain}")
        evidence = [report["cases"][k] for k in keys]
        if method == "coverage":
            measured = report["complete"]
            evidence = [
                {"verified": report["verifiedCriteria"], "approved": report["approvedCriteria"]}
            ]
        else:
            measured = bool(keys) and all(
                catalog.cases[k]["method"] == method and report["cases"][k]["state"] == "passed"
                for k in keys
            )
        rows[domain] = dict(
            rubric,
            cases=keys,
            evidence=evidence,
            maturity="measured locally" if measured else "evidence needed",
        )
    return {
        "dimensions": rows,
        "coverage": report["matrix"],
        "drift": drift(root, m),
        "expiredExceptions": [
            e for e in m["exceptions"] if date.fromisoformat(e["expires"]) < date.today()
        ],
        "measuredDimensions": sum(r["maturity"] == "measured locally" for r in rows.values()),
    }
