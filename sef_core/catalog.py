"""Resolve the requirements graph, file boundaries and bidirectional trace matrix."""

from graphlib import CycleError, TopologicalSorter

from .io import Problem, contract, digest, encode, file_digest, read, safe


def indexed(rows):
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise Problem("Duplicate stable identifier")
    return result


class Catalog:
    def __init__(self, root):
        self.root = root
        raw = contract("catalog", read(safe(root, ".sef/catalog.json")))
        self.objectives = indexed(raw["objectives"])
        self.capabilities = indexed(raw["capabilities"])
        self.requirements = indexed(raw["requirements"])
        self.cases = indexed(raw["cases"])
        self.criteria = indexed(
            [ac for req in self.requirements.values() for ac in req["criteria"]]
        )
        self.references = {}
        self.graph = {}

        def connect(node, *parents):
            self.graph[node] = list(parents)

        for key in self.objectives:
            connect(key)
        for key, row in self.capabilities.items():
            connect(key, row["objective"])
        titles = set()
        for key, row in self.requirements.items():
            title = " ".join(row["title"].casefold().split())
            if title in titles:
                raise Problem(f"Duplicate requirement title {key}")
            titles.add(title)
            parents = list(row["dependencies"])
            if (row["kind"] == "derived") != ("parent" in row):
                raise Problem(f"{key} needs consistent derivation metadata")
            if "parent" in row:
                parents.append(row["parent"])
            for parent in parents:
                p = self.requirements.get(parent)
                if not p or row["status"] == "approved" and p["status"] != "approved":
                    raise Problem(f"{key} has missing or inactive parent {parent}")
            connect(key, row["capability"], *parents)
            self.references[key] = row["architecture"] + row["implementation"]
            for ac in row["criteria"]:
                connect(ac["id"], key)
        for key, case in self.cases.items():
            owners = [ac["id"] for ac in self.criteria.values() if key in ac["cases"]]
            if not owners:
                raise Problem(f"Unlinked verification case {key}")
            self.references[key] = case["inputs"]
            connect(key, *owners)
        for ac in self.criteria.values():
            if set(ac["cases"]) - self.cases.keys():
                raise Problem(f"{ac['id']} refers to an unknown case")
        for node, parents in self.graph.items():
            if set(parents) - self.graph.keys():
                raise Problem(f"{node} has unresolved references")
        try:
            list(TopologicalSorter(self.graph).static_order())
        except CycleError as err:
            raise Problem(f"Cyclic requirements: {err.args[1]}") from None
        for paths in self.references.values():
            for path in paths:
                if not safe(root, path).is_file() or path.startswith(".sef/state/"):
                    raise Problem(f"Missing or mutable evidence input {path}")

    def related(self, node, reverse=False):
        if node not in self.graph:
            raise Problem(f"Unknown trace identity {node}")
        edges = (
            self.graph
            if not reverse
            else {k: [c for c, ps in self.graph.items() if k in ps] for k in self.graph}
        )
        seen, pending = set(), list(edges[node])
        while pending:
            k = pending.pop()
            if k not in seen:
                seen.add(k)
                pending.extend(edges[k])
        return sorted(seen)

    def impact(self, value):
        roots = (
            {value}
            if value in self.graph
            else {k for k, paths in self.references.items() if value in paths}
        )
        if not roots:
            raise Problem(f"No mapped identity or path {value}")
        return sorted(roots.union(*(self.related(k, True) for k in roots)))

    def fingerprint(self, case_id):
        nodes = [case_id, *self.related(case_id)]
        definitions = {
            **self.objectives,
            **self.capabilities,
            **self.requirements,
            **self.criteria,
            **self.cases,
        }
        files = {p for node in nodes for p in self.references.get(node, ())}
        return digest(
            encode(
                {
                    "definitions": {k: definitions[k] for k in nodes},
                    "files": {p: file_digest(safe(self.root, p)) for p in files},
                }
            )
        )
