"""Install a reviewed local copy. No network access or third-party dependencies."""
import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path

NAME = "travel-planner"
MANIFEST = "manifest.json"
LEGACY = {
    "references/decisions.md": "7b8ef2112c13754feda8ead72e4871dded977afe0badbe97b2eddbfbd5ea56be",
    "references/templates.md": "c39f2eca5e80ba681304e86387f865068de1b1a91859b31ea9c28e6569cb0984",
    "SKILL.md": "c6824d172254586bdd067ca890ae664c34f279fb3f393c51ee420a2c0ff8279b"
}
FILES = set(LEGACY)

def read_files(path):
    if path.is_symlink() or not path.is_dir():
        raise ValueError(f"Not a regular skill directory: {path}")
    data = {}
    for item in path.rglob("*"):
        name = item.relative_to(path).as_posix()
        if item.is_symlink() or getattr(item, "is_junction", lambda: False)():
            raise ValueError(f"Unexpected link: {name}")
        if name == "references" and item.is_dir():
            continue
        if name not in FILES | {MANIFEST} or not item.is_file():
            raise ValueError(f"Unexpected local file: {name}")
        if item.stat().st_size > 1024 * 1024:
            raise ValueError(f"File too large: {name}")
        data[name] = item.read_bytes()
    if not FILES <= data.keys():
        raise ValueError("Incomplete skill")
    return data

def version_of(data):
    hashes = {name: hashlib.sha256(data[name]).hexdigest() for name in FILES}
    if MANIFEST not in data:
        if hashes == LEGACY:
            return "0.0.0"
        raise ValueError("Unknown unversioned skill; preserve local files")
    meta = json.loads(data[MANIFEST])
    if not isinstance(meta, dict) or set(meta) != {"version", "files"}:
        raise ValueError("Invalid manifest")
    version = meta["version"]
    if not isinstance(version, str) or not re.fullmatch(r"(0|[1-9][0-9]{0,8})([.](0|[1-9][0-9]{0,8})){2}", version):
        raise ValueError("Invalid version")
    if meta["files"] != hashes:
        raise ValueError("Checksum mismatch; possible local modifications")
    for name in FILES:
        data[name].decode("utf-8")
    if not data["SKILL.md"].splitlines()[:2] == [b"---", b"name: travel-planner"]:
        raise ValueError("Invalid skill identity")
    return version

def verify(path: Path) -> str:
    return version_of(read_files(path))

def apply(source: Path, target: Path, action: str) -> str:
    if action not in {"install", "check", "update"}:
        raise ValueError("Unknown action")
    if target.name != NAME or target.is_symlink() or target.parent.is_symlink():
        raise ValueError("Invalid target")
    data = read_files(source)
    new = version_of(data)
    if MANIFEST not in data:
        raise ValueError("Source needs a versioned manifest")
    previous = read_files(target) if target.exists() else None
    if previous is not None:
        old = version_of(previous)
        if previous == data:
            return "current"
        if tuple(map(int, new.split("."))) <= tuple(map(int, old.split("."))):
            raise ValueError("Version conflict or downgrade; no changes made")
        if action == "check":
            return "available"
        if action == "install":
            raise ValueError("Already installed; use update explicitly")
    elif action != "install":
        return "missing"
    target.parent.mkdir(parents=True, exist_ok=True)
    backups = target.parent.parent / ".travel-planner-backups"
    if backups.is_symlink():
        raise ValueError("Invalid backup directory")
    backups.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="travel-planner-", dir=backups))
    stage = work / "candidate"
    backup = work / "previous"
    for name, content in data.items():
        item = stage / name
        item.parent.mkdir(parents=True, exist_ok=True)
        item.write_bytes(content)
    if verify(stage) != new or read_files(stage) != data:
        raise ValueError("Staging verification failed")
    if target.exists() != (previous is not None) or (previous is not None and read_files(target) != previous):
        raise ValueError("Target changed during preparation")
    if previous is not None:
        target.rename(backup)
    placed = False
    try:
        stage.rename(target)
        placed = True
        if verify(target) != new or read_files(target) != data:
            raise ValueError("Installation verification failed")
    except Exception:
        if placed:
            target.rename(work / "failed")
        if previous is not None:
            backup.rename(target)
        raise
    if previous is not None:
        print(f"Backup: {backup}")
        return "updated"
    work.rmdir()
    return "installed"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "check", "update"])
    parser.add_argument("--client", choices=["agents", "claude"], default="agents")
    args = parser.parse_args()
    source = Path(__file__).resolve().parent / "skills" / NAME
    target = Path.home() / ("." + args.client) / "skills" / NAME
    try:
        print(f"Target: {target}")
        print(f"Candidate: {verify(source)}")
        if target.exists():
            print(f"Local: {verify(target)}")
        result = apply(source, target, args.action)
        print(result)
        if result == "missing" and args.action == "update":
            parser.error("Not installed; use install")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
