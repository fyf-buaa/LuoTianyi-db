from pathlib import Path
import json,re,hashlib
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'qa/audit-2026-11-29'
LEDGER=OUT/'entities-ledger.json'
ledger=json.loads(LEDGER.read_text(encoding='utf-8')) if LEDGER.exists() else {}
MG='https://zh.moegirl.org.cn/'
WP='https://zh.wikipedia.org/wiki/'
OFF='https://vsinger.com/vsinger'
ACT=MG+'上海禾念信息科技有限公司/相关活动'

def sources(s,urls):
    base=s.split('### 来源')[0].rstrip()
    return base+'\n\n### 来源\n\n'+'\n'.join('- ['+label+']('+url+')' for label,url in urls)+'\n'

def field(s,key,value):
    pat=r'^\| '+re.escape(key)+r' \|.*\|$'
    row='| '+key+' | '+value+' |'
    if re.search(pat,s,re.M): return re.sub(pat,lambda m:row,s,flags=re.M)
    pos=s.find('\n\n',s.find('| 字段 |'))
    return s[:pos]+'\n'+row+s[pos:]

def revise(file,changes=None,desc=None,urls=None,reason='',status='部分核实',issues=None,title=None):
    p=ROOT/file; old=p.read_text(encoding='utf-8-sig'); s=old
    if title:
        if re.search(r'^## ',s,re.M): s=re.sub(r'^## .+$',lambda m:'## '+title,s,count=1,flags=re.M)
        else: s=s.replace(s.splitlines()[0],s.splitlines()[0]+'\n## '+title,1)
    if changes:
        for k,v in changes.items(): s=field(s,k,v)
    if desc is not None:
        if '### 描述' in s: s=re.sub(r'### 描述\s*.*?(?=\n### |\Z)',lambda m:'### 描述\n\n'+desc+'\n',s,flags=re.S)
        else: s=s.replace('### 来源','### 描述\n\n'+desc+'\n\n### 来源')
    if urls: s=sources(s,urls)
    if s!=old: p.write_text(s,encoding='utf-8')
    prior=ledger.get(file,{})
    ledger[file]={'file':file,'structure_review':'complete','fact_review':status,'reviewed_at':'2026-11-29','changed':s!=old or prior.get('changed',False),'change_reason':reason or prior.get('change_reason',''),'sources':[u for _,u in urls] if urls else prior.get('sources',[]),'remaining_issues':issues or [],'sha256':hashlib.sha256(s.encode()).hexdigest()}
    LEDGER.write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding='utf-8')

def mg(t): return ('moegirl',MG+t)
def wp(t): return ('wikipedia',WP+t)
def off(): return ('official_character_profiles',OFF)

revise('core/luo-tian-yi.md',{'声源':'山新（中文及日语 Normal）；鹿乃（V4 日语 Sweet）','声库版本':'VOCALOID 3 中文（2012-07-12）；VOCALOID 4 中文 萌/凝（2017-12-30）；VOCALOID 4 日语 Normal/Sweet（2018-05-21）；VOCALOID 5 中文 萌/凝/婉（正式发售日期存在来源冲突，见描述）；ACE AI（2022-08-27 公测，2023-10-16 正式版）；X Studio AI（2024-01-16 公测）；另有舞台 Talk 合成语音'},
 '洛天依是上海禾念信息科技有限公司旗下 Vsinger 虚拟歌手，首款中文 VOCALOID 声库于2012年7月12日发行。官方角色资料为15岁、身高156cm、生日7月12日、代表色 #66CCFF，性格感性、温柔而坚强，音之精灵为天钿。原始 VCP 动画及设定集的异世界故事属于早期作品背景，应与当前艺人档案区分。歌声库的主要声源为山新，V4日语 Sweet 由鹿乃提供声音；舞台互动还使用合成语音。2021年2月11日参演总台春晚《听我说》。\n\nV5正式发售日存在来源冲突：萌娘百科记为2022年10月14日，中文维基百科记为2023年2月11日；在找到原始发售公告前不将两者混作同一确定日期。声库测试、开放兑换和正式发售亦分别记录。',
 [off(),mg('洛天依'),wp('洛天依'),('official_spring_gala','https://vsinger.com/news/28')], '修正声源遗漏；区分角色设定/舞台语音；删除无出处8000首统计及山新截止年份；标出V5日期来源冲突','部分核实', ['V5正式发售日需原始公告消歧'])

