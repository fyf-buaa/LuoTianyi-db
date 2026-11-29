from pathlib import Path
import json,re,hashlib
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'qa/audit-2026-11-29'
LEDGER=OUT/'entities-ledger.json'
ledger=json.loads(LEDGER.read_text(encoding='utf-8')) if LEDGER.exists() else {}
MG='https://zh.moegirl.org.cn/'
WP='https://zh.wikipedia.org/wiki/'
OFF='https://vsinger.com/vsinger'
ACT=MG+'上海禾念信息科技有限公司/相关活动'

def sources(s,urls):
    base=s.split('### 来源')[0].rstrip()
    return base+'\n\n### 来源\n\n'+'\n'.join('- ['+label+']('+url+')' for label,url in urls)+'\n'

def field(s,key,value):
    pat=r'^\| '+re.escape(key)+r' \|.*\|$'
    row='| '+key+' | '+value+' |'
    if re.search(pat,s,re.M): return re.sub(pat,lambda m:row,s,flags=re.M)
    pos=s.find('\n\n',s.find('| 字段 |'))
    return s[:pos]+'\n'+row+s[pos:]

def revise(file,changes=None,desc=None,urls=None,reason='',status='部分核实',issues=None,title=None):
    p=ROOT/file; old=p.read_text(encoding='utf-8-sig'); s=old
    if title:
        if re.search(r'^## ',s,re.M): s=re.sub(r'^## .+$',lambda m:'## '+title,s,count=1,flags=re.M)
        else: s=s.replace(s.splitlines()[0],s.splitlines()[0]+'\n## '+title,1)
    if changes:
        for k,v in changes.items(): s=field(s,k,v)
    if desc is not None:
        if '### 描述' in s: s=re.sub(r'### 描述\s*.*?(?=\n### |\Z)',lambda m:'### 描述\n\n'+desc+'\n',s,flags=re.S)
        else: s=s.replace('### 来源','### 描述\n\n'+desc+'\n\n### 来源')
    if urls: s=sources(s,urls)
    if s!=old: p.write_text(s,encoding='utf-8')
    prior=ledger.get(file,{})
    ledger[file]={'file':file,'structure_review':'complete','fact_review':status,'reviewed_at':'2026-11-29','changed':s!=old or prior.get('changed',False),'change_reason':reason or prior.get('change_reason',''),'sources':[u for _,u in urls] if urls else prior.get('sources',[]),'remaining_issues':issues or [],'sha256':hashlib.sha256(s.encode()).hexdigest()}
    LEDGER.write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding='utf-8')

def mg(t): return ('moegirl',MG+t)
def wp(t): return ('wikipedia',WP+t)
def off(): return ('official_character_profiles',OFF)

