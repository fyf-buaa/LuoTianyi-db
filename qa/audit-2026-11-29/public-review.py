#!/usr/bin/env python3
"""Read every non-runtime repository file; classify scope and author/acceptance coverage.

Only writes public-* audit outputs. It does not edit business data, run migration
scripts, access the network, or turn successful parsing into fact verification.
"""
from __future__ import annotations
import ast
import collections
import gzip
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
MUSIC = {"music", "music_non_luotianyi", "music_review", "suspicious_music"}
ENTITIES = {"core", "members", "timeline", "events", "performances", "relationships", "lore", "fandom", "fanworks", "media", "merchandise"}
BUSINESS = MUSIC | ENTITIES | {"albums", "creators"}
RUNTIME = {".git", ".omo", "__pycache__", ".pytest_cache"}
HISTORIC_ROOT = {"prompt.txt", "creator-bio-batch.json", "verification_report_50files.json", "verify_batch091.ps1", "0", "null"}
HISTORIC_QA = {"final-report.md", "known_issues.json", "critical-files.txt"}
SELF_OUTPUTS = {"public-repository-coverage.json", "public-files-ledger.json", "public-check-results.json"}
PUBLIC_NOTES = {
    ".gitignore": "Exclude local Python and pytest runtime caches, retaining historical evidence.",
    "README.md": "Correct recursive counts and directory duplication; separate evidence limits and current indexes.",
    "todo.md": "Replace contradictory June progress with dated current tasks; exact original archived.",
    "CLOSURE_CHECKPOINT.md": "Remove nonexistent resume script and online-completion claims; preserve original checkpoint.",
    "LICENSE": "Complete existing MIT text and fyf copyright retained unchanged; no authorization change.",
    "batch_assignments.json": "Current music-only sorted batches of 50; relative paths and current raw SHA; June list archived.",
    "music_file_index.json": "Current music-only paths/IDs/SHA; remove obsolete D-drive metadata; old list archived.",
    "music-id-migration.json": "Read all 8141 historical aliases; validate targets against four recursive music directories; no fabricated old IDs.",
    "creator-id-migration.json": "Read all 317 historical aliases and validate current target IDs; preserve compatibility.",
    "creator-name-map.json": "Retain alias keys and synchronize canonical display values from current creator documents.",
    "creator-slug-map.json": "Resolve historical targets through migration map and add current document names.",
    "member-name-map.json": "Synchronize all 15 member plus one core IDs and names from current documents.",
    "check_bare_urls.py": "Exact homepage detection in source sections; author/search/video URLs are distinct; no fact validation.",
    "count_sources.ps1": "UTF8, scoped source-link counts, explicit zero bucket, repository-relative default; no evidence-independence claim.",
    "bin/inventory.py": "Read-only content metrics, skip table headers, retain all source links, expose unverified text status and SHA.",
    "bin/clean.py": "Localized headings, preserve tables/sections/values and Markdown hard breaks, no invented missing facts.",
    "bin/correct-refs.py": "Only exact explicit creator aliases/placeholders and allowed singer prefixes; preserve/report different Latin credits and uncertainty prefixes; raw-byte backup.",
    "bin/verify-online.py": "Generate pending jobs from current file content; no network or stale blank fallback; refuse result overwrite.",
    "bin/sync-public-indexes.py": "New deterministic read-only-by-default synchronizer; recursive all-music support and target validation.",
    "qa/tests/__init__.py": "Empty package marker retained.",
    "qa/tests/conftest.py": "Synthetic fixtures replace mutable business-file assumptions; module loader is scoped.",
    "qa/tests/test_clean.py": "Replace five skipped stubs with assertions and preservation/idempotency/hard-break regressions.",
    "qa/tests/test_clean_integration.py": "Review all transformations; preserve prose heading mention and remove unused incorrect fixture.",
    "qa/tests/test_inventory.py": "Replace obsolete skipped dict schema with live temporary-file tests; recursive and pending-job regressions.",
    "qa/tests/test_refs_integration.py": "Explicit creator alias/placeholder boundaries, different Latin credit reporting, unknown/uncertain prefixes and known member type regressions; parser tests retained.",
    "qa/tests/test_schema.py": "Review six schema/missing-value checks using synthetic clean/dirty fixtures, not factual assertions.",
    "qa/README.md": "Explicit catalog of current QA, generated evidence, historical jobs/backups and limitations.",
    "qa/inventory.json": "Rebuild current music path/SHA/field-presence metrics; archived June snapshot retained.",
    "qa/summary.json": "Aggregate only current music local metrics with explicit scope and no fact certification.",
    "qa/current-all-music-index.json": "New recursive four-directory path/ID/SHA index including batch subdirectories.",
    "qa/current-index-metadata.json": "New exact directory counts, scopes and duplicate-copy distinction.",
    ".pipeline/README.md": "Classify old scripts/results as historical, document unsafe old assumptions and batch-number mismatch."
}