member_data={
 'cang-qiong':({'年龄':'18','生日':'未设定；首版声库发布日期为2019-06-28','声库版本':'Synthesizer V 初代（2019-06-28）；Synthesizer V Studio 标准声库（2020-06-27）','与洛天依关系':'other','声源':'Kinoko蘑菇'},'苍穹是平行四界（北京福托科技开发有限责任公司）五维介质企划的虚拟歌手，角色为18岁、身高175cm的温柔大姐姐，浅绿发、青绿瞳，声源为Kinoko蘑菇。初代Synthesizer V声库于2019年6月28日发布，第二代标准声库于2020年6月27日发布。与洛天依分属不同企划；未见双方官方朋友关系设定。','苍穹(平行四界)'),
 'chi-yu':({'年龄':'17','生日':'未设定；首版声库发布日期为2019-04-19','声库版本':'Synthesizer V 初代（2019-04-19）；Synthesizer V Studio 标准声库（2020-06-27）','与洛天依关系':'other','声源':'呦猫UNEKO'},'赤羽是平行四界五维介质企划的虚拟歌手，角色为17岁、身高158cm，声源为呦猫UNEKO。初代Synthesizer V声库于2019年4月19日发布，第二代标准声库于2020年6月27日发布。旧条目将生日、首发年份及AI版发售写为确定事实，所引资料未能支持这些日期；此处按可核实的标准声库记录。与洛天依无已核实的官方人物关系。','赤羽'),
 'hai-yi':({'声库版本':'Synthesizer V 初代（2019-08-22）；Synthesizer V Studio 标准声库（2020-06-27）；Synthesizer V AI（2024-12-20 开启预售）','声源':'花筝Anly'},'海伊是平行四界五维介质企划的虚拟女性歌手，角色为15岁、身高155cm，声源为花筝Anly。初代Synthesizer V声库于2019年8月22日发布，第二代标准声库于2020年6月27日发布；2024年12月20日公开AI声库预售及试听曲《假花没有枯萎的权利》。预售不等于正式交付。海伊与洛天依分属不同公司，无已核实的官方关系设定。','海伊'),
 'shi-an':({'声库版本':'Synthesizer V 初代（2019-06-20）；Synthesizer V Studio 标准声库；Synthesizer V 2 AI「诗岸Clay」（2026-11-07，二手资料待官方复核）','声源':'Warma'},'诗岸是平行四界五维介质企划的虚拟女性歌手，角色为14岁、身高148cm，声源为Warma。初代Synthesizer V声库于2019年6月20日发布，后有Synthesizer V Studio标准声库。萌娘百科记载2026年11月7日推出Synthesizer V 2 AI「诗岸Clay」及试听《Close to me》；该近期日期尚需原始发售公告复核。与洛天依分属不同企划，无已核实的官方关系设定。','诗岸'),
 'xing-chen':({'声库版本':'VOCALOID 4（2016-04-13）；Synthesizer V AI「星尘Infinity」（2022-02-20）','声源':'茶理理'},'星尘是平行四界（北京福托科技开发有限责任公司）五维介质企划的虚拟歌手。VOCALOID 4中文声库由平行四界委托上海禾念开发，于2016年4月13日发售，是首款VOCALOID 4中文声库；Synthesizer V AI「星尘Infinity」于2022年2月20日发售。角色声源为茶理理。星尘不属于Vsinger六人组，不能将声库开发合作写成人物的同公司或固定关系。','星尘(平行四界)'),
 'xin-hua':({'声库版本':'VOCALOID 3 中文（2015-02-10）；VOCALOID 4 中文（2017-09-07）、日文（2017-09-22）；另有ACE AI企划','声源':'王文仪'},'心华是GYNOID推出的虚拟女性歌手，中国地区版权及运营涉及上海望乘。角色设计为VOFAN，年龄16岁、身高160cm，声源为王文仪。V3中文声库于2015年2月10日在台湾发售，V4中文与日文分别于2017年9月7日、9月22日发售；另有AI形象及声库企划。心华与洛天依分属不同企划，合唱作品及粉丝组合称呼不等同于官方固定人物关系。','心华'),
}
for slug,(fields,desc,title) in member_data.items():
    revise('members/'+slug+'.md',fields,desc,[mg(title)],'核对所属企划、声源与版本历史；纠正旧条目错误时间/年龄或补充新版本',issues=['核心事实目前主要据一项二手资料，待官方原始档案交叉核验'])

