from unittest.mock import patch

from test_core import Project

from sef_core.admin import MockAdmin, bootstrap
from sef_core.catalog import Catalog
from sef_core.io import HOME, Problem, read, save
from sef_core.tracker import Mock, Rest, reconcile


class Tracker(Project):
    def test_preview_idempotence_and_human_notes(self):
        plan = self.cli("sync")
        self.assertFalse((self.root / ".sef/state").exists())
        self.cli("sync", "--apply", plan["plan"])
        self.assertEqual(self.cli("sync")["rows"][0]["action"], "keep")
        store = next((self.root / ".sef/state/tracker").glob("*/mock.json"))
        issues = read(store)
        issues[0]["description"] += "\nHuman release notes."
        issues[0]["summary"] = "Human planning title"
        save(store, issues)
        self.cli("verify", "--run")
        revised = self.cli("sync")
        self.assertEqual(revised["rows"][0]["action"], "update")
        self.cli("sync", "--apply", plan["plan"], code=2)
        self.cli("sync", "--apply", revised["plan"])
        self.assertEqual(read(store)[0]["description"], issues[0]["description"])
        self.assertEqual(read(store)[0]["summary"], issues[0]["summary"])
        self.assertEqual(len(read(store)[0]["comments"]), 1)
        self.assertEqual(self.cli("sync")["rows"][0]["action"], "keep")
        duplicate = dict(read(store)[0], id="2-2")
        save(store, [*read(store), duplicate])
        self.assertTrue(self.cli("sync", code=1)["conflicts"])

    def test_ambiguous_create_recovery(self):
        cfg = {"mode": "mock", "project": "DEMO"}
        mock = Mock(self.root / "fixture.json", "DEMO")
        cat = Catalog(self.root)
        states = {"VC-DELIVERY": {"state": "unexecuted"}}

        def do(approval=None):
            return reconcile(self.root, cfg, cat, states, approval, mock)

        token = do()["plan"]
        original = mock.post

        def lost(ident, body):
            original(ident, body)
            raise Problem("Lost acknowledgement")

        with patch.object(mock, "post", side_effect=lost), self.assertRaises(Problem):
            do(token)
        plan = do()
        self.assertFalse(plan["conflicts"])
        do(plan["plan"])
        self.assertEqual(len(mock.issues("DEMO")), 1)

    def test_unconfirmed_missing_post_blocks_retry(self):
        cfg = {"mode": "mock", "project": "DEMO"}
        mock = Mock(self.root / "fixture.json", "DEMO")
        cat = Catalog(self.root)
        states = {"VC-DELIVERY": {"state": "unexecuted"}}

        def run(key=None):
            return reconcile(self.root, cfg, cat, states, key, mock)

        with patch.object(mock, "post", side_effect=Problem("timeout")), self.assertRaises(Problem):
            run(run()["plan"])
        self.assertTrue(run()["conflicts"])

    def test_bootstrap_layers_and_target_binding(self):
        api = MockAdmin(self.root / "admin.json")
        spec = read(HOME / "integrations/youtrack/project-template.json")
        one = bootstrap(api, spec, "one")
        two = bootstrap(api, spec, "two")
        self.assertNotEqual(one["plan"], two["plan"])
        self.assertRaises(Problem, bootstrap, api, spec, "two", one["plan"])
        for _ in range(5):
            current = self.cli("bootstrap")
            if not current["actions"]:
                break
            self.cli("bootstrap", "--apply", current["plan"])
        self.assertEqual(self.cli("bootstrap")["actions"], [])
        self.assertIn("stateBundle", current["operatorSetup"])
        for _ in range(3):
            fields = self.cli("project-fields")
            if not fields["actions"]:
                break
            if any("before" in action for action in fields["actions"]):
                store = next((self.root / ".sef/state/tracker").glob("*/admin.json"))
                db = read(store)
                p = next(
                    k
                    for k in db
                    if k.startswith("/api/admin/projects/") and k.endswith("/customFields")
                )
                target = next(f for f in db[p] if f["field"].get("name") == "Type")
                target["bundle"] = {"id": "4-40"}
                save(store, db)
                self.cli("project-fields", "--apply", fields["plan"], code=2)
                self.assertEqual(
                    next(f for f in read(store)[p] if f["id"] == target["id"])["bundle"],
                    {"id": "4-40"},
                )
                fields = self.cli("project-fields")
            self.cli("project-fields", "--apply", fields["plan"])
        self.assertEqual(self.cli("project-fields")["actions"], [])
        self.assertEqual(self.cli("project-fields")["manual"], [])

    def test_hierarchy_readback(self):
        cat = self.data()
        parent = cat["requirements"][0]
        child = dict(
            parent,
            id="REQ-CHILD",
            parent=parent["id"],
            kind="derived",
            title="Child",
            criteria=[dict(parent["criteria"][0], id="AC-CHILD")],
        )
        cat["requirements"].append(child)
        self.update(cat)
        self.cli("relations", code=2)
        self.cli("sync", "--apply", self.cli("sync")["plan"])
        plan = self.cli("relations")
        self.assertFalse(plan["relations"][0]["present"])
        self.assertTrue(self.cli("relations", "--apply", plan["plan"])["relations"][0]["present"])
        self.assertTrue(self.cli("relations")["relations"][0]["present"])

    def test_rest_contract_without_network(self):
        import io
        import json

        with patch.dict("os.environ", {"SEF_TEST_TOKEN": "fixture"}):
            api = Rest(
                {"endpoint": "https://tracker.example.invalid/tenant", "tokenEnv": "SEF_TEST_TOKEN"}
            )
        pages = [b'[{"id":"0-7","shortName":"DEMO","archived":false}]', b"[]"]
        with patch.object(api.client, "open", side_effect=[io.BytesIO(p) for p in pages]) as send:
            self.assertEqual(api.project("DEMO"), "0-7")
            urls = [c.args[0].full_url for c in send.call_args_list]
            self.assertIn("/tenant/api/admin/projects?", urls[0])
            self.assertIn("%24skip=1", urls[1])
        with patch.object(api.client, "open", return_value=io.BytesIO(b'{"id":"2-3"}')) as send:
            api.comment("2-3", "review")
            req = send.call_args.args[0]
            self.assertEqual(req.get_method(), "POST")
            self.assertEqual(json.loads(req.data), {"text": "review"})
            self.assertIn("/api/issues/2-3/comments?", req.full_url)
        with patch.object(api, "call", return_value=[{"id": "0-7"}]), self.assertRaises(Problem):
            api.pages("/api/admin/projects", "id")
