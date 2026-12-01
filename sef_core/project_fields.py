"""Configure dedicated type, workflow and release bundles for an empty project."""

from .io import Problem, digest, encode
from .tracker import wire_id


def configure(api, spec, destination, approval=None):
    projects = [
        p
        for p in api.pages("/api/admin/projects", "id,shortName,name,archived")
        if p["shortName"] == spec["key"]
    ]
    if len(projects) != 1 or projects[0]["name"] != spec["name"] or projects[0].get("archived"):
        raise Problem("Bootstrap or resolve the intended active project first")
    project = wire_id(projects[0]["id"])
    path = f"/api/admin/projects/{project}"
    field_projection = "id,$type,field(name),bundle(id),defaultValues(id)"
    fields = api.pages(path + "/customFields", field_projection)

    def observed(field):
        return {
            "id": field["id"],
            "kind": field["$type"],
            "bundle": (field.get("bundle") or {}).get("id"),
            "defaults": sorted(v["id"] for v in (field.get("defaultValues") or [])),
        }

    actions, manual = [], []
    for name, kind, values in [
        ("Type", "enum", spec["types"]),
        ("State", "state", spec["workflow"]),
        (spec["releaseField"], "version", spec["versions"]),
    ]:
        candidates = [f for f in fields if f["field"].get("name") == name]
        if len(candidates) != 1:
            manual.append(
                f"Attach one project {name} field before configuring its dedicated bundle"
            )
            continue
        field = candidates[0]
        expected_type = {
            "enum": "EnumProjectCustomField",
            "state": "StateProjectCustomField",
            "version": "VersionProjectCustomField",
        }[kind]
        if field.get("$type") != expected_type:
            raise Problem("Unexpected project field type for " + name)
        bundles = "/api/admin/customFieldSettings/bundles/" + kind
        label = spec["key"] + " engineering " + name
        selection = (
            "id,name,values(id,name,isResolved)" if kind == "state" else "id,name,values(id,name)"
        )
        matches = [b for b in api.pages(bundles, selection) if b["name"] == label]
        desired = [
            {"name": v, **({"isResolved": v == "Done"} if kind == "state" else {})} for v in values
        ]
        if not matches:
            actions.append({"path": bundles, "body": {"name": label, "values": desired}})
            continue
        if len(matches) != 1:
            raise Problem("Ambiguous dedicated field bundle " + label)
        bundle = matches[0]
        actual = {v["name"]: v for v in bundle["values"]}
        if (
            set(actual) != set(values)
            or kind == "state"
            and any(actual[v]["isResolved"] != (v == "Done") for v in values)
        ):
            raise Problem("Existing dedicated bundle differs; review it in project administration")
        if (field.get("bundle") or {}).get("id") != bundle["id"]:
            body = {"$type": expected_type, "bundle": {"id": wire_id(bundle["id"])}}
            if kind != "version":
                body["defaultValues"] = [{"id": wire_id(actual[values[0]]["id"])}]
            actions.append(
                {
                    "path": path + "/customFields/" + wire_id(field["id"]),
                    "body": body,
                    "before": observed(field),
                }
            )
    if actions and api.pages(path + "/issues", "id"):
        raise Problem("Existing issues require a reviewed project-field migration")
    token = digest(encode([destination, spec, project, actions, manual]))
    if approval:
        if approval != token:
            raise Problem("Field configuration plan changed")
        for row in actions:
            if api.pages(path + "/issues", "id"):
                raise Problem("Project received issues during setup")
            if "before" in row:
                current = [
                    f
                    for f in api.pages(path + "/customFields", field_projection)
                    if f["id"] == row["before"]["id"]
                ]
                if len(current) != 1 or observed(current[0]) != row["before"]:
                    raise Problem("Project field changed after preview")
            api.call(row["path"], {"fields": "id"}, row["body"])
            if "before" in row:
                updated = [
                    f
                    for f in api.pages(path + "/customFields", field_projection)
                    if f["id"] == row["before"]["id"]
                ]
                if (
                    len(updated) != 1
                    or observed(updated[0])["bundle"] != row["body"]["bundle"]["id"]
                ):
                    raise Problem("Field bundle assignment lacks readback")
        after = configure(api, spec, destination)
        if any(a in after["actions"] for a in actions):
            raise Problem("Field change lacks readback")
        return after
    return {"plan": token, "actions": actions, "manual": manual, "destination": destination}