revise('members/gumi.md',{'年龄':'未设定','声库版本':'VOCALOID 2（2009-06-26）；VOCALOID 3（2011-10-21）；VOCALOID 4（2015-11-05）；VOCALOID 6 AI Megpoid（2022-10-13）；Synthesizer V AI Megpoid（2023-12-20）；另有Talk及A.I.VOICE语音产品','与洛天依关系':'other'},'GUMI是Internet Co., Ltd.的Megpoid歌声合成软件代表角色，声源为中岛爱。初版于2009年6月26日发售；后续歌声产品包括VOCALOID 3、4、6以及Synthesizer V AI Megpoid。产品名、歌声引擎与Talk/A.I.VOICE语音合成产品应分别记录。官方未公布固定年龄；与洛天依的同人合唱不构成官方朋友设定。',[('official_product','https://www.ssw.co.jp/products/vocaloid6/megpoid/'),mg('Megpoid')],'删除虚构V5与17岁设定，纠正V3/V4日期，补充V6/SynthV','已交叉核实')
crypton={
 'miku':({'声库版本':'VOCALOID 2（2007-08-31）；Append（2010-04-30）；VOCALOID 3（2013-09-26）；VOCALOID 4X（2016-08-31）；V4 中文（2017-09-05）；NT（2020-11-27）；Piapro Characters Super Pack（2024-08-30）；NT Ver.2（2025）','与洛天依关系':'other'},'初音未来是Crypton Future Media的角色主唱系列第一作，由藤田咲提供声音。角色设定为16岁、身高158cm，初版VOCALOID 2于2007年8月31日发售，后有V3、V4X、中文声库、NT及Super Pack等产品。Super Pack不是VOCALOID 5声库。洛天依与初音未来分属不同厂商，曾在BML VR 2019共同演出；粉丝的朋友或组合设定应与官方活动事实区分。','初音未来'),
 'rerin':({'声库版本':'VOCALOID 2（2007-12-27）；act2（2008-07-18）；Append（2010-12-27）；VOCALOID 4X/English（2015-12-24）；Piapro Characters Super Pack（2024-08-30）；镜音铃·连 NT（2025-10-15）','与洛天依关系':'other'},'镜音铃是Crypton Future Media角色主唱系列第二作「镜音铃·连」中的女性角色，声源为下田麻美，年龄设定为14岁。初版于2007年12月27日发售，V4X于2015年12月24日发售，另有Super Pack及2025年的NT产品。官方未固定规定铃与连为双胞胎；创作者可在作品中自由设定两人的关系。与洛天依分属不同厂商。','镜音铃·连'),
 'luka':({'声库版本':'VOCALOID 2（2009-01-30）；VOCALOID 4X（2015-03-19）；Piapro Characters Super Pack（2024-08-30）','与洛天依关系':'other'},'巡音流歌是Crypton Future Media角色主唱系列第三作，声源为浅川悠，角色设定为20岁、身高162cm。初版日英双语VOCALOID 2声库于2009年1月30日发售；V4X于2015年3月19日发售，后收录于Piapro Characters Super Pack。Super Pack不应标记为VOCALOID 5。与洛天依分属不同厂商，未见官方固定朋友设定。','巡音流歌')
}
for slug,(fields,desc,title) in crypton.items(): revise('members/'+slug+'.md',fields,desc,[('official_characters','https://piapro.net/pages/character'),('official_product','https://sonicwire.com/product/virtualsinger/special/superpack'),mg(title)],'纠正虚构V5、错误发售日期及未经官方规定的人物关系；补充后续产品','已交叉核实', ['2025后产品细目需继续跟踪厂商最新公告'] if slug=='miku' else [])

