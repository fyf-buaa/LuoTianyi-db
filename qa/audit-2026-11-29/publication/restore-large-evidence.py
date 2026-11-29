#!/usr/bin/env python3
"""Verify and restore published audit evidence without overwriting other data."""
from __future__ import annotations
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import tempfile


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def confined(root: Path, relative: str) -> Path:
    item = Path(relative)
    if item.is_absolute() or ".." in item.parts:
        raise ValueError(f"Unsafe manifest path: {relative}")
    resolved = (root / item).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"Path leaves selected root: {relative}")
    return resolved


def restore(output_root: Path, verify_only: bool = False) -> dict:
    repository = Path(__file__).resolve().parents[3]
    manifest = json.loads(Path(__file__).with_name("manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 2:
        raise ValueError("Unsupported manifest schema")
    records = manifest.get("entries")
    if not isinstance(records, list) or not records:
        raise ValueError("Manifest has no archive entries")
    output_root = output_root.resolve()
    prepared = []
    seen = set()
    for record in records:
        relative = record["restore_path"]
        target = confined(output_root, relative)
        if target in seen:
            raise ValueError(f"Duplicate output path: {relative}")
        seen.add(target)
        archive = confined(repository, record["archive_path"])
        compressed = archive.read_bytes()
        if len(compressed) != record["archive_bytes"] or sha256(compressed) != record["archive_sha256"]:
            raise ValueError(f"Archive hash/size mismatch: {record['archive_path']}")
        with gzip.open(archive, "rb") as stream:
            raw = stream.read(record["restored_bytes"] + 1)
        if len(raw) != record["restored_bytes"] or sha256(raw) != record["restored_sha256"]:
            raise ValueError(f"Restored hash/size mismatch: {relative}")
        if not verify_only and target.exists() and (not target.is_file() or sha256(target.read_bytes()) != record["restored_sha256"]):
            raise FileExistsError(f"Refusing to replace different existing content: {target}")
        prepared.append((record, target, raw))
    results = []
    for record, target, raw in prepared:
        status = "verified_archive"
        if not verify_only:
            if target.exists():
                status = "already_identical"
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                temporary = None
                try:
                    with tempfile.NamedTemporaryFile(mode="wb", dir=target.parent, prefix=".restore-", delete=False) as handle:
                        temporary = Path(handle.name)
                        handle.write(raw)
                    if target.exists():
                        raise FileExistsError(f"Output appeared during restore: {target}")
                    os.replace(temporary, target)
                    temporary = None
                    status = "restored"
                finally:
                    if temporary is not None:
                        temporary.unlink(missing_ok=True)
            if sha256(target.read_bytes()) != record["restored_sha256"]:
                raise ValueError(f"Post-write hash mismatch: {target}")
        results.append({"path":record["restore_path"],"sha256":record["restored_sha256"],"bytes":record["restored_bytes"],"status":status,"content_mode":record["content_mode"]})
    return {"success":True,"verify_only":verify_only,"output_root":str(output_root),"entries":results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(__file__).resolve().parents[3], help="Repository-shaped destination; defaults to this checkout")
    parser.add_argument("--verify-only", action="store_true", help="Verify archives and restored hashes without writing outputs")
    args = parser.parse_args()
    try:
        result = restore(args.output_root, args.verify_only)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Evidence restore failed: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
