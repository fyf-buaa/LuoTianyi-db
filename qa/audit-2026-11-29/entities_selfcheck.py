"""Reproducible read-back check; it does not certify Internet facts."""
from pathlib import Path
import collections,hashlib,json,re
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
ledger=json.loads((OUT/'entities-ledger.json').read_text(encoding='utf-8'))
original=json.loads((OUT/'entities-structure.json').read_text(encoding='utf-8'))
issues=[];ids={};groups=collections.Counter();statuses=collections.Counter();rows=[]
for f,entry in ledger.items():
    p=ROOT/f;s=p.read_text(encoding='utf-8');groups[f.split('/')[0]]+=1;statuses[entry['fact_review']]+=1
    digest=hashlib.sha256(s.encode()).hexdigest()
    if digest!=entry['sha256']:issues.append({'file':f,'issue':'ledger_hash_mismatch'})
    m=re.match(r'^# ([a-z_]+:[a-z0-9-]+)\s*$',s.splitlines()[0])
    if not m:issues.append({'file':f,'issue':'invalid_entity_id'})
    elif m.group(1) in ids:issues.append({'file':f,'issue':'duplicate_id','other':ids[m.group(1)]})
    else:ids[m.group(1)]=f
    for h in ['## ','### 基本信息','### 描述','### 来源']:
        if h not in s:issues.append({'file':f,'issue':'missing_heading','heading':h})
    active=s.split('### 原导入线索')[0]
    for line in active.splitlines():
        if line.startswith('|') and not line.endswith('|'):issues.append({'file':f,'issue':'broken_table_row','line':line[:150]})
    if entry['fact_review']=='无法核实' and f.startswith(('events/','performances/','timeline/','merchandise/','fanworks/')):
        if '### 原导入线索（未核实）' not in s:issues.append({'file':f,'issue':'missing_import_separation'})
        for key in {'events':['日期','地点'],'performances':['日期','场地'],'timeline':['日期'],'merchandise':['release_date','manufacturer'],'fanworks':['publish_date']}.get(f.split('/')[0],[]):
            cell=re.search(r'^\| '+re.escape(key)+r' \| (.*?) \|',active,re.M)
            if cell and cell.group(1) and '待核实' not in cell.group(1):issues.append({'file':f,'issue':'unqualified_unverified_field','field':key,'value':cell.group(1)})
    if re.search(r'BV1liuGuang2025|BV1Wxx4xxxxx|video/BML2018VR|question/1234567890',active):issues.append({'file':f,'issue':'known_placeholder_url'})
    rows.append({'file':f,'sha256':digest,'bytes':len(s.encode()),'fact_review':entry['fact_review']})
for x in original:
    if x['file'] not in ledger:issues.append({'file':x['file'],'issue':'missing_original_coverage'})
result={'scope':'182 original records plus 2 new announcement records; structure read-back only','read_back_files':len(rows),'original_records':len(original),'new_records':len(rows)-len(original),'groups':dict(groups),'fact_review_statuses':dict(statuses),'issues':issues,'passed':not issues,'files':rows}
(OUT/'entities-selfcheck-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='files'},ensure_ascii=False,indent=2))
raise SystemExit(0 if not issues else 1)
