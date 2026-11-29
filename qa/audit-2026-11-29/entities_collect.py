"""Read-only source collection and the pre-network structure inventory for entity audit."""
from pathlib import Path
import concurrent.futures, hashlib, json, re, urllib.request, urllib.parse

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'qa/audit-2026-11-29/entities-sources'
DIRS = 'core members timeline events performances merchandise media lore relationships fanworks fandom'.split()
OUT.mkdir(parents=True, exist_ok=True)
FILES = sorted(p for d in DIRS for p in (ROOT/d).glob('*.md'))

def get(url):
    key = hashlib.sha256(url.encode()).hexdigest()[:20]
    dest = OUT / (key + '.json')
    if dest.exists():
        saved=json.loads(dest.read_text(encoding='utf-8'))
        if 'error' not in saved: return saved
    result = {'url':url,'retrieved':'2026-11-29'}
    try:
        req = urllib.request.Request(urllib.parse.quote(url,safe=':/?=&%#|+'), headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=25) as res:
            result.update(status=res.status, final_url=res.url, content=res.read(4000000).decode('utf-8','replace'))
    except Exception as exc: result.update(error=str(exc))
    dest.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result

def wiki(title,site='https://zh.moegirl.org.cn'):
    return site+'/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','prop':'revisions','rvprop':'timestamp|content','rvslots':'main','titles':title})

rows=[]
for p in FILES:
    s=p.read_text(encoding='utf-8-sig')
    urls=list(dict.fromkeys(re.findall(r'https?://[^\s|)]+',s)))
    title=re.search(r'^## (.+)',s,re.M)
    rows.append({'file':p.relative_to(ROOT).as_posix(),'title':title.group(1) if title else p.stem, 'structure':{k: k in s for k in ['### 基本信息','### 描述','### 来源']},'urls':urls})
(ROOT/'qa/audit-2026-11-29/entities-structure.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':
    titles=['洛天依','言和','乐正绫','乐正龙牙','徵羽摩柯','墨清弦','星尘','心华','海伊','苍穹','赤羽','诗岸','初音未来','镜音铃·连','巡音流歌','GUMI','天钿','Vsinger','66CCFF','千年食谱颂','权御天下','普通DISCO','妄想症系列','三月雨','华哉有夏','LING聽','南北寻光','南北谐响诗','诺II：誓','夏末青春','声迹','中华少女','NOISE心噪音','THE GALLERY','时轮·刻痕','青','Starlit Whispers']
    urls=[wiki(t) for t in titles]+[wiki(t,'https://zh.wikipedia.org/w') for t in ['洛天依','言和','乐正绫','乐正龙牙','星尘_(虚拟歌手)','心华','五维介质','初音未来','镜音铃·连','巡音流歌','Megpoid']]
    urls+=['https://vsinger.com/api/vsinger','https://vsinger.com/api/news','https://vsinger.com/assets/index.a8f69b68.js']
    for row in rows:
        for u in row['urls']:
            if urllib.parse.urlparse(u).path not in ['', '/'] and 'bilibili.com/blackboard/topic-list' not in u and 'E:' not in u:
                urls.append(u)
    urls=list(dict.fromkeys(urls))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(get,urls))
    (ROOT/'qa/audit-2026-11-29/entities-source-index.json').write_text(json.dumps([{k:v for k,v in x.items() if k!='content'} for x in results],ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'files':len(rows),'sources':len(results),'http_ok':sum(x.get('status')==200 for x in results),'errors':sum('error' in x for x in results)},ensure_ascii=False))
