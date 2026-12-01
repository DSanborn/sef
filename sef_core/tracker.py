"""A requirement projection with durable intent and a remote-shaped offline fixture."""

import os
import re
from urllib import error, parse, request

from .io import Problem, digest, encode, lock, read, safe, save

FIELDS = "id,idReadable,summary,description,project(id)"
BLOCK = re.compile(r"^\[SEF (REQ-[A-Z0-9-]+) ([0-9a-f]{64})\]\n(.*?)\n\[/SEF\]$", re.M | re.S)


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise Problem("YouTrack redirected the request; check the configured endpoint")


class Rest:
    def __init__(self, cfg):
        self.endpoint = cfg.get("endpoint", "").rstrip("/")
        url = parse.urlsplit(self.endpoint)
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username
            or url.password
            or url.query
            or url.fragment
        ):
            raise Problem(
                "YouTrack requires an HTTPS installation URL without embedded credentials, query or fragment"
            )
        self.token = os.environ.get(cfg.get("tokenEnv", "SEF_YOUTRACK_TOKEN"))
        if not self.token:
            raise Problem("Missing configured YouTrack token environment variable")
        self.client = request.build_opener(NoRedirect)

    def call(self, path, query, body=None):
        url = self.endpoint + path + "?" + parse.urlencode(query)
        req = request.Request(
            url,
            data=encode(body) if body is not None else None,
            headers={
                "Authorization": "Bearer " + self.token,
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )
        try:
            with self.client.open(req, timeout=12) as res:
                raw = res.read(4_000_001)
        except (error.URLError, TimeoutError) as err:
            raise Problem(
                f"YouTrack request failed ({getattr(err, 'code', None) or type(err).__name__}); inspect pending intent"
            ) from None
        if len(raw) > 4_000_000:
            raise Problem("YouTrack response exceeds limit")
        from .io import parse as decode

        return decode(raw)

    def pages(self, path, fields):
        rows, seen = [], set()
        for _ in range(400):
            page = self.call(path, {"fields": fields, "$top": 64, "$skip": len(rows)})
            if not isinstance(page, list):
                raise Problem("Malformed YouTrack collection")
            if not page:
                return rows
            for item in page:
                ident = item["id"]
                if ident in seen:
                    raise Problem("Ambiguous YouTrack pagination")
                seen.add(ident)
            rows.extend(page)
        raise Problem("YouTrack pagination limit reached")

    def project(self, key):
        rows = [
            p
            for p in self.pages("/api/admin/projects", "id,shortName,archived")
            if p["shortName"] == key
        ]
        if len(rows) != 1 or rows[0].get("archived"):
            raise Problem("Expected one active configured YouTrack project")
        return wire_id(rows[0]["id"])

    def issues(self, project):
        rows = self.pages("/api/admin/projects/" + wire_id(project) + "/issues", FIELDS)
        for row in rows:
            wire_id(row["id"])
            if row.get("project", {}).get("id") != project:
                raise Problem("Issue outside configured project")
        return rows

    def comments(self, ident):
        return self.pages("/api/issues/" + wire_id(ident) + "/comments", "id,text,created")

    def comment(self, ident, text):
        return self.call(
            "/api/issues/" + wire_id(ident) + "/comments", {"fields": "id,text"}, {"text": text}
        )

    def post(self, ident, body):
        return self.call(
            "/api/issues" + ("/" + wire_id(ident) if ident else ""), {"fields": FIELDS}, body
        )


def wire_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+-[0-9]+", value):
        raise Problem("Unexpected YouTrack database ID")
    return value


class Mock:
    def __init__(self, path, key):
        self.path, self.key = path, key

    def project(self, key):
        return self.key

    def issues(self, project):
        return read(self.path) if self.path.exists() else []

    def comments(self, ident):
        return next(r for r in self.issues(self.key) if r["id"] == ident).get("comments", [])

    def comment(self, ident, text):
        rows = self.issues(self.key)
        target = next(r for r in rows if r["id"] == ident)
        comments = target.setdefault("comments", [])
        seq = len(comments) + 1
        comments.append({"id": f"3-{seq}", "text": text, "created": seq})
        save(self.path, rows)

    def post(self, ident, body):
        rows = self.issues(self.key)
        if ident:
            row = next(r for r in rows if r["id"] == ident)
            row.update(body)
        else:
            seq = len(rows) + 1
            row = dict(body, id=f"2-{seq}", idReadable=f"{self.key}-{seq}")
            rows.append(row)
        save(self.path, rows)
        return row


def projection(req, states):
    lines = [
        req["title"],
        f"Approval: {req['status']}",
        f"Capability: {req['capability']}",
        f"Risk: {req['risk']}",
    ]
    if req.get("parent"):
        lines.append("Derived from: " + req["parent"])
    lines.append("Dependencies: " + ", ".join(req["dependencies"]))
    for ac in req["criteria"]:
        cases = ", ".join(k + "=" + states[k]["state"] for k in ac["cases"])
        lines.append(f"{ac['id']}: {ac['statement']} [{cases or 'unmapped'}]")
    payload = "\n".join(lines)
    if "[SEF " in payload or "[/SEF]" in payload:
        raise Problem("Reserved projection delimiter in requirement text")
    return f"[SEF {req['id']} {digest(payload.encode())}]\n{payload}\n[/SEF]"


def plan_rows(project, issues, catalog, states, mapped):
    indexed = {}
    conflicts = []
    for row in issues:
        desc = row.get("description") or ""
        if "[SEF " not in desc:
            continue
        match = BLOCK.search(desc)
        if (
            not match
            or desc.count("[SEF ") != 1
            or desc.count("[/SEF]") != 1
            or digest(match[3].encode()) != match[2]
        ):
            conflicts.append(row["id"])
            continue
        if match[1] in indexed:
            conflicts.append(match[1])
        indexed[match[1]] = (row, match)
    actions = []
    for key, req in catalog.requirements.items():
        pair = indexed.get(key)
        if key in mapped and (not pair or pair[0]["id"] != mapped[key]):
            conflicts.append(key)
        desired = projection(req, states)
        if not pair:
            actions.append(
                {
                    "key": key,
                    "action": "create",
                    "id": None,
                    "body": {
                        "summary": req["title"],
                        "project": {"id": project},
                        "description": desired,
                    },
                }
            )
        else:
            row, match = pair
            latest = row.get("latestProjection", match[0])
            actions.append(
                {
                    "key": key,
                    "action": "keep" if latest == desired else "update",
                    "id": row["id"],
                    "body": {"description": desired},
                }
            )
    orphans = sorted((indexed.keys() | mapped.keys()) - catalog.requirements.keys())
    return actions, sorted(set(conflicts)), orphans


def reconcile(root, cfg, catalog, states, approval=None, service=None):
    key = cfg["project"]
    namespace = digest(encode([cfg["mode"], cfg.get("endpoint", ""), key]))[:24]
    folder = f".sef/state/tracker/{namespace}/"
    state = safe(root, folder + "mapping.json")
    adapter = service or (
        Mock(safe(root, folder + "mock.json"), key) if cfg["mode"] == "mock" else Rest(cfg)
    )
    project = adapter.project(key)

    def perform():
        saved = read(state) if state.exists() else {"mappings": {}, "pending": {}}

        def snapshot():
            issues = adapter.issues(project)
            for issue in issues:
                match = BLOCK.search(issue.get("description") or "")
                if match and match[1] in catalog.requirements:
                    notes = [
                        n
                        for n in adapter.comments(issue["id"])
                        if (n.get("text") or "").startswith("[SEF projection]\n")
                    ]
                    if notes:
                        last = max(
                            notes, key=lambda n: (n["created"], int(wire_id(n["id"]).split("-")[1]))
                        )
                        issue["latestProjection"] = last["text"].split("\n", 1)[1]
            return plan_rows(project, issues, catalog, states, saved["mappings"])

        rows, conflicts, orphans = snapshot()
        for row in rows:
            pending = saved["pending"].get(row["key"])
            if pending and (
                row["action"] != "keep" or pending != digest(encode(row["body"]["description"]))
            ):
                conflicts.append(row["key"] + ": unconfirmed prior write")
        token = digest(encode([namespace, project, rows, conflicts, orphans]))
        result = {
            "project": key,
            "mode": cfg["mode"],
            "plan": token,
            "conflicts": conflicts,
            "unmappedRemoteKeys": orphans,
            "rows": rows,
        }
        if approval is None:
            return result
        if conflicts or approval != token:
            raise Problem("Conflicting or stale tracker preview; refresh and inspect the plan")
        for row in rows:
            k = row["key"]
            if row["action"] != "keep":
                fresh, issues, _ = snapshot()
                actual = next(r for r in fresh if r["key"] == k)
                if issues or actual != row:
                    raise Problem("Remote issue changed after preview")
                saved["pending"][k] = digest(encode(row["body"]["description"]))
                save(state, saved)
                if row["action"] == "create":
                    adapter.post(None, row["body"])
                else:
                    adapter.comment(row["id"], "[SEF projection]\n" + row["body"]["description"])
            fresh, issues, _ = snapshot()
            actual = next(r for r in fresh if r["key"] == k)
            if (
                issues
                or actual["action"] != "keep"
                or actual["body"]["description"] != row["body"]["description"]
            ):
                raise Problem("Unconfirmed tracker write; retain intent for inspection")
            saved["mappings"][k] = actual["id"]
            saved["pending"].pop(k, None)
            save(state, saved)
        return dict(result, confirmed=saved["mappings"])

    if approval is None:
        return perform()
    with lock(safe(root, ".sef/state/project.lock")):
        return perform()
