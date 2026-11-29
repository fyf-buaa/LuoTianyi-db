#!/usr/bin/env python3
"""Independent public navigation, preservation, classification and tool checks.
Reads business documents for local IDs/fields/hashes only; does no factual web review.
Writes only acceptance-public-final-local-* outputs.
"""
from pathlib import Path
import ast, collections, datetime, gzip, hashlib, importlib.util, io, json, re, subprocess, sys, tempfile, zipfile, contextlib

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
MUSIC = ("music","music_non_luotianyi","music_review","suspicious_music")
ENTITIES = ("core","members","timeline","events","performances","relationships","lore","fandom","fanworks","media","merchandise")
BUSINESS = MUSIC + ("albums","creators") + ENTITIES
ACTIVE = set(""".gitignore
.pipeline/README.md
README.md
todo.md
CLOSURE_CHECKPOINT.md
LICENSE
batch_assignments.json
music_file_index.json
music-id-migration.json
creator-id-migration.json
creator-name-map.json
creator-slug-map.json
member-name-map.json
bin/clean.py
bin/correct-refs.py
bin/inventory.py
bin/sync-public-indexes.py
bin/verify-online.py
check_bare_urls.py
count_sources.ps1
qa/README.md
qa/inventory.json
qa/summary.json
qa/current-all-music-index.json
qa/current-index-metadata.json
qa/tests/__init__.py
qa/tests/conftest.py
qa/tests/test_clean.py
qa/tests/test_clean_integration.py
qa/tests/test_inventory.py
qa/tests/test_refs_integration.py
qa/tests/test_schema.py""".splitlines())
RUNTIME={".git",".omo","__pycache__",".pytest_cache"}
errors=[]; checks=[]

def digest(b): return hashlib.sha256(b).hexdigest()
def load(n): return json.loads((ROOT/n).read_text(encoding="utf-8-sig"))
def require(test, label, detail=None):
    if not test: errors.append({"check":label,"detail":detail})
def git(*args):
    return subprocess.run(["git",*args],cwd=ROOT,capture_output=True,check=True).stdout
def normalized(b): return b.replace(b"\r\n",b"\n").replace(b"\r",b"\n")
def records(group):
    rows=[]
    for p in sorted((ROOT/group).rglob("*.md")):
        raw=p.read_bytes();text=raw.decode("utf-8-sig");lines=text.splitlines()
        fields={};active=False
        for line in lines:
            s=line.strip()
            if s=="### 基本信息": active=True;continue
            if active and re.match(r"^#{1,3}\s",s): break
            if active and s.startswith("|") and s.endswith("|"):
                bits=[x.strip() for x in re.split(r"(?<!\\)\|",s)]
                if len(bits)>=4 and bits[1]!="字段" and not re.fullmatch(r":?-+:?",bits[1]):
                    fields[bits[1]]=bits[2]
        rows.append({"path":p.relative_to(ROOT).as_posix(),"id":lines[0].removeprefix("# ").strip(),"sha256":digest(raw),
                     "title":next((x[3:].strip() for x in lines if x.startswith("## ")),""),"fields":fields,"text":text})
    return rows

groups={g:records(g) for g in BUSINESS}
allmusic=[r for g in MUSIC for r in groups[g]]
allbusiness=[r for rows in groups.values() for r in rows]
counts={g:len(rows) for g,rows in groups.items()}
require(len(allmusic)==12058,"music_recursive_count",len(allmusic))
require(len({r["id"] for r in allmusic})==8147,"music_entity_count")
require(len(allbusiness)==12883,"business_count",len(allbusiness))
require(len({r["id"] for r in allbusiness})==8972,"business_entity_count")
require(len(groups["music"])==4326,"root_music_count")
music_by_path={r["path"]:r for r in groups["music"]}
expected_index=[{"Index":i,"File":{"value":Path(r["path"]).name},"Path":r["path"],"ID":r["id"],"SHA256":r["sha256"]}
                for i,r in enumerate(groups["music"],1)]
require(load("music_file_index.json")==expected_index,"root_music_index_exact")
batch=load("batch_assignments.json")
expected_batch={}
for i in range(0,len(groups["music"]),50):
    expected_batch[f"Batch_{i//50+1:03d}"]=[{"value":Path(r["path"]).name,"path":r["path"],"id":r["id"],"sha256":r["sha256"]}
                                         for r in groups["music"][i:i+50]]
