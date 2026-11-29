import json,re,sys,importlib.util,concurrent.futures
from pathlib import Path
spec=importlib.util.spec_from_file_location("ac",Path(__file__).with_name("albums-creators-fetch.py"));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);OUT=Path(__file__).parent
def read(n):return json.loads((OUT/n).read_text(encoding="utf8"))
extra=read("albums-creators-extra-search.json");items={"albums":{},"artists":{}}
for r in extra:
 for x in r["response"].get("data",{}).get("items",[]):items[r["kind"]][x["id"]]=x
album_map={"chaohuaxishi":18377,"chaohuaxishi-luotianyiyanhelezhenglingxinhuaxingchen":26083,"congzhongxiaoyingconformity":26484,"diantang":7965,"diantangiii":22580,"dianyindouju-vol":16262,"distortion-overdrive":18031,"fressia":23448,"game-theory-xinliboyi":35816,"gouhuobian":42514,"gududeqizhongxingtai":16263,"les-fleurs-du-mal-ezhihua":26423,"luotianyijianghudaoep":34535,"mibaolvren-isv":39756,"mibaolvren":47000,"moriendlessav-xingchendeng":29665,"nanbeixunguang-final-version":22683,"qiairensheng-love-elegia":26031,"renjian-luotianyiyanhelezhenglingxinhuaxingchen":23017,"shiluodejixiechengxufuzhidou":9299,"shuangxiang-lunhuiyuxingfu":15065,"shufengliu-wangchuanfenghualusv-chiyuhaiyishiancangqionginfinity":39891,"sizixilie":26482,"tianshiriji-featxingchen":30584,"tianshuixiangjiawunianzhongqiuji-yuexingshu":9706,"weishengvsong":27385,"wugengyezhi":35553,"xingjianwuyu":20098,"xingxinginfinity":12638,"xinyu-xinhua":32291,"xuanxie-catharsis-chuyinweilai":38229,"yudingdiaohe-yanhe":24882,"yuechurimu-xingcheninfinitychiyuyongyeminusmuxin":42207,"yueguangruqinjihua-shian":28577,"zaiqidongreaction":29463}
# Edition-specific download copy and remasters remain distinct; no forced merge.
artist_map={"akinuma-pqiuzhaop":182674,"dongguakeyp":175777,"evalia-aiwa":49745,"gridgezi":74495,"lemonjiazizhanghaozhuxiao":56321,"mounianyueri":118122,"muhuayuchungufengyinyueshe":200359,"qiguaileizi":117282,"qianyulingyun":114416,"rotbohnexiaodou":23379,"sihaiforesea":114643,"terminal-p":139998,"tongyetongye":21277,"xinglin-alleinallein-asharya-lin":115161,"zhoucun":7400,"zhuanyubanchep":76335}
tasks=[("albums",i) for i in set(album_map.values())]+[("artists",i) for i in set(artist_map.values())]
def get(task):
 kind,i=task;f="Artists,Tracks,WebLinks,Names,Description" if kind=="albums" else "WebLinks,Names,Description";return {"kind":kind,"id":i,"response":m.fetch(f"https://vocadb.net/api/{kind}/{i}?fields={f}")}
new=list(concurrent.futures.ThreadPoolExecutor(max_workers=3).map(get,tasks))
for src,kind,mp in [("albums","albums",album_map),("creators","artists",artist_map)]:
 rows=read(f"albums-creators-{src}-source-search.json");details=read(f"albums-creators-{src}-details.json");existing={r['id'] for r in details}
 details.extend(r for r in new if r['kind']==kind and r['id'] not in existing)
 for row in rows:
  slug=Path(row['path']).stem
  if slug in mp:
   i=mp[slug];row['identity_query_expansion']={'reviewed_id':i,'reason':'标题/旧拼写/版本/别名人工消歧，需继续结合声库与作品核实'};row['expanded_candidates']=[items[kind][i]]
 (OUT/f"albums-creators-{src}-details.json").write_text(json.dumps(details,ensure_ascii=False,indent=2),encoding='utf8')
 (OUT/f"albums-creators-{src}-source-search.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
(OUT/'albums-creators-reviewed-query-expansions.json').write_text(json.dumps({'albums':album_map,'creators':artist_map},ensure_ascii=False,indent=2),encoding='utf8')
print('enriched album identities',len(album_map),'creator identities',len(artist_map))
