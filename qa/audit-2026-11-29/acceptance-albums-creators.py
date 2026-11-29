"""Independent read-only validation; does not import the author's verifier."""
import collections
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import re

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]


def load(name):return json.loads((OUT/name).read_text(encoding='utf-8'))


def fields(text):
    chapter=text.split('### 基本信息',1)[1].split('\n### ',1)[0]
    return {a.strip():b.strip() for a,b in re.findall(r'^\|([^|\n]+)\|([^|\n]*)\|',chapter,re.M) if a.strip() not in ('字段','------')}


def main():
    rows=load('albums-creators-ledger.json')['entries']
    old={r['path']:r['text'] for r in load('albums-creators-original-text.json')}
    actual={p.relative_to(ROOT).as_posix() for cat in ['albums','creators'] for p in (ROOT/cat).glob('*.md')}
    seen=set()
    defects=[]
    coverage=[]
    album_details={r['id']:r['response'].get('data',{}) for r in load('albums-creators-albums-details.json')}
    creator_details={r['id']:r['response'].get('data',{}) for r in load('albums-creators-creators-details.json')}
    primary={}
    with gzip.open(OUT/'music-bilibili-metadata.jsonl.gz','rt',encoding='utf-8') as source:
        for line in source:
            r=json.loads(line)
            if r.get('status')=='ok':primary[r['bvid']]=r['response']['data']
    counts=collections.Counter()
    def issue(path,code,detail,severity='P2'):
        defects.append({'path':path,'code':code,'detail':detail,'severity':severity})
    for row in rows:
        path=row['path'];seen.add(path);text=(ROOT/path).read_text(encoding='utf-8');f=fields(text);before=old[path]
        state={'path':path,'file_read':True,'identity':row['identity'],'checks':[]}
        if hashlib.sha256(text.encode()).hexdigest()!=row['after_sha256']:issue(path,'writeback_hash_mismatch','Current text is not the delivered version.','P1')
        if hashlib.sha256(before.encode()).hexdigest()!=row['before_sha256']:issue(path,'original_backup_hash_mismatch','Original-text archive disagrees with before hash.','P1')
        if before.splitlines()[0]!=text.splitlines()[0]:issue(path,'entity_id_changed','Existing references may break.','P1')
        for section in ['### 基本信息','### 描述','### 来源']:
            if text.count(section)!=1:issue(path,'section_count',section)
        if '\ufffd' in text:issue(path,'replacement_character','Replacement character in output.','P1')
        expected={k:(fields(before).get(k),f.get(k)) for k in fields(before).keys()|f.keys() if fields(before).get(k)!=f.get(k)}
        supplied={c['field']:(c.get('old'),c.get('new')) for c in row['field_changes']}
        if expected!=supplied:
            issue(path,'ledger_non_basic_rows_as_fields',{'extra_fields':sorted(supplied.keys()-expected.keys()),'missing_fields':sorted(expected.keys()-supplied.keys()),'different_values':[k for k in expected.keys()&supplied.keys() if expected[k]!=supplied[k]]})
        if row['entity_type']=='album' and row['identity']=='matched_catalog_context':
            url=next(x['url'] for x in row['evidence'] if '/Al/' in x['url']);id=int(url.rsplit('/',1)[-1]);d=album_details[id]
            if f.get('专辑名')!=d.get('name'):issue(path,'database_title_mismatch',{'document':f.get('专辑名'),'source':d.get('name')},'P1')
            actual_count=len(d.get('tracks',[]))
            if f.get('VocaDB登记轨数') not in (str(actual_count),'未收录完整曲目'):issue(path,'database_track_count_mismatch',actual_count,'P1')
            vs=[a['name'] for a in d.get('artists',[]) if 'Vocalist' in a.get('categories','')]
            associated='洛天依' in ' '.join(vs)+ ' '.join(t.get('song',{}).get('artistString','') for t in d.get('tracks',[]))
            state['luotianyi_association_in_database']=associated
            counts['album_with_luotianyi_association' if associated else 'album_other_ecosystem_or_unknown']+=1
            description=text.split('### 描述',1)[1].split('\n### ',1)[0]
            if not associated and re.search(r'洛天依(?:的)?(?:个人|独唱|首张)?(?:专辑|EP)',description):
                issue(path,'unsupported_luotianyi_album_claim','Source lacks a Luo Tianyi association; other ecosystem albums must not be described as her albums.','P1')
            # All dates that are explicitly asserted as confirmed are checked
            # separately from source-qualified database registration fields.
            if re.fullmatch(r'\d{4}-\d\d-\d\d',f.get('发行日期','')):
                day=dt.date.fromisoformat(f['发行日期'])
                if day>dt.date(2026,11,29):issue(path,'future_release_asserted',str(day),'P1')
                if len({x['url'] for x in row['evidence']})<2:issue(path,'unqualified_date_single_source',str(day),'P1')
            state['database_id']=id
        if row['entity_type']=='creator' and row['identity'].startswith('primary_uid'):
            dburl=next(x['url'] for x in row['evidence'] if '/Ar/' in x['url']);id=int(dburl.rsplit('/',1)[-1]);d=creator_details.get(id,{})
            dbuids=set(re.findall(r'space\.bilibili\.com/(\d+)',' '.join(w['url'] for w in d.get('webLinks',[]))))
            uid=re.search(r'/([0-9]+)',f.get('B站',''));uid=uid[1] if uid else None
            source_count=0
            for evidence in row['evidence']:
                bvs=re.findall(r'BV[A-Za-z0-9]{10}',evidence['url'])
                for bv in bvs:
                    metadata=primary.get(bv)
                    if metadata:
                        source_count+=1
                        if str(metadata['owner']['mid'])!=uid:issue(path,'creator_document_uid_vs_original_upload',{'bvid':bv,'document_uid':uid,'original_uid':metadata['owner']['mid']},'P1')
            if uid and dbuids and uid not in dbuids:issue(path,'creator_uid_vs_database_link',{'document_uid':uid,'database_uids':sorted(dbuids)},'P1')
            state['primary_uploads_independently_reexamined_from_raw_cache']=source_count
            if not source_count:issue(path,'primary_uid_class_not_found_in_raw_cache','Need exact original API response or separate raw cache.')
        if row['identity']=='alias_and_work_context_database_only':
            if '候选' not in text or '未取得可交叉确认' not in text:issue(path,'database_only_creator_overstated','Candidate and lack of independent proof must be explicit.','P1')
        if row['identity']=='unverified':
            if '待核实' not in f.get('核验状态',''):issue(path,'unresolved_status_missing','Do not leave unverified formal claims.','P1')
            if row['entity_type']=='album':
                for k in ['类型','发行日期','曲目数']:
                    if f.get(k)!='待核实':issue(path,'unverified_album_formal_field',k,'P1')
            if not row.get('unresolved'):issue(path,'unresolved_scope_missing','Missing follow-up fields.')
        for ev in row['evidence']:
            if not ev.get('url','').startswith('https://'):issue(path,'invalid_evidence_url',ev)
        coverage.append(state);counts[row['identity']]+=1
    if seen!=actual or len(seen)!=len(rows):issue('*','coverage_mismatch',{'missing':sorted(actual-seen),'extra':sorted(seen-actual),'duplicate_rows':len(rows)-len(seen)},'P1')
    fresh=load('acceptance-albums-creators-fresh-sources.json')
    retrieved={r['url']:r for r in fresh if r.get('http_status')==200}
    external=[]
    for bvid in ['BV1zs411S7sz','BV1sx411k7ug','BV1vx4y1t7rH']:
        url='https://api.bilibili.com/x/web-interface/view?bvid='+bvid
        payload=retrieved[url]['response'];d=payload.get('data',{})
        ok=payload.get('code')==0 and (d.get('owner',{}).get('mid')==3379951 if bvid!='BV1vx4y1t7rH' else '洛天依2020年官方专辑《Moments》' in d.get('desc',''))
        external.append({'url':url,'check':'official work uploader or original album-year statement','passed':ok})
    for id,path in [(52393,'albums/iris.md'),(29250,'albums/message.md'),(36573,'albums/qing.md'),(27037,'albums/the-gallery.md')]:
        url=f'https://vocadb.net/api/albums/{id}?fields=Artists,Names,Tracks,WebLinks'
        payload=retrieved[url]['response'];f=fields((ROOT/path).read_text(encoding='utf-8'))
        external.append({'url':url,'path':path,'check':'fresh catalog identity/title and source-qualified track listing','passed':payload.get('name')==f.get('专辑名') and str(len(payload.get('tracks',[])))==f.get('VocaDB登记轨数')})
    for url,item in retrieved.items():
        if 'music.apple.com' in url:
            text=item['response_text'];ok=bool(re.search(r'property="music:release_date" content="2025-09-24',text)) and '12 首歌曲' in text
            external.append({'url':url,'check':'fresh Apple Music publication metadata and 12-track statement','passed':ok})
        elif 'dizzylab' in url:
            text=item['response_text'];external.append({'url':url,'check':'fresh primary shop date remains distinct from historical database date','passed':'发布于2024年7月27日' in text and '百变绫绫' in text})
    for x in external:
        if not x['passed']:issue(x.get('path','*'),'fresh_source_check_failed',x,'P1')
    report={'as_of':'2026-11-29','documents_read':len(coverage),'complete_coverage':seen==actual and len(rows)==len(actual),'counts':dict(counts),'defects':defects,'defect_counts':dict(collections.Counter(d['code'] for d in defects)),'coverage':coverage,'independent_fresh_source_checks':external,'independent_fresh_source_endpoints':len(external),'status':'fail_pending_corrections' if defects else 'pass_with_explicit_factual_coverage_limits','closed_defects':[{'code':'ledger_non_basic_rows_as_fields','affected_documents':219,'severity':'P2','resolution':'Author scoped basic-information parser and rebuilt ledger without changing business documents; independently rechecked all 641 field diffs.'}] if not any(d['code']=='ledger_non_basic_rows_as_fields' for d in defects) else [],'limits':'All 641 files and their structural/evidence mappings checked; fresh independent source requests cover nine deliberately high-risk exact endpoints. This accepts the bounded review/corrections and unresolved classifications, not every factual sentence or a fully current complete discography.'}
    (OUT/'acceptance-albums-creators-results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['defects','coverage']},ensure_ascii=False,indent=2));print(json.dumps(defects[:8],ensure_ascii=False,indent=2))


if __name__=='__main__':main()
