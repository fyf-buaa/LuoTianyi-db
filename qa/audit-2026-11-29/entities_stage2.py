from entities_revise import *

def bv(b): return ('official_video','https://www.bilibili.com/video/'+b)
items=[json.loads(p.read_text(encoding='utf-8')) for p in (OUT/'entities-sources').glob('*.json')]
api={x['url']:x for x in items}

# Each account is checked against an official outbound link or its native identity response.
bili={'bilibili-luotianyi':('36081646','洛天依'),'bilibili-vsinger':('10878474','vsinger团队'),'bilibili-yanhe':('406948276','言和'),'bilibili-yuezhengling':('406948651','乐正绫')}
for slug,(uid,name) in bili.items():
    u='https://api.bilibili.com/x/web-interface/card?mid='+uid
    card=json.loads(api[u]['content'])['data']['card']
    desc='bilibili官方账号「'+card['name']+'」，UID '+uid+'。账号身份据官方人物页及平台认证核实；粉丝数随时变化，本条不将历史估数作为当前值。'
    revise('media/'+slug+'.md',{'account_id':uid,'account_url':'https://space.bilibili.com/'+uid,'handle':card['name'],'display_name':card['name'],'description':desc,'last_verified_at':'2026-11-29','verification_status':'verified_identity'},desc,[off(),('platform_identity_api',u)],'纠正误指向他人的UID及旧昵称，去除无时点粉丝估算','已交叉核实',title=name+' bilibili官方账号')
social={
 'douyin':('https://www.douyin.com/user/MS4wLjABAAAAF-io8D5lj7pjzdhLJj66i3jDjx8elVgnV7eKul7KZOLkbu7V8bi0HCv5GVDwU--t','洛天依抖音账号','MS4wLjABAAAAF-io8D5lj7pjzdhLJj66i3jDjx8elVgnV7eKul7KZOLkbu7V8bi0HCv5GVDwU--t'),
 'douyin-luotianyi':('https://www.douyin.com/user/MS4wLjABAAAAF-io8D5lj7pjzdhLJj66i3jDjx8elVgnV7eKul7KZOLkbu7V8bi0HCv5GVDwU--t','洛天依抖音账号','MS4wLjABAAAAF-io8D5lj7pjzdhLJj66i3jDjx8elVgnV7eKul7KZOLkbu7V8bi0HCv5GVDwU--t'),
 'facebook':('https://www.facebook.com/luotianyi.official','洛天依Facebook账号','luotianyi.official'),
 'niconico':('https://sp.nicovideo.jp/user/92180435','洛天依niconico账号','92180435'),
 'twitter-jp':('https://x.com/LTYjp','洛天依日语X账号','LTYjp'),
 'twitter-luotianyi':('https://x.com/LTYjp','洛天依日语X账号','LTYjp'),
 'youtube':('https://www.youtube.com/channel/UCDUCCsxopoiZCtzdr81C6EQ','洛天依YouTube频道','UCDUCCsxopoiZCtzdr81C6EQ'),
 'youtube-vsinger':('https://www.youtube.com/channel/UCrPcag12BQmWAdKyUO2B9_A','Vsinger YouTube频道','UCrPcag12BQmWAdKyUO2B9_A'),
 'weibo-luotianyi':('https://weibo.com/luotianyi0712','洛天依微博账号','luotianyi0712'),
 'weibo-vsinger-luotianyi':('https://weibo.com/luotianyi0712','洛天依微博账号','luotianyi0712'),
 'weibo-vsinger':('https://weibo.com/vsingeroffical','Vsinger微博账号','vsingeroffical'),
}
for slug,(url,name,ident) in social.items():
    desc=name+'。本次以官方外链或百科外链目录核对入口；未取得平台实时粉丝数和认证页，故不保留旧有粉丝估数与「已认证」断言。'
    urls=[mg('洛天依'),('account_entry',url)]
    if slug.startswith('weibo-'): urls.insert(0,off())
    revise('media/'+slug+'.md',{'account_id':ident,'account_url':url,'handle':ident,'display_name':name,'description':desc,'last_verified_at':'2026-11-29','verification_status':'outbound_link_only'},desc,urls,'纠正无依据账号入口并区分外链核对与平台身份实时验证',issues=['部分平台需要登录；实时认证/粉丝数未核实','同平台重复记录保留ID，待下游决定合并'],title=name)
