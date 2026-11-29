#!/usr/bin/env python3
"""Targeted final signature over an explicitly notified public author freeze.
Reuses completed independent tests/integrity work; does not repeat business facts.
"""
from pathlib import Path
import argparse, collections, datetime, hashlib, json, re
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("--manifest-sha",required=True);parser.add_argument("--revision",type=int,required=True);parser.add_argument("--fixed-count",type=int,required=True)
args=parser.parse_args();errors=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(n):return json.loads((OUT/n).read_text(encoding="utf-8-sig"))
def require(ok,label,detail=None):
    if not ok:errors.append({"check":label,"detail":detail})
manifest_raw=(OUT/"public-freeze-manifest.json").read_bytes();manifest=json.loads(manifest_raw.decode("utf-8-sig"))
require(sha(manifest_raw)==args.manifest_sha,"notified_manifest_sha")
require(manifest.get("revision")==args.revision,"notified_revision")
fixed=[]
for row in manifest["files"]:
    p=ROOT/row["path"];actual=sha(p.read_bytes()) if p.is_file() else None
    fixed.append({"path":row["path"],"expected_sha256":row["sha256"],"actual_sha256":actual,"matches":actual==row["sha256"]})
require(len(fixed)==args.fixed_count and len({e["path"] for e in fixed})==args.fixed_count,"notified_fixed_count")
require(all(e["matches"] for e in fixed),"all_fixed_delivery_hashes",[e["path"] for e in fixed if not e["matches"]])
progress=read("acceptance-public-final-progress.json")
initial=read("acceptance-public-local-initial-results.json")
snapshot=read("acceptance-public-local-initial-coverage.json")
require(sha((OUT/"acceptance-public-local-initial-results.json").read_bytes())==progress["completed_local_check_results_sha256"],"completed_result_preserved")
require(sha((OUT/"acceptance-public-local-initial-coverage.json").read_bytes())==progress["completed_snapshot_coverage_sha256"],"completed_coverage_preserved")
require(collections.Counter(e["check"] for e in initial["errors"])=={"historic_only_two_quote_escapes":2,"fixed_public45_paths":1},"no_hidden_initial_failures",initial["errors"])
snapshot_rows={e["path"]:e for e in snapshot["entries"]}
active_rows=[e for e in read("public-files-ledger.json")["entries"] if e["classification"]=="active_public"]
active={e["path"] for e in active_rows}
require(len(active)==32 and active<=set(e["path"] for e in fixed),"active32_frozen")
code_test_hashes=[]
for path in sorted(active):
    if path.endswith((".py",".ps1")):
        current=sha((ROOT/path).read_bytes());old=snapshot_rows[path]["sha256"]
        require(current==old,"tested_code_unchanged",path);code_test_hashes.append({"path":path,"sha256":current,"unchanged_since_completed_tests":current==old})
require(sha((ROOT/"bin/correct-refs.py").read_bytes())=="f37011ba143175d40732473fe6febba85616ed3cfee7bb96984dd13c1e67aee4","repaired_code_test_identity")
for name,expected in {"acceptance-public-regression-probes.py":"14c8464a46ed29570e6070a318e92629dae16f8d2b5e753822c862f4c077437a","acceptance-public-stage1-check-results.json":"82d750e1c06dc7da9b9ec2427670d67b93816c793f7dd2ea01da35c5bcabb3f9","acceptance-public-stage1-report.md":"6ecccbcb453cc1e03ccd6352aea4b7b7264c10d7481ad1ee20571215ddd92026"}.items():
    require(sha((OUT/name).read_bytes())==expected,"stage1_history_preserved",name)
syntax=[]
for record in read("public-history-syntax-fixes.json"):
    before=(ROOT/record["original"]).read_bytes();after=(ROOT/record["path"]).read_bytes();i=j=0;insertions=[]
    while i<len(before) and j<len(after):
        if before[i]==after[j]:i+=1;j+=1
        elif after[j:j+2]==b'\\"' and before[i:i+1]==b'"':insertions.append({"old_byte":i,"new_byte":j});j+=1
        else:break
    exact=i==len(before) and j==len(after) and len(insertions)==2
    require(exact,"P3_only_two_quote_escapes_raw_bytes",{"path":record["path"],"offsets":[i,j],"insertions":insertions})
    require(sha(before)==record["before_sha256"] and sha(after)==record["after_sha256"],"P3_history_hashes",record["path"])
    require(b"\r\r\n" not in after and after.count(b"\r\n")==before.count(b"\r\n"),"P3_original_CRLF_preserved",record["path"])
    json.loads(after.decode("utf-8-sig"))
    syntax.append({"path":record["path"],"before_bytes":len(before),"after_bytes":len(after),"before_sha256":sha(before),"after_sha256":sha(after),"only_two_backslashes_added":exact,"insertions":insertions,"CRLF_preserved":True})
