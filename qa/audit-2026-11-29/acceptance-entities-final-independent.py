"""Independent final acceptance of entity continuation; never edits business.

Written by the music repair author, who did not author the entity changes.
No entity author checker/mutation module is imported or executed.
"""
from pathlib import Path
import argparse, collections, concurrent.futures, datetime, hashlib, html
import json, re, subprocess, urllib.request

Q=Path(__file__).resolve().parent
ROOT=Q.parents[1]
PREFIX='acceptance-entities-final-independent'
DIRS=['core','members','timeline','events','performances','merchandise','media','lore','relationships','fanworks','fandom']

def read(n):return json.loads((Q/n).read_text(encoding='utf-8'))
def dump(n,v):(Q/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='')
def sha(v):return hashlib.sha256(v).hexdigest()
def active(text):return re.split(r'^### 原导入',text,maxsplit=1,flags=re.M)[0]
def archive(text):
    m=re.search(r'^### 原导入',text,re.M)
    return text[m.start():] if m else ''
def basic(text):
    m=re.search(r'^### 基本信息\s*\n(.*?)(?=^### |\Z)',active(text),re.M|re.S)
    return m[1] if m else ''
def fields(text):
    return [(m[1].strip(),m[2].strip()) for m in re.finditer(r'^\|\s*([^|]+?)\s*\|\s*([^|]*)\s*\|\s*$',basic(text),re.M) if m[1].strip() not in ['字段','------']]
def live_section(text,name):
    m=re.search(r'^### '+re.escape(name)+r'\s*\n(.*?)(?=^### |\Z)',active(text),re.M|re.S)
    return m[1].strip() if m else ''

def check():
    paths=sorted(p.relative_to(ROOT).as_posix() for d in DIRS for p in (ROOT/d).rglob('*.md'))
    ledger=read('entities-ledger.json');before=read('entities-finish-before.json');after=read('entities-finish-readback.json');changes=read('entities-finish-change-log.json');changeby={r['file']:r for r in changes};errors=[];coverage=[];snapshot=[];counts=collections.Counter()
    def fail(path,code,detail):errors.append({'path':path,'code':code,'detail':detail})
    if set(paths)!=set(ledger) or set(paths)!=set(before):fail('*','scope_mismatch',{'files':len(paths),'ledger':len(ledger),'before':len(before)})
    if set(after)!=set(changeby) or len(changes)!=len(changeby):fail('*','change_coverage_mismatch','After snapshot must cover every changed document exactly once.')
    for path in paths:
        raw=(ROOT/path).read_bytes();text=(ROOT/path).read_text(encoding='utf-8-sig');old=before[path];row=ledger[path];current=sha(text.encode('utf-8'));act=active(text);pairs=fields(text);f=dict(pairs);counts[path.split('/')[0]]+=1
        snapshot.append({'path':path,'raw_sha256':sha(raw),'normalized_text_sha256':current,'text':text})
        if current!=row['sha256']:fail(path,'ledger_current_hash','Ledger differs from actual bytes.')
        oldid=re.match(r'^#\s+(\S+)',old);newid=re.match(r'^#\s+(\S+)',text)
        if not oldid or not newid or oldid[1]!=newid[1]:fail(path,'stable_id_changed','Before/current first heading differs.')
        if text!=old:
            if path not in changeby:fail(path,'unlogged_change','Document changed but omitted from continuation log.')
            else:
                if current!=changeby[path]['after_sha256']:fail(path,'change_after_hash','Logged final SHA differs.')
                if sha(old.encode('utf-8'))!=changeby[path]['before_sha256']:fail(path,'change_before_hash','Logged before SHA differs from saved UTF-8 text.')
                if after.get(path)!=text:fail(path,'readback_not_current','Saved full readback differs from actual text.')
        elif path in changeby:fail(path,'listed_change_not_actual','Listed change is identical to saved before text.')
        if archive(text)!=archive(old):fail(path,'unverified_history_changed','Existing original history must remain exact.')
        duplicate=[k for k,n in collections.Counter(k for k,v in pairs).items() if n>1]
        if duplicate:fail(path,'duplicate_live_field',duplicate)
        for line in basic(text).splitlines():
            if line.strip() and not line.strip().startswith('|'):fail(path,'orphan_text_in_basic_table',line)
            if line.strip().startswith('|') and line.count('|')!=3:fail(path,'non_two_column_table',line)
        if not live_section(text,'来源'):fail(path,'source_section_missing','No active sources section.')
        reasons=changeby.get(path,{}).get('reasons',[])
        if any('二手资料' in s for s in reasons):
            for name,value in pairs:
                if name in ['日期','地点','场地'] and re.search(r'\d{4}[-年]',value) and not re.search(r'二手|待|记载|另核',value):fail(path,'unbounded_secondary_precise_field',{name:value})
            if not live_section(text,'描述').startswith('据所列二手资料'):fail(path,'secondary_description_scope_missing',live_section(text,'描述')[:150])
        if row['fact_review']=='无法核实':
            for k,v in pairs:
                if k in ['日期','地点','场地','release_date','publish_date','manufacturer','发售日期'] and v and not re.search(r'待|unverified|未核|原记录|原始|线索|所引|另核|未知|unknown',v,re.I):fail(path,'unverified_formal_specific_claim',{k:v})
        if path.startswith(('merchandise/','fanworks/')) and row['fact_review']=='无法核实':
            if any(k in ['description','summary'] and v!=live_section(text,'描述') for k,v in pairs):fail(path,'stale_active_description','Formal description/summary differs from corrected active prose.')
            if not archive(text):fail(path,'old_claim_archive_missing','Unverified imported claims need traceable historical preservation.')
        if path in ['events/asus-tianxuan-2026.md','events/oppo-reno17-2026.md']:
            if f.get('类型')!='collaboration_announcement' or not ('预告' in live_section(text,'描述') and re.search(r'另|不从|仅',live_section(text,'描述'))):fail(path,'announcement_scope_lost','Announcement is not an outcome.')
        coverage.append({'path':path,'raw_sha256':sha(raw),'ledger_normalized_text_sha256':current,'stable_id':newid[1] if newid else None,'changed_in_continuation':path in changeby,'active_fields':f,'history_sha256':sha(archive(text).encode()),'fact_review':row['fact_review'],'remaining_issue_count':len(row.get('remaining_issues',[]))})
    head=subprocess.run(['git','ls-tree','-r','--name-only','HEAD','--']+DIRS,capture_output=True,text=True,encoding='utf-8');headpaths={p for p in head.stdout.splitlines() if p.endswith('.md')};missing=headpaths-set(paths);new=set(paths)-headpaths
    if missing:fail('*','head_path_missing',sorted(missing))
    if new!={'events/asus-tianxuan-2026.md','events/oppo-reno17-2026.md'}:fail('*','unexpected_new_entities',sorted(new))
    result={'as_of':'2026-11-29','independent_entity_repair_author':False,'author_scripts_imported_or_executed':False,'full_documents_read':len(paths),'changed_documents_independently_compared':len(changeby),'unique_stable_ids':len({r['stable_id'] for r in coverage}),'directory_counts':dict(counts),'head_original_documents':len(headpaths),'head_missing_paths':sorted(missing),'new_official_announcement_documents':sorted(new),'files_with_remaining_issues':sum(bool(r.get('remaining_issues')) for r in ledger.values()),'remaining_issue_entries':sum(len(r.get('remaining_issues',[])) for r in ledger.values()),'fact_statuses':dict(collections.Counter(r['fact_review'] for r in ledger.values())),'errors':errors,'coverage':coverage,'status':'pass_local_independent_checks' if not errors else 'fail_independent_checks','scope':'Full local structure, exact change/log/hash/history boundaries, and formal uncertainty checks. External semantic checks are separately recorded, not inferred from this pass.'}
    dump(PREFIX+'-results.json',result);dump(PREFIX+'-readback.json',snapshot)
    print(json.dumps({k:v for k,v in result.items() if k not in ['coverage','errors']},ensure_ascii=False,indent=2));print('ERRORS',len(errors),json.dumps(errors[:12],ensure_ascii=False,indent=2))

