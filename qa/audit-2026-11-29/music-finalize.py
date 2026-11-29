"""Finalize evidence-linked ledgers; never equate metadata with all-field proof."""
from __future__ import annotations
import collections
import datetime as dt
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location('enrich', OUT / 'music-enrich.py')
enrich = importlib.util.module_from_spec(spec)
spec.loader.exec_module(enrich)
audit = enrich.audit


def load_originals():
    with gzip.open(OUT / 'music-originals.jsonl.gz','rt',encoding='utf-8') as source:
        return {row['path']: row for row in map(json.loads,source)}


def clean_headers(text):
    seen = False
    output = []
    skip = False
    for line in text.splitlines():
        if line.strip() == '| 字段 | 值 |':
            if seen:
                skip = True
                continue
            seen = True
        elif skip and re.fullmatch(r'\|[- :|]+\|',line.strip()):
            skip = False
            continue
        else:
            skip = False
        output.append(line)
    return '\n'.join(output)+'\n'


def warning(text):
    if '> 核验状态（2026-11-29）' in text:
        return text
    title = re.search(r'^## [^\n]+\n',text,re.M)
    if title:
        note = (
            '\n> 核验状态（2026-11-29）：本条已完成结构审查，尚未完成作品身份与全部事实核验。'
            '以下表格及原有正文为历史收录信息，不能视为已确认事实；未检索到匹配不代表作品不存在。\n\n'
        )
        text = text[:title.end()]+note+text[title.end():].lstrip('\n')
    return text


