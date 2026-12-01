import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from infrastructure.object_store import transfer
from security.check_licenses import findings
from sef_core.io import HOME
from sef_core.quality import scan
from tools.check_docs import check
from tools.package import package


class Assets(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_license_inventory(self):
        policy = {"allowed": ["MIT"]}
        bom = {
            "bomFormat": "CycloneDX",
            "components": [{"name": "core", "licenses": [{"license": {"id": "MIT"}}]}],
        }
        self.assertEqual(findings(bom, policy), [])
        bom["components"][0]["components"] = [{"name": "unknown"}]
        self.assertEqual(findings(bom, policy), ["unknown"])
        self.assertRaises(ValueError, findings, {}, policy)

    def test_secret_detection(self):
        p = self.root / "file.txt"
        p.write_text("AK" + "IA" + "X" * 16)
        self.assertEqual(scan(self.root, ["file.txt"]), ["file.txt"])
        p.write_text("public example")
        self.assertEqual(scan(self.root, ["file.txt"]), [])

    def test_package_reproducibility_and_exclusions(self):
        repo = self.root / "source"
        repo.mkdir()

        def git(*args):
            return subprocess.check_output(
                [
                    "git",
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@example.invalid",
                    *args,
                ],
                cwd=repo,
                stderr=subprocess.STDOUT,
            )

        git("init", "-b", "main")
        (repo / "hello").write_text("portable")
        (repo / "hello").chmod(0o755)
        git("add", "hello")
        git("commit", "-m", "test")
        first, second = self.root / "one.zip", self.root / "two.zip"
        self.assertEqual(package(repo, first), package(repo, second))
        self.assertRaises(FileExistsError, package, repo, first)
        with zipfile.ZipFile(first) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.namelist(), ["sef/hello"])
            self.assertEqual(z.read("sef/hello"), b"portable")
            self.assertTrue(z.getinfo("sef/hello").external_attr >> 16 & 0o111)
        (repo / ".env").write_text("fixture")
        git("add", ".env")
        git("commit", "-m", "bad input")
        self.assertRaises(ValueError, package, repo, self.root / "unsafe.zip")

    def test_docs_freshness_and_conflicts(self):
        (self.root / "governance").mkdir()
        (self.root / "guide.md").write_text("[Missing](absent.md)")
        (self.root / "code").write_text("v2")
        policy = {
            "path": "guide.md",
            "topic": "API",
            "sources": {"code": hashlib.sha256(b"v1").hexdigest()},
        }
        (self.root / "governance/documents.json").write_text(json.dumps([policy, policy]))
        self.assertEqual(len(check(self.root)), 4)

    def test_external_report_contract(self):
        directory = HOME / "integrations/external_reports"
        report = json.loads((directory / "example.json").read_bytes())
        run, scenario = report["id"], report["scenario_id"]
        path = self.root / "report.json"

        def inspect(strict=True, revision=2):
            path.write_text(json.dumps(report))
            return subprocess.run(
                [
                    sys.executable,
                    str(directory / "inspect_report.py"),
                    str(path),
                    "--run",
                    run,
                    "--scenario",
                    scenario,
                    "--revision",
                    str(revision),
                    *(["--require-pass"] if strict else []),
                ],
                capture_output=True,
                timeout=5,
            )

        self.assertEqual(inspect().returncode, 0)
        report["cleanup_status"] = "pending"
        self.assertEqual(inspect(False).returncode, 0)
        self.assertEqual(inspect().returncode, 1)
        report["cleanup_status"] = "complete"
        self.assertEqual(inspect().returncode, 0)
        report["results"][0]["status"] = "skipped"
        self.assertEqual(inspect().returncode, 1)
        report["results"][0]["status"] = "passed"
        report["execution_verdict"] = "failed"
        self.assertEqual(inspect().returncode, 1)
        self.assertNotEqual(inspect(False, 4).returncode, 0)
        report["id"] = "different-run"
        self.assertNotEqual(inspect(False).returncode, 0)

    def test_project_input_provenance(self):
        repo = self.root / "sample"
        repo.mkdir()

        def git(*args):
            return subprocess.check_output(
                [
                    "git",
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@example.invalid",
                    *args,
                ],
                cwd=repo,
                stderr=subprocess.STDOUT,
            )

        def tool(*args):
            return subprocess.run(
                [sys.executable, str(HOME / "tools/verify_origin.py"), str(repo), *args],
                capture_output=True,
                timeout=5,
            )

        git("init", "-b", "main")
        source = repo / "prompt.txt"
        source.write_text("Return one category.")
        git("add", "prompt.txt")
        git("commit", "-m", "Evaluation inputs")
        result = tool("--record", "prompt.txt")
        self.assertEqual(result.returncode, 0, result.stderr)
        record = json.loads(result.stdout)
        self.assertEqual(
            record["files"], {"prompt.txt": hashlib.sha256(source.read_bytes()).hexdigest()}
        )
        source.write_text("Return two categories.")
        git("commit", "-am", "New evaluation")
        manifest = self.root / "inputs.json"
        manifest.write_bytes(result.stdout)
        replay = tool("--manifest", str(manifest))
        self.assertEqual(replay.returncode, 0, replay.stderr)
        self.assertEqual(json.loads(replay.stdout)["revision"], record["revision"])
        record["files"]["prompt.txt"] = "0" * 64
        manifest.write_text(json.dumps(record))
        self.assertNotEqual(tool("--manifest", str(manifest)).returncode, 0)
        self.assertNotEqual(tool("--record", "missing.txt").returncode, 0)

    def test_promotion_preconditions(self):
        from infrastructure.promotion import plan

        old, new = ("registry.invalid/test@sha256:" + c * 64 for c in "ab")
        workload = {
            "kind": "Deployment",
            "metadata": {
                "name": "canary",
                "namespace": "test",
                "uid": "fixture",
                "resourceVersion": "1",
            },
            "spec": {"template": {"spec": {"containers": [{"name": "app", "image": old}]}}},
        }
        initial = plan(workload, "fixture", "test", "canary", "app", new)
        self.assertEqual(initial["previous"], old)
        self.assertEqual(initial["patch"][1]["op"], "test")
        workload["metadata"]["resourceVersion"] = "2"
        current = plan(workload, "fixture", "test", "canary", "app", new)
        self.assertNotEqual(initial["plan"], current["plan"])
        self.assertRaises(ValueError, plan, workload, "fixture", "different", "canary", "app", new)
        self.assertRaises(
            ValueError, plan, workload, "fixture", "test", "canary", "app", "image:latest"
        )

    def test_s3_round_trip_contract(self):
        data = {}

        def cp(argv, check, timeout):
            source, dest = argv[-2:]
            if source.startswith("s3://"):
                Path(dest).write_bytes(data[source])
            else:
                data[dest] = Path(source).read_bytes()

        src, dst = self.root / "source", self.root / "restored"
        src.write_bytes(b"artifact")
        with patch("infrastructure.object_store.subprocess.run", side_effect=cp):
            sha = transfer("backup", src, "fixture-bucket", "https://example.invalid", None)
            self.assertEqual(
                transfer("restore", dst, "fixture-bucket", "https://example.invalid", sha), sha
            )
            self.assertEqual(dst.read_bytes(), src.read_bytes())
            self.assertRaises(
                FileExistsError,
                transfer,
                "restore",
                dst,
                "fixture-bucket",
                "https://example.invalid",
                sha,
            )
            data[next(iter(data))] = b"changed"
            self.assertRaises(
                ValueError,
                transfer,
                "restore",
                self.root / "new",
                "fixture-bucket",
                "https://example.invalid",
                sha,
            )
