from entities_common import *

def val(s,key):
    m=re.search(r'^\| '+re.escape(key)+r' \| (.*?) \|',s,re.M)
    return m.group(1) if m else ''

primary=json.loads((OUT/'albums-creators-albums-primary-extracted.json').read_text(encoding='utf-8-sig'))
details=json.loads((OUT/'albums-creators-albums-details.json').read_text(encoding='utf-8-sig'))
vdb={x['id']:x['response']['data'] for x in details if x.get('response',{}).get('data')}
stores={x['title']:x for x in primary}
known={
 'remake-zhong-hua-shao-nv':('中华少女Remeet','2024-01-04','中华少女重制版同人音乐专辑，Sodatune店铺列14条曲目。商店简介称洛天依Only，音乐及美术由多位创作者共同制作。萌娘百科将专辑推出记为2023年12月29日，数字商店页面日期为2024年1月4日；这是不同来源/发行节点，不能将2023-01-01当作精确发行日。'),
 'nan-bei-xie-xiang-shi':('南北谐响诗','2025-11-24','数字商店列《南北谐响诗》页面日期为2025年11月24日，收录7条曲目，曲目署名涉及闹·柒、苍梧_abilrue、函数、鬼面P等。应按具体曲目核对演唱与制作职责，不将整张专辑概括为未知作者制作的MAD。'),
 'starlit-whispers':('Starlit Whispers','2025-12-28','Lunar Dusk概念乐队首张专辑，由音乐人胧等制作，数字商店列发售日2025年12月28日，共8条曲目，以星尘为主唱，包含赤羽、苍穹、海伊、诗岸参与的歌曲。不是洛天依演唱的专辑，旧文的统一洛天依模板有误。'),
 'shi-jian-lun-hen':('时轮与刻痕','2024-09-21（商店页面）；2024-10（简介预告发售）','飞梦星韵社2024虚拟歌手原创专辑，数字商店标题为《时轮与刻痕》，简介亦作《时轮·刻痕》，列10条曲目。页面日期2024年9月21日，简介预告10月发售；VocaDB另登记2024年10月3日。这些日期口径尚未完全消歧，不再用2024-01-01代替。')
}
for slug,(title,date,desc) in known.items():
    x=stores[title]; urls=[('creator_digital_store',x['url'])]
    if slug=='remake-zhong-hua-shao-nv': urls.append(mg('中华少女系列'))
    revise('fanworks/'+slug+'.md',{'work_type':'music_album','publish_date':date,'url':x['url'],'summary':desc,'核验状态':'primary_store_checked'},desc,urls,'纠正MAD类型、伪精确元旦日期/演唱者模板，补充商店曲目与发行节点','原始商店已核实', ['商店页面时间与其他发行节点需按版本区分'] if slug in ['shi-jian-lun-hen','remake-zhong-hua-shao-nv'] else [])

refs={'dian-tang-1':7965,'e-zhi-hua':26423,'game-theory':35816,'hua-zai-you-xia':24671,'ling-ting':22963,'nuo-2':30324,'qing':36573,'san-yue-yu':7974,'they-gallery':27037}
for slug,ident in refs.items():
    d=vdb[ident]; rd=d.get('releaseDate',{}); date='-'.join(str(rd[k]).zfill(2) if k!='year' else str(rd[k]) for k in ['year','month','day'] if k in rd)
    singers=[]
    for a in d.get('artists',[]):
        if a.get('artist',{}).get('artistType') in ['Vocaloid','SynthesizerV','UTAU','OtherVoiceSynthesizer']: singers.append(a['name'])
    desc='同人音乐专辑《'+d['name']+'》。VocaDB登记的发行时间精度为'+date+'；这只是社区数据库记录，尚未以发行方原始公告交叉确认。'
    if singers: desc+='数据库列出的虚拟歌手包括'+ '、'.join(dict.fromkeys(singers))+'，不能一律套写为洛天依演唱。'
    if slug=='nuo-2': desc+='萌娘百科记载2021年7月10日公布宣传PV并开放预售、8首单曲由言和演唱；宣传预售日与数据库8月发行月不是同一节点。原author_id不能由错误的作者猜测沿用。'
    fields={'work_type':'music_album','publish_date':date,'url':'https://vocadb.net/Al/'+str(ident),'summary':desc,'核验状态':'community_database_only'}
    if slug=='nuo-2': fields['author_id']='creator:unknown'
    urls=[('vocadb','https://vocadb.net/Al/'+str(ident))]
    if slug=='nuo-2': urls.append(mg('诺II：誓'))
    revise('fanworks/'+slug+'.md',fields,desc,urls,'纠正作品类型、名称/时间精度与泛化演唱者，保留单源置信限制','部分核实',['发行方原公告/作者精确身份仍需核实'])

