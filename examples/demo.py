#!/usr/bin/env python3
"""Exercise the public CLI end-to-end in disposable new and existing projects."""

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def demo():
    summary = {}
    with tempfile.TemporaryDirectory(prefix="sef-demo-") as tmp:
        project = Path(tmp) / "new-product"

        def run(*args, expected=0):
            completed = subprocess.run(
                [sys.executable, "-B", str(ROOT / "bin/sef"), "--project", str(project), *args],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if completed.returncode != expected:
                raise RuntimeError((args, completed.stdout, completed.stderr))
            return json.loads(completed.stdout or completed.stderr)

        run("init", "--dry-run")
        if project.exists():
            raise RuntimeError("Preview wrote files")
        run("init")
        run("validate")
        summary["newProject"] = run("verify", "--run")["verifiedCriteria"]
        summary["newProjectGates"] = [item["outcome"] for item in run("gates")["checks"]]
        project = Path(tmp) / "existing-product"
        project.mkdir()
        subject, check = project / "addition.py", project / "check.py"
        subject.write_text("def total(a,b):\n    return a+b\n")
        check.write_text(
            "from addition import total\nif total(2,3) != 5: raise SystemExit(1)\nprint('Observed sum 5')\n"
        )
        agreement = project / "interface.md"
        agreement.write_text("The public total(a,b) returns the sum of two integers.\n")
        original = subject.read_bytes()
        run("adopt")
        run("verify", expected=1)
        if subject.read_bytes() != original:
            raise RuntimeError("Adoption changed a project source")
        catfile = project / ".sef/catalog.json"
        cat = json.loads(catfile.read_bytes())
        cat["objectives"] = [{"id": "OBJ-MATH", "title": "Compute integer arithmetic"}]
        cat["capabilities"] = [{"id": "CAP-SUM", "objective": "OBJ-MATH", "title": "Addition"}]
        req = cat["requirements"][0]
        req.update(
            id="REQ-SUM",
            title="Add two integers",
            capability="CAP-SUM",
            status="approved",
            implementation=["addition.py"],
            architecture=["interface.md"],
            criteria=[
                {"id": "AC-SUM", "statement": "Adding 2 and 3 returns 5", "cases": ["VC-SUM"]}
            ],
        )
        cat["cases"][0].update(
            id="VC-SUM",
            title="Observe the public total",
            method="unit",
            oracle="2 + 3 equals 5",
            inputs=["check.py"],
            command=["{python}", "-B", "check.py"],
            requiredOutput="Observed sum 5",
        )
        catfile.write_text(json.dumps(cat))
        run("validate")
        summary["existingProject"] = run("verify", "--run")["verifiedCriteria"]
        summary["trace"] = run("trace", "OBJ-MATH")["downstream"]
        summary["impact"] = run("impact", "addition.py")["affected"]
        subject.write_text("def total(a,b):\n    return a-b\n")
        summary["mutation"] = run("verify", "--run", expected=1)["cases"]["VC-SUM"]["state"]
        subject.write_bytes(original)
        run("verify", "--run")
        run("gates")
        summary["issue"] = run("sync", "--apply", run("sync")["plan"])["confirmed"]
        summary["secondSync"] = run("sync")["rows"][0]["action"]
        # Reconstruct the documented 0.9 compatibility input, then use public migration commands.
        policy = project / ".sef/policy.md"
        previous = (ROOT / "templates/baselines/0.9.0/policy.md").read_bytes()
        policy.write_bytes(previous)
        manifest = project / ".sef/manifest.json"
        m = json.loads(manifest.read_bytes())
        m.update(sefVersion="0.9.0", managed={"policy.md": hashlib.sha256(previous).hexdigest()})
        manifest.write_text(json.dumps(m))
        run("upgrade", "--dry-run")
        summary["upgrade"] = run("upgrade")["to"]
        policy.write_text("Local edit to preserve")
        summary["drift"] = run("doctor", expected=1)["drift"]
        run("rollback", expected=2)
        policy.write_bytes(
            (ROOT / "templates/baselines" / summary["upgrade"] / "policy.md").read_bytes()
        )
        summary["rollback"] = run("rollback")["to"]
        summary["retention"] = len(list((project / ".sef/state/receipts").glob("*.json")))
    return summary


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
