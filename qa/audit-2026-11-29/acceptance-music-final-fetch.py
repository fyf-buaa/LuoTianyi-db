"""Independent fresh exact-source audit. Only writes this QA prefix."""
from pathlib import Path
import concurrent.futures, datetime, hashlib, json, time, urllib.request
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
def readj(n):return json.loads((OUT/n).read_text(encoding='utf-8-sig'))
m=readj('music-continuation-manifest.json')
r={x['path']:x for x in readj('acceptance-music-semantic-recovery-results.json')['entries']}
l={x['path']:x for x in readj('music-ledger.json')['entries']}
planned={}
def plan(url,reason,path):
    planned.setdefault(url,{'url':url,'reasons':[],'paths':[]})
    if reason not in planned[url]['reasons']:planned[url]['reasons'].append(reason)
    if path not in planned[url]['paths']:planned[url]['paths'].append(path)
for e in m['entries']:
    for c in e['changes']:
        bv=c.get('primary_bvid') or r.get(e['path'],{}).get('primary_bvid')
        if bv:plan('https://api.bilibili.com/x/web-interface/view?bvid='+bv,c['kind'],e['path'])
for f in ['music/buzhisuoyun.md','music/lianchuishenyuan.md','music_non_luotianyi/wangyizhedezaoyu.md','suspicious_music/1282.md']:
    plan('https://api.bilibili.com/x/web-interface/view?bvid='+r[f]['primary_bvid'],'prior_named_singer_and_identity_defect',f)
for e in l.values():
    if e['path'].endswith('-2026.md') and e['path'].startswith('music/'):
        plan('https://api.bilibili.com/x/web-interface/view?bvid='+e['fields_after']['视频ID'],'new_official_record',e['path'])
for ident in [555999,240680,216747,711778]:
    plan('https://vocadb.net/api/songs/'+str(ident)+'?fields=Artists,Names,PVs','independent_database_object',str(ident))
for x in readj('acceptance-music-vocalist-segment-candidates.json'):
    plan('https://api.bilibili.com/x/web-interface/view?bvid='+x['bvid'],'all_85_reverse_vocal_credit_candidates',x['path'])
plan('https://vsinger.com/api/vsinger','official_character_identity','member:yan-he')
plan('https://api.bilibili.com/x/web-interface/card?mid=406948276','official_linked_profile_gender','member:yan-he')
def get(item):
    out=dict(item);attempts=[]
    for attempt in range(2):
        try:
            req=urllib.request.Request(item['url'],headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.bilibili.com/'})
            with urllib.request.urlopen(req,timeout=25) as resp:
                raw=resp.read();status=resp.status
            value=json.loads(raw.decode('utf-8-sig'))
            valid=status==200 and (value.get('code')==0 if '/x/web-interface/' in item['url'] else bool(value))
            attempts.append({'http_status':status,'bytes':len(raw),'valid':valid})
            if valid:
                out.update({'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'http_status':status,'raw_sha256':hashlib.sha256(raw).hexdigest(),'response':value,'valid':True});break
        except Exception as ex:attempts.append({'error':type(ex).__name__+': '+str(ex)})
    else:out['valid']=False
    out['attempts']=attempts
    return out
saved=OUT/'acceptance-music-final-fresh-sources.json'
existing={x['url']:x for x in json.loads(saved.read_text(encoding='utf-8'))['responses']} if saved.exists() else {}
todo=[item for item in planned.values() if item['url'] not in existing or not existing[item['url']].get('valid')]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    for x in pool.map(get,todo):existing[x['url']]=x
results=[]
for u,item in planned.items():
    x=existing[u];x['reasons']=list(dict.fromkeys(x.get('reasons',[])+item['reasons']));x['paths']=list(dict.fromkeys(x.get('paths',[])+item['paths']));results.append(x)
out={'as_of':'2026-11-29','independent_acceptance_source_requests':True,'planned_unique_endpoints':len(planned),'valid_endpoints':sum(x['valid'] for x in results),'responses':results}
(OUT/'acceptance-music-final-fresh-sources.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'planned':len(planned),'valid':out['valid_endpoints'],'new_requests_this_run':len(todo),'requests_total':sum(len(x['attempts']) for x in results),'failed':[{'url':x['url'],'attempts':x['attempts']} for x in results if not x['valid']]},ensure_ascii=False,indent=2))
