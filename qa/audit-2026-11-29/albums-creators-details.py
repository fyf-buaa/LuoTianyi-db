import importlib.util,json,sys,concurrent.futures,urllib.parse
from pathlib import Path
spec=importlib.util.spec_from_file_location("ac",Path(__file__).with_name("albums-creators-fetch.py"));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
OUT=Path(__file__).parent
def details(task):
 kind,i=task
 fields="Artists,Tracks,WebLinks,Names,Description" if kind=="albums" else "WebLinks,Names,Description"
 u=f"https://vocadb.net/api/{kind}/{i}?fields={fields}"
 return {"kind":kind,"id":i,"response":m.fetch(u)}
for src,kind in [("albums","albums"),("creators","artists")]:
 rows=json.loads((OUT/f"albums-creators-{src}-source-search.json").read_text(encoding="utf8"))
 tasks=sorted(set((kind,x["id"]) for r in rows for x in r["source_search"].get("data",{}).get("items",[])))
 results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  for i,r in enumerate(pool.map(details,tasks),1):
   results.append(r)
   if i%25==0:print(src,i,"/",len(tasks),flush=True)
 (OUT/f"albums-creators-{src}-details.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
 print(src,"DONE",len(tasks),flush=True)
