import json,importlib.util,urllib.parse,concurrent.futures,re,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location("ac",Path(__file__).with_name("albums-creators-fetch.py"));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
OUT=Path(__file__).parent
queries={"albums":['朝花夕拾','吹玉','初心','Conformity','忆香','Dear：致亲爱之人','殿堂','殿堂3','电音斗剧','Distortion','独术','Freesia','Game Theory','篝火边','Saligia','11号狂怒者','Lunatic','九光年宇宙','Les Fleurs','Love Theory','江湖道','秘宝旅人','末日','南北寻光','NOISE','奇爱人生','人·間','失落的机械城','双向','数风流','肆自','天依游学记','甜食日记','月行书','忘川','唯声','我和我记忆里的地方','五更','夏末青春','夏日应时而至','星·间物语','星砂','行星','心语','Catharsis','言青','依睐','以念之名','异色合鸣','遇定调和','月初日暮','月光入侵计划','予你成光','YUo','与依梦','再启动','重力幻想曲'],"artists":['AkiNuma','白糖の正义铃','魔法汐の正义铃','ColdWarmKite','冬瓜Key','Evalia','Grid','湫刀鱼','卡米亚','lemon夹子','李阿充','潋兮','泠语','离真','鸾音鹤信','绿叶歌颂者','玛尔芙塔','梦竞','Mineways','Morean','某年月日','暮华语春','Newbiao','Orange Soda','扑克','铅笔酱','奇怪雷子','千羽凌云','清风Sunny','青森灼柳','七夜月','雨观','rainy_roC','Regretful Love','RotBohne','深蓝猫','玄晴','失量中子弹','四海','斯哲','谭朝月','Terminal','TM丶桑桑','桐叶','忘川风华录','维弟','微凉浩浩','围巾君','夏玖菜','星凛','ChiliChill','雨狸','delap','云龙军惠','杨咩秋','JUSF周存','昼眠','半彻P']}
def do(task):
 kind,q=task;u='https://vocadb.net/api/'+kind+'?'+urllib.parse.urlencode({'query':q,'nameMatchMode':'Auto','fields':'Names,WebLinks,Description','maxResults':10});return {'kind':kind,'query':q,'response':m.fetch(u)}
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for i,r in enumerate(pool.map(do,[(k,q) for k,qs in queries.items() for q in qs]),1):
  results.append(r)
  if i%20==0:print(i,flush=True)
(OUT/'albums-creators-extra-search.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8');print('DONE',len(results),flush=True)