def fresh():
    ledger=read('entities-ledger.json');urls={'https://piapro.net/pages/character','https://sonicwire.com/product/virtualsinger/special/superpack','https://www.vsinger.com/api/vsinger','https://vsinger.com/news/28','https://vsinger.com/news/52','https://www.ssw.co.jp/products/vocaloid6/megpoid/'}
    selected=['performances/liu-guang-xie-zou-2025.md','performances/luotianyi-2019-birthday.md','performances/luotianyi-2021-birthday.md','performances/luotianyi-11th-birthday.md','performances/cctv-spring-festival-2021.md','timeline/v5-voicebank-beta.md']
    for path in selected:
        for url in ledger[path]['sources']:
            m=re.search(r'BV[0-9A-Za-z]{10}',url)
            if m:urls.add('https://api.bilibili.com/x/web-interface/view?bvid='+m[0])
            elif 'cctv.com' in url:urls.add(url)
    for r in ledger.values():
        if r['fact_review']=='原始商店已核实':urls.update(u for u in r['sources'] if 'dizzylab' in u)
    for uid in ['36081646','10878474','406948276','406948651']:urls.add('https://api.bilibili.com/x/web-interface/card?mid='+uid)
    for dyn in ['1196935232140345352','1270023549579427879']:urls.add('https://api.bilibili.com/x/polymer/web-dynamic/v1/detail?id='+dyn)
    def one(url):
        row={'url':url,'checked_at':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()}
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.bilibili.com/','Accept':'application/json,text/html'})
            with urllib.request.urlopen(req,timeout=25) as f:raw=f.read();row.update(http_status=f.status,final_url=f.url,raw_sha256=sha(raw))
            text=raw.decode('utf-8','replace')
            try:row['response']=json.loads(text)
            except json.JSONDecodeError:
                row['html']=text;clean=re.sub(r'<(script|style)\b[^>]*>.*?</\1>',' ',text,flags=re.I|re.S);row['text']=html.unescape(re.sub('<[^>]+>',' ',clean));row['text']=re.sub(r'\s+',' ',row['text'])
        except Exception as e:row['error']=str(e)
        return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:rows=list(pool.map(one,sorted(urls)))
    dump(PREFIX+'-fresh-sources.json',rows)
    print(json.dumps({'endpoints':len(rows),'http_200':sum(r.get('http_status')==200 for r in rows),'responses':[{'url':r['url'],'http':r.get('http_status'),'api_code':r.get('response',{}).get('code'),'error':r.get('error')} for r in rows]},ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['check','fresh']);args=parser.parse_args();globals()[args.action]()