def main():
    ledger = json.loads((OUT / 'music-ledger.json').read_text(encoding='utf-8'))
    originals = load_originals()
    eligible,rejected = enrich.eligible()
    metadata = {}
    for value in enrich.metadata_rows():
        if value['bvid'] not in metadata or value['status']=='ok':
            metadata[value['bvid']] = value
    downgrades = []
    conflicts = []
    singer_fixes = 0
    source_checked_documents = 0
    for row in ledger['entries']:
        if row.get('new_record'):
            continue
        path = ROOT / row['path']
        text = path.read_text(encoding='utf-8-sig')
        before = text
        if row['external_review']=='identity_and_original_video_cross_checked' and row['entity'] not in eligible:
            text = warning(clean_headers(originals[row['path']]['content']))
            row['external_review'] = 'unresolved_work_identity_or_fields'
            row['identity_confidence'] = 'downgraded_missing_explicit_complete_vocalist_evidence'
            row['unresolved_fields'] = ['完整演唱者列表','作品身份/版本','原始字段与描述正文']
            row['changes'].append({'field':'verification_status_and_prose','old':'cross-checked','new':'unresolved; original factual values restored','reason':'Stricter review requires all database vocalists explicitly named in primary singer credits; prior match did not satisfy this.','evidence_urls':row.get('evidence_urls',[])})
            downgrades.append(row['entity'])
        # Certain repeated factual defect, based on official character profile
        # and the verified official Bilibili account's female gender field.
        lines = []
        yanhe_evidence = ['https://vsinger.com/vsinger','https://vsinger.com/api/vsinger','https://api.bilibili.com/x/web-interface/card?mid=406948276']
        for line in text.splitlines():
            if line.startswith('- **') and ('yan-he' in line or 'yanhe' in line or '言和' in line) and ('男性' in line or '男歌手' in line):
                replacement = '- **yan-he**（言和）：Vsinger旗下女性虚拟歌手，官方角色介绍称其具有略带中性的声线。'
                row['changes'].append({'field':'singer_biography_yanhe','old':line,'new':replacement,'reason':'The official character has a neutral voice; the official verified account lists female, not male.','evidence_urls':yanhe_evidence})
                line = replacement
                singer_fixes += 1
                for url in yanhe_evidence:
                    if url not in row.setdefault('evidence_urls',[]):
                        row['evidence_urls'].append(url)
            lines.append(line)
        text = '\n'.join(lines)+'\n'
        # Recover the evidence record as well when a prior pass changed text
        # successfully but stopped before saving its ledger.
        if 'Vsinger旗下女性虚拟歌手，官方角色介绍称其具有略带中性的声线。' in text:
            prior_bad=[line for line in originals[row['path']]['content'].splitlines() if line.startswith('- **') and ('yan-he' in line or 'yanhe' in line or '言和' in line) and ('男性' in line or '男歌手' in line)]
            if prior_bad and not any(c['field']=='singer_biography_yanhe' for c in row['changes']):
                row['changes'].append({'field':'singer_biography_yanhe','old':prior_bad,'new':'Vsinger female character with a neutral voice','reason':'Official character profile and verified account gender correct an inherited male-character template.','evidence_urls':yanhe_evidence})
            for url in yanhe_evidence:
                if url not in row.setdefault('evidence_urls',[]):
                    row['evidence_urls'].append(url)
                if url not in text:
                    if '### 来源' not in text:
                        text+='\n### 来源\n\n'
                    text+=f'- [言和官方角色/账号资料]({url})\n'
        checks = []
        for bvid in row['video_ids']:
            item = metadata.get(bvid)
            check = {'bvid':bvid,'source_url':item.get('source_url') if item else None,'checked_at':item.get('checked_at') if item else None}
            if item and item.get('status')=='ok':
                data=item['response']['data']
                check.update(status='metadata_accessible',title=data['title'],uploader=data.get('owner',{}).get('name'),uid=data.get('owner',{}).get('mid'),video_publication_date=dt.datetime.fromtimestamp(data['pubdate'],audit.TZ).date().isoformat(),title_contains_claim=enrich.norm(row['fields'].get('曲名','')) in enrich.norm(data['title']))
            elif item:
                check.update(status=item['status'],api_code=item.get('response',{}).get('code'),error=item.get('error'))
            else:
                check['status']='not_fetched'
            checks.append(check)
        row['source_video_checks']=checks
        if checks:
            source_checked_documents+=1
        if row['external_review']!='identity_and_original_video_cross_checked' and checks and '### 来源核查记录（2026-11-29）' not in text:
            body='### 来源核查记录（2026-11-29）\n\n'
            for check in checks:
                if check['status']=='metadata_accessible':
                    body+=f'- 所引 [{check["bvid"]}](https://www.bilibili.com/video/{check["bvid"]}/) 的实际视频标题为“{check["title"]}”，投稿者“{check["uploader"]}”，投稿日期 {check["video_publication_date"]}。本记录仅确认视频元数据，尚不能确认与本曲、演唱版本或最早发行日期的对应关系。\n'
                elif check.get('api_code') is not None:
                    body+=f'- 所引 {check["bvid"]} 本次接口返回代码 {check["api_code"]}，未取得可用视频元数据；不能据此断言作品不存在。\n'
                else:
                    body+=f'- 所引 {check["bvid"]} 本次未取得可用视频元数据，仍待核实。\n'
            if '### 来源' in text:
                at=text.rfind('### 来源')
                text=text[:at]+body+'\n'+text[at:]
            else:
                text+='\n'+body
            row['changes'].append({'field':'source_video_audit','old':None,'new':'Actual cited-video metadata with unresolved identity warning','reason':'Video availability/title is not evidence of song/singer/version identity.','evidence_urls':[c['source_url'] for c in checks if c.get('source_url')]})
        if text != before:
            path.write_text(text,encoding='utf-8',newline='')
        row['absolute_path']=str(path.resolve())
        row['sha256_after']=hashlib.sha256(path.read_bytes()).hexdigest()
        row['fields_after']=audit.table(text)
        actual_diffs={key:{'old':row['fields'].get(key),'new':row['fields_after'].get(key)} for key in row['fields'].keys()|row['fields_after'].keys() if row['fields'].get(key)!=row['fields_after'].get(key)}
        row['final_field_differences']=actual_diffs
        row['changed']=row['sha256_before']!=row['sha256_after']
        row['review_method']='Programmatic complete-file structural/claim/source checks with constrained external-identity matching; not a claim of semantic verification of every sentence.'
        row['structural_change']='duplicate_table_header' in row['issues'] or any(c['field'] in {'source_sections','placeholder_title'} for c in row.get('changes',[]))
        row['substantive_fact_change']=any(key not in {'核验状态','VocaDB','播放量查询时间'} for key in actual_diffs) or any(c['field']=='singer_biography_yanhe' for c in row['changes'])
        row['status_only_change']=not row['structural_change'] and not row['substantive_fact_change'] and not checks
    # Persist document writes before parsing independent legacy support files.
    audit.dump(OUT/'music-ledger.json',ledger)
    for support in ledger['support_files']:
        path=ROOT/support['path']
        support_text=path.read_text(encoding='utf-8-sig')
        try:
            data=json.loads(support_text)
        except json.JSONDecodeError as error:
            broken='》"用1000次遗忘换一个真实的记忆"【MV】'
            repaired='》“用1000次遗忘换一个真实的记忆”【MV】'
            if broken in support_text:
                support_text=support_text.replace(broken,repaired)
                data=json.loads(support_text)
                support['syntax_correction']={'old':broken,'new':repaired,'reason':'Unescaped double quotes made the legacy JSON invalid.'}
            else:
                support['review_status']='invalid_legacy_json_preserved_for_manual_repair'
                support['error']=str(error)
                continue
        if isinstance(data,dict):
            data['_audit_2026_11_29']={
                'status':'historical_verification_output_not_independent_current_evidence',
                'warning':'Prior confirmed/verified fields must not be treated as current factual proof. Use the per-file music-ledger and cached original-source evidence; creator existence or a same-title search alone does not verify a song.',
                'cross_reference':'qa/audit-2026-11-29/music-ledger.json',
            }
            audit.dump(path,data)
            support['changed']=True
            support['review_status']='Historical JSON parsed; prior verification labels explicitly scoped as untrusted legacy outputs.'
            support['sha256_after']=hashlib.sha256(path.read_bytes()).hexdigest()
    # Explicit discrepancy queue: singer conflicts and uncertain identities.
    plans=json.loads((OUT/'music-match-plan.json').read_text(encoding='utf-8'))['matches']
    for match in plans:
        claimed=enrich.singer_claim_refs(match['original_fields'].get('演唱',''))
        expected={enrich.singer_ref(v.get('name','')) for v in match['vocalists']}
        expected.discard(None)
        if claimed and expected and claimed!=expected:
            conflicts.append({'entity':match['entity'],'paths':match['paths'],'original_singer':match['original_fields'].get('演唱'),'database_vocalists':match['vocalists'],'vocadb_url':match['vocadb_url'],'candidate_video_ids':list(match['original_bilibili_pvs']),'decision':'manual_review_no_singer_overwrite_or_file_move'})
    audit.dump(OUT/'music-ledger.json',ledger)
    audit.dump(OUT/'music-singer-conflicts.json',conflicts)
    audit.dump(OUT/'music-downgraded-identities.json',sorted(set(downgrades)))
    counts={
        'as_of':audit.AS_OF,'documents':len(ledger['entries']),'support_json_files':len(ledger['support_files']),
        'changed_documents':sum(r['changed'] for r in ledger['entries']),
        'cross_checked_documents':sum(r['external_review']=='identity_and_original_video_cross_checked' for r in ledger['entries']),
        'cross_checked_entities':len({r['entity'] for r in ledger['entries'] if r['external_review']=='identity_and_original_video_cross_checked'}),
        'source_video_checked_documents':source_checked_documents,'singer_biography_fixes':singer_fixes,
        'substantive_fact_changed_documents':sum(r['substantive_fact_change'] for r in ledger['entries']),
        'structurally_changed_documents':sum(r['structural_change'] for r in ledger['entries']),
        'status_only_changed_documents':sum(r['status_only_change'] for r in ledger['entries']),
        'manual_singer_conflicts':len(conflicts),'downgraded_entities':len(set(downgrades)),
        'classification_note':'Substantive, structural, and metadata/status changes may overlap; status_only excludes structural and substantive changes and existing-video checks.',
    }
    audit.dump(OUT/'music-final-summary.json',counts)
    print(json.dumps(counts,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
