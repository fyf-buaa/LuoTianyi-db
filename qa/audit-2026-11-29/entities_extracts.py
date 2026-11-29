from entities_collect import *

titles=['洛天依','言和','乐正绫','乐正龙牙','徵羽摩柯','墨清弦','星尘','心华','海伊','苍穹','赤羽','诗岸','初音未来','镜音铃','巡音流歌','GUMI','天钿','Vsinger','66CCFF','千年食谱颂','权御天下','普通DISCO','妄想症系列','三月雨','华哉有夏','LING聽','南北寻光','南北谐响诗','诺II：誓','夏末青春','声迹','中华少女','NOISE心噪音','THE GALLERY','时轮·刻痕','青','Starlit Whispers']
titles += ['洛天依十一周年生日会','洛天依十二周年生日会','洛天依十周年生日会','洛天依九周年生日会','Vsinger Live 2017','Vsinger Live 2020','BML-VR 2018','BML VR 2019','洛天依2025无限共鸣·流光协奏全息巡回演唱会']
urls=['https://zh.moegirl.org.cn/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','prop':'extracts','explaintext':1,'titles':t,'redirects':1}) for t in titles]
urls += ['https://zh.wikipedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','prop':'revisions','rvprop':'timestamp|content','rvslots':'main','titles':'洛天依','redirects':1}), 'https://www.vsinger.com/api/vsinger','https://www.vsinger.com/api/news']
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(get,urls))
print(json.dumps({'sources':len(results),'errors':sum('error' in x for x in results)},ensure_ascii=False))
