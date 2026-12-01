"""Preview one dependency layer of YouTrack provisioning; existing resources are preserved."""

from .io import Problem, digest, encode
from .tracker import wire_id


def bootstrap(api, spec, destination, approval=None):
    key = spec["key"]
    actions = []

    def ensure(path, fields, name, match, body, query=None, compatible=lambda row: True):
        rows = [r for r in api.pages(path, fields) if match(r)]
        if len(rows) > 1 or (rows and not compatible(rows[0])):
            raise Problem(f"Conflicting YouTrack resource {name}")
        if rows:
            return wire_id(rows[0]["id"])
        actions.append({"name": name, "path": path, "query": query or {}, "body": body})
        return None

    project = ensure(
        "/api/admin/projects",
        "id,name,shortName,archived",
        key,
        lambda r: r["shortName"] == key or r["name"] == spec["name"],
        {"shortName": key, "name": spec["name"], "leader": {"id": wire_id(spec["leaderId"])}},
        compatible=lambda r: (
            r["shortName"] == key and r["name"] == spec["name"] and not r.get("archived")
        ),
    )
    if project:
        for name in spec["fields"]:
            field = ensure(
                "/api/admin/customFieldSettings/customFields",
                "id,name,fieldType(id),isAutoAttached",
                name,
                lambda r, name=name: r["name"] == name,
                {"name": name, "fieldType": {"id": "string"}, "isAutoAttached": False},
                compatible=lambda r: r["fieldType"]["id"] == "string" and not r["isAutoAttached"],
            )
            if field:
                ensure(
                    f"/api/admin/projects/{project}/customFields",
                    "id,field(id)",
                    name,
                    lambda r, field=field: r["field"]["id"] == field,
                    {
                        "$type": "SimpleProjectCustomField",
                        "field": {"id": field},
                        "canBeEmpty": True,
                    },
                )
        board = ensure(
            "/api/agiles",
            "id,name,projects(id)",
            spec["board"],
            lambda r: r["name"] == spec["board"],
            {"name": spec["board"], "projects": [{"id": project}]},
            {"template": "scrum"},
            lambda r: [p["id"] for p in r["projects"]] == [project],
        )
        if board:
            ensure(
                f"/api/agiles/{board}/sprints",
                "id,name",
                spec["sprint"],
                lambda r: r["name"] == spec["sprint"],
                {"name": spec["sprint"], "goal": "Verify the first approved project criteria"},
            )
        for label, expr in spec["views"].items():
            title, query = key + " " + label, "project: " + key + " " + expr
            ensure(
                "/api/savedQueries",
                "id,name,query",
                title,
                lambda r, title=title: r["name"] == title,
                {"name": title, "query": query},
                compatible=lambda r, query=query: r["query"] == query,
            )
    token = digest(encode([destination, project, spec, actions]))
    if approval:
        if approval != token:
            raise Problem("Stale provisioning preview")
        for row in actions:
            api.call(row["path"], dict(row["query"], fields="id"), row["body"])
        after = bootstrap(api, spec, destination)
        remaining = {a["name"] + a["path"] for a in after["actions"]}
        if any(a["name"] + a["path"] in remaining for a in actions):
            raise Problem("Administrative write was not confirmed")
        return dict(after, applied=len(actions))
    return {
        "plan": token,
        "destination": destination,
        "actions": actions,
        "operatorSetup": {
            "issueTypes": spec["types"],
            "stateBundle": spec["workflow"],
            "releaseVersionField": spec["releaseField"],
            "dashboard": "Add project saved searches as widgets after checking field values",
        },
    }


class MockAdmin:
    def __init__(self, path, issues=None):
        self.path, self.issues = path, issues

    def database(self):
        from .io import read

        return read(self.path) if self.path.exists() else {}

    def pages(self, path, fields):
        if path.endswith("/issues") and self.issues:
            return self.issues.issues(self.issues.key)
        return self.database().get(path, [])

    def call(self, path, query, body):
        from .io import save

        db = self.database()
        seq = sum(map(len, db.values())) + 1
        row = dict(body, id=f"0-{seq}")
        if path == "/api/admin/projects":
            fields = [("Type", "Enum"), ("State", "State"), ("Fix versions", "Version")]
            db[f"{path}/{row['id']}/customFields"] = [
                {
                    "id": f"9-{i}",
                    "$type": kind + "ProjectCustomField",
                    "field": {"id": f"5-{i}", "name": name},
                }
                for i, (name, kind) in enumerate(fields, 1)
            ]
        if "/bundles/" in path:
            row["values"] = [dict(v, id=f"{seq}-{i}") for i, v in enumerate(row["values"], 1)]
        if "/customFields/" in path and path.rsplit("/", 1)[0] in db:
            old = next(
                item for item in db[path.rsplit("/", 1)[0]] if item["id"] == path.rsplit("/", 1)[1]
            )
            old.update(body)
        else:
            db.setdefault(path, []).append(row)
        save(self.path, db)
        return row