sync=read("public-final-sync-results.json")
for name,expected in sync["upstream_sha256"].items():require(sha((OUT/name).read_bytes())==expected,"upstream_pin",name)
music=read("acceptance-music-final-independent-results.json");finding=read("acceptance-music-final-findings.json")
entity=read("acceptance-entities-final-independent-results.json");flags=read("acceptance-music-final-legacy-flag-adjudication.json")
pin="d68ba26bf3e9ccaafed4b19c4cd38fcd93cab7b96642d9801f1b9193d2ce7223"
require(sha((OUT/"music-continuation-manifest.json").read_bytes())==manifest["music_manifest_sha256"]==music["continuation_manifest_sha256"]==pin,"same_final_music_manifest")
require(len(read("music-continuation-manifest.json")["entries"])==81,"music81_overlay")
require(len(music["coverage"])==12058 and music["unique_entities"]==8147 and music["final_raw_hash_recheck_files"]==12058 and not music["errors"],"music_final_scope")
require(finding["open_confirmed_P1_P2"]==0 and finding["final_verdict"]=="conditional_pass_with_explicit_factual_coverage_limits","music_conditional_status")
require(flags["machine_flags_retained"]==21 and flags["files"]==3 and flags["open_actionable_defects"]==0 and len(flags["entries"])==21,"retained_flags_independent_adjudication")
require(entity["full_documents_read"]==184 and entity["changed_documents_independently_compared"]==75 and entity["files_with_remaining_issues"]==154 and entity["remaining_issue_entries"]==191 and not entity["errors"],"entity_scope_and_unresolved")
issues=read("public-open-issues.json")
require(issues["music"]["selected_conflict_entity_count"]==101 and issues["music"]["remaining_full_identity_or_all_field_scope_documents_reported_by_author"]==10079,"music_unresolved")
require(len(issues["albums_creators"]["unconfirmed_identities"])==239 and len(issues["albums_creators"]["single_database_creator_candidates"])==32 and len(issues["albums_creators"]["source_version_conflicts"])==31,"album_creator_unresolved")
require(len(issues["entities"]["file_scopes"])==154 and issues["entities"]["remaining_issue_records"]==191,"entity_unresolved")
handoffs=read("public-review-handoffs.json")
require(handoffs["music"]["independent_acceptance"]["report"]=="acceptance-music-final-report.md" and handoffs["entities"]["independent_acceptance"]["report"]=="acceptance-entities-final-independent-report.md","formal_final_reports_linked")
report=(OUT/"final-audit-report.md").read_text(encoding="utf-8")
for value in ["12058","81份","有条件通过","P1/P2为0","101","10079","184份","75份","191","21条","acceptance-music-final-report.md","acceptance-entities-final-independent-report.md"]:
    require(value in report,"final_report_required_scope",value)
require("当前不是全库事实核实完成声明" in report and "不能写成所有旧扫描0旗标" in report,"final_report_no_overclaim")
for name in ["README.md","todo.md","CLOSURE_CHECKPOINT.md"]:
    text=(ROOT/name).read_text(encoding="utf-8")
    require("有条件通过" in text and "191" in text and "10079" in text,"current_entry_scope",name)
for path in active:
    if path.endswith(".json") and path not in {"creator-id-migration.json","music-id-migration.json"}:
        require(sha((ROOT/path).read_bytes())==snapshot_rows[path]["sha256"],"validated_navigation_data_unchanged",path)
# Final inventory is paths/classification only. Full byte/parse evidence remains the explicit earlier read snapshot.
MUSIC={"music","music_non_luotianyi","music_review","suspicious_music"};ENT={"core","members","timeline","events","performances","relationships","lore","fandom","fanworks","media","merchandise"};BUS=MUSIC|ENT|{"albums","creators"};RUNTIME={".git",".omo","__pycache__",".pytest_cache"}
def classify(path):
    parts=Path(path).parts
    if parts[0] in BUS and path.endswith(".md"):return "active_business"
    if path in active:return "active_public"
    if parts[0]==".pipeline":return "historical_pipeline"
    if parts[0]=="music_review" and path.endswith(".json"):return "historical_music_result"
    if parts[:2] in {("qa","backups"),("qa","backups_singerfix")}:return "historical_business_backup"
    if parts[:2]==("qa","history"):return "public_prechange_snapshot"
    if len(parts)>1 and parts[0]=="qa" and parts[1].startswith("verify-batches"):return "historical_verification_job_or_test"
    if parts[:2]==("qa","audit-2026-11-29"):return "current_audit_evidence"
    if path in {"prompt.txt","creator-bio-batch.json","verification_report_50files.json","verify_batch091.ps1","0","null","qa/final-report.md","qa/known_issues.json","qa/critical-files.txt"}:return "historical_reference"
    return "unclassified"
