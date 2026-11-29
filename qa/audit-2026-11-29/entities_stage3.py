from entities_common import *

def bv(b): return ('official_video','https://www.bilibili.com/video/'+b)
def annotate(file,note,issues,changes=None):
    p=ROOT/file; s=p.read_text(encoding='utf-8-sig')
    m=re.search(r'### 描述\s*(.*?)(?=\n### |\Z)',s,re.S)
    desc=m.group(1).strip() if m else ''
    revise(file,changes,desc+'\n\n'+note,reason=note,status='无法核实',issues=issues)

timeline={
 '10th-anniversary-concert':({},'2022年7月12日，洛天依举办十周年线上生日会，官方发布回顾。同日杜莎蜡像揭幕是另一项活动；ACE AI内测早在2022年5月5日公告，不能说直到十周年当晚才开始。',[('official_report','https://vsinger.com/news/52'),('official_beta_announcement','https://vsinger.com/news/38')]),
 '66ccff':({},'《66CCFF》由杉田朗于2012年9月22日投稿至bilibili，洛天依主唱、初音未来和声，收录于《X-Loid》。2022年另有ACE AI重调版本，原版与重调版不应混作同一发行记录。',[mg('66CCFF')]),
 'ace-ai-public-beta':({},'洛天依ACE AI声库于2022年8月27日公开测试，此前2022年5月5日已有内测公告。2023年10月16日结束公测并上线正式版；公测日不等同于正式版发售日。',[mg('洛天依'),('official_beta_announcement','https://vsinger.com/news/38')]),
 'bml-2016-concert':({},'洛天依作为嘉宾参演Bilibili Macro Link 2016。原始资料对7月23日整场与7月24日V4形象登场的表述存在差异，需以当天节目单或原始录像确认具体舞台日期。',[('activity_chronology',ACT),mg('洛天依')]),
 'bml-vr-2018-concert':({},'2018年7月20日，Vsinger全员参演BML VR 2018。旧记录的59秒售罄及440万在线未附统计来源；不能把人气热度、累计观看和同时在线人数混用。',[('activity_chronology',ACT)]),
 'bml-vr-2019-miku':({},'2019年7月19日，Vsinger成员参演BML VR 2019。洛天依与初音未来在本届首次官方联合演出。旧记录666万在线的统计口径未核实。',[('activity_chronology',ACT),mg('洛天依')]),
 'cctv-everlasting-classics':({},'2018年3月31日，洛天依与王珮瑜在《经典咏流传》演唱《水调歌头·明月几时有》（亦见《但愿人长久》曲名）。不能据此断言应援口号在本场才出现。',[('activity_chronology',ACT),mg('洛天依')]),
 'cctv-spring-gala-2021':({},'2021年2月11日，洛天依与月亮姐姐、王源在总台春晚表演少儿歌舞《听我说》，是洛天依首次登上该春晚。',[('official_report','https://vsinger.com/news/28'),('activity_chronology',ACT)]),
 'copyright-transfer':({},'2014年2月1日，原VCP五名角色的著作权转至上海禾念。角色著作权、歌声合成引擎授权及软件产品权利并非同一概念，不应笼统写为「所有版权」或推断授权关系全部结束。',[wp('洛天依')]),
 'first-hologram':({},'2013年1月19日，韩国MVZ Production举办非正式SeeU同人音乐会，洛天依客串演唱《66CCFF》。应标明这是一场同人性质演出，而不是上海禾念主办的首次个人官方演唱会。',[('activity_chronology',ACT),mg('66CCFF')]),
 'hunan-tv-dabut':({},'2016年2月2日，洛天依在湖南卫视小年夜春晚与杨钰莹合唱《花儿纳吉》。这是其早期主流电视舞台演出，不能把宽泛的「中文虚拟歌手首次出现在电视荧屏」当作未经界定的绝对纪录。',[('activity_chronology',ACT),wp('洛天依')]),
 'infinite-resonance-2024':({},'2024年10月5日，洛天依「歌行宇宙·无限共鸣」全息演唱会在上海静安体育中心举办，官方发布完整回放。旧文的万人规模、27曲与硬膜技术应分别查证，不能由活动标题推断。',[bv('BV1Yq2LYdExC'),('activity_chronology',ACT)]),
 'japanese-v4-voicebank':({},'洛天依VOCALOID 4日语声库于2018年5月21日发售，包含Normal与Sweet两种音色，分别涉及山新及鹿乃提供声音。音色不是「双音域」的同义词。',[off(),mg('洛天依'),wp('洛天依')]),
 'lang-lang-hologram':({},'2019年2月23日，洛天依与郎朗在上海梅赛德斯-奔驰文化中心合作举办全息演唱会。官方《雨滴》视频简介确认日期、场地与合作。',[bv('BV13b411b7qw'),('activity_chronology',ACT)]),
 'light-concerto-tour':({},'2025年7月19日，「无限共鸣·流光协奏」全国巡演启幕。官方回放确认首段巡演于7月19日至8月23日在北京、成都、广州和上海举行；活动年表另记2025年12月27日武汉及2026年2月7日无锡站。不将早期宣传规模当作巡演最终完成场数。',[bv('BV1B4n4zGEuv'),('activity_chronology',ACT)]),
 'luotianyi-debut':({},'2012年7月12日，VOCALOID3 Library洛天依在CCG EXPO正式发布，是首款中文VOCALOID歌声库。中文声源为山新，角色设计由ideolo完成。',[off(),mg('洛天依'),wp('洛天依')]),
 'ming-lab-talk-voice':({},'2023年7月12日举办洛天依十一周年生日会，官方保留完整回放。舞台互动使用合成语音不等于歌声库更换声源；旧文「取代山新、时代更替」是评价与过度推断，不能作事实。Talk具体首用时间仍需原始技术公告。',[bv('BV1bx4y1X7hr'),mg('洛天依')]),
 'moments-album':({},'2020年7月12日洛天依八周年生日会期间推出数字专辑《Moments》。官方生日会回放简介链接数字专辑，并称其为首张官方数字专辑；不能推广成所有载体意义上的首张单人专辑。',[bv('BV1Hk4y1B7Cx'),mg('洛天依')]),
 'putong-disco-milestone':({},'《普通DISCO》是ilem于2015年3月21日投稿、洛天依与言和共同演唱的VOCALOID中文原创曲，成为中文VOCALOID首首达成百万播放「传说」的歌曲。旧记录2015年4月4日作为达成日，尚需原始播放记录或榜单核对；原曲投稿日与百万达成日不能混用。',[mg('普通DISCO')]),
 'qian-nian-shi-pu-song':({},'《千年食谱颂》由H.K.君制作、平安夜的噩梦制作并投稿PV，2012年7月13日在bilibili发布。该曲推动洛天依「吃货」二次设定传播；这是作品及粉丝文化的发展，不能视为全部官方原始设定的唯一来源。',[mg('千年食谱颂'),mg('洛天依')]),
 'quan-yu-tian-xia-song':({},'《权御天下》原版于2015年3月5日投稿，是洛天依演唱的VOCALOID中文歌曲，乌龟Sui参与作曲。作品亦在2015年拜年祭出现；2025年7月15日有重制版本，原版、演出与重制的日期应分开记录。',[mg('权御天下'),('activity_chronology',ACT)]),
 'v5-voicebank-beta':({},'2021年7月12日，洛天依生日贺曲《夏虫》使用V5音源，官方宣布V5进入测试阶段。新增Nature音色后命名为「婉」。测试日与正式发售日不同；正式发售日的二手来源冲突另见核心档案。',[bv('BV1Hf4y1L7MF'),mg('洛天依')]),
 'voice-of-heaven-tv':({'日期':'2020-05-17'},'2020年5月17日，洛天依参加浙江卫视《天赐的声音》巅峰歌会，与张韶涵合唱《芒种》、与白举纲合唱《万古生香》。旧日期5月16日与现有节目活动年表不一致；具体播出时点仍可查台方节目单。',[('activity_chronology',ACT)]),
 'vsinger-brand-launch':({},'2015年5月28日，上海禾念宣布Vsinger品牌，包含洛天依、言和、乐正绫、乐正龙牙、徵羽摩柯、墨清弦六名角色。品牌成员、声库发售时间及受托开发的其他产品不应混淆。',[off(),wp('洛天依')]),
 'vsinger-live-2017-concert':({},'2017年6月17日，Vsinger Live 2017在上海梅赛德斯-奔驰文化中心举办，Vsinger六名成员登场。旧记录售罄分钟数与直播人数缺少具体统计来源。',[('activity_chronology',ACT),wp('洛天依')]),
 'xs-ai-voicebank':({},'2024年1月16日，洛天依X Studio AI声库公开测试，先前2022年十周年活动展示过XS的合成效果。应区分体验版、公开测试及正式发售，不把产品覆盖平台数量当作独立技术版本。',[mg('洛天依'),wp('洛天依')]),
 'yanhe-debut':({},'言和VOCALOID 3声库于2013年7月11日发布，为第二款中文VOCALOID声库，声源为刘婧荦。言和是女性角色，中性声线不等于男性。',[off(),mg('言和'),wp('言和')]),
}
for slug,(changes,desc,urls) in timeline.items():
    revise('timeline/'+slug+'.md',changes,desc,urls,'纠正事件概念/来源和不支持的绝对纪录，补足版本及活动时间区分','部分核实', ['单源细节、统计或明确保留的争议日期仍需原始公告复核'] if len(urls)<2 or slug in ['bml-2016-concert','putong-disco-milestone'] else [])
