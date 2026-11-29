import json,re,sys,hashlib,collections,datetime,subprocess
from pathlib import Path
sys.stdout.reconfigure(encoding="utf8");OUT=Path(__file__).parent;ROOT=OUT.parents[1]
def read(n):return json.loads((OUT/n).read_text(encoding="utf8"))
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
def fs(t):
 basic=t.split("### 基本信息",1)[1].split("### ",1)[0] if "### 基本信息" in t else ""
 return {k.strip():v.strip() for k,v in re.findall(r"^\|([^|\n]+)\|([^|\n]*)\|",basic,re.M) if k.strip() not in ["字段","------"]}
ledger=read('albums-creators-ledger.json')['entries'];errors=[];warnings=[];expected={p.relative_to(ROOT).as_posix() for cat in ['albums','creators'] for p in (ROOT/cat).glob('*.md')};seen=set();facts=collections.Counter();counts=collections.Counter();full_old=[]
for e in ledger:
 path=e['path'];seen.add(path);p=ROOT/path;t=p.read_text(encoding='utf8');f=fs(t);kind='album' if path.startswith('albums/') else 'creator';counts[kind]+=1
 if sha(t)!=e['after_sha256']:errors.append(path+': content hash differs from verified read-back')
 before=subprocess.run(['git','show','HEAD:'+path],cwd=ROOT,capture_output=True,check=True).stdout.decode('utf8').replace('\r\n','\n');full_old.append({'path':path,'sha256':sha(before),'text':before})
 if sha(before)!=e['before_sha256']:errors.append(path+': original hash differs')
 if t.splitlines()[0]!=before.splitlines()[0]:errors.append(path+': stable entity ID changed')
 for marker in ['## ','### 基本信息','### 描述','### 来源']:
  if marker not in t:errors.append(path+': missing '+marker)
 if 'https://www.bilibili.com/)' in t:errors.append(path+': unsupported homepage citation remains')
 if '\ufffd' in t:errors.append(path+': replacement character')
 if len(re.findall(r'^### 描述$',t,re.M))!=1 or len(re.findall(r'^### 来源$',t,re.M))!=1:errors.append(path+': duplicate section')
 basic=t.split('### 基本信息',1)[1].split('### ',1)[0];keys=[k.strip() for k in re.findall(r'^\|([^|\n]+)\|',basic,re.M) if k.strip() not in ['字段','------']]
 if len(keys)!=len(set(keys)):errors.append(path+': duplicate basic-info field')
 if kind=='album':
  value=f.get('发行日期','');iso=re.fullmatch(r'\d{4}-\d{2}-\d{2}',value)
  if iso:
   try:datetime.date.fromisoformat(value)
   except:errors.append(path+': invalid release date')
   if value>'2026-11-29':errors.append(path+': future release represented as established')
   if len(e['evidence'])<2:errors.append(path+': exact unqualified release date lacks independent evidence')
  if e['identity']=='unverified' and (f.get('类型')!='待核实' or f.get('发行日期')!='待核实' or f.get('曲目数')!='待核实'):errors.append(path+': unverified album retains unsupported formal metadata')
  for k,v in f.items():
   if '日期' in k and '3021' in v:errors.append(path+': source typo 3021 copied as fact')
 else:
  if e['identity']=='unverified' and not f.get('角色','').startswith('待核实'):errors.append(path+': unidentified creator retains asserted role')
  if e['identity'].startswith('primary_uid') and not any(x.get('kind')=='bilibili_original_metadata' for x in e['evidence']):errors.append(path+': primary UID classification lacks original metadata')
 for x in e['evidence']:
  if not x.get('url','').startswith('https://'):errors.append(path+': invalid evidence URL')
 facts[e['external_fact_status']]+=1
if seen!=expected:errors.append('coverage difference: '+str(expected^seen))
if len(ledger)!=len(seen):errors.append('ledger duplicate path')
if counts!={'album':297,'creator':344}:errors.append('unexpected counts '+str(counts))
(OUT/'albums-creators-original-text.json').write_text(json.dumps(full_old,ensure_ascii=False,indent=2),encoding='utf8')
result={'passed':not errors,'checked_files':len(seen),'counts':dict(counts),'errors':errors,'warnings':warnings,'facts':dict(facts),'fully_fact_verified_files':0,'notes':['Structure and evidence consistency passed does not mean every fact is independently verified.','Exact API search responses are preserved separately from manually reviewed query expansions.','All original wording is retained in albums-creators-original-text.json and original-field inventories.']}
(OUT/'albums-creators-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(result,ensure_ascii=False,indent=2));sys.exit(0 if not errors else 1)
