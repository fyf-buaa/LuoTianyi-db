import json,re,time,concurrent.futures,requests,hashlib,sys
from pathlib import Path
from bs4 import BeautifulSoup
sys.stdout.reconfigure(encoding="utf8")
OUT=Path(__file__).parent
a=json.loads((OUT/"albums-creators-albums-details.json").read_text(encoding="utf8"))
urls=sorted(set(w["url"].strip() for x in a for w in x["response"].get("data",{}).get("webLinks",[]) if any(s in w["url"] for s in ["dizzylab.net/","bandcamp.com/album/","music.apple.com/"])))
def get(u):
 out={"url":u,"access_date":"2026-11-29"}
 for attempt in range(3):
  try:
   r=requests.get(u,timeout=20);r.encoding="utf8";out["status"]=r.status_code;out["text"]=BeautifulSoup(r.text,"html.parser").get_text(" ",strip=True);out["html"]=r.text;break
  except Exception as e:out["error"]=str(e)[:200];time.sleep(1)
 time.sleep(.2);return out
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for i,r in enumerate(pool.map(get,urls),1):
  results.append(r)
  if i%10==0:print(i,"/",len(urls),flush=True)
(OUT/"albums-creators-albums-primary-pages.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
print("DONE",len(results),flush=True)
