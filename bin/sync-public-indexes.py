#!/usr/bin/env python3
"""Rebuild local path/name indexes. Default is a read-only consistency check.

Run from any directory. Use --write after authors have frozen business files.
No network calls, content rewrites, identity inference, or fact certification.
Historical June indexes are preserved under qa/history/ before replacement.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MUSIC_DIRS = ("music", "music_non_luotianyi", "music_review", "suspicious_music")
ENTITY_DIRS = ("core", "members", "timeline", "events", "performances", "relationships", "lore", "fandom", "fanworks", "media", "merchandise")

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def parse_record(path):
    text = path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    fields = {}
    active = False
    for line in lines:
        if line.strip() == "### 基本信息":
            active = True
            continue
        if active and line.startswith("#"):
            break
        if active and line.startswith("|"):
            parts = line.split("|")
            if len(parts) >= 4:
                fields[parts[1].strip()] = parts[2].strip()
    return {"path": path.relative_to(ROOT).as_posix(), "id": lines[0].removeprefix("# ").strip(),
            "title": next((s[3:].strip() for s in lines if s.startswith("## ")), ""),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "fields": fields}

def build_outputs():
    groups = {name: [parse_record(p) for p in sorted((ROOT / name).rglob("*.md"))]
              for name in MUSIC_DIRS + ENTITY_DIRS + ("albums", "creators")}
    music = groups["music"]
    index = [{"Index": i, "File": {"value": Path(row["path"]).name},
              "Path": row["path"], "ID": row["id"], "SHA256": row["sha256"]}
             for i, row in enumerate(music, 1)]
    batches = {f"Batch_{i // 50 + 1:03d}": [{"value": Path(row["path"]).name, "path": row["path"],
                "id": row["id"], "sha256": row["sha256"]} for row in music[i:i+50]]
               for i in range(0, len(music), 50)}
    migration = load(ROOT / "creator-id-migration.json")
    creator_ids = {r["id"] for r in groups["creators"]}
    names = load(ROOT / "creator-name-map.json")
    for r in groups["creators"]:
        names[r["id"].split(":", 1)[1]] = r["fields"].get("昵称") or r["title"]
    for old, current in migration.items():
        names[old.split(":", 1)[1]] = names[current.split(":", 1)[1]]
    slugs = {name: migration.get(ident, ident) for name, ident in load(ROOT / "creator-slug-map.json").items()}
    for r in groups["creators"]:
        slugs[r["fields"].get("昵称") or r["title"]] = r["id"]
    invalid_creators = sorted((set(migration.values()) | set(slugs.values())) - creator_ids)
    if invalid_creators:
        raise ValueError(f"Dangling creator targets: {invalid_creators}")
    members = {r["id"]: r["fields"].get("中文名", r["title"].split(" (")[0]) for r in groups["core"] + groups["members"]}
    all_music = [r for group in MUSIC_DIRS for r in groups[group]]
    all_music_ids = {r["id"] for r in all_music}
    missing_migration = sorted(set(load(ROOT / "music-id-migration.json").values()) - all_music_ids)
    if missing_migration:
        raise ValueError(f"Dangling historical music migration targets: {missing_migration}")
    spec = importlib.util.spec_from_file_location("inventory_scanner", ROOT / "bin" / "inventory.py")
    scanner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scanner)
    inventory = [scanner.scan_file(ROOT / r["path"]) for r in music]
    if any("error" in r for r in inventory):
        raise ValueError("Unreadable music file; refuse partial index")
    summary = scanner.build_summary(inventory)
    summary["scope"] = "music/*.md only; field presence is not factual verification"
    summary["generated_by"] = "bin/sync-public-indexes.py"
    summary["as_of"] = "2026-11-29"
    outputs = {"music_file_index.json": index, "batch_assignments.json": batches,
               "creator-name-map.json": dict(sorted(names.items())),
               "creator-slug-map.json": dict(sorted(slugs.items())),
               "member-name-map.json": dict(sorted(members.items())),
               "qa/inventory.json": inventory, "qa/summary.json": summary,
               "qa/current-all-music-index.json": [{k: v for k, v in r.items() if k != "fields"} for r in all_music]}
    outputs["qa/current-index-metadata.json"] = {
        "as_of": "2026-11-29", "generator": "bin/sync-public-indexes.py",
        "kind": "local_navigation_and_field_presence_only", "external_fact_verification": False,
        "directory_counts": {k: len(v) for k, v in groups.items()},
        "music_documents": len(all_music), "unique_music_entity_ids": len(all_music_ids),
        "duplicate_music_copies": len(all_music) - len(all_music_ids),
        "business_documents": sum(map(len, groups.values())),
        "unique_business_entity_ids": len({row["id"] for rows in groups.values() for row in rows}),
        "batch_scope": "Current music/*.md, sorted by filename, 50 per batch; June batch numbers belong to archived assignments.",
        "historical_snapshot": "qa/history/pre-public-review-2026-11-29/",
        "index_scopes": {"music_file_index.json": "music/*.md only", "batch_assignments.json": "music/*.md only",
                         "qa/current-all-music-index.json": "four music directories; copies retained as separate paths"}}
    return outputs

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Synchronize only public indexes, never business Markdown")
    args = parser.parse_args()
    outputs = build_outputs()
    changed = []
    for name, data in outputs.items():
        path = ROOT / name
        matches = path.exists() and load(path) == data
        if not matches:
            changed.append(name)
            if args.write:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"mode": "write" if args.write else "check", "differences": changed,
                      "counts": outputs["qa/current-index-metadata.json"]["directory_counts"]}, ensure_ascii=False, indent=2))
    if changed and not args.write:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
