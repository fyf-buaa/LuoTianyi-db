from entities_collect import *
import html
items=[json.loads(p.read_text(encoding='utf-8')) for p in OUT.glob('*.json')]
s=next(x['content'] for x in items if '%E7%9B%B8%E5%85%B3%E6%B4%BB%E5%8A%A8' in x['url'])
links=[]
for block in re.findall(r'<(?:p|li)\b[^>]*>.*?</(?:p|li)>',s,re.S):
    txt=html.unescape(re.sub('<[^>]+>',' ',block)); txt=re.sub(r'\s+',' ',txt).strip()
    if not any(y in txt for y in ['2019','2020','2021','2022','2023','2024','2025','2026']): continue
    for u in re.findall(r'href="(https?[^"<>]+)"',block):
        if any(d in u for d in ['bilibili.com','cctv.com','weibo.com','yangshipin']): links.append({'context':txt,'url':html.unescape(u)})
(ROOT/'qa/audit-2026-11-29/entities-activity-links.json').write_text(json.dumps(links,ensure_ascii=False,indent=2),encoding='utf-8')
urls=[]
for x in links:
    bv=re.search(r'BV[A-Za-z0-9]{10}',x['url'])
    if bv: urls.append('https://api.bilibili.com/x/web-interface/view?bvid='+bv.group())
    elif 't.bilibili.com/' in x['url']: urls.append('https://api.bilibili.com/x/polymer/web-dynamic/v1/detail?id='+x['url'].rsplit('/',1)[-1])
    elif 'cctv.com' in x['url']: urls.append(x['url'])
urls+=['https://api.bilibili.com/x/web-interface/card?mid='+uid for uid in ['36081646','10878474','406948276','406948651']]
urls+=['https://music.163.com/api/artist/12679281','https://music.163.com/api/artist/30612775']
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: results=list(pool.map(get,list(dict.fromkeys(urls))))
print(json.dumps({'links':len(links),'requests':len(results),'errors':sum('error' in x for x in results)},ensure_ascii=False))
