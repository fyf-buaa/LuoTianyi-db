"""Fresh independent exact-endpoint evidence retrieval for high-risk samples."""
import concurrent.futures
import datetime as dt
import json
from pathlib import Path
import re
import time
import requests

OUT=Path(__file__).resolve().parent
TZ=dt.timezone(dt.timedelta(hours=8))
def main():
    ledger=json.loads((OUT/'music-ledger.json').read_text(encoding='utf-8'))['entries']
    paths=['music/11-59-pm.md','music/21.md','music_non_luotianyi/yuhuibu.md',
           'music_non_luotianyi/xuelu.md','music/8-d.md','music/mibao-2.md',
           'music/chunalaiya.md','music/buhuji-2.md','music/buzhisuoyun.md',
           'music/bingjiaoshaonv.md','music/haibianchengpiano-ver.md',
           'music_non_luotianyi/zanhuarenjian.md']
    wanted=[r for r in ledger if r['path'] in paths or r.get('new_record')]
    special=next((r for r in ledger if r['entity']=='music:1282'),None)
    if special and special not in wanted: wanted.append(special)
    endpoints=[]
    for r in wanted:
        sid=next((m[1] for u in r.get('evidence_urls',[]) if (m:=re.search(r'vocadb\.net/S/(\d+)',u))),None)
        bvid=r['fields_after'].get('视频ID')
        if sid and bvid:
            endpoints += [
                {'path':r['path'],'kind':'original_video','url':'https://api.bilibili.com/x/web-interface/view?bvid='+bvid},
                {'path':r['path'],'kind':'catalog_song','url':f'https://vocadb.net/api/songs/{sid}?fields=Names,Artists,PVs,WebLinks'}]
    endpoints += [
        {'kind':'official_character_profile','url':'https://vsinger.com/api/vsinger'},
        {'kind':'official_character_account','url':'https://api.bilibili.com/x/web-interface/card?mid=406948276'},
        {'kind':'official_upload_account','url':'https://api.bilibili.com/x/web-interface/card?mid=36081646'}]
    seen=set();endpoints=[x for x in endpoints if not(x['url'] in seen or seen.add(x['url']))]
    def fetch(endpoint):
        results=[]
        for attempt in range(1,3):
            row={**endpoint,'attempt':attempt,'checked_at':dt.datetime.now(TZ).isoformat()}
            try:
                response=requests.get(endpoint['url'],headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.bilibili.com/' if 'bilibili.com' in endpoint['url'] else 'https://vocadb.net/'},timeout=25)
                row['http_status']=response.status_code
                try:row['response']=response.json()
                except ValueError:row['response_text']=response.text
                results.append(row)
                payload=row.get('response',{})
                if response.status_code==200 and not('bilibili.com' in endpoint['url'] and payload.get('code')!=0):break
            except Exception as err:
                row['error']=str(err);results.append(row)
            if attempt==1:time.sleep(0.5)
        return results
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        all_results=list(pool.map(fetch,endpoints))
    flat=[r for rows in all_results for r in rows]
    output={'as_of':'2026-11-29','selection_rationale':'Five added official records; corrected wrong BV/date; numeric/same-title identities; covers, duet/ensemble, remaster and piano versions; creator rename; longest removed prose with a precise secondary reference; official character gender and account identity. Exact endpoints were freshly requested by the independent reviewer, not counted from author caches.','distinct_endpoints':len(endpoints),'selected_music_records':len(wanted),'responses':flat}
    (OUT/'acceptance-music-fresh-sources.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for endpoint,attempts in zip(endpoints,all_results):
        r=attempts[-1];d=r.get('response',{});data=d.get('data',{})
        print(json.dumps({'kind':endpoint['kind'],'path':endpoint.get('path'),'url':endpoint['url'],'http':r.get('http_status'),'api_code':d.get('code'),'title':data.get('title',d.get('name')),'uid':data.get('owner',{}).get('mid'),'error':r.get('error')},ensure_ascii=False))
    print(json.dumps({'distinct_endpoints':len(endpoints),'music_records':len(wanted),'responses_including_retries':len(flat)},ensure_ascii=False))

if __name__=='__main__':main()
