import json,re,sys,unicodedata,collections,gzip
from pathlib import Path
sys.stdout.reconfigure(encoding="utf8")
OUT=Path(__file__).parent;ROOT=OUT.parents[1]
def norm(s):return re.sub(r"[^\w\u4e00-\u9fff]","",unicodedata.normalize("NFKC",s)).casefold()
songs=[]
for p in OUT.glob("music-vocadb-artist1778-start*.json*"):
 d=json.loads(gzip.decompress(p.read_bytes()).decode("utf8") if p.suffix==".gz" else p.read_text(encoding="utf8"));songs+=d.get("response",{}).get("items",[])
artistsongs=collections.defaultdict(list)
for s in songs:
 for a in s.get("artists",[]):
  if a.get("artist"):artistsongs[a["artist"]["id"]].append(s)
primary={}
_mp=OUT/"music-bilibili-metadata.jsonl"
_mt=_mp.read_text(encoding="utf8") if _mp.exists() else gzip.decompress(_mp.with_suffix(".jsonl.gz").read_bytes()).decode("utf8")
for l in _mt.splitlines():
 try:d=json.loads(l)
 except:continue
 x=d.get("response",{}).get("data",{})
 if x.get("bvid"):primary[x["bvid"]]=x;primary[str(x["aid"])]=x
rows=json.loads((OUT/"albums-creators-creators-source-search.json").read_text(encoding="utf8"))
local=collections.defaultdict(list)
for cat in ["music","music_non_luotianyi","music_review","suspicious_music"]:
 for p in (ROOT/cat).glob("*.md"):
  t=p.read_text(encoding="utf-8-sig");refs=re.findall(r"creator:([A-Za-z0-9-]+)",t);title=re.search(r"^\| 曲名 \| (.+?) \|",t,re.M)
  if title:
   for ref in set(refs):local[ref].append(title.group(1))
results=[]
for row in rows:
 cands=[];slug=Path(row["path"]).stem
 for c in row.get("expanded_candidates",row["source_search"].get("data",{}).get("items",[])):
  names=[c.get("name","")]+[n["value"] for n in c.get("names",[])]
  exact=norm(row["query"]) in set(map(norm,names)) or row.get("identity_query_expansion",{}).get("reviewed_id")==c["id"]
  refs=local[slug];owned=[];linked=[];overlap=[]
  uids=set(re.findall(r"space.bilibili.com/(\d+)"," ".join(w["url"] for w in c.get("webLinks",[]))))
  for s in artistsongs[c["id"]]:
   snames=[s.get("name","")]+[n["value"] for n in s.get("names",[])]
   if set(map(norm,snames)) & set(map(norm,refs)):overlap.append({"id":s["id"],"name":s["name"]})
   for pv in s.get("pvs",[]):
    if pv.get("service")=="Bilibili" and str(pv.get("pvId")) in primary:
     b=primary[str(pv["pvId"])];rec={"song_id":s["id"],"name":s["name"],"bvid":b["bvid"],"title":b["title"],"owner":b["owner"],"description":b.get("desc","")}
     linked.append(rec)
     if str(b.get("owner",{}).get("mid")) in uids:owned.append(rec)
  cands.append({"id":c["id"],"name":c["name"],"artistType":c.get("artistType"),"exact_alias":exact,"aliases":names,"uids":sorted(uids),"local_title_matches":overlap[:10],"primary_owned":owned[:3],"primary_linked":linked[:3],"song_count":len(artistsongs[c["id"]])})
 results.append({"path":row["path"],"title":row["title"],"query":row["query"],"local_song_titles":refs[:5],"candidates":cands})
(OUT/"albums-creators-creator-identity-analysis.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
for i,r in enumerate(results):
 print(i,r["path"],[(c["id"],c["name"],c["artistType"],"exact",c["exact_alias"],"local",len(c["local_title_matches"]),"owned",len(c["primary_owned"]),"songs",c["song_count"]) for c in r["candidates"]])