require(batch==expected_batch,"root_batches_exact")
require(len(batch)==87,"root_batch_count")
expected_all=[{k:r[k] for k in ("path","id","title","sha256")} for r in allmusic]
require(load("qa/current-all-music-index.json")==expected_all,"recursive_music_index_exact")
meta=load("qa/current-index-metadata.json")
require(meta["directory_counts"]==counts,"metadata_directory_counts",counts)
require(meta["music_documents"]==12058 and meta["unique_music_entity_ids"]==8147 and meta["business_documents"]==12883,
        "metadata_totals")
require(meta["external_fact_verification"] is False,"metadata_fact_boundary")

creator_by_id={r["id"]:r for r in groups["creators"]}
music_ids={r["id"] for r in allmusic}
cm=load("creator-id-migration.json");mm=load("music-id-migration.json")
names=load("creator-name-map.json");slugs=load("creator-slug-map.json");members=load("member-name-map.json")
require(cm==json.loads(git("show","HEAD:creator-id-migration.json").decode("utf-8-sig")),"creator_legacy_migration_unchanged")
require(mm==json.loads(git("show","HEAD:music-id-migration.json").decode("utf-8-sig")),"music_legacy_migration_unchanged")
require(set(cm.values())<=set(creator_by_id),"creator_migration_targets")
require(set(mm.values())<=music_ids,"music_migration_targets")
require(set(slugs.values())<=set(creator_by_id),"creator_slug_targets")
canonical_names=collections.defaultdict(list)
for ident,r in creator_by_id.items():
    name=r["fields"].get("昵称") or r["title"]
    canonical_names[name].append(ident)
    require(names.get(ident.split(":",1)[1])==name,"creator_canonical_name",ident)
    require(slugs.get(name)==ident,"creator_canonical_slug",{"id":ident,"name":name,"target":slugs.get(name)})
for old,new in cm.items():
    require(names.get(old.split(":",1)[1])==names.get(new.split(":",1)[1]),"creator_alias_display",old)
oldnames=json.loads(git("show","HEAD:creator-name-map.json").decode("utf-8-sig"))
oldslugs=json.loads(git("show","HEAD:creator-slug-map.json").decode("utf-8-sig"))
require(set(oldnames)<=set(names),"legacy_creator_name_keys_preserved")
for key,value in oldslugs.items():
    require(slugs.get(key)==cm.get(value,value),"legacy_creator_slug_preserved",key)
expected_members={r["id"]:r["fields"].get("中文名",r["title"].split(" (")[0]) for r in groups["core"]+groups["members"]}
require(members==expected_members and len(members)==16,"member_map_exact")
checks.append({"name":"independent_navigation_and_mapping","counts":counts,"music_entity_ids":len(music_ids),
               "business_entities":8972,"root_batches":len(batch),"creator_migrations":len(cm),"music_migrations":len(mm),
               "creator_name_keys":len(names),"creator_slug_keys":len(slugs),"member_ids":len(members),
               "duplicate_creator_names":{k:v for k,v in canonical_names.items() if len(v)>1}})

inventory=load("qa/inventory.json")
require(len(inventory)==4326,"inventory_count")
inv_by_path={x["file"].replace("\\","/"):x for x in inventory}
require(set(inv_by_path)==set(music_by_path) and len(inv_by_path)==len(inventory),"inventory_paths_exact")
fields_for_flags={"has_title":"曲名","has_singer":"演唱","has_date":"发行日期","has_platform":"首发平台","has_engine":"引擎","has_style":"风格","has_tags":"标签","has_plays":"播放量"}
for path,r in music_by_path.items():
    e=inv_by_path[path];f=r["fields"]
    require(e["sha256"]==r["sha256"] and e["slug"]==r["id"].split(":",1)[1],"inventory_hash_identity",path)
    for flag,field in fields_for_flags.items(): require(e[flag]==bool(f.get(field)),"inventory_field_presence",{"path":path,"field":field})
    require(e["has_creator_slug"]==bool(f.get("P主","").startswith("creator:")),"inventory_creator_presence",path)
    require(e["has_videoid"]==bool(re.fullmatch(r"(?:BV[A-Za-z0-9]{10}|av\d+)",f.get("视频ID",""))),"inventory_video_presence",path)
    require(e["has_wrong_heading"]==bool(re.search(r"(?m)^### 描述[ \t]*$",r["text"])),"inventory_heading",path)
    require(set(e["field_status"])==set(f),"inventory_field_status_keys",path)
    for field,value in f.items():
        status="missing" if not value else "explicitly_unverified" if re.search("待核|未核|冲突|待补|未知|无法确认|原收录",value) else "recorded_not_fact_verified"
        require(e["field_status"][field]==status,"inventory_fact_boundary",{"path":path,"field":field})