official=json.loads((OUT/'entities-official-singers.json').read_text(encoding='utf-8-sig'))['result']
slugs={'言和':'yan-he','乐正绫':'yue-zheng-ling','乐正龙牙':'yue-zheng-long-ya','徵羽摩柯':'zheng-yu-mo-ke','墨清弦':'mo-qing-xian'}
for person in official:
    if person['name'] not in slugs: continue
    slug=slugs[person['name']]
    attrs={x.split('：',1)[0]:x.split('：',1)[1] for x in person['intro_text']}
    changes={'声源':attrs.get('声源',''),'身高':attrs.get('身高',''),'代表色':person['primary_color'],'与洛天依关系':'comrade'}
    if person['name']=='言和': changes['年龄']='未设定'
    desc=person['name']+'是上海禾念旗下Vsinger成员。'+person['charter_text']+'官方资料中的乐器为'+attrs.get('乐器','未列出')+'，声源为'+attrs.get('声源','未列出')+'。'
    if person['name']=='言和': desc+='其V3声库于2013年7月11日发布，另有V5、ACE AI及舞台Talk语音。言和不在2012年原始五人VCP动画中，不能据此断言与洛天依来自同一异世界。'
    else: desc+='早期VCP动画中的乐队背景与目前官方艺人资料应分别理解。另有VOCALOID及ACE AI声库企划。'
    revise('members/'+slug+'.md',changes,desc,[off(),mg(person['name'])],'依据官网补全身高/声源/颜色，剥离未经支持的异世界推断','已交叉核实')

lore={
 'tiandian':'天钿是洛天依的音之精灵，能化身为麦克风。2012年原始设定为10岁、身高30cm，自幼与洛天依相伴，能帮助表达她的情绪。官方现行人物页仍列「音之精灵：天钿」「乐器：麦克」。它并非八音盒，也不能据此解释为洛天依灵力的核心载体。',
 'wuyin-wuxing':'2012年VCP原始五名角色的设计借用了中国五音：洛天依为羽、乐正绫为徵、乐正龙牙为角、徵羽摩柯为商、墨清弦为宫。言和于2013年加入，不能硬套进原始五音体系；徵羽摩柯也不是「变徵」。洛天依名字的创作意象包括洛水/洛神、天降歌手及「依」的谐音与互相支持含义；不将「出自《洛书》天一生水」当作确定考据。',
 'three-worlds':'早期Vocaloid China Project动画及《Art Collections》使用三界背景：瓦纳海姆（Vanaheim，洛天依的故乡）、米德嘉特（Midgard，人类世界）和音之精灵所居的精灵乡。此为2012年原始作品设定，不能将2013年加入的言和自动纳入同乡设定，也不代表当前所有Vsinger创作必须采用此世界观。',
 'vanaheim':'瓦纳海姆（Vanaheim）是2012年VCP动画及《Art Collections》中的异世界。洛天依居住在其中保有中国传统风貌的「神州领」，后来前往人类世界与乐正绫等相遇。早期五人动画没有言和，不据此声称言和的故乡同为瓦纳海姆。',
 'luo-tian-yi-bio':'洛天依官方档案为15岁、身高156cm、生日7月12日、代表色#66CCFF，性格感性、温柔、细致而坚强，音之精灵为天钿。早期VCP故事中的故乡与共鸣能力属于2012年作品背景；贪吃、包子等知名形象由歌曲及粉丝文化发展而来，不应与所有原始官方设定混写。',
 'original-2012-setting':'2012年Vocaloid China Project宣传动画描绘洛天依离开瓦纳海姆，来到人类世界，与乐正绫相遇，并通过共鸣唱出绫心中的歌声；乐正龙牙、徵羽摩柯、墨清弦也是原始五名角色。后续Vsinger艺人运营不要求所有创作统一沿用这一世界观。没有证据证明所有早期设定在某日一并作废。',
 'resonance-ability':'共鸣是早期VCP设定中洛天依能感受并读出他人心中歌声的能力。2012年宣传动画第二话描绘她坠落后与乐正绫意外接触并产生共鸣，随后以歌声表现绫的心声。这是作品内的剧情与能力，不能当作虚拟歌手语音合成技术的实际工作原理。',
 'sound-spirits':'2012年VCP五人组的音之精灵分别为洛天依的天钿、乐正绫的释天、乐正龙牙的呗辰、徵羽摩柯的绯、墨清弦的一弦青，对应麦克风、吉他、鼓、键盘和低音贝斯。现行Vsinger官网仍列出这五名精灵；言和官方页列乐器为卷轴式键盘，但没有列音之精灵。因此不能说每位Vsinger都有已公布的精灵。',
 'mascot-items':'洛天依的知名符号包括天钿化身的麦克风、初始服饰中的中国结，以及由歌曲和粉丝文化发展起来的包子形象。《千年食谱颂》等作品推动了「吃货」二次设定。角色装饰、官方音之精灵和同人代表物应分别描述。',
 'art-collections-book':'《Art Collections》是2012年VOCALOID3洛天依首发限定版附带的官方设定集，收录世界观、角色资料及ideolo设计稿。同捆内容还包括1:8人物模型、CD《Sing Sing Sing》和8GB闪存盘。早期设定集可用于解释VCP动画背景，但不应推断为后续所有作品必须遵守的统一正史。'
}
for slug,desc in lore.items(): revise('lore/'+slug+'.md',desc=desc,urls=[off(),wp('洛天依'),mg('洛天依')],reason='纠正音之精灵/五音/姓名出处错误，区分2012作品背景和现行官方档案',status='部分核实',issues=['涉及2012设定集原件的细节仍需原本核对'])