for slug in ['netease','netease-luotianyi']:
    ident='30612775' if slug=='netease' else '12679281'; u='https://music.163.com/api/artist/'+ident
    name=json.loads(api[u]['content'])['artist']['name']
    desc='旧记录的网易云艺人ID '+ident+' 实际返回「'+name+'」，并非洛天依。已撤销错误账号入口；洛天依与洛天依Official的正确艺人ID需要分别从平台当前目录核实，不能由名字猜测。'
    revise('media/'+slug+'.md',{'account_id':'未核实','account_url':'','display_name':'洛天依（网易云入口待核实）','description':desc,'last_verified_at':'2026-11-29','verification_status':'rejected_wrong_identity'},desc,[('platform_identity_api',u)],'平台API证实原ID属于其他艺人，撤销错误指向','确认冲突', ['正确入口未能取得，需从平台检索核实'],title='网易云音乐洛天依入口（待核实）')
for slug in ['qq-music','qq-luotianyi']:
    p=ROOT/('media/'+slug+'.md'); s=p.read_text(encoding='utf-8'); url=re.search(r'^\| account_url \| (.*?) \|',s,re.M).group(1)
    desc='旧记录保存的QQ音乐入口为 '+url+'。本次访问仅返回通用「QQ音乐」壳页，无法确认对应艺人身份；原粉丝数和「已认证」标签没有可复核依据，暂不作为已验证官方账号使用。'
    revise('media/'+slug+'.md',{'description':desc,'verification_status':'unverified_identity','last_verified_at':'2026-11-29'},desc,[('unverified_account_entry',url)],'删除无证粉丝估数及认证断言，明确入口待核实','无法核实',['原始艺人ID身份未能核实'],title='QQ音乐洛天依入口（待核实）')

