"""One durable claim per criterion across linked worktrees, with bounded attempts."""

import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .evidence import candidate, coverage
from .io import Problem, lock, read, safe, save, utc


def cycle(root, catalog, action, key, actor, attempts, minutes):
    if not re.fullmatch(r"REQ-[A-Z0-9]+(?:-[A-Z0-9]+)*", key):
        raise Problem("Invalid requirement ID")
    row = catalog.requirements.get(key) if catalog else None
    if action in ("claim", "handoff") and (not row or row["status"] != "approved"):
        raise Problem("An approved requirement is required")
    base = candidate(root)
    if action in ("claim", "handoff") and not base:
        raise Problem("A clean committed project worktree is required")
    raw = subprocess.check_output(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=root,
        text=True,
        timeout=5,
    ).strip()
    folder = Path(raw) / "sef-claims"
    path = safe(folder, key + ".json")
    if action == "status":
        return read(path) if path.exists() else {"state": "available"}
    with lock(safe(folder, "claims.lock")):
        claim = read(path) if path.exists() else None
        if action == "claim":
            if claim and claim["state"] in ("claimed", "in review"):
                raise Problem(f"Active claim owned by {claim['owner']}")
            if not 1 <= attempts <= 10 or not 1 <= minutes <= 1440:
                raise Problem("Invalid attempt or time budget")
            claim = {
                "requirement": key,
                "owner": actor,
                "worktree": str(root),
                "base": base,
                "attemptsLeft": attempts,
                "deadline": (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat(),
                "state": "claimed",
            }
        else:
            allowed = ("claimed", "in review") if action == "release" else ("claimed",)
            if (
                not claim
                or claim["state"] not in allowed
                or claim["owner"] != actor
                or claim["worktree"] != str(root)
            ):
                raise Problem("Active claim owner and worktree must match")
            if action == "release":
                claim["state"] = "released"
            elif utc() >= claim["deadline"]:
                raise Problem("Claim budget expired; release and replan")
            elif action == "attempt":
                if claim["attemptsLeft"] < 1:
                    raise Problem("Repair budget exhausted")
                claim["attemptsLeft"] -= 1
            elif action == "handoff":
                current = coverage(root, catalog)
                items = [r for r in current["matrix"] if r["requirement"] == key]
                if not all(r["verified"] for r in items):
                    raise Problem("Fresh passing evidence for each criterion required")
                changed = subprocess.check_output(
                    ["git", "status", "--porcelain", "--untracked-files=all"], cwd=root, timeout=5
                )
                if changed:
                    raise Problem("Commit or resolve candidate changes before handoff")
                claim.update(
                    state="in review",
                    candidate=base,
                    receipts={k: current["cases"][k]["receipt"] for r in items for k in r["cases"]},
                )
        save(path, claim)
        if action in ("handoff", "release"):
            from .io import digest, encode

            record = dict(claim, recorded=utc())
            save(safe(folder, "history/" + digest(encode(record)) + ".json"), record)
        return claim