def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8-sig"))

def classify(path):
    parts = path.relative_to(ROOT).parts
    name = path.name
    if parts[0] in BUSINESS and path.suffix == ".md":
        return "active_business", ("music" if parts[0] in MUSIC else "entities" if parts[0] in ENTITIES else "albums_creators")
    if parts[0] == ".pipeline":
        return ("active_public" if name == "README.md" else "historical_pipeline"), "public"
    if len(parts) == 1:
        return ("historical_reference" if name in HISTORIC_ROOT else "active_public"), "public"
    if parts[0] == "bin" or parts[:2] == ("qa", "tests"):
        return "active_public", "public"
    if parts[0] == "qa":
        if parts[1] in {"backups", "backups_singerfix"}:
            return "historical_business_backup", "public"
        if parts[1] == "history":
            return "public_prechange_snapshot", "public"
        if parts[1].startswith("verify-batches"):
            return "historical_verification_job_or_test", "public"
        if name in HISTORIC_QA:
            return "historical_reference", "public"
        if parts[1] == "audit-2026-11-29":
            group = "albums_creators" if "albums-creators" in name else "entities" if "entities" in name or "entities-sources" in parts else "music" if "music" in name else "public"
            return "current_audit_evidence", group
        return "active_public", "public"
    if parts[0] == "music_review" and path.suffix == ".json":
        return "historical_music_result", "music"
    return "unclassified", "unassigned"

