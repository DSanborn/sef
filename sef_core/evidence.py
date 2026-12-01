"""Bounded POSIX command execution and content-identified case evidence."""

import os
import platform
import selectors
import signal
import subprocess
import sys
import time
from datetime import datetime

from . import VERSION
from .io import Problem, digest, encode, file_digest, lock, read, safe, utc, write

LIMIT = 1024 * 1024


def candidate(root):
    cmd = ["git", "-C", str(root), "rev-parse", "--show-toplevel"]
    try:
        top = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        if top.returncode or top.stdout.strip() != str(root):
            return None
        rev = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        state = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"],
            capture_output=True,
            timeout=8,
        )
        return (
            rev.stdout.strip()
            if rev.returncode == state.returncode == 0 and not state.stdout
            else None
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def execute(root, argv, timeout):
    """Drain output within byte and wall-clock budgets; release owned process group."""
    command = [sys.executable if arg == "{python}" else arg for arg in argv]
    try:
        proc = subprocess.Popen(
            command,
            cwd=root,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    except OSError as err:
        return "blocked", None, str(err).encode()
    data = bytearray()
    deadline = time.monotonic() + timeout
    outcome = None
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout, selectors.EVENT_READ)
            while selector.get_map() and time.monotonic() < deadline:
                if not selector.select(min(0.25, max(0, deadline - time.monotonic()))):
                    continue
                block = os.read(proc.stdout.fileno(), 65536)
                if not block:
                    break
                if len(data) + len(block) > LIMIT:
                    data.extend(block[: LIMIT - len(data)])
                    outcome = "output-limit"
                    break
                data.extend(block)
            if not outcome:
                try:
                    proc.wait(max(0, deadline - time.monotonic()))
                    outcome = (
                        "timed-out"
                        if time.monotonic() >= deadline
                        else ("passed" if proc.returncode == 0 else "failed")
                    )
                except subprocess.TimeoutExpired:
                    outcome = "timed-out"
    finally:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.stdout.close()
        proc.wait()
    return outcome, proc.returncode, bytes(data)


def retain(root, folder, data):
    key = digest(data)
    path = safe(root, f".sef/state/{folder}/{key}" + (".json" if folder == "receipts" else ".log"))
    if path.exists():
        if file_digest(path) != key:
            raise Problem("Retained object failed its digest check")
    else:
        write(path, data)
    return key


def run_cases(root, catalog, keys):
    unknown = set(keys) - catalog.cases.keys()
    if unknown:
        raise Problem(f"Unknown cases {sorted(unknown)}")
    with lock(safe(root, ".sef/state/project.lock")):
        for key in keys:
            case = catalog.cases[key]
            before, revision = catalog.fingerprint(key), candidate(root)
            start, tick = utc(), time.monotonic()
            if case["method"] == "manual":
                outcome, code, log = (
                    "manual-pending",
                    None,
                    b"Independent reviewer observation required",
                )
            else:
                outcome, code, log = execute(root, case["command"], case["timeout"])
            marker = case["requiredOutput"].encode()
            if outcome == "passed" and marker not in log.splitlines():
                outcome = "oracle-failed"
            from .catalog import Catalog

            try:
                consistent = (
                    Catalog(root).fingerprint(key) == before and candidate(root) == revision
                )
            except (ValueError, OSError):
                consistent = False
            if not consistent:
                outcome = "inputs-changed"
            receipt = {
                "format": 1,
                "sefVersion": VERSION,
                "case": key,
                "method": case["method"],
                "level": "local-command",
                "command": case["command"],
                "oracle": case["oracle"],
                "started": start,
                "finished": utc(),
                "durationSeconds": round(time.monotonic() - tick, 4),
                "platform": platform.system() + "/" + platform.machine(),
                "python": platform.python_version(),
                "environment": case["environment"],
                "revision": revision,
                "fingerprint": before,
                "candidateScope": "clean-commit" if revision else "working-files",
                "outcome": outcome,
                "exit": code,
                "log": retain(root, "logs", log),
            }
            retain(root, "receipts", encode(receipt))


def coverage(root, catalog):
    latest = {}
    for path in safe(root, ".sef/state/receipts").glob("*.json"):
        path = safe(root, ".sef/state/receipts/" + path.name)
        if file_digest(path) != path.stem:
            raise Problem(f"Receipt digest mismatch {path.name}")
        row = read(path)
        log = safe(root, ".sef/state/logs/" + row["log"] + ".log")
        if file_digest(log) != row["log"]:
            raise Problem(f"Log digest mismatch {log.name}")
        when = datetime.fromisoformat(row["finished"])
        if when < datetime.fromisoformat(row["started"]):
            raise Problem("Invalid receipt interval")
        if row["case"] not in latest or when > latest[row["case"]][0]:
            latest[row["case"]] = (when, row, path.stem)
    cases = {}
    revision = candidate(root)
    for key in catalog.cases:
        if key not in latest:
            cases[key] = {"state": "unexecuted"}
            continue
        _, row, ident = latest[key]
        current = row["fingerprint"] == catalog.fingerprint(key) and row["revision"] == revision
        cases[key] = {
            "state": row["outcome"] if current else "stale",
            "receipt": ident,
            "revision": row["revision"],
        }
    matrix = []
    for req in catalog.requirements.values():
        for ac in req["criteria"]:
            states = [cases[k]["state"] for k in ac["cases"]]
            matrix.append(
                {
                    "requirement": req["id"],
                    "status": req["status"],
                    "criterion": ac["id"],
                    "risk": req["risk"],
                    "cases": ac["cases"],
                    "architecture": req["architecture"],
                    "implementation": req["implementation"],
                    "verified": bool(req["implementation"] and states)
                    and all(s == "passed" for s in states),
                }
            )
    approved = [r for r in matrix if r["status"] == "approved"]
    return {
        "approvedCriteria": len(approved),
        "verifiedCriteria": sum(r["verified"] for r in approved),
        "cases": cases,
        "matrix": matrix,
        "complete": bool(approved) and all(r["verified"] for r in approved),
    }
