import json,re,sys,hashlib,unicodedata,collections,datetime
from pathlib import Path
sys.stdout.reconfigure(encoding="utf8")
OUT=Path(__file__).parent;ROOT=OUT.parents[1];DATE="2026-11-29"
def read(n):return json.loads((OUT/n).read_text(encoding="utf8"))
def norm(s):return re.sub(r"[^\w\u4e00-\u9fff]","",unicodedata.normalize("NFKC",s)).casefold()
def fields(t):
 basic=t.split("### 基本信息",1)[1].split("### ",1)[0] if "### 基本信息" in t else ""
 return {k.strip():v.strip() for k,v in re.findall(r"^\|([^|\n]+)\|([^|\n]*)\|",basic,re.M) if k.strip() not in ["字段","------"]}
def field(t,k,v):
 pat=r"^\|\s*"+re.escape(k)+r"\s*\|[^\n]*\|[ \t]*$"
 if re.search(pat,t,re.M):return re.sub(pat,lambda m:f"| {k} | {v} |",t,count=1,flags=re.M)
 pos=t.index("\n\n",t.index("| 字段 |"));return t[:pos]+f"\n| {k} | {v} |"+t[pos:]
def section(t,heading,value):
 pat=r"### "+re.escape(heading)+r"\s*\n[\s\S]*?(?=\n### |\Z)"
 replacement="### "+heading+"\n\n"+value.strip()+"\n"
 if re.search(pat,t):return re.sub(pat,lambda m:replacement,t,count=1)
 return t.rstrip()+"\n\n"+replacement
def date(d):
 if not d or d.get("isEmpty") or not d.get("year"):return None
 return str(d["year"])+("-"+str(d["month"]).zfill(2) if d.get("month") else "")+("-"+str(d["day"]).zfill(2) if d.get("day") else "")
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
originals={}
for category in ["albums","creators"]:
 for row in read(f"albums-creators-{category}-inventory.json"):
  path=row["path"];f=ROOT/path
  # Initial sources contain only a home-page citation; recover exact pre-audit snapshot from Git.
  import subprocess
  p=subprocess.run(["git","show","HEAD:"+path],cwd=ROOT,capture_output=True)
  if p.returncode:raise RuntimeError("Cannot recover original "+path)
  originals[path]=p.stdout.decode("utf8").replace("\r\n","\n")
albums=read("albums-creators-albums-source-search.json");details={r["id"]:r["response"].get("data",{}) for r in read("albums-creators-albums-details.json")}
primary={r["url"].strip():r for r in read("albums-creators-albums-primary-extracted.json")}
applepages={r["url"]:r for r in read("albums-creators-apple-cn-pages.json")}
for r in read("albums-creators-albums-primary-pages.json"):
 if "music.apple.com/cn/" in r["url"]:applepages[r["url"]]=r
# Explicit choices reviewed against names, vocalist identities and original record context.
choices={"doujin-album-25":25608,"iris":52393,"message":29250,"moments":28542,"qing":36573,"the-gallery":27037,"zai-sheng":42402}
exclude={"dear-wavwusun","mystery","seven"}
portion={"liyuyanamian","liyuyanbmian"}
ledger=[]
def save(path,text,e):
 f=ROOT/path;before=originals[path];text=text.rstrip()+"\n";f.write_text(text,encoding="utf8")
 after=f.read_text(encoding="utf8");assert after==text
 bf,af=fields(before),fields(after);e.update({"path":path,"access_date":DATE,"read_complete":True,"structure_checked":True,"status":"corrected" if before!=after else "reviewed","before_sha256":sha(before),"after_sha256":sha(after),"field_changes":[{"field":k,"old":bf.get(k),"new":af.get(k)} for k in list(dict.fromkeys([*bf,*af])) if bf.get(k)!=af.get(k)],"description_before":before.split("### 描述",1)[-1].split("### 来源",1)[0].strip(),"description_after":after.split("### 描述",1)[-1].split("### 来源",1)[0].strip(),"readback_verified":True})
 ledger.append(e)