for p in sorted((ROOT/'timeline').glob('*.md')):
    f=p.relative_to(ROOT).as_posix()
    if f in ledger: continue
    annotate(f,'核验状态（2026-11-29）：本条原来源为B站首页，尚未找到支持具体日期及完整叙述的原始公告。原记录保留供复核，不能当作已验证事实。',['核心日期/资本变化或发行统计缺少精确信源'],{'核验状态':'unverified_core_claims'})

# Missing links and placeholder video identifiers are facts about the evidence, not proof that an event never happened.
for slug in ['anisonic-2025','jiangsu-tv-nye-2017','luotianyi-2013-new-year','waw-2025']:
    f='performances/'+slug+'.md'
    if slug=='jiangsu-tv-nye-2017':
        revise(f,desc='2017年12月31日，洛天依与周华健在江苏卫视2018跨年演唱会合作《Let It Go》。演出年份与节目名称中的迎新年份不同，需分别记录。',urls=[('activity_chronology',ACT)],reason='补充可复核活动年表，区分迎新年份',issues=['具体场馆仍需台方节目单复核'])
    else: annotate(f,'核验状态（2026-11-29）：未取得与本条匹配的精确演出公告；原来源只有B站首页。保留活动名称线索，日期、场地及主办性质均待复核。',['无精确公告/原始节目视频'])