for p in sorted((ROOT/'fanworks').glob('*.md')):
    f=p.relative_to(ROOT).as_posix()
    if f in ledger: continue
    s=p.read_text(encoding='utf-8-sig'); desc=re.search(r'### 描述\s*(.*?)(?=\n### |\Z)',s,re.S).group(1).strip(); fields={}
    date=val(s,'publish_date')
    if val(s,'work_type')=='mad': fields['work_type']='music_album'
    if re.fullmatch(r'\d{4}-01-01',date): fields['publish_date']=date[:4]+'（原记录年份，未核实）'
    if p.stem=='xia-mo-qing-chun':
        desc='原记录将《夏末青春》写为2010年的洛天依同人音乐专辑，但洛天依声库2012年才发布，该组合叙述有时间矛盾。同名专辑存在不同年份/版本记录，尚不能确认本条对应哪版，不能由标题自动匹配或猜填演唱者。'
        fields.update(author_id='creator:unknown',summary=desc)
    elif p.stem=='nan-bei-xun-guang':
        desc='原记录保存《南北寻光》专辑线索。社区数据库区分原版与《南北寻光（最终版）》（后者登记2017年3月20日），现有条目不足以确认具体版本，不将两版日期、曲目及作者互相移植。'
        fields['summary']=desc
    elif p.stem=='zhonghua-shaonu-novel':
        desc='《中华少女》是薇采之依创作、与纯白等人的中华少女歌曲系列关联的小说。百科资料记载全篇已完结，并通过数字专辑附特典；原记录的本地目录只是文件副本线索，不能据目录名断言正式小说仅24章。'
        fields.update(creator='薇采之依',description=desc)
    elif p.stem=='paranoia-novel':
        fields['creator']='雨狸'
    note='核验状态（2026-11-29）：'
    if val(s,'source_path'):
        note+='所列E盘副本路径在当前环境不存在，无法检查实际文件、章节数、特典内容及来源授权；B站首页也不能证明这些细节。保留原始库存线索，文件数及内容完整性均未核实。'
        issues=['本地副本不可访问；文件数/章节/特典范围未核实','需要原始专辑/出版页面精确来源']
    else:
        note+='旧来源只有B站首页，未找到可唯一对应的原始发行页面。年份、作者及演唱者尚未证实；日期精度已退回原记录所能表达的年份。'
        issues=['作品身份/版本及原始发行源待核实']
    desc+='\n\n'+note
    if val(s,'summary'): fields['summary']=desc
    if val(s,'description'): fields['description']=desc
    fields['核验状态']='unverified_source_or_edition'
    urls=[mg('中华少女系列')] if p.stem=='zhonghua-shaonu-novel' else None
    revise(f,fields,desc,urls,'逐条保留库存线索，纠正MAD分类/伪精确日期/错误引用类型，明示不可访问证据','无法核实',issues)

