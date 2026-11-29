import requests,re,json,time,concurrent.futures,sys,urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup
sys.stdout.reconfigure(encoding="utf8");OUT=Path(__file__).parent
rows=json.loads((OUT/"acceptance-entities-initial-snapshot.json").read_text(encoding="utf8"));urls=sorted(set(u for r in rows for u in re.findall(r'https?://[^\s)]+',r['text'])))
def get(u):
 rec={"url":u,"access_date":"2026-11-29"}
 try:
  r=requests.get(u,timeout=25);r.encoding="utf8";rec["http_status"]=r.status_code;rec["text"]=BeautifulSoup(r.text,"html.parser").get_text(" ",strip=True);rec["html"]=r.text
  if 'zh.moegirl.org.cn/' in u:
   title=urllib.parse.unquote(u.split('.cn/',1)[1]);au='https://zh.moegirl.org.cn/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','prop':'extracts','explaintext':1,'titles':title});a=requests.get(au,timeout=25);rec['extract_api_url']=au;rec['extract_api_response']=a.json()
 except Exception as e:rec['error']=str(e)[:250]
 time.sleep(.4);return rec
result=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for i,r in enumerate(pool.map(get,urls),1):
  result.append(r)
  if i%5==0:print(i,'/',len(urls),flush=True)
(OUT/'acceptance-entities-independent-sources.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');print('DONE',len(result),flush=True)