performances={
 'bilibili-new-year-2019':({'场地':'bilibili跨年晚会（播出平台；实体录制场地另核）'},'2019年12月31日，洛天依与方锦龙合作表演《茉莉花》，为bilibili跨年晚会单品。平台官方发布了节目视频。','BV1TJ411h7HL'),
 'bilibili-new-year-2020':({'场地':'bilibili跨年晚会（播出平台）'},'2020年12月31日，洛天依在bilibili跨年晚会演唱《夜航星》，舞台采用机甲形象。该节目使用了测试阶段的V5声线；表演时间、声库正式发售日期应分别记录。','BV1mT4y1K72h'),
 'bilibili-new-year-2024':({},'2024年12月31日，洛天依与陈丽君在bilibili跨年晚会演唱《戏游九州》。旧条目所列BV返回不存在，知乎问答ID为占位形式，均不能支持本场；已移除。晚会整体直播热度不等于本节目观看人数。',None),
 'liu-guang-xie-zou-2025':({'日期':'2025-07-19—2026-02-07（已收录场次）','场地':'北京、成都、广州、上海、武汉、无锡（各站场馆应分别核实）'},'「无限共鸣·流光协奏」是洛天依首次全国巡回演唱会。官方完整回放简介确认2025年7月19日至8月23日已在北京、成都、广州、上海举办；活动年表还记载2025年12月27日武汉站和2026年2月7日无锡站。旧文把全巡概括为固定六城七场，并写入未经证实的技术占比、乐队人数及30秒售罄；这些细节缺少对应原始公告。', 'BV1B4n4zGEuv'),
 'luotianyi-11th-birthday':({'场地':'bilibili线上直播','类型':'online'},'2023年7月12日，洛天依举办十一周年线上生日会。官方完整回放为BV1bx4y1X7hr，视频简介列出表演曲目和制作信息。旧BV1vh411Q7kL实际为无关游戏视频，不能用作生日会来源；观看人数、首用某语音技术等需另查原始公告。','BV1bx4y1X7hr'),
 'luotianyi-12th-birthday':({'场地':'bilibili线上生日音乐会；BW线下欢聚会为另项活动','类型':'online'},'2024年7月12日举办十二周年「共鸣之夜」线上生日音乐会；官方账号保存了相关节目合集。同日BW的「以无限爱意奔向你」线下欢聚会是另一活动，不应将展台位置直接写成音乐会演出场地。旧有15首/五篇章、百家影院等细节仍待对应公告复核。',None),
 'luotianyi-2018-birthday':({'日期':'2018-07-14'},'2018年7月14日举办in-Music洛天依、言和2018生日会。不能以言和或洛天依的角色生日直接代替本场举办日期。',None),
 'luotianyi-2019-birthday':({'场地':'上海环球金融中心94层 - 上海'},'2019年7月12日，洛天依在上海环球金融中心94层举办海洋主题七周年生日会。日期、场地及主题由官方回放简介确认。','BV1At411379L'),
 'luotianyi-2020-birthday':({'场地':'bilibili线上直播','类型':'online'},'2020年7月12日举办洛天依八周年线上生日会，官方账号发布回放。同年推出官方数字专辑《Moments》，官方回放简介链接其数字发行页。','BV1Hk4y1B7Cx'),
 'luotianyi-2021-birthday':({'场地':'梅赛德斯-奔驰文化中心音乐俱乐部 - 上海'},'2021年7月12日举办洛天依九周年线下生日会，场地为上海梅赛德斯-奔驰文化中心音乐俱乐部。日期及场地由官方回放简介确认。','BV1Tf4y1j7np'),
 'luotianyi-2022-birthday':({'场地':'bilibili线上直播','类型':'online'},'2022年7月12日，洛天依举办十周年线上生日会。官网回顾与bilibili十周年专题保存了相关活动及节目资料；当天上海杜莎蜡像揭幕是另一项纪念活动。',None),
 'luotianyi-langlang-2019':({'名称':'洛天依&郎朗全息演唱会','场地':'梅赛德斯-奔驰文化中心 - 上海'},'2019年2月23日，洛天依与钢琴家郎朗在上海梅赛德斯-奔驰文化中心合作举办全息演唱会。官方发布的《雨滴》视频简介确认本场日期与场地。旧条目将郎朗姓名误写为「朗朗」。','BV13b411b7qw'),
 'vsinger-live-2020':({'日期':'2020-08-21','场地':'线上演唱会','类型':'online'},'Vsinger Live 2020于2020年8月21日线上举办，Vsinger成员参演。旧记录写为8月14日及上海线下场地，不能由现有活动年表支持；网络合集为第三方转载，应与官方原始回放区分。',None),
 'isegye-festival-2025':({},'2025年5月16日，洛天依参加ISEGYE FESTIVAL SEOUL 2025周五场。不能称为「首次韩国演出」：已有2013年韩国SeeU同人演唱会客串记录。演出曲目与场馆须以本届主办方节目单为准。',None),
 'sino-japan-50th-2022':({'日期':'2022-09-24—2022-09-25','场地':'北京（纪念活动；非东京）'},'在北京举行的「协力同心，共创未来」日中邦交正常化50周年纪念活动于2022年9月24日至25日举办；洛天依与平原绫香合作演唱《忆》和《MOSHIMO》。旧文写为东京，已据活动资料纠正。',None),
 'dive-xr-2019':({},'2019年9月22日，洛天依参加日本DIVE XR Festival演出。现可找到第三方现场录像；录像上传日不能充当演出日期。具体场馆及曲目仍需主办方节目单复核。',None),
 'lizhi-sound-festival-2019':({'场地':'广州（活动年表记载；具体场馆待核）'},'2019年5月18日，洛天依参加荔枝声音节。活动资料记载本场位于广州，演唱《权御天下》《千年食谱颂》《小柠檬》《中华铄金娘》《夜舞》等。旧记录的深圳场地未有来源支持。',None),
}
for slug,(changes,desc,video) in performances.items():
    urls=[('activity_chronology',ACT)]
    if video: urls.insert(0,bv(video))
    if slug=='luotianyi-2022-birthday': urls.insert(0,('official_report','https://vsinger.com/news/52'))
    if slug=='luotianyi-12th-birthday': urls.insert(0,('official_program_collection','https://space.bilibili.com/36081646/channel/collectiondetail?sid=3406369'))
    revise('performances/'+slug+'.md',changes,desc,urls,'校正日期/场地/来源错配并区分线上节目与线下活动','已交叉核实' if video else '部分核实',[] if video else ['部分核心事实仅有活动年表支持，待原始公告复核'])