summary=load("qa/summary.json")
for flag in ["has_title","has_creator_slug","has_singer","has_date","has_platform","has_engine","has_style","has_tags","has_videoid","has_plays"]:
    present=sum(bool(e[flag]) for e in inventory)
    require(summary["field_counts"][flag]=={"present":present,"missing":len(inventory)-present},"summary_field_count",flag)
for key in ["has_placeholder","has_bare_bilibili_url","has_wrong_heading"]:
    require(summary[key]==sum(bool(e[key]) for e in inventory),"summary_count",key)
require(summary["total_files"]==4326 and "not factual verification" in summary["scope"],"summary_scope")
checks.append({"name":"independent_inventory_local_fields","paths":len(inventory),"statement":"Presence/unverified status only; no field promoted to externally verified."})

historical=[]
for e in load("qa/audit-2026-11-29/public-history-syntax-fixes.json"):
    old=(ROOT/e["original"]).read_bytes();new=(ROOT/e["path"]).read_bytes()
    require(digest(old)==e["before_sha256"] and digest(new)==e["after_sha256"],"historic_syntax_pin",e["path"])
    oldtext=old;newtext=new;i=j=0;inserts=[]
    while i<len(oldtext) and j<len(newtext):
        if oldtext[i]==newtext[j]:i+=1;j+=1
        elif newtext[j:j+2]==b'\\"' and oldtext[i:i+1]==b'"':inserts.append({"old_offset":i,"new_offset":j});j+=1
        else:break
    require(i==len(oldtext) and j==len(newtext) and len(inserts)==2,"historic_only_two_quote_escapes",{"path":e["path"],"offsets":[i,j],"inserts":inserts})
    json.loads(new.decode("utf-8-sig"))
    historical.append({"path":e["path"],"original_sha256":digest(old),"current_sha256":digest(new),"normalized_text_only_inserted_backslashes":inserts,"raw_line_endings_preserved":old.count(b"\r\n")==new.count(b"\r\n") and b"\r\r\n" not in new})
license_bytes=(ROOT/"LICENSE").read_bytes()
require(license_bytes==git("show","HEAD:LICENSE"),"license_raw_preserved")
backups=[p for dirname in ["qa/backups","qa/backups_singerfix"] for p in (ROOT/dirname).rglob("*.md")]
tracked=git("ls-tree","-rz","--name-only","HEAD","--","qa/backups","qa/backups_singerfix").decode("utf-8").rstrip("\0").split("\0")
actual_backup_paths={p.relative_to(ROOT).as_posix() for p in backups}
require(len(backups)==1103 and set(tracked)==actual_backup_paths,"historical_backup_paths")
require(not git("diff","HEAD","--name-only","--","qa/backups","qa/backups_singerfix"),"historical_backup_git_preserved")
checks.append({"name":"historical_and_license_preservation","license_raw_identical_to_HEAD":license_bytes==git("show","HEAD:LICENSE"),"backup_paths":len(backups),"backup_git_diff_empty":True,"syntax_repairs":historical})

