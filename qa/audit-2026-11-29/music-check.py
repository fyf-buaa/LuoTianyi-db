"""Read-only offline audit validation and reproducible final report generation.

Run: python -X utf8 qa/audit-2026-11-29/music-check.py
No network requests and no music data writes are performed.
"""
from __future__ import annotations
import collections
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import re
from urllib.parse import urlparse

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sp=importlib.util.spec_from_file_location('enrich',OUT/'music-enrich.py')
e=importlib.util.module_from_spec(sp)
sp.loader.exec_module(e)


def precise(url):
    p=urlparse(url)
    host=p.netloc.casefold()
    if host.endswith('bilibili.com'):
        return bool(re.search(r'/video/(?:BV|av)',p.path))
    if host.endswith('vocadb.net'):
        return bool(re.search(r'/(?:S/|Song/Details/)\d+',p.path))
    if 'moegirl' in host or 'vcpedia' in host:
        return p.path not in ('','/') and not any(x in p.path for x in ['分类:','Category:','Special:'])
    if 'music.163.com' in host:
        return 'id=' in url
    return p.path not in ('','/')


def main():
    ledger=json.loads((OUT/'music-ledger.json').read_text(encoding='utf-8'))
    rows=ledger['entries']
    current={p.relative_to(ROOT).as_posix() for directory in e.audit.DIRS for p in (ROOT/directory).rglob('*.md')}
    listed=[r['path'] for r in rows]
    errors=[]
    reverse_data=json.loads((OUT/'music-source-vocalist-review.json').read_text(encoding='utf-8'))
    reverse_rows={r['path']:r for r in reverse_data['entries']}
    matched_paths={r['path'] for r in rows if r['external_review']=='identity_and_original_video_cross_checked'}
    if set(reverse_rows)!=matched_paths or len(reverse_rows)!=len(reverse_data['entries']):
        errors.append({'issue':'reverse_vocalist_review_coverage_mismatch'})
    if set(listed)!=current or len(listed)!=len(set(listed)):
        errors.append({'coverage_missing':sorted(current-set(listed)),'coverage_extra':sorted(set(listed)-current),'duplicate_paths':len(listed)-len(set(listed))})
    accepted,_=e.eligible()
    kinds=collections.Counter()
    field_changes=collections.Counter()
    source_clusters=collections.defaultdict(list)
    missing_by_creator=collections.Counter()
    missing_by_year=collections.Counter()
    missing_by_directory=collections.Counter()
    exact_source_docs=0
    seen_entities=set()
    for row in rows:
        path=ROOT/row['path']
        raw=path.read_bytes()
        text=raw.decode('utf-8-sig')
        fields=e.audit.table(text)
        if len(re.findall(r'^## [^\r\n]+',text,re.M))!=1:
            errors.append({'path':row['path'],'issue':'required_title_count'})
        if len(re.findall(r'^### 来源[ \t]*\r?$',text,re.M))!=1:
            errors.append({'path':row['path'],'issue':'required_exact_source_heading_count'})
        if row['external_review']=='unresolved_work_identity_or_fields' and '> 核验状态（2026-11-29）' not in text:
            errors.append({'path':row['path'],'issue':'unresolved_scope_banner_absent'})
        if hashlib.sha256(raw).hexdigest()!=row['sha256_after']:
            errors.append({'path':row['path'],'issue':'ledger_after_hash_mismatch'})
        if sum(line.strip()=='| 字段 | 值 |' for line in text.splitlines())>1:
            errors.append({'path':row['path'],'issue':'duplicate_table_header_remaining'})
        if '\ufffd' in text:
            errors.append({'path':row['path'],'issue':'replacement_character'})
        if re.search(r'^- \*\*[^\n]*(?:yan-he|yanhe|言和)[^\n]*(?:男性|男歌手)',text,re.M):
            errors.append({'path':row['path'],'issue':'known_yanhe_gender_template_remaining'})
        verified=row['external_review'] in ('identity_and_original_video_cross_checked','identity_and_official_video_cross_checked')
        if verified and '> 核验状态（2026-11-29）' in text:
            errors.append({'path':row['path'],'issue':'contradictory_unverified_identity_banner'})
        if row['external_review']=='identity_and_original_video_cross_checked':
            evidence=accepted.get(row['entity'])
            if not evidence or fields.get('视频ID')!=evidence['bvid']:
                errors.append({'path':row['path'],'issue':'strict_identity_eligibility_failed'})
            if fields.get('B站投稿日期')!=(evidence or {}).get('bilibili_publication_date'):
                errors.append({'path':row['path'],'issue':'publication_day_mismatch'})
            expected=e.singer_claim_refs((evidence or {}).get('singer_refs','')) | set(row.get('source_confirmed_additional_vocalist_labels',[]))
            if evidence and fields.get('演唱','').strip() and e.singer_claim_refs(fields.get('演唱',''))!=expected:
                errors.append({'path':row['path'],'issue':'final_singer_claim_mismatch'})
            if '### 原导入线索（未逐项核实）' not in text or '### 原投稿署名与版本信息（来源限定）' not in text:
                errors.append({'path':row['path'],'issue':'semantic_recovery_sections_absent'})
            if '演唱全阵容与主辅分工未逐项确认' not in fields.get('核验状态','') or row.get('vocalist_review',{}).get('status')!='full_roster_not_confirmed':
                errors.append({'path':row['path'],'issue':'vocalist_completeness_scope_missing'})
            if row.get('source_roster_conflict') and ('来源阵容/版本冲突待核' not in text or '据投稿标题；简介阵容/版本待核' not in fields.get('演唱','')):
                errors.append({'path':row['path'],'issue':'known_source_roster_conflict_not_visible'})
            reverse=reverse_rows.get(row['path'],{})
            if reverse.get('sha256_after')!=row['sha256_after'] or reverse.get('primary_bvid')!=fields.get('视频ID'):
                errors.append({'path':row['path'],'issue':'reverse_vocalist_review_stale'})
        if row.get('new_record'):
            if not row.get('evidence_urls') or fields.get('官方投稿账号')!='洛天依 / UID 36081646':
                errors.append({'path':row['path'],'issue':'new_official_record_missing_identity_evidence'})
        for key in ('发行日期','B站投稿日期'):
            date=fields.get(key,'')
            if re.fullmatch(r'20\d\d-\d\d-\d\d',date):
                try:
                    dt.date.fromisoformat(date)
                    if date>'2026-11-29':
                        errors.append({'path':row['path'],'issue':'unqualified_future_publication','field':key,'date':date})
                except ValueError:
                    errors.append({'path':row['path'],'issue':'invalid_calendar_day','field':key,'date':date})
        diffs=row.get('final_field_differences',{})
        factual=bool(row.get('new_record')) or any(key not in {'核验状态','VocaDB','播放量查询时间'} for key in diffs) or any(c['field']=='singer_biography_yanhe' for c in row.get('changes',[]))
        row['substantive_fact_change']=factual
        for key in diffs:
            field_changes[key]+=1
        structural=any(c['field'] in {'markdown_table','source_sections','placeholder_title'} for c in row.get('changes',[]))
        sources=bool(row.get('source_video_checks'))
        if row.get('new_record'):
            kinds['new_official_records']+=1
        elif factual:
            kinds['existing_substantive_fact_correction']+=1
        elif structural:
            kinds['structure_plus_scope_note_without_fact_replacement']+=1
        elif sources:
            kinds['source_metadata_and_scope_note_only']+=1
        else:
            kinds['scope_note_only']+=1
        if row['entity'] in seen_entities:
            continue
        seen_entities.add(row['entity'])
        urls=row.get('source_urls',[])
        if any(precise(u) for u in urls):
            exact_source_docs+=1
        else:
            missing_by_creator[row.get('fields',{}).get('P主','')]+=1
            missing_by_year[row.get('fields',{}).get('发行日期','')[:4] or 'unknown']+=1
            missing_by_directory[row['path'].split('/')[0]]+=1
            domains=sorted({urlparse(u).netloc for u in urls}) or ['no_url']
            source_clusters['|'.join(domains)].append(row['entity'])
    for support in ledger['support_files']:
        path=ROOT/support['path']
        try:
            data=json.loads(path.read_text(encoding='utf-8-sig'))
            if not isinstance(data,dict) or '_audit_2026_11_29' not in data:
                errors.append({'path':support['path'],'issue':'legacy_support_scope_missing'})
        except json.JSONDecodeError as error:
            errors.append({'path':support['path'],'issue':'invalid_json','detail':str(error)})
    meta={}
    for item in e.metadata_rows():
        if item['bvid'] not in meta or item['status']=='ok':
            meta[item['bvid']]=item
    summary={
        'as_of':'2026-11-29','initial_documents':12053,'current_documents':len(rows),'unique_entities':len(seen_entities),
        'support_json_files':len(ledger['support_files']),'complete_file_structural_checks':len(rows),
        'existing_cross_checked_documents':sum(r['external_review']=='identity_and_original_video_cross_checked' for r in rows),
        'existing_cross_checked_entities':len({r['entity'] for r in rows if r['external_review']=='identity_and_original_video_cross_checked'}),
        'new_official_records':sum(r.get('new_record',False) for r in rows),
        'matched_documents_with_visible_original_history':sum(r['external_review']=='identity_and_original_video_cross_checked' and any(c['field']=='semantic_history_recovery' for c in r.get('changes',[])) for r in rows),
        'matched_documents_without_full_vocalist_roster_claim':sum(r['external_review']=='identity_and_original_video_cross_checked' and r.get('vocalist_review',{}).get('status')=='full_roster_not_confirmed' for r in rows),
        'remaining_unresolved_identity_documents':sum(r['external_review']=='unresolved_work_identity_or_fields' for r in rows),
        'disjoint_final_change_categories':dict(kinds),
        'overlapping_structure_changed_documents':sum(any(c['field'] in {'markdown_table','source_sections','placeholder_title'} for c in r.get('changes',[])) for r in rows),
        'overlapping_sourced_yanhe_gender_corrections':sum(any(c['field']=='singer_biography_yanhe' for c in r.get('changes',[])) for r in rows),
        'overlapping_qualified_engine_conflicts':sum('VocaDB声库类型' in r.get('fields_after',{}).get('引擎','') for r in rows),
        'field_changes':dict(field_changes),'metadata_unique_bvs':len(meta),'metadata_status':dict(collections.Counter(i['status'] for i in meta.values())),
        'offline_checks_passed':not errors,'error_count':len(errors),
        'scope_limit':'Every document was read and checked programmatically; work identity and original-upload claims are verified only for explicitly listed matches. No claim that every sentence, credit, first-release date, or missing work has been externally verified.',
    }
    e.audit.dump(OUT/'music-check-results.json',{'summary':summary,'errors':errors})
    e.audit.dump(OUT/'music-final-summary.json',summary)
    e.audit.dump(OUT/'music-source-clusters.json',{
        'note':'Clusters use original source URLs, one row per entity; search pages and author profiles do not count as work-specific sources.',
        'original_entity_count':len(seen_entities),'original_entities_with_work_specific_urls':exact_source_docs,
        'without_work_specific_sources_by_creator':missing_by_creator.most_common(),
        'without_work_specific_sources_by_year':dict(missing_by_year),'without_work_specific_sources_by_directory':dict(missing_by_directory),
        'source_domain_clusters':dict(source_clusters),
        'follow_up_routes':[
            'Remaining exact-title+creator VocaDB candidates need original-upload and singer/version confirmation; no same-title-only import.',
            'Moegirl extracts API can discover exact work pages; resolve redirects/disambiguation, then check original video credits.',
            'Author uploader catalog/API can resolve exact-title covers and original versions; a profile alone is insufficient.',
            'NetEase track/album identifiers and precise work pages can cross-check identity, but a streaming release date may differ from original video publication.',
            '65 recent official-upload candidates were recorded; five were corroborated and added. The remaining candidates include live versions and require version/de-duplication review.',
        ],
    })
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    if errors:
        print(json.dumps(errors[:20],ensure_ascii=False,indent=2))
        raise SystemExit(1)


if __name__=='__main__':
    main()