for slug in ['bml-2018','bml-2019','vsinger-live-2017','wu-xian-gong-ming-2024','cctv-spring-festival-2021']:
    p=ROOT/('performances/'+slug+'.md'); s=p.read_text(encoding='utf-8'); desc=re.search(r'### 描述\s*(.*?)(?=\n### |\Z)',s,re.S).group(1).strip()
    if slug=='bml-2018': desc='2018年7月20日，Vsinger全员参演BML VR 2018，场地为上海梅赛德斯-奔驰文化中心。旧文的售罄秒数及直播人数口径未找到精确来源，不作为已核实数据。'
    if slug=='bml-2019': desc='2019年7月19日，Vsinger全员参演上海梅赛德斯-奔驰文化中心的BML VR 2019；洛天依与初音未来首次官方联合演出。旧文的直播人数未有明确统计口径及对应来源。'
    if slug=='vsinger-live-2017': desc='2017年6月17日，Vsinger Live 2017洛天依全息演唱会在上海梅赛德斯-奔驰文化中心举办，Vsinger六名成员登场。旧文中cv1234567并非可证明本场的来源，已移除。'
    if slug=='wu-xian-gong-ming-2024': desc='2024年10月5日，洛天依「歌行宇宙·无限共鸣」全息演唱会在上海静安体育中心举办。官方完整回放简介确认日期、场地与演出成功举办；不据此推出屏幕尺寸、音响型号、嘉宾或售罄情况。'
    if slug=='cctv-spring-festival-2021': desc='2021年2月11日除夕，洛天依与月亮姐姐、王源在总台春晚表演少儿歌舞《听我说》。这是洛天依首次登上该春晚。旧文把晚会整体受众数等同于本节目观看人数，并加入未有来源的灯光/技术因果，已移除。'
    urls=[('activity_chronology',ACT),wp('洛天依')]
    if slug=='wu-xian-gong-ming-2024': urls.insert(0,bv('BV1Yq2LYdExC'))
    if slug=='cctv-spring-festival-2021': urls.insert(0,('official_report','https://vsinger.com/news/28'))
    revise(p.relative_to(ROOT).as_posix(),desc=desc,urls=urls,reason='删除伪URL和未经统计来源支持的规模/技术叙述',status='部分核实')

