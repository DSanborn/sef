"""Install a private project namespace and migrate only vendor-owned policy files."""

import shutil
import tempfile
from datetime import date
from pathlib import Path

from . import VERSION
from .io import HOME, Problem, contract, digest, file_digest, lock, read, safe, save, write

BASE = "policy.md"
VERSIONS = ("0.9.0", "1.0.0", VERSION)


def baseline(version):
    if version not in VERSIONS:
        raise Problem("Unsupported foundation version")
    return (HOME / "templates/baselines" / version / BASE).read_bytes()


def profiles():
    return read(HOME / "profiles/registry.json")


def manifest(root):
    m = contract("manifest", read(safe(root, ".sef/manifest.json")))
    from urllib.parse import urlsplit

    cfg = m["integrations"].get("youtrack", {})
    if cfg.get("mode") == "rest":
        url = urlsplit(cfg.get("endpoint", ""))
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username
            or url.password
            or url.query
            or url.fragment
        ):
            raise Problem("Invalid HTTPS YouTrack installation endpoint")
    registry = profiles()
    if set(m["profiles"]) - registry.keys() or "general" not in m["profiles"]:
        raise Problem("Unknown profile or missing general profile")
    if m["managed"] != {BASE: digest(baseline(m["sefVersion"]))}:
        raise Problem("Manifest baseline does not match the installed release")
    known = {p + "." + key for p in m["profiles"] for key in registry[p]["checks"]}
    if set(m["overrides"]) - known:
        raise Problem("Override must name an adopted profile check")
    for item in m["exceptions"]:
        date.fromisoformat(item["expires"])
    return m


def install(root, mode, name, selected, preview):
    if mode == "init" and root.exists() and any(root.iterdir()):
        raise Problem("Project directory contains files. Use adopt for an existing project")
    if mode == "adopt" and not root.is_dir():
        raise Problem("Adoption requires an existing directory")
    dest = safe(root, ".sef")
    if dest.exists():
        raise Problem("Existing .sef directory requires review")
    chosen = list(dict.fromkeys(["general", *selected]))
    if set(chosen) - profiles().keys():
        raise Problem("Unknown profile")
    m = contract(
        "manifest",
        {
            "schemaVersion": 1,
            "sefVersion": VERSION,
            "project": name or root.name,
            "profiles": chosen,
            "capabilities": ["verification", "assessments", "tracker"],
            "integrations": {"youtrack": {"mode": "mock", "project": "DEMO"}},
            "overrides": {},
            "exceptions": [],
            "compatibility": {"schemaMajor": 1, "minimumPython": "3.11"},
            "managed": {BASE: digest(baseline(VERSION))},
        },
    )
    source = HOME / "templates/project"
    created = [
        ".sef/" + str(p.relative_to(source)) for p in sorted(source.rglob("*")) if p.is_file()
    ]
    result = {
        "project": m["project"],
        "profiles": chosen,
        "create": created + [".sef/manifest.json", ".sef/" + BASE],
    }
    if preview:
        return result
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root, prefix=".sef-install-") as tmp:
        staged = Path(tmp) / "project"
        shutil.copytree(source, staged, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        if mode == "adopt":
            catalog = read(staged / "catalog.json")
            for req in catalog["requirements"]:
                req["status"] = "proposed"
            save(staged / "catalog.json", catalog)
        save(staged / "manifest.json", m)
        write(staged / BASE, baseline(VERSION))
        # Serialize installs by using an exclusive reservation for the destination.
        # A concurrent completed installation is always nonempty.
        if dest.exists():
            raise Problem("A foundation appeared during installation")
        staged.rename(dest)
    return result


def drift(root, m):
    return [
        name
        for name, expected in m["managed"].items()
        if not (p := safe(root, ".sef/" + name)).is_file() or file_digest(p) != expected
    ]


def migration(root, action, preview):
    old = manifest(root)
    journal = safe(root, ".sef/state/migration.json")
    history = read(journal) if journal.exists() else None
    if history and history.get("phase") == "pending":
        if action != "rollback":
            raise Problem("Interrupted migration. Run rollback to recover")
        before, after = history["before"], history["after"]
        # Only resume on exact known states. Preserve edits made during interruption.
        if old not in (before, after):
            raise Problem("Manifest changed after the migration started")
        current = file_digest(safe(root, ".sef/" + BASE))
        if current not in {before["managed"][BASE], after["managed"][BASE]}:
            raise Problem("Managed policy changed after the migration started")
        target = before
    else:
        conflicts = drift(root, old)
        if conflicts:
            raise Problem(f"Managed-file drift requires review: {conflicts}")
        if action == "rollback":
            if not history or history.get("phase") != "applied" or old != history["after"]:
                raise Problem("No matching upgrade checkpoint, or project configuration changed")
            target = history["before"]
        else:
            if old["sefVersion"] == VERSION:
                return {"changed": False, "version": VERSION}
            target = dict(old, sefVersion=VERSION, managed={BASE: digest(baseline(VERSION))})
    contract("manifest", target)
    if target["managed"] != {BASE: digest(baseline(target["sefVersion"]))}:
        raise Problem("Invalid recovery checkpoint")
    result = {
        "changed": True,
        "from": old["sefVersion"],
        "to": target["sefVersion"],
        "files": [BASE, "manifest.json"],
    }
    if preview:
        return result
    if action == "upgrade":
        history = {"before": old, "after": target}
    save(journal, dict(history, phase="pending"))
    write(safe(root, ".sef/" + BASE), baseline(target["sefVersion"]))
    save(safe(root, ".sef/manifest.json"), target)
    save(journal, dict(history, phase="applied" if action == "upgrade" else "rolled-back"))
    return result


def migrate(root, action, preview):
    if preview:
        return migration(root, action, preview)
    manifest(root)
    with lock(safe(root, ".sef/state/project.lock")):
        return migration(root, action, preview)