path_rows=[];exclusions=[]
for p in sorted(p for p in ROOT.rglob("*") if p.is_file()):
    rel=p.relative_to(ROOT).as_posix()
    if set(p.relative_to(ROOT).parts)&RUNTIME:exclusions.append(rel)
    else:path_rows.append({"path":rel,"classification":classify(rel)})
classes=dict(collections.Counter(e["classification"] for e in path_rows))
require("unclassified" not in classes and classes["active_business"]==12883 and classes["active_public"]==32 and classes["historical_business_backup"]==1103,"final_path_classification")
author_coverage=read("public-repository-coverage.json");author_paths={e["path"] for e in author_coverage["entries"]};current_paths={e["path"] for e in path_rows}
require(author_paths<=current_paths,"author_no_missing_paths")
require(all(p.startswith("qa/audit-2026-11-29/") for p in current_paths-author_paths),"new_outputs_only_QA")
require(not author_coverage["errors"],"author_coverage_no_errors")
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()
manual_notes={
".gitignore":"Read exclusions; runtime caches excluded without hiding audit evidence.",
".pipeline/README.md":"Read historical warnings and root/old batch distinction; historical scripts not executed.",
"README.md":"Read complete scope/format/tool/permission entry and final grouped statuses; limits consistent with formal reports.",
"todo.md":"Read dated current progress, final bounded group statuses and unresolved queue; old original archived.",
"CLOSURE_CHECKPOINT.md":"Read current commands/status/history; nonexistent runner removed and task generation correctly described.",
"LICENSE":"Read complete MIT text; actual raw bytes identical to HEAD.",
"batch_assignments.json":"Independently rebuilt current music paths/IDs/raw hashes and exact 87 batches of50, final26.",
"music_file_index.json":"Independently compared all4326 entries including order/filename/path/stable ID/current raw SHA.",
"music-id-migration.json":"All8141 legacy mappings unchanged versus HEAD and every current target exists in four recursive directories.",
"creator-id-migration.json":"All317 legacy mappings unchanged versus HEAD; all targets exist.",
"creator-name-map.json":"All344 canonical names match current records;317 historical aliases and old keys preserved;661 keys.",
"creator-slug-map.json":"All350 targets exist, prior alias targets follow explicit migration;344 canonical names have no collisions.",
"member-name-map.json":"Exact equality with15 member plus1 core records and correct ID types/names.",
"bin/clean.py":"Complete code read; localized section/table behavior and hard-break preservation covered by actual regressions.",
"bin/correct-refs.py":"Complete original and repair review; both independent preservation probes now pass and anomalies retain conflicting credits.",
"bin/inventory.py":"Complete code read;4326 path/hash/field-presence/status checks and fixture source boundaries; no factual certification.",
"bin/sync-public-indexes.py":"Complete code read; default read-only behavior; independent maps/counts/indexes and actual no-difference run.",
"bin/verify-online.py":"Complete code read; independently generated4326 current-SHA pending jobs in128 batches; existing jobs/results refused.",
"check_bare_urls.py":"Complete code read and independent homepage/author/video distinction fixture.",
"count_sources.ps1":"Complete code read; actual zero/no-heading/one/two-link section fixtures; syntax parsed as explicit UTF8.",
"qa/README.md":"Read current evidence versus historical artifacts, backups, unsafe scripts and fact limits.",
"qa/inventory.json":"Independently checked4326 current path/raw SHA/stable slug/recorded presence and explicit unverified status.",
"qa/summary.json":"Checked aggregation from4326 current inventory records and explicit local-metric-only scope.",
"qa/current-all-music-index.json":"Independent exact path/title/ID/raw SHA comparison for all12058 recursive paths including nested batches.",
"qa/current-index-metadata.json":"Independent17-directory counts,12883 business paths/8972 IDs,12058 music paths/8147 IDs and3911 copies.",
"qa/tests/__init__.py":"Read empty package marker, retained.",
"qa/tests/conftest.py":"Read synthetic fixtures/module loader; no mutable historical-business assertions.",
"qa/tests/test_clean.py":"Read six local-preservation regressions; actual complete suite passed.",
"qa/tests/test_clean_integration.py":"Read all integration cases; heading mention/prose and existing values retained.",
"qa/tests/test_inventory.py":"Read parser/current-blank/pending/refuse-overwrite/recursive-index regressions; actual suite passed.",
"qa/tests/test_refs_integration.py":"Read original and three added preservation regressions; original independent probes independently rerun.",
"qa/tests/test_schema.py":"Read six synthetic structural tests; unchanged business facts not certified."
}
require(set(manual_notes)==active,"independent32_review_notes")
verdict="PASS_WITH_EXPLICIT_FACTUAL_COVERAGE_LIMITS" if not errors else "FAIL_PENDING_REPAIR"
result={"as_of":now,"reviewer":"public_independent_acceptance","verdict":verdict,"scope":"Public32 semantics and tools, frozen delivery, navigation/classification/history preservation, and final report aggregation boundaries; no renewed full business factual external review.","public_author_revision":args.revision,"public_freeze_manifest_sha256":sha(manifest_raw),"fixed_delivery_paths":len(fixed),"open_confirmed_public_P1_P2":0 if not errors else None,"open_public_preservation_findings":0 if not errors else None,"errors":errors,"completed_independent_reruns":progress["completed_independent_reruns"],"tested_code_unchanged":code_test_hashes,"findings":[{"id":"P2-PUBLIC-001","status":"independently_closed","evidence":"Original unchanged independent probe + full36 suite + repaired code semantic review."},{"id":"P2-PUBLIC-002","status":"independently_closed","evidence":"Original unchanged independent probe + full36 suite + repaired prefix allowlist review."},{"id":"P3-PUBLIC-003","status":"independently_closed" if all(x["only_two_backslashes_added"] for x in syntax) else "open","evidence":syntax}],"initial_checker_version_note":"An earlier fixed45-count assertion observed legitimate revision4's46 paths. It is superseded by this exact notified revision/count/hash check, with original failed output preserved.","reused_integrity_snapshot":{"results":"acceptance-public-local-initial-results.json","coverage":"acceptance-public-local-initial-coverage.json","as_of":initial["as_of"],"paths":snapshot["files_read"],"classes":snapshot["classification_counts"],"meaning":"Full independent bytes/parse/classification run; its two true history CRLF failures are closed by exact targeted recheck above."},"final_path_snapshot":{"content_paths":len(path_rows),"excluded":len(exclusions),"classes":classes,"snapshot_note":"Paths counted before writing final signature results/coverage/report. QA may subsequently grow; business/active-public counts remain fixed."},"upstream":{"music":"conditional pass within explicit factual coverage;81 changed paths;0 open confirmed P1/P2;d68 manifest","entities":"184 records/75 changed;bounded PASS;154 records191 remaining issues","albums_creators":"641 bounded PASS;239 identities/32 candidates/31 version conflicts retained"},"legacy_flags":{"files":3,"machine_flags_retained":21,"independent_adjudications":21,"open_actionable_defects":0},"remaining_business_scope":{"music_vocalist_conflict_entities":101,"music_original_documents_without_full_identity_version_roster_verification":10079,"unconfirmed_album_creator_identities":239,"single_database_creator_candidates":32,"album_source_version_conflicts":31,"entity_issue_files":154,"entity_issue_records":191},"no_business_files_edited":True,"no_commit":True,"external_business_facts_newly_verified_by_this_public_acceptor":False}
coverage={"as_of":now,"verdict":verdict,"public_author_revision":args.revision,"public_freeze_manifest_sha256":sha(manifest_raw),"fixed_delivery":fixed,"active_public_independent_semantic_review":[{"path":p,"current_sha256":sha((ROOT/p).read_bytes()),"review_notes":manual_notes[p],"status":"reviewed"} for p in sorted(active)],"whole_repository_byte_read_snapshot":{"path":"acceptance-public-local-initial-coverage.json","sha256":progress["completed_snapshot_coverage_sha256"],"as_of":initial["as_of"],"paths":snapshot["files_read"],"classes":snapshot["classification_counts"]},"final_path_inventory_before_signing_outputs":path_rows,"exclusions":exclusions,"new_current_QA_since_author_snapshot":sorted(current_paths-author_paths)}
(OUT/"acceptance-public-final-results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(OUT/"acceptance-public-final-coverage.json").write_text(json.dumps(coverage,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
for n in ["acceptance-public-final-results.json","acceptance-public-final-coverage.json"]:json.loads((OUT/n).read_text(encoding="utf-8"))
print(json.dumps({k:result[k] for k in ["as_of","verdict","public_author_revision","public_freeze_manifest_sha256","fixed_delivery_paths","errors","final_path_snapshot","legacy_flags"]},ensure_ascii=False,indent=2))
raise SystemExit(bool(errors))