event_updates={
 '10th-anniversary-exhibition':({'地点':'上海静安大悦城','日期':'2022-07-01—2022-08-21'},'洛天依十周年主题展「星空之约」于2022年7月1日至8月21日在上海静安大悦城举办。官方公告描述了互动体验、主题展区及周边活动。活动起止日和场地应与同期线上生日会、杜莎蜡像揭幕分别记录。',[('official_announcement','https://vsinger.com/news/51'),('activity_chronology',ACT)]),
 '12th-cinema-screening':({},'本条记录洛天依2024年十二周年生日音乐会相关的线下影院观影线索。官方节目合集可确认生日音乐会存在，但目前未取得「百家影院」完整名单及主办公告，影院数量与覆盖地区尚未核实；同日BW欢聚会是另一项活动。',[('official_program_collection','https://space.bilibili.com/36081646/channel/collectiondetail?sid=3406369'),('activity_chronology',ACT)]),
 '13th-dinosaur-park':({},'2025年7月12日，洛天依举办十三周年「共鸣之夜·UnL∞ck」生日会，官方发布精彩回放。本条所述常州中华恐龙园关联活动、无人机数量、院线覆盖与游客统计尚未取得精确原始公告，不能将这些线索等同于已验证的生日会场地与规模。',[bv('BV1dRuGziEgV'),('activity_chronology',ACT)]),
 '9th-birthday-concert':({'地点':'上海梅赛德斯-奔驰文化中心音乐俱乐部'},'2021年7月12日举办洛天依九周年线下生日会，官方回放确认场地为上海梅赛德斯-奔驰文化中心音乐俱乐部。旧条目的报名数、观看人数与定制显卡细节没有逐项来源支持。',[bv('BV1Tf4y1j7np'),('official_report','https://vsinger.com/news/10')]),
 'bw-2024':({'日期':'2024-07-12—2024-07-14'},'洛天依参加2024年7月12日至14日在上海举办的BilibiliWorld。7月12日10:00—16:30安排十二周年「以无限爱意奔向你」BW线下欢聚会。BW活动与晚间线上生日音乐会应分别记录；旧条目10万人次不能证明为洛天依展台访客数。',[('activity_chronology',ACT)]),
 'bw-2025':({'日期':'2025-07-11—2025-07-13'},'洛天依参加2025年7月11日至13日在上海举办的BilibiliWorld2025。旧条目的展区面积、VR配置及非遗展品尚未取得可复核原始公告，暂不作为确定活动细节。',[('activity_chronology',ACT)]),
 'gexing-yuzhou-exhibition':({'日期':'2024-09-15—2024-10-31','地点':'上海月星环球港'},'洛天依「歌行宇宙」无限遨游·沉浸式展览于2024年9月15日至10月31日在上海月星环球港举行。展览的技术设备、面积与互动空间数需按主办方展览公告分别核实。',[('activity_chronology',ACT),mg('洛天依「歌行宇宙」无限遨游·沉浸式展览')]),
 'lawson-11th-store':({'日期':'2023-07-03起（联动公告）','地点':'全国多地主题门店，具体店址另核'},'2023年7月3日洛天依与罗森便利店联动，在多地开设主题门店。本条旧记录将7月14日、长沙及「周边全部售罄」混在一起，尚无对应单店公告支持；角色周年生日也不等于每家门店开业日期。',[('activity_chronology',ACT)]),
}
for slug,(changes,desc,urls) in event_updates.items(): revise('events/'+slug+'.md',changes,desc,urls,'纠正活动日期/场地，拆分混同活动及未经支持的规模',issues=['未列出的规模/设备细节仍待原始公告复核'])

for p in (ROOT/'events').glob('*.md'):
    f=p.relative_to(ROOT).as_posix()
    if f in ledger: continue
    s=p.read_text(encoding='utf-8'); desc=re.search(r'### 描述\s*(.*?)(?=\n### |\Z)',s,re.S).group(1).strip()
    desc+='\n\n核验状态（2026-11-29）：原来源只有B站首页，不能验证本条具体日期、地点、人数或销售数字。本次未取得匹配的原始公告；以上旧记录保留为待核实线索，不作为已确认活动事实。'
    revise(f,{'核验状态':'unverified_event_details'},desc,reason='保留逐条原记录并明确缺失证据，避免将网站首页当具体公告',status='无法核实',issues=['活动核心日期/地点与规模缺少准确原始信源'])

print('ledger',len(ledger),'changed',sum(x['changed'] for x in ledger.values()))
