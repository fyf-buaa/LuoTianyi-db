#!/usr/bin/env python3
"""Collect declared unresolved scope without promoting it to discrete proven errors."""
from pathlib import Path
import collections
import hashlib
import json

BASE = Path(__file__).resolve().parent

def read(name):
    return json.loads((BASE / name).read_text(encoding="utf-8-sig"))

def main():
    music = read("music-ledger.json")["entries"]
    continuation = read("music-continuation-manifest.json")
    albums = read("albums-creators-ledger.json")["entries"]
    entities = read("entities-ledger.json")
    music_rows = [{"path": row["path"], "entity": row["entity"],
                   "initial_author_unresolved_scope": row.get("unresolved_fields", []),
                   "initial_external_review": row.get("external_review"),
                   "interpretation": "Continuation-selected field corrections do not establish every listed field or complete version identity."}
                  for row in music if row.get("unresolved_fields")]
    album_rows = [{"path": row["path"], "identity_status": row["identity"],
                   "external_fact_status": row["external_fact_status"], "unresolved": row.get("unresolved", [])}
                  for row in albums if row.get("unresolved") or row["external_fact_status"] != "verified"]
    entity_rows = [{"path": path, "factual_status": row["fact_review"], "remaining_issues": row.get("remaining_issues", [])}
                   for path, row in entities.items() if row.get("remaining_issues")]
    conflicts = [row for row in continuation["conflict_reviews"] if row["decision"] == "retained_unresolved"]
    output = {"as_of": "2026-11-29", "meaning": "Declared unresolved file/field scopes and source conflicts, not a count of proven factual errors; rows can overlap and copies are retained.",
              "music": {"source": "music-ledger.json plus music-continuation-manifest.json; initial hashes superseded for continuation paths",
                        "continuation_manifest_sha256": hashlib.sha256((BASE / "music-continuation-manifest.json").read_bytes()).hexdigest(),
                        "initial_unresolved_file_scopes": music_rows,
                        "selected_vocalist_source_conflicts_still_unresolved": conflicts,
                        "selected_conflict_entity_count": len(conflicts),
                        "protected_identity_downgrades": continuation["protected_downgraded_identities"],
                        "remaining_full_identity_or_all_field_scope_documents_reported_by_author": 10079},
              "albums_creators": {"source": "albums-creators-ledger.json and albums-creators-source-conflicts.json",
                                   "file_scopes": album_rows,
                                   "unconfirmed_identities": [row["path"] for row in albums if row["identity"] == "unverified"],
                                   "single_database_creator_candidates": [row["path"] for row in albums if row["identity"] == "alias_and_work_context_database_only"],
                                   "source_version_conflicts": read("albums-creators-source-conflicts.json")},
              "entities": {"source": "entities-ledger.json after entities-finish continuation", "file_scopes": entity_rows,
                           "remaining_issue_records": sum(len(row["remaining_issues"]) for row in entity_rows),
                           "confirmed_conflict_paths": [path for path, row in entities.items() if row["fact_review"] == "确认冲突"],
                           "factual_status_counts": dict(collections.Counter(row["fact_review"] for row in entities.values()))},
              "public": {"remaining": ["Independent review of public tools, navigation indexes, coverage classification and final-audit-report is pending; local parser/test success does not certify business facts."]}}
    (BASE / "public-open-issues.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"music_unresolved_vocalist_conflict_entities": len(conflicts),
                      "album_creator_unconfirmed_identities": len(output["albums_creators"]["unconfirmed_identities"]),
                      "single_database_creator_candidates": len(output["albums_creators"]["single_database_creator_candidates"]),
                      "album_source_version_conflict_files": len(output["albums_creators"]["source_version_conflicts"]),
                      "entity_remaining_issue_files": len(entity_rows), "entity_remaining_issue_records": output["entities"]["remaining_issue_records"]}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