def main():
    handoffs_path = OUT / "public-review-handoffs.json"
    handoffs = json.loads(handoffs_path.read_text(encoding="utf-8")) if handoffs_path.exists() else {}
    author = {}
    for filename, group in [("music-ledger.json", "music"), ("albums-creators-ledger.json", "albums_creators"), ("entities-ledger.json", "entities")]:
        data = load(filename)
        rows = data["entries"] if "entries" in data else data
        iterable = rows.values() if isinstance(rows, dict) else rows
        for row in iterable:
            name = row.get("path", row.get("file"))
            author[name] = {"group": group, "ledger": filename,
                            "recorded_sha256": row.get("sha256_after", row.get("after_sha256", row.get("sha256"))),
                            "factual_status": row.get("external_review", row.get("external_fact_status", row.get("fact_review"))),
                            "remaining_issues": row.get("unresolved_fields", row.get("unresolved", row.get("remaining_issues", [])))}
    acceptance_album = {row["path"] for row in load("acceptance-albums-creators-results.json").get("coverage", [])}
    all_paths = sorted(p for p in ROOT.rglob("*") if p.is_file())
    excluded = [{"path": p.relative_to(ROOT).as_posix(), "reason": "Git internal metadata, not repository content" if ".git" in p.relative_to(ROOT).parts else "Local generated runtime/cache; not source, business content or audit evidence"}
                for p in all_paths if set(p.relative_to(ROOT).parts) & RUNTIME]
    files = [p for p in all_paths if not (set(p.relative_to(ROOT).parts) & RUNTIME)]
    continuation = {row["path"]: row for row in load("music-continuation-manifest.json")["entries"]} if (OUT / "music-continuation-manifest.json").exists() else {}
    coverage, public, errors, originals = [], [], [], []
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        if path.parent == OUT and path.name in SELF_OUTPUTS:
            continue  # self-referential hashes are deliberately excluded
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        classification, group = classify(path)
        parse_status = "bytes_read"
        try:
            if path.suffix == ".json":
                json.loads(raw.decode("utf-8-sig"))
                parse_status = "json_parsed"
            elif path.suffix == ".py":
                ast.parse(raw.decode("utf-8-sig"), filename=rel)
                parse_status = "python_ast_parsed_not_executed"
            elif path.suffix in {".md", ".txt", ".ps1", ".patch", ".log"} or path.name in {"LICENSE", ".gitignore"}:
                raw.decode("utf-8-sig")
                parse_status = "complete_text_read"
            elif path.suffix == ".gz":
                with gzip.open(path, "rb") as stream:
                    for _ in iter(lambda: stream.read(1024 * 1024), b""):
                        pass
                parse_status = "gzip_integrity_read"
            elif path.suffix == ".zip":
                with zipfile.ZipFile(path) as archive:
                    invalid = archive.testzip()
                    if invalid:
                        raise ValueError(f"Corrupt ZIP member: {invalid}")
                parse_status = "zip_crc_checked"
        except Exception as exc:
            if "syntax-originals" in path.parts:
                parse_status = "deliberately_preserved_invalid_original"
                originals.append(rel)
            else:
                parse_status = "parse_error"
                errors.append({"path": rel, "error": str(exc)})
        row = {"path": rel, "sha256": digest, "bytes": len(raw), "classification": classification,
               "group": group, "complete_bytes_read": True, "local_check": parse_status}
        if classification == "active_business":
            record = author.get(rel)
            row["author_review"] = record or {"status": "missing"}
            row["author_covered"] = record is not None
            if record:
                author_digest = digest if group == "music" else hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
                row["current_author_hash_policy"] = "raw_bytes_sha256" if group == "music" else "UTF8_text_after_universal_newline_read_sha256"
                row["initial_author_ledger_hash_matches_current"] = record["recorded_sha256"] == author_digest
                row["hash_interpretation"] = "Initial snapshot mismatch may be superseded by a continuation layer; inspect the latest handoff, never infer a business regression from it alone."
                overlay = continuation.get(rel)
                expected = overlay["sha256_after_continuation"] if overlay else record["recorded_sha256"]
                row["current_author_sha_source"] = "music-continuation-manifest.json" if overlay else record["ledger"]
                row["current_author_sha256_matches"] = expected == author_digest
                if expected != author_digest:
                    errors.append({"path": rel, "error": "Current authoritative author layer SHA mismatch"})
            row["current_author_handoff"] = handoffs.get(group, {"status": "continuation_or_final_handoff_pending"})
            row["independent_acceptance"] = ({"status": "pass_with_explicit_factual_coverage_limits", "path_covered": rel in acceptance_album,
                                                "report": "acceptance-albums-creators-report.md"}
                                               if group == "albums_creators" else handoffs.get(group, {}).get("independent_acceptance", {"status": "pending_final_independent_review"}))
            if not record:
                errors.append({"path": rel, "error": "No business author coverage entry"})
        elif classification == "active_public":
            note = PUBLIC_NOTES.get(rel)
            row["author_review"] = {"reviewer": "public_files_review", "status": "read_and_reviewed", "method": "Complete local text/data read, scoped semantic review, and script regression where applicable", "review_notes": note}
            if note is None:
                errors.append({"path": rel, "error": "Active public file lacks individual review notes"})
            row["independent_acceptance"] = handoffs.get("public", {}).get("independent_acceptance", {"status": "pending_independent_review"})
        elif classification == "current_audit_evidence":
            row["author_review"] = {"status": "audit_support_not_business_fact_coverage", "owner": group,
                                      "public_review_scope": "format/integrity read only; group scripts and conclusions remain their author's responsibility"}
            row["independent_acceptance"] = {"status": "consult_group_final_report"}
        else:
            row["author_review"] = {"status": "historical_classification_only_no_current_fact_endorsement"}
            row["independent_acceptance"] = {"status": "not_current_acceptance_evidence"}
        if classification == "unclassified":
            errors.append({"path": rel, "error": "Unclassified repository file"})
        coverage.append(row)
        if group == "public":
            public.append(row)
    for name in sorted(SELF_OUTPUTS):
        row = {"path": (OUT / name).relative_to(ROOT).as_posix(), "sha256": None,
               "sha_policy": "Self-referential output SHA intentionally omitted; JSON read back after this run writes it",
               "classification": "current_audit_evidence", "group": "public", "complete_bytes_read": True,
               "local_check": "generated_and_json_read_back", "author_review": {"status": "generated_current_coverage_output"},
               "independent_acceptance": handoffs.get("public", {}).get("independent_acceptance", {"status": "pending_independent_review"})}
        coverage.append(row)
        public.append(row)
    counts = dict(collections.Counter(row["classification"] for row in coverage))
    business = [row for row in coverage if row["classification"] == "active_business"]
    result = {"as_of": "2026-11-29", "scope": "Every file path classified; runtime/Git internals excluded from content read; self-output hashes omitted to avoid recursion",
              "meaning": "Local coverage/integrity and declared author/independent-review status; no public-agent external factual verification",
              "files_read": len(coverage), "classification_counts": counts, "business_documents": len(business),
              "total_filesystem_paths": len(coverage) + len(excluded), "excluded_paths_count": len(excluded),
              "exclusions": excluded,
              "active_public_files_individually_reviewed": sum(row["classification"] == "active_public" for row in coverage),
              "business_author_covered": sum(row["author_covered"] for row in business),
              "historical_business_backup_markdown": sum(row["path"].startswith(("qa/backups/", "qa/backups_singerfix/")) and row["path"].endswith(".md") for row in coverage),
              "errors": errors, "preserved_invalid_originals": originals, "open_scope": handoffs,
              "external_fact_verification_performed_by_public_agent": False}
    for name, data in [("public-repository-coverage.json", {**result, "entries": coverage}),
                       ("public-files-ledger.json", {"as_of": "2026-11-29", "entries": public}),
                       ("public-check-results.json", result)]:
        (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name in SELF_OUTPUTS:
        json.loads((OUT / name).read_text(encoding="utf-8"))
    compact = {key: value for key, value in result.items() if key not in {"open_scope", "exclusions", "errors"}}
    compact["error_count"] = len(errors)
    compact["first_errors"] = errors[:10]
    print(json.dumps(compact, ensure_ascii=False, indent=2))
    raise SystemExit(bool(errors))

if __name__ == "__main__":
    main()
