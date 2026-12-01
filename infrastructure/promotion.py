#!/usr/bin/env python3
"""Plan a Kubernetes canary image change or rollback on a named existing deployment."""

import argparse
import hashlib
import json
import re
import subprocess


def plan(deployment, context, namespace, name, container, image):
    if not re.fullmatch(r"[^\s@]+@sha256:[a-f0-9]{64}", image):
        raise ValueError("Target image must be an immutable registry digest")
    meta = deployment["metadata"]
    if deployment["kind"] != "Deployment" or meta["namespace"] != namespace or meta["name"] != name:
        raise ValueError("Deployment identity mismatch")
    items = deployment["spec"]["template"]["spec"]["containers"]
    matches = [(i, c) for i, c in enumerate(items) if c["name"] == container]
    if len(matches) != 1:
        raise ValueError("Expected one named workload container")
    index, current = matches[0]
    path = f"/spec/template/spec/containers/{index}"
    before = current["image"]
    if not re.fullmatch(r"[^\s@]+@sha256:[a-f0-9]{64}", before):
        raise ValueError("Resolve and pin the previous image to make rollback reproducible")
    operations = [
        {"op": "test", "path": "/metadata/uid", "value": meta["uid"]},
        {"op": "test", "path": "/metadata/resourceVersion", "value": meta["resourceVersion"]},
        {"op": "test", "path": path + "/name", "value": container},
        {"op": "test", "path": path + "/image", "value": before},
        {"op": "replace", "path": path + "/image", "value": image},
    ]
    preview = {
        "context": context,
        "namespace": namespace,
        "deployment": name,
        "container": container,
        "previous": before,
        "target": image,
        "patch": operations,
    }
    preview["plan"] = hashlib.sha256(json.dumps(preview, sort_keys=True).encode()).hexdigest()
    return preview


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("context", "namespace", "deployment", "container", "image"):
        p.add_argument("--" + key, required=True)
    p.add_argument("--apply", help="apply the matching preview digest")
    a = p.parse_args()
    kubectl = ["kubectl", "--context", a.context, "--namespace", a.namespace]

    def get():
        data = subprocess.check_output(
            [*kubectl, "get", "deployment", a.deployment, "-o", "json"], timeout=15
        )
        return json.loads(data)

    result = plan(get(), a.context, a.namespace, a.deployment, a.container, a.image)
    if a.apply:
        if result["plan"] != a.apply:
            raise SystemExit("Deployment changed since preview")
        subprocess.run(
            [
                *kubectl,
                "patch",
                "deployment",
                a.deployment,
                "--type=json",
                "-p",
                json.dumps(result["patch"]),
            ],
            check=True,
            timeout=30,
        )
        subprocess.run(
            [*kubectl, "rollout", "status", "deployment/" + a.deployment, "--timeout=180s"],
            check=True,
            timeout=190,
        )
        actual = plan(get(), a.context, a.namespace, a.deployment, a.container, a.image)
        if actual["previous"] != a.image or actual["patch"][0] != result["patch"][0]:
            raise SystemExit("Deployment identity or image changed during rollout")
        result["rollout"] = "observed"
    print(json.dumps(result, indent=2))
