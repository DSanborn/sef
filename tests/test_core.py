import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sef_core import VERSION
from sef_core.evidence import execute
from sef_core.io import HOME, digest, read, save
from sef_core.lifecycle import BASE, baseline


class Project(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "sample"
        self.cli("init")

    def cli(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-B", str(HOME / "bin/sef"), "--project", str(self.root), *args],
            capture_output=True,
            text=True,
            timeout=25,
        )
        self.assertEqual(result.returncode, code, (args, result.stdout, result.stderr))
        return json.loads(result.stdout or result.stderr)

    def data(self, name="catalog"):
        return read(self.root / ".sef" / (name + ".json"))

    def update(self, value, name="catalog"):
        save(self.root / ".sef" / (name + ".json"), value)

    def git(self, *args):
        return (
            subprocess.check_output(
                [
                    "git",
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@example.invalid",
                    *args,
                ],
                cwd=self.root,
                stderr=subprocess.STDOUT,
            )
            .decode()
            .strip()
        )

    def commit(self):
        self.git("init", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-m", "Sample baseline")

    def legacy(self):
        m = self.data("manifest")
        m.update(sefVersion="0.9.0", managed={BASE: digest(baseline("0.9.0"))})
        m["exceptions"] = [
            {"control": "review", "owner": "team", "expires": "2030-01-01", "rationale": "example"}
        ]
        self.update(m, "manifest")
        (self.root / ".sef" / BASE).write_bytes(baseline("0.9.0"))
        return m


class Lifecycle(Project):
    def test_new_and_existing(self):
        self.cli("init", code=2)
        self.root = self.root.parent / "existing"
        self.root.mkdir()
        original = self.root / "AGENTS.md"
        original.write_text("Project-specific instructions")
        self.cli("adopt", "--dry-run")
        self.assertEqual(list(self.root.iterdir()), [original])
        self.cli("adopt")
        self.assertEqual(original.read_text(), "Project-specific instructions")
        self.assertEqual(self.cli("verify", "--run", code=1)["approvedCriteria"], 0)
        self.cli("adopt", code=2)

    def test_drift_upgrade_and_rollback(self):
        old = self.legacy()
        self.assertTrue(self.cli("upgrade", "--dry-run")["changed"])
        self.assertFalse((self.root / ".sef/state").exists())
        self.cli("upgrade")
        self.assertEqual(self.data("manifest")["exceptions"], old["exceptions"])
        self.assertFalse(self.cli("upgrade")["changed"])
        path = self.root / ".sef" / BASE
        path.write_text("local policy")
        self.cli("doctor", code=1)
        self.cli("rollback", code=2)
        self.assertEqual(path.read_text(), "local policy")
        path.write_bytes(baseline(VERSION))
        self.cli("rollback")
        self.assertEqual(self.data("manifest"), old)
        self.assertEqual(path.read_bytes(), baseline("0.9.0"))

    def test_existing_release_upgrade(self):
        previous = self.data("manifest")
        previous.update(sefVersion="1.0.0", managed={BASE: digest(baseline("1.0.0"))})
        self.update(previous, "manifest")
        (self.root / ".sef" / BASE).write_bytes(baseline("1.0.0"))
        self.assertEqual(self.cli("upgrade", "--dry-run")["from"], "1.0.0")
        self.assertEqual(self.cli("upgrade")["to"], VERSION)
        self.assertEqual(self.cli("rollback")["to"], "1.0.0")
        self.assertEqual(self.data("manifest"), previous)

    def test_interrupted_migration(self):
        old = self.legacy()
        self.cli("upgrade")
        journal = self.root / ".sef/state/migration.json"
        save(journal, dict(read(journal), phase="pending"))
        self.update(old, "manifest")
        self.cli("upgrade", code=2)
        self.cli("rollback")
        self.assertEqual((self.root / ".sef" / BASE).read_bytes(), baseline("0.9.0"))

    def test_manifest_contract_and_endpoint(self):
        m = self.data("manifest")
        m["integrations"]["youtrack"] = {
            "mode": "rest",
            "project": "DEMO",
            "endpoint": "http://example.invalid",
        }
        self.update(m, "manifest")
        self.cli("validate", code=2)
        m["integrations"] = {}
        m["profiles"] = ["general", "unused"]
        self.update(m, "manifest")
        self.cli("validate", code=2)

    def test_symlink_boundary(self):
        (self.root / ".sef/policy.md").unlink()
        (self.root / ".sef/policy.md").symlink_to(self.root.parent / "outside")
        self.cli("upgrade", code=2)
        self.assertFalse((self.root.parent / "outside").exists())


class Trace(Project):
    def test_forward_reverse_and_impact(self):
        self.assertIn("VC-DELIVERY", self.cli("trace", "OBJ-DELIVERY")["downstream"])
        self.assertIn("OBJ-DELIVERY", self.cli("trace", "VC-DELIVERY")["upstream"])
        self.assertIn("AC-FORMAT", self.cli("impact", ".sef/engineering/produce.py")["affected"])

    def test_duplicates_cycles_missing_paths(self):
        original = self.data()
        for change in ("cycle", "title", "path", "case", "parent"):
            with self.subTest(change=change):
                cat = copy.deepcopy(original)
                req = cat["requirements"][0]
                if change == "cycle":
                    req["dependencies"] = [req["id"]]
                if change == "title":
                    cat["requirements"].append(
                        dict(
                            req, id="REQ-OTHER", criteria=[dict(req["criteria"][0], id="AC-OTHER")]
                        )
                    )
                if change == "case":
                    req["criteria"][0]["cases"] = ["VC-MISSING"]
                if change == "path":
                    req["implementation"] = ["../outside"]
                if change == "parent":
                    req["kind"] = "derived"
                self.update(cat)
                self.cli("validate", code=2)

    def test_schema_and_duplicate_keys(self):
        cat = self.data()
        cat["cases"][0]["timeout"] = True
        self.update(cat)
        self.cli("validate", code=2)
        (self.root / ".sef/catalog.json").write_text('{"cases":[],"cases":[]}')
        self.assertIn("Duplicate", self.cli("validate", code=2)["error"])


class Evidence(Project):
    def test_pass_fail_recover_stale_tamper(self):
        self.cli("verify", code=1)
        self.cli("gates", code=1)
        self.assertEqual(self.cli("verify", "--run")["verifiedCriteria"], 1)
        self.cli("gates")
        self.assertEqual(self.cli("audit")["measuredDimensions"], 2)
        producer = self.root / ".sef/engineering/produce.py"
        original = producer.read_bytes()
        producer.write_text("print('{\"format\":true}')")
        self.assertEqual(self.cli("verify", code=1)["cases"]["VC-DELIVERY"]["state"], "stale")
        self.assertEqual(
            self.cli("verify", "--run", code=1)["cases"]["VC-DELIVERY"]["state"], "failed"
        )
        producer.write_bytes(original)
        self.cli("verify", "--run")
        next((self.root / ".sef/state/logs").glob("*.log")).write_bytes(b"changed")
        # Validate the digests of every receipt-bound log.
        for path in (self.root / ".sef/state/receipts").glob("*.json"):
            (self.root / ".sef/state/logs" / (read(path)["log"] + ".log")).write_bytes(b"changed")
        self.cli("verify", code=2)

    def test_skip_and_manual_cannot_pass(self):
        cat = self.data()
        case = cat["cases"][0]
        case["command"] = ["{python}", "-c", "print('OK (skipped=1)')"]
        self.update(cat)
        self.assertEqual(
            self.cli("verify", "--run", code=1)["cases"]["VC-DELIVERY"]["state"], "oracle-failed"
        )
        case["method"] = "manual"
        self.update(cat)
        self.assertEqual(
            self.cli("verify", "--run", code=1)["cases"]["VC-DELIVERY"]["state"], "manual-pending"
        )

    def test_dirty_candidate_unattributed(self):
        self.commit()
        report = self.cli("verify", "--run")
        self.assertEqual(report["cases"]["VC-DELIVERY"]["revision"], self.git("rev-parse", "HEAD"))
        (self.root / ".sef/engineering/produce.py").open("a").close()
        (self.root / "stray").write_text("uncommitted")
        report = self.cli("verify", "--run")
        self.assertIsNone(report["cases"]["VC-DELIVERY"]["revision"])

    def test_runner_bounds(self):
        self.assertEqual(execute(self.root, ["nonexistent-sef-check"], 1)[0], "blocked")
        self.assertEqual(
            execute(self.root, ["{python}", "-c", "import time; time.sleep(5)"], 1)[0], "timed-out"
        )
        state, _, log = execute(self.root, ["{python}", "-c", "print('x' * 1200000)"], 3)
        self.assertEqual((state, len(log)), ("output-limit", 1048576))


class Ownership(Project):
    def test_cycle_across_worktrees(self):
        self.commit()
        other = self.root.parent / "other"
        self.git("worktree", "add", "-b", "second", str(other))
        self.cli("cycle", "claim", "REQ-FORMAT", "--actor", "a", "--attempts", "1")
        first, self.root = self.root, other
        self.cli("cycle", "claim", "REQ-FORMAT", "--actor", "b", code=2)
        self.root = first
        work = self.root / "working.txt"
        work.write_text("in progress")
        self.assertEqual(self.cli("cycle", "status", "REQ-FORMAT")["state"], "claimed")
        self.cli("cycle", "attempt", "REQ-FORMAT", "--actor", "a")
        self.cli("cycle", "attempt", "REQ-FORMAT", "--actor", "a", code=2)
        self.cli("cycle", "handoff", "REQ-FORMAT", "--actor", "a", code=2)
        work.unlink()
        self.cli("verify", "--run")
        self.assertEqual(
            self.cli("cycle", "handoff", "REQ-FORMAT", "--actor", "a")["state"], "in review"
        )
        work.write_text("new local changes")
        self.cli("cycle", "release", "REQ-FORMAT", "--actor", "a")
        self.root = other
        self.cli("cycle", "claim", "REQ-FORMAT", "--actor", "b")