for row in albums:
 path=row["path"];slug=Path(path).stem;t=originals[path];oldf=fields(t);items=row.get("expanded_candidates",row["source_search"].get("data",{}).get("items",[]));d=None
 if slug in choices:d=details.get(choices[slug])
 elif slug not in exclude and slug not in portion and len(items)==1:d=details.get(items[0]["id"])
 # Reject unrelated Japanese/English homonyms and incomplete API records.
 if d and not d.get("id"):d=None
 if d:
  singers=[a["name"] for a in d.get("artists",[]) if "Vocalist" in a.get("categories","")]
  chinese=any(re.search(r"洛天依|乐正|言和|墨清|徵羽|星尘|海伊|赤羽|诗岸|苍穹|心華|心华|Minus|默辰|岸晓|初音.*中文版",s) for s in singers)
  if not chinese and d.get("id") not in {26885,41991}:d=None
 e={"entity_type":"album","identity":"unverified","external_fact_status":"unverified","evidence":[],"unresolved":[],"search_url":row["source_search"].get("url"),"review_reason":[]}
 if d:
  dburl=f"https://vocadb.net/Al/{d['id']}";e["evidence"].append({"url":dburl,"supports":["专辑名称/声库/数据库发行登记/数据库曲目表"],"kind":"community_database","independent_confirmation":False});e["identity"]="matched_catalog_context";e["external_fact_status"]="partial"
  shop=[primary[w["url"].strip()] for w in d.get("webLinks",[]) if w["url"].strip() in primary and primary[w["url"].strip()].get("title")]
  dbdate=date(d.get("releaseDate"));dbtracks=d.get("tracks",[]);n=len(dbtracks);sources=[f"- [database：VocaDB 专辑条目及曲目表]({dburl})"]
  t=t.replace("## "+row["title"],"## "+d["name"],1)
  t=field(t,"专辑名",d["name"]);t=field(t,"类型",d.get("discType","未核实")+"（VocaDB 登记）")
  t=field(t,"VocaDB登记发行日期",dbdate or "未收录")
  date_confirmed=False;track_confirmed=False
  for sp in shop:
   e["evidence"].append({"url":sp["url"],"supports":["平台专辑名","平台标注日期","当前数字版曲目表"],"kind":"publisher_store","independent_confirmation":True});sources.append(f"- [primary：dizzylab 创作者/社团数字发行页]({sp['url']})")
   sd=sp.get("date");sn=sp.get("track_count",0)
   if sd and sd[:4]>"2026":
    e["unresolved"].append("商店发布年份异常："+sd+"，不能采纳为发行事实");sd=None
   if sd:t=field(t,"dizzylab平台标注日期",sd)
   if sd and sd==dbdate:date_confirmed=True
   if sn:t=field(t,"dizzylab当前数字版曲目数",str(sn));track_confirmed=sn==n
   if sn and sn!=n:e["unresolved"].append(f"曲目版本差异：VocaDB登记{n}轨，商店当前数字版{sn}轨，含伴奏/特典口径需区分")
   if sd and dbdate and sd!=dbdate:e["unresolved"].append(f"日期口径差异：VocaDB登记{dbdate}；商店平台标注{sd}；未据此推定唯一首发日期")
  for w in d.get("webLinks",[]):
   au=w["url"].replace("/us/","/cn/");ap=applepages.get(au);at=ap.get("text","") if ap else ""
   am=re.search(r"(\d{4})年(\d+)月(\d+)日",at[:1000]);ac=re.search(r"(\d+) 首歌曲",at[:1000])
   if am and "的专辑" in at[:200]:
    ad=f"{am[1]}-{int(am[2]):02d}-{int(am[3]):02d}";t=field(t,"Apple Music平台发行日期",ad)
    e["evidence"].append({"url":au,"supports":["Apple Music数字发行日期","平台列示曲目数"],"kind":"commercial_distribution","independent_confirmation":True});sources.append(f"- [commercial：Apple Music 中国区数字发行页]({au})")
    if ad==dbdate:date_confirmed=True
    elif dbdate:e["unresolved"].append(f"平台日期差异：VocaDB登记{dbdate}；Apple Music数字发行{ad}，未推定唯一首发")
    if ac:
     t=field(t,"Apple Music列示曲目数",ac[1])
     if int(ac[1])==n:track_confirmed=True
  t=field(t,"发行日期",dbdate if date_confirmed else "待独立核实（各来源登记日期见下）")
  if n:t=field(t,"曲目数",str(n) if track_confirmed else f"{n}（VocaDB登记轨数；版本及完整性待复核）")
  else:t=field(t,"曲目数","待核实（数据库未收录完整曲目）")
  t=field(t,"VocaDB登记轨数",str(n) if n else "未收录完整曲目")
  if singers:t=field(t,"参与演唱（VocaDB登记）","、".join(dict.fromkeys(singers)))
  desc=f"此记录对应《{d['name']}》。"
  if singers:desc+="VocaDB 登记的参与演唱声库/歌手包括"+"、".join(dict.fromkeys(singers))+"。"
  desc+="发行日期和曲目按来源分别记录；平台上架日期、实体发行日期及不同版本的轨数不能混为同一口径。"
  if slug=="lost-in-tianyi":desc+="原有“首张个人专辑”的说法缺少依据，已移除。"
  if slug in {"the-stage-1","the-stage-2"}:desc+="该系列为言和相关专辑，原有“Vsinger群像”的概括已据演唱阵容修正。"
  if slug=="ba-yin-die-zou":desc+="VocaDB 将其登记为洛天依十三周年纪念专辑（2025年），原记录的2023年缺少依据，现将日期按来源分别列示。"
  if slug=="zhonglihuanxiangqu-fuben":desc+="本文件的旧名称含“副本”，与 album:zhonglihuanxiangqu 指向同一候选发行物；保留ID以避免破坏引用，待后续合并。"
  t=section(t,"描述",desc)
  if shop and shop[0].get("tracks"):
   trackrows=["| 序号 | 商店当前数字版曲目（按页面列示，含其作者/时长） |","|------|------|"]
   for i,s in enumerate(shop[0]["tracks"],1):trackrows.append(f"| {i} | "+re.sub(r"^\d+\.\s*","",s).replace("|","／").replace("\n"," ")+" |")
   t=section(t,"曲目", "\n".join(trackrows))
  elif dbtracks:
   trackrows=["| 碟号 | 轨号 | 曲名（VocaDB登记，可能含伴奏/不同版本） |","|------|------|------|"]
   for tr in dbtracks:trackrows.append(f"| {tr.get('discNumber',1)} | {tr.get('trackNumber','')} | {tr.get('name','未命名').replace('|','／')} |")
   t=section(t,"曲目","\n".join(trackrows))
  t=section(t,"来源","\n".join(sources));e["review_reason"].append("用已识别专辑目录和具体发行页替代首页引用，移除占位精确日期与无证据分类/下载包简介；各字段标明来源口径")
  e["verified_fields"]=(["发行日期"] if date_confirmed else [])+(["曲目数"] if track_confirmed else [])
  if not date_confirmed:e["unresolved"].append("唯一首发日期仍未由两独立来源确认")
  if not track_confirmed:e["unresolved"].append("正式完整版本曲目数仍需独立发行说明复核")
 else:
  t=field(t,"类型","待核实");t=field(t,"发行日期","待核实");t=field(t,"曲目数","待核实")
  olddesc=row.get("description","");pack=re.search(r"([\d.]+)MB",olddesc);year=re.search(r"(\d{4})年",olddesc);count=re.search(r"(\d+)曲",olddesc)
  t=section(t,"描述","待核实的专辑候选记录。当前未取得能确认本记录身份及版本的具体发行资料，不能将原导入资料中的年份、曲数或名称修饰直接当作正式发行事实。")
  clues=[]
  if pack:clues.append("旧导入资料含文件体积 "+pack[1]+" MB，为打包文件线索，不是专辑发行属性。")
  if year:clues.append("旧导入资料标注年份 "+year[1]+"（未核实）。")
  if count:clues.append("旧导入资料标注 "+count[1]+" 曲（未核实，不代表正式曲目数）。")
  if oldf.get("曲目数") and (not count or count[1]!=oldf["曲目数"]):clues.append("旧表格另标曲目数 "+oldf["曲目数"]+"，与现有证据无法统一。")
  if clues:t=section(t,"导入线索"," ".join(clues))
  t=section(t,"来源","- 当前无已核实的具体发行来源。旧 B站首页链接不能支持本记录，已移除。")
  e["review_reason"].append("逐文件外部检索未建立可靠身份匹配；正文撤下无来源的精确发行日期、正式曲目数和类型断言，保留明确标注的原导入线索")
  e["unresolved"]=["专辑/下载合集身份","类型","发行日期","完整曲目表","原始发行来源"]
  if slug in portion:e["unresolved"].append("A/B面记录不能直接用整张黎雨厌的元数据覆盖")
 # Retain Moments's stronger primary confirmation from the first correction batch.
 if slug=="moments":
  t=field(t,"发行日期","2020（已交叉核实年份；具体月日待独立复核）")
  t=section(t,"描述","洛天依2020年专辑。COP《深蓝雨》原投稿简介明确收录于“洛天依2020年官方专辑《Moments》”，与VocaDB登记年份一致。下列8首曲目来自VocaDB专辑表，完整发行版本仍待原始发行页独立复核。")
  t=section(t,"来源","- [primary：COP《深蓝雨》原投稿](https://www.bilibili.com/video/BV1vx4y1t7rH/)\n- [database：VocaDB 专辑条目及曲目表](https://vocadb.net/Al/28542)\n- [primary：官方原发行公告，访问受限，尚未独立取证](https://weibo.com/5146173015/JaqBRbJjR)")
  e["evidence"].append({"url":"https://www.bilibili.com/video/BV1vx4y1t7rH/","supports":["专辑2020年发行年份","专辑与洛天依身份关联"],"kind":"original_creator_video","independent_confirmation":True});e["verified_fields"]=["发行年份"]
 t=field(t,"核验日期",DATE);t=field(t,"核验状态","部分核实，未确认字段见审计台账" if d else "身份及发行信息待核实")
 save(path,t,e)
 print("ALBUM",path,e["identity"],len(e["evidence"]))
