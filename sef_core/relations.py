"""Add hierarchy and dependency edges between positively identified project issues."""

from urllib.parse import quote

from .io import Problem, digest, encode, read, save
from .tracker import BLOCK, wire_id


def relationships(api, cfg, catalog, approval):
    project = api.project(cfg["project"])
    mapping = {}
    for issue in api.issues(project):
        match = BLOCK.search(issue.get("description") or "")
        if match:
            key = match[1]
            if key in mapping or digest(match[3].encode()) != match[2]:
                raise Problem("Ambiguous issue marker " + key)
            mapping[key] = wire_id(issue["id"])
    rows = []
    for key, req in catalog.requirements.items():
        targets = [(p, "depends on") for p in req["dependencies"]]
        if "parent" in req:
            targets.append((req["parent"], "subtask of"))
        for parent, label in targets:
            if key not in mapping or parent not in mapping:
                raise Problem("Synchronize both issue identities first")
            source, target = mapping[key], mapping[parent]
            links = api.pages(
                f"/api/issues/{source}/links",
                "id,direction,linkType(sourceToTarget,targetToSource)",
            )
            matches = [
                link["id"]
                for link in links
                if link["linkType"].get(
                    "targetToSource" if link["direction"] == "INWARD" else "sourceToTarget"
                )
                == label
            ]
            if len(matches) != 1:
                raise Problem(f"Ambiguous or missing installed relationship {label}")
            path = f"/api/issues/{source}/links/{quote(matches[0], safe='')}/issues"
            present = any(r["id"] == target for r in api.pages(path, "id"))
            rows.append(
                {
                    "source": key,
                    "target": parent,
                    "relation": label,
                    "post": path,
                    "id": target,
                    "present": present,
                }
            )
    token = digest(encode([cfg["project"], cfg["mode"], cfg.get("endpoint", ""), project, rows]))
    if approval:
        if approval != token:
            raise Problem("Stale relation preview")
        for row in rows:
            if not row["present"]:
                api.call(row["post"], {"fields": "id"}, {"id": row["id"]})
        result = relationships(api, cfg, catalog, None)
        if not all(row["present"] for row in result["relations"]):
            raise Problem("Unconfirmed issue links")
        return result
    return {"plan": token, "relations": rows}


class MockLinks:
    def __init__(self, issues, store):
        self.project = issues.project
        self.issues = issues.issues
        self.store = store

    def pages(self, path, fields):
        if path.endswith("/links"):
            return [
                {"id": "1-1s", "direction": "INWARD", "linkType": {"targetToSource": "subtask of"}},
                {"id": "1-2s", "direction": "INWARD", "linkType": {"targetToSource": "depends on"}},
            ]
        data = read(self.store) if self.store.exists() else {}
        return data.get(path, [])

    def call(self, path, query, body):
        data = read(self.store) if self.store.exists() else {}
        if body not in data.setdefault(path, []):
            data[path].append(body)
        save(self.store, data)