for p in sorted((ROOT/'merchandise').glob('*.md')):
    f=p.relative_to(ROOT).as_posix(); s=p.read_text(encoding='utf-8-sig'); desc=val(s,'description'); fields={}; urls=None; status='无法核实'; issues=['发行日期、制造商/规格及价格缺少准确产品页，需补原始公告']
    if p.stem=='v3-limited-edition':
        desc='2012年7月12日VOCALOID3洛天依首发限定版包含1:8人物模型、官方设定集《Art Collections》、CD《Sing Sing Sing》和8GB闪存盘。是首款中文VOCALOID声库的限定产品；声库发行日与同捆内容由两项百科资料记载。'; urls=[wp('洛天依'),mg('洛天依')]; status='部分核实';issues=['初版商品公告/包装原件待核对']
    elif p.stem=='album-wu-jin-lan':
        desc='洛天依十周年专辑《无尽蓝》有实体商品记录。官网于2022年12月24日公告专辑正式上线，但这不能证明实体版同日发货。旧记录ISBN 978-7-7992-3463只有12位，格式不完整，已撤销而不猜补校验位。';fields['release_date']='实体发售日待核实（数字上线公告2022-12-24）'; urls=[('official_album_announcement','https://vsinger.com/news/57')];status='部分核实';issues=['实体版发货日期、曲目与完整ISBN待原包装核实']
    elif p.stem=='album-yi-ru-chu-jian':
        desc='洛天依十周年纪念专辑《依如初见》实体版线索。官网于2022年9月9日发布全球数字上线公告；数字发行与实体版销售/发货日期须分开记录。旧记录的实体日期和ISBN尚未取得原始包装资料支持。'; fields['release_date']='实体发售日待核实（数字上线2022-09-09）';urls=[('official_album_announcement','https://vsinger.com/news/55')];status='部分核实';issues=['实体商品细节与ISBN待原始商品页核实']
    elif p.stem=='nubia-phone':
        desc='努比亚与洛天依于2025年开展合作，并有Z80 Ultra联名限定版记录。活动年表将合作记为8月6日，不能据此证明手机在7月已上市或作为ChinaJoy展品。限定版实际开售日、定制功能与礼盒清单需以努比亚商品公告为准。'; fields['release_date']='2025（限定版确切开售日待核实）';urls=[('activity_chronology',ACT),('collaboration_video','https://www.bilibili.com/video/BV1GJtEz8EH5/')];status='部分核实';issues=['限定手机实际开售日/规格/售价待品牌产品页核实']
    elif p.stem=='12th-anniversary-figure':
        fields['release_status']='planned_unverified'
        desc+='\n\n核验状态（2026-11-29）：原记录2027年3月属于未来计划月份，不能写成已经发售。未取得制造商该产品页，上市计划、售价与尺寸仍未证实。'
    elif p.stem=='storm-rider-figure':
        fields['release_status']='delivery_not_verified'
        desc+='\n\n核验状态（2026-11-29）：原记录2026年10月可能为计划出货月；日期已过不证明已经交付。限量4999体、尺寸及制造商需要原始商品公告复核。'
    else:
        fields['release_status']='unverified'
        desc+='\n\n核验状态（2026-11-29）：原来源仅为B站首页，不能证明上述产品日期、制造商、规格或价格。所列金额仅是未核实的历史线索，不应当作当前售价；预订与实际出货也须分别核实。'
    fields['description']=desc
    revise(f,fields,desc,urls,'逐件审查商品来源；纠正数字/实体日期混用、不完整ISBN与未来发售状态',status,issues)

desc='洛天依粉丝群体自2012年声库发布后围绕歌曲、插画、视频、演出和生日应援形成。「天依蓝」#66CCFF及「华风夏韵，洛水天依」是常见文化符号。粉丝活动包括二次创作、应援灯光和线下观影等，但不同活动的主办方、场次及参与规模应分别核实。原条目把2024影院数和2025恐龙园游客数说成「历史纪录」，没有对应统计来源，不能保留为确定纪录。'
revise('fandom/tianyi-fans.md',{'description':desc},desc,[off(),mg('洛天依')],'区分常见粉丝文化与无统计依据的活动规模纪录','部分核实',['粉丝口号起源及具体应援纪录需原始社群公告'])
LEDGER.write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding='utf-8')
print('ledger',len(ledger),'changed',sum(x['changed'] for x in ledger.values()))
