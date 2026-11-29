import json,requests,re,concurrent.futures,sys,time
from pathlib import Path
from bs4 import BeautifulSoup
sys.stdout.reconfigure(encoding="utf8");OUT=Path(__file__).parent
rows=json.loads((OUT/"albums-creators-albums-primary-pages.json").read_text(encoding="utf8"));urls=sorted(set(r["url"].replace("/us/","/cn/") for r in rows if "music.apple.com/us/" in r["url"]))
def get(u):
 try:
  r=requests.get(u,timeout=20);r.encoding="utf8";s=BeautifulSoup(r.text,"html.parser");return {"url":u,"status":r.status_code,"text":s.get_text(" ",strip=True),"access_date":"2026-11-29"}
 except Exception as e:return {"url":u,"error":str(e)}
results=list(concurrent.futures.ThreadPoolExecutor(max_workers=3).map(get,urls));(OUT/"albums-creators-apple-cn-pages.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
for r in results:print(r["url"],r.get("text","")[:400])
