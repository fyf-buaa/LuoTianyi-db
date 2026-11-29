import requests,json,re,time,sys,concurrent.futures,urllib.parse,unicodedata,hashlib,tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent
CACHE=Path(tempfile.gettempdir())/"luotianyi-albums-creators-20261129"
CACHE.mkdir(exist_ok=True)

def key(s):
 return re.sub(r"[^\w\u4e00-\u9fff]", "", unicodedata.normalize("NFKC",s)).casefold()
def query_for(row,kind):
 title=row["title"].strip()
 if kind=="albums":
  title=re.split(r"--| - |（|\(|【|\[|\{",title)[0].strip()
  title=re.sub(r"[：:]$", "", title)
 else:
  title=re.split(r"（|\(|【|\[",title)[0].strip()
 return title
def fetch(url):
 f=CACHE/(hashlib.sha256(url.encode()).hexdigest()+".json")
 if f.exists():return json.loads(f.read_text(encoding="utf8"))
 record={"url":url}
 for attempt in range(3):
  try:
   r=requests.get(url,timeout=30,headers={"User-Agent":"LuoTianyiDB-fact-audit/1.0 (public metadata verification)"})
   record["http_status"]=r.status_code
   if r.status_code in (429,403,412):
    record["error"]="rate_or_access_block";break
   r.raise_for_status();record["data"]=r.json();break
  except Exception as e:
   record["error"]=type(e).__name__+": "+str(e)[:200]
   if attempt<2:time.sleep(1+attempt)
 f.write_text(json.dumps(record,ensure_ascii=False),encoding="utf8")
 time.sleep(.25)
 return record
def process(row,kind):
 q=query_for(row,kind); url="https://vocadb.net/api/"+kind+"?"+urllib.parse.urlencode({"query":q,"nameMatchMode":"Exact","fields":"Names,WebLinks,Description","maxResults":20})
 result=fetch(url);row=dict(row);row["query"]=q;row["source_search"]=result
 return row
if __name__=="__main__":
 for kind in ["albums","creators"]:
  rows=json.loads((OUT/f"albums-creators-{kind}-inventory.json").read_text(encoding="utf8"))
  endpoint="artists" if kind=="creators" else kind
  results=[]
  with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
   for i,result in enumerate(pool.map(lambda r:process(r,endpoint),rows),1):
    results.append(result)
    if i%25==0:print(kind,i,"matched",sum(bool(r["source_search"].get("data",{}).get("items")) for r in results),flush=True)
  (OUT/f"albums-creators-{kind}-source-search.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
  print(kind,"DONE",len(results),"matched",sum(bool(r["source_search"].get("data",{}).get("items")) for r in results),flush=True)