# Two recent additions are explicitly announcements; a poster alone does not prove launch completion or sales.
def new_record(file,type_id,title,fields,desc,urls):
    p=ROOT/file
    if p.exists(): raise RuntimeError('Refuse overwrite '+file)
    s='# '+type_id+'\n## '+title+'\n\n### 基本信息\n| 字段 | 值 |\n|------|----|\n'+''.join('| '+k+' | '+v+' |\n' for k,v in fields.items())+'\n### 描述\n\n'+desc+'\n\n### 来源\n\n'+''.join('- ['+k+']('+v+')\n' for k,v in urls)
    p.write_text(s,encoding='utf-8')
    revise(file,urls=urls,reason='补充2026年已获取官方原始公告的缺失联动，明确公告与实际发售不同',status='官方公告已核实',issues=['公告海报不证明后续实际销售/活动完成情况'])
    ledger[file]['changed']=True; ledger[file]['new_record']=True

new_record('events/asus-tianxuan-2026.md','event:asus-tianxuan-2026','华硕天选×洛天依2026联动公告',{'活动名':'次元热爱，依见倾心','公告日期':'2026-04-30','类型':'collaboration_announcement','后续预告':'2026-05-08 19:00新品发布会（海报预告）'},'2026年4月30日，华硕天选官方账号发布与洛天依的联动海报，标有「华硕天选2026新品发布会邀请函」，并预告5月8日19:00发布会。这里记录的是官方联动公告及海报预告；实际发布会举办、产品销售及合作曲发布需另有结果证据。',[('official_dynamic','https://t.bilibili.com/1196935232140345352'),('activity_chronology',ACT)])
new_record('events/oppo-reno17-2026.md','event:oppo-reno17-2026','OPPO Reno17系列×洛天依联动预告',{'活动名':'OPPO Reno17系列×洛天依','公告日期':'2026-11-13','类型':'collaboration_announcement','后续预告':'2026-11-16 19:00新品发布（海报预告）'},'2026年11月13日，洛天依官方bilibili账号发布OPPO×洛天依海报，海报文字为「Reno17系列」「11月16日19:00新品发布」。本条仅确认合作公告及发布预告；不从海报推断手机限定版、周边礼盒内容、售价、销量或联动曲发布日期。',[('official_dynamic','https://t.bilibili.com/1270023549579427879'),('activity_chronology',ACT)])
LEDGER.write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding='utf-8')
print('ledger',len(ledger),'changed',sum(x['changed'] for x in ledger.values()))