for p in sorted((ROOT/'relationships').glob('*.md')):
    slug=p.stem
    if slug=='luo-tian-yi-yan-he': desc='洛天依与言和同为Vsinger虚拟歌手，合作演唱《普通DISCO》《达拉崩吧》等作品。「言洛」「相声组」是粉丝及二次创作中的组合称呼。言和没有出现在2012年VCP五人动画中，不能将同乡、战友或恋爱关系当作已公布的官方设定。'; urls=[off(),mg('洛天依'),mg('言和')]
    elif slug=='luo-tian-yi-xing-chen': desc='星尘属于平行四界五维介质企划，洛天依属于Vsinger。星尘V4声库曾由平行四界委托上海禾念开发，属于产品开发合作；不能由公司关系推断角色间竞争或固定人物关系。粉丝组合及合唱作品应按具体作品记录。'; urls=[off(),mg('星尘(平行四界)')]
    elif slug in ['luo-tian-yi-hai-yi','luo-tian-yi-shi-an','luo-tian-yi-xin-hua']:
        name={'luo-tian-yi-hai-yi':'海伊','luo-tian-yi-shi-an':'诗岸','luo-tian-yi-xin-hua':'心华'}[slug]
        desc=name+'与洛天依分属不同虚拟歌手企划。双方可能在创作者作品中合唱或被粉丝赋予组合称呼，这不构成官方固定人物关系。未找到将双方关系定义为官方设定集内容的依据。'; urls=[off(),mg(name),mg('洛天依')]
    else:
        s=p.read_text(encoding='utf-8'); desc=re.search(r'### 描述\s*(.*?)(?=\n### |\Z)',s,re.S).group(1).strip(); urls=[off(),wp('洛天依'),mg('乐正绫')]
        if slug=='luo-tian-yi-yue-zheng-ling': desc='洛天依与乐正绫同属Vsinger。2012年VCP动画中二人相遇，天依通过共鸣唱出绫心中的歌声；早期乐队背景中分别为主唱及吉他手。「南北组」是粉丝组合称呼，不能据此认定官方恋爱关系。具体合唱及翻唱须区分版本，例如《九九八十一》原版主唱为乐正绫、洛天依和声。'
    revise(p.relative_to(ROOT).as_posix(),{'来源':'official_profiles / early_VCP_work / fan_convention（按描述区分）'},desc,urls,'删除伪官方设定来源及过度人物关系推断',issues=['粉丝称呼与具体作品应分别追溯，非官方人物关系'])

print('ledger',len(ledger),'changed',sum(x['changed'] for x in ledger.values()))