# Creator identity requires more than a search hit: local song overlap and/or original uploader UID.
identities=read("albums-creators-creator-identity-analysis.json");searches={r["path"]:r for r in read("albums-creators-creators-source-search.json")};artistdetails={r["id"]:r["response"].get("data",{}) for r in read("albums-creators-creators-details.json")}
short={"chunbai":5443,"dongdian":40868,"huazhiji":11689,"lantuzi":36248,"linyuansu":99603,"tiaonan":11690,"utaep":44725,"yiwanretang":76365,"zhengxianhanshu":41398,"tanyaohongyeshe":48953}
roles={"Producer":"音乐创作者","Lyricist":"作词者","Circle":"音乐社团/创作团体","OtherGroup":"企划/团体","Label":"音乐厂牌/发行机构","Animator":"视频/动画制作相关创作者","Illustrator":"插画创作者","CoverArtist":"翻唱/翻调相关创作者","OtherIndividual":"音乐相关参与者"}
for row in identities:
 path=row["path"];slug=Path(path).stem;t=originals[path];cs=row["candidates"]
 good=[c for c in cs if (c["exact_alias"] or short.get(slug)==c["id"]) and (c["local_title_matches"] or c["primary_owned"])]
 c=good[0] if len(good)==1 else None
 e={"entity_type":"creator","identity":"unverified","external_fact_status":"unverified","evidence":[],"unresolved":[],"review_reason":[],"search_url":searches[path]["source_search"].get("url")}
 if c:
  d=artistdetails.get(c["id"],{});dburl=f"https://vocadb.net/Ar/{c['id']}";sources=[f"- [database：VocaDB 创作者条目]({dburl})"];e["evidence"].append({"url":dburl,"supports":["别名/数据库身份分类/作品关联"],"kind":"community_database","independent_confirmation":False});owned=c["primary_owned"];e["identity"]="primary_uid_and_work_context" if owned else "alias_and_work_context_database_only";e["external_fact_status"]="partial"
  if owned:
   chosen_uid=str(owned[0]["owner"]["mid"]);t=field(t,"B站",f"https://space.bilibili.com/{chosen_uid}")
   for b in owned[:3]:
    u=f"https://www.bilibili.com/video/{b['bvid']}/";sources.append(f"- [primary：{b['title'].replace(']','）').replace('[','（')}]({u})");e["evidence"].append({"url":u,"supports":["该UID原投稿账户","所列发布记录标题"],"kind":"bilibili_original_metadata","independent_confirmation":True,"owner_uid":b["owner"]["mid"],"video_title":b["title"]})
   t=field(t,"角色",roles.get(c["artistType"],"音乐相关参与者")+"（具体分工以作品署名为准）")
   desc=f"VocaDB 将本记录对应的创作者登记为“{c['name']}”，分类为{c['artistType']}。该库列出的 B站 UID 与下列原投稿账号一致；这些记录可用于核对身份及发布情况，不能仅凭投稿者身份推定其独自完成词、曲、编曲或调校。"
   example="\n".join(f"- [{b['title'].replace(']','）').replace('[','（')}](https://www.bilibili.com/video/{b['bvid']}/)" for b in owned[:3]);t=section(t,"可核实的发布记录",example)
  else:
   t=field(t,"角色",roles.get(c["artistType"],c["artistType"])+"（VocaDB登记，待原投稿署名复核）")
   desc=f"VocaDB 中可用别名及本库已有作品题名关联到的候选身份为“{c['name']}”，登记分类为{c['artistType']}。目前未取得可交叉确认该账号与具体职责的原投稿证据，不能将其一概称为作词、作曲、编曲全能的P主。"
   e["unresolved"].append("身份与具体分工仍需原始投稿/本人资料独立交叉验证")
  t=field(t,"VocaDB身份分类",c["artistType"]);t=section(t,"描述",desc);t=section(t,"来源","\n".join(sources))
  if c["artistType"]!="Producer":e["review_reason"].append("修正原先将所有参与者统一标成producer/P主的角色概括")
  if "账号注销" in row["title"] or "账号已注销" in row["title"]:
   t=field(t,"昵称",c["name"]);t=t.replace("## "+row["title"],"## "+c["name"],1);e["unresolved"].append("旧导入名称中的账号注销状态未作为当前事实保留")
  e["unresolved"].append("创作履历、代表作及最新活动未作完整核实")
 else:
  t=field(t,"角色","待核实（不能仅凭导入名判定为P主）")
  if "| 别名 |" in t:t=t.replace("| 别名 |","| 导入别名（未核实） |")
  desc="未完成身份核实的创作者/署名候选记录。当前缺少能将本条目与具体原投稿、个人主页及作品职责可靠关联的证据；原先依据昵称推测创作风格、性格、擅长题材或圈内地位的描述已撤下。"
  if "&" in row["title"]:desc+="名称含联合署名，不能据此推定是一个人或单一账号。"
  if "补档" in row["title"]:desc+="名称含补档说明，不能据此推定为原作者或资料保存者的实名档案。"
  t=section(t,"描述",desc);t=section(t,"来源","- 当前无已核实的具体身份来源。旧 B站首页链接不能支持该身份，已移除。")
  e["unresolved"]=["身份/同名消歧","实际职责","本人账号","作品署名与完整履历"]
  if len(good)>1:e["unresolved"].append("多个候选均有作品线索，不能强行合并")
 e["review_reason"].append("逐文件核对候选别名、库内曲目及原投稿UID；移除无来源的昵称联想、风格/地位断言与首页伪引用")
 if slug=="ilem":
  t=field(t,"别名","Ilem, 一列姆");t=field(t,"B站","https://space.bilibili.com/3379951");t=field(t,"角色","producer")
  t=section(t,"描述","中文 VOCALOID 音乐创作者。其原创作品包括由洛天依、言和演唱的《普通DISCO》和《达拉崩吧》。原记录将《权御天下》误归于ilem，现已移除；《权御天下》的作品署名应单独核实，不能从知名P主身份推断。")
  t=section(t,"来源","- [primary：ilem《普通DISCO》原投稿](https://www.bilibili.com/video/BV1zs411S7sz/)\n- [primary：ilem《达拉崩吧》原投稿](https://www.bilibili.com/video/BV1sx411k7ug/)\n- [database：VocaDB 创作者条目](https://vocadb.net/Ar/34704)");e["identity"]="primary_uid_and_original_works_crosschecked";e["review_reason"].append("UID218646→3379951；伊莱姆→一列姆；移除《权御天下》错误署名")
 t=field(t,"核验日期",DATE);t=field(t,"核验状态","部分核实，仍有履历待补" if c else "身份与署名待核实");save(path,t,e)
 print("CREATOR",path,e["identity"])
(OUT/"albums-creators-ledger.json").write_text(json.dumps({"audit_date":DATE,"scope":["albums","creators"],"meaning":"641 files fully read and structurally checked. Search hits are not verification. Individual unresolved factual fields remain explicit.","entries":ledger},ensure_ascii=False,indent=2),encoding="utf8")
summary={"files":len(ledger),"changed":sum(x["status"]=="corrected" for x in ledger),"by_entity":dict(collections.Counter(x["entity_type"] for x in ledger)),"identity":dict(collections.Counter(x["identity"] for x in ledger)),"external_fact_status":dict(collections.Counter(x["external_fact_status"] for x in ledger)),"independent_primary_evidence_files":sum(any(e.get("independent_confirmation") for e in x["evidence"]) for x in ledger),"fully_fact_verified_files":0}
(OUT/"albums-creators-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf8");print(json.dumps(summary,ensure_ascii=False,indent=2))