def module(n):
    p=ROOT/n;s=importlib.util.spec_from_file_location("independent_"+p.stem.replace("-","_"),p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
with tempfile.TemporaryDirectory(prefix="luotianyi-independent-public-") as tmp:
    t=Path(tmp);source=t/"sources";source.mkdir()
    (source/"none.md").write_text("# no source\n",encoding="utf-8")
    (source/"zero.md").write_text("### 来源\nNo links\n",encoding="utf-8")
    (source/"one.md").write_text("### 来源\n[a](https://example.test/one)\n### 后文\n[b](https://outside.test)\n",encoding="utf-8")
    (source/"two.md").write_text("### 来源\n[a](https://example.test/a(b)) [b](https://example.test/b)\n",encoding="utf-8")
    counter=subprocess.run(["powershell","-NoProfile","-NonInteractive","-File",str(ROOT/"count_sources.ps1"),"-MusicDir",str(source),"-AsJson"],capture_output=True,text=True,encoding="utf-8")
    counted=json.loads(counter.stdout.lstrip("\ufeff")) if counter.returncode==0 else {}
    require(counter.returncode==0 and counted.get("counts")=={"no source section":1,"0 source links":1,"1 source link":1,"2 source links":1},"source_counter_independent_fixtures",counted)
    bare=module("check_bare_urls.py")
    require(bare.is_bare_bilibili("https://bilibili.com/?x=1") and not bare.is_bare_bilibili("https://space.bilibili.com/123") and not bare.is_bare_bilibili("https://www.bilibili.com/video/BV1234567890"),"bare_homepage_distinction")
    gen=module("bin/verify-online.py");jobdir=t/"jobs";stream=io.StringIO()
    with contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):gen.mode_batch(str(ROOT/"music"),str(jobdir),None,None)
    manifests=[json.loads(p.read_text(encoding="utf-8")) for p in sorted(jobdir.glob("batch-*.json")) if not p.name.endswith("_results.json")]
    jobs=[j for m in manifests for j in m["jobs"]]
    require(len(jobs)==4326 and {j["file"] for j in jobs}==set(music_by_path),"pending_job_complete_paths")
    for j in jobs:require(j["verification_status"]=="pending_not_executed" and j["source_sha256"]==music_by_path[j["file"]]["sha256"],"pending_job_current_sha",j["file"])
    before={p.name:digest(p.read_bytes()) for p in jobdir.glob("*.json")}
    try:
        with contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):gen.mode_batch(str(ROOT/"music"),str(jobdir),None,None)
        overwrite_refused=False
    except SystemExit as e: overwrite_refused=e.code==1
    require(overwrite_refused and before=={p.name:digest(p.read_bytes()) for p in jobdir.glob("*.json")},"existing_job_result_refused")
    checks.append({"name":"independent_public_tool_smokes","source_counter":counted,"pending_job_count":len(jobs),"pending_batches":len(manifests),"all_source_hashes_current":True,"overwrite_refused":overwrite_refused,"network_performed":False,"temporary_outputs_removed":True})

def classify(rel):
    parts=Path(rel).parts
    if parts[0] in BUSINESS and rel.endswith(".md"):return "active_business"
    if rel in ACTIVE:return "active_public"
    if parts[0]==".pipeline":return "historical_pipeline"
    if parts[0]=="music_review" and rel.endswith(".json"):return "historical_music_result"
    if parts[:2] in {("qa","backups"),("qa","backups_singerfix")}:return "historical_business_backup"
    if parts[:2]==("qa","history"):return "public_prechange_snapshot"
    if len(parts)>1 and parts[0]=="qa" and parts[1].startswith("verify-batches"):return "historical_verification_job_or_test"
    if parts[:2]==("qa","audit-2026-11-29"):return "current_audit_evidence"
    if rel in {"prompt.txt","creator-bio-batch.json","verification_report_50files.json","verify_batch091.ps1","0","null","qa/final-report.md","qa/known_issues.json","qa/critical-files.txt"}:return "historical_reference"
    return "unclassified"
snapshot_paths=sorted(p for p in ROOT.rglob("*") if p.is_file())
entries=[];excluded=[];integrity=collections.Counter()
for p in snapshot_paths:
    rel=p.relative_to(ROOT).as_posix()
    if set(p.relative_to(ROOT).parts)&RUNTIME:
        excluded.append({"path":rel,"reason":"Git internals" if ".git" in p.relative_to(ROOT).parts else "runtime/cache"});continue
    raw=p.read_bytes();kind=classify(rel);check="bytes_read"
    require(kind!="unclassified","repository_classification",rel)
    try:
        if p.suffix==".json":json.loads(raw.decode("utf-8-sig"));check="json_parsed"
        elif p.suffix==".py":ast.parse(raw.decode("utf-8-sig"),filename=rel);check="python_ast"
        elif p.suffix==".gz":
            with gzip.open(p,"rb") as fh:
                while fh.read(1024*1024):pass
            check="gzip_integrity"
        elif p.suffix==".zip":
            with zipfile.ZipFile(p) as z:require(z.testzip() is None,"zip_crc",rel)
            check="zip_crc"
        elif p.suffix in {".md",".txt",".ps1",".log",".patch"} or p.name in {"LICENSE",".gitignore"}:
            raw.decode("utf-8-sig");check="utf8_text"
    except Exception as e:
        if "syntax-originals" in p.parts:check="intentionally_preserved_invalid_json"
        else:errors.append({"check":"integrity","path":rel,"detail":str(e)})
    integrity[check]+=1
    entries.append({"path":rel,"sha256":digest(raw),"bytes":len(raw),"classification":kind,"local_integrity":check})
