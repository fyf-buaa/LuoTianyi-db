from entities_collect import *
urls=[]
for t in ['苍穹(平行四界)','星尘(平行四界)','镜音铃·连','GUMI','洛天依','心华','妄想症Paranoia','三月雨(专辑)','Vsinger/演唱会','Vsinger(上海禾念)','Vsinger Live','洛天依/演出记录']:
    urls.append('https://zh.moegirl.org.cn/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','prop':'extracts','explaintext':1,'titles':t,'redirects':1}))
urls += ['https://www.crypton.co.jp/mp/pages/prod/vocaloid/cv01.jsp','https://www.crypton.co.jp/mp/pages/prod/vocaloid/rinlenv4x.jsp','https://www.crypton.co.jp/mp/pages/prod/vocaloid/lukav4x.jsp','https://piapro.net/pages/character','https://sonicwire.com/product/virtualsinger/special/superpack','https://www.ssw.co.jp/products/vocaloid6/megpoid/','https://www.ssw.co.jp/products/synth_v/megpoid/','https://vsinger.com/api/vsinger','https://vsinger.com/api/news','https://www.bilibili.com/video/BV1aC4y1h7HG','https://api.bilibili.com/x/web-interface/view?bvid=BV1aC4y1h7HG','https://api.bilibili.com/x/web-interface/view?bvid=BV1vh411Q7kL']
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: results=list(pool.map(get,urls))
print(json.dumps({'sources':len(results),'errors':sum('error' in x for x in results)},ensure_ascii=False))