classcounts=dict(collections.Counter(e["classification"] for e in entries))
require(classcounts.get("active_public")==32,"independent_active_public_count")
require(classcounts.get("active_business")==12883,"independent_active_business_count")
require(classcounts.get("historical_business_backup")==1103,"independent_backup_classification")
author=load("qa/audit-2026-11-29/public-repository-coverage.json")
author_entries={e["path"]:e for e in author["entries"]}
independent_entries={e["path"]:e for e in entries}
require(set(author_entries)<=set(independent_entries),"author_coverage_no_missing_actual_paths")
for rel,e in author_entries.items():
    require(e["classification"]==independent_entries[rel]["classification"],"author_independent_classification_agreement",rel)
newpaths=sorted(set(independent_entries)-set(author_entries))
require(all(p.startswith("qa/audit-2026-11-29/") for p in newpaths),"new_paths_only_current_qa",newpaths)
author_sha_drifts=[rel for rel,e in author_entries.items() if e.get("sha256") and e["sha256"]!=independent_entries[rel]["sha256"]]
fixed=load("qa/audit-2026-11-29/public-freeze-manifest.json")
frozen=[]
for row in fixed["files"]:
    p=ROOT/row["path"];sha=digest(p.read_bytes())
    frozen.append({"path":row["path"],"expected_sha256":row["sha256"],"actual_sha256":sha,"matches":sha==row["sha256"]})
require(len(frozen)>=45 and len({e["path"] for e in frozen})==len(frozen),"fixed_public_delivery_paths")
require(all(e["matches"] for e in frozen),"fixed_public_delivery_SHA",[e["path"] for e in frozen if not e["matches"]])
require(fixed["music_manifest_sha256"]==digest((OUT/"music-continuation-manifest.json").read_bytes())=="d68ba26bf3e9ccaafed4b19c4cd38fcd93cab7b96642d9801f1b9193d2ce7223","final_music_manifest_pin")
author_active=[e for e in load("qa/audit-2026-11-29/public-files-ledger.json")["entries"] if e["classification"]=="active_public"]
require({e["path"] for e in author_active}==ACTIVE and all(e["author_review"].get("review_notes") for e in author_active),"active32_individual_notes")
checks.append({"name":"independent_whole_repository_integrity_and_classification","snapshot_paths":len(snapshot_paths),"content_paths":len(entries),"exclusions":len(excluded),"classification_counts":classcounts,"integrity_counts":dict(integrity),"new_current_QA_since_author_snapshot":newpaths,"author_snapshot_SHA_drifts":author_sha_drifts,"author_snapshot_paths":author["files_read"],"author_classification_agreement":True,"fixed_public_paths":len(frozen),"fixed_public_revision":fixed.get("revision")})
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()
result={"as_of":now,"reviewer":"public_independent_acceptance","kind":"independent_local_public_checks_not_business_factual_external_verification","errors":errors,"error_count":len(errors),"checks":checks,"snapshot_note":"Snapshot includes the check script itself, and was captured before writing these two result/coverage outputs. Later QA additions do not alter business counts.","public_freeze_revision_observed":fixed.get("revision"),"public_freeze_sha256":digest((OUT/"public-freeze-manifest.json").read_bytes())}
coverage={"as_of":now,"snapshot_note":result["snapshot_note"],"files_read":len(entries),"excluded_paths":excluded,"classification_counts":classcounts,"fixed_public_delivery":frozen,"entries":entries}
(OUT/"acceptance-public-final-local-results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
(OUT/"acceptance-public-final-local-coverage.json").write_text(json.dumps(coverage,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
for n in ["acceptance-public-final-local-results.json","acceptance-public-final-local-coverage.json"]:json.loads((OUT/n).read_text(encoding="utf-8"))
print(json.dumps({k:v for k,v in result.items() if k not in {"checks"}},ensure_ascii=False,indent=2))
print(json.dumps(checks,ensure_ascii=False,indent=2))
raise SystemExit(bool(errors))
