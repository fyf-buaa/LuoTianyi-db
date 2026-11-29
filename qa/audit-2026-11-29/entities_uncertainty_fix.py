from entities_common import *

snapshot={f:(ROOT/f).read_text(encoding='utf-8-sig') for f in ledger}
snap_path=OUT/'entities-before-uncertainty-fix.json'
if not snap_path.exists(): snap_path.write_text(json.dumps(snapshot,ensure_ascii=False,indent=2),encoding='utf-8')
changed=[]
def original_section(s,keys):
    fields=[]
    for key in keys:
        m=re.search(r'^\| '+re.escape(key)+r' \| (.*?) \|',s,re.M)
        if m and m.group(1): fields.append('> 原 '+key+'：'+m.group(1))
    m=re.search(r'### 描述\s*(.*?)(?=\n### |\Z)',s,re.S)
    desc=m.group(1).strip() if m else ''
    desc=re.split(r'\n\n核验状态',desc)[0]
    return '\n\n### 原导入线索（未核实）\n\n'+ '\n'.join(fields)+'\n>\n'+ '\n'.join('> '+line for line in desc.splitlines())+'\n'

for f,row in ledger.items():
    if row['fact_review']!='无法核实': continue
    p=ROOT/f; s=p.read_text(encoding='utf-8'); old=s; group=f.split('/')[0]
    if group=='media': continue # QQ identity is already explicitly unverified in every active field.
    title_m=re.search(r'^## (.+)$',s,re.M); title=title_m.group(1) if title_m else p.stem
    label=re.sub(r'\s*\([^)]*\)\s*$','',title)
    keys=[]; updates={}
    if group=='events':
        keys=['活动名','日期','地点']; updates={'日期':'待核实','地点':'待核实','核验状态':'unverified_event'}
        desc='本条保留「'+label+'」的原始活动线索。目前没有取得能证明该活动举办日期、地点及规模的精确公告，正式字段暂记待核实。原导入内容列在下方，不能作为已发生事件或统计结果使用。'
    elif group=='performances':
        keys=['名称','日期','场地']; updates={'日期':'待核实','场地':'待核实','核验状态':'unverified_performance'}
        desc='本条保存「'+label+'」的演出线索，尚无精确节目或主办公告可确认身份、举办日期和场地。下方原导入内容仅用于继续溯源。'
    elif group=='timeline':
        keys=['事件','日期']; updates={'日期':'待核实','核验状态':'unverified_timeline_claim'}
        desc='本条为「'+label+'」的时间线待核线索。旧来源没有具体公告，无法确认原登记日期及资本/发行等核心细节；下方保存原文，不作为已确认年表事实。'
    elif group=='merchandise':
        keys=['name','release_date','manufacturer','description']; updates={'release_date':'待核实','manufacturer':'待核实','release_status':'unverified_product','核验状态':'unverified_product'}
        desc='本条登记「'+label+'」的商品线索，尚未取得制造商或发行方的准确商品页。发售/出货时间、制造商、规格、价格及限量数均待核实；下方原导入内容不代表当前售价或已交付状态。'
        updates['description']=desc
    elif group=='fanworks':
        keys=['title','publish_date','author_id','creator','source_path','summary','description']; updates={'publish_date':'待核实','核验状态':'unverified_source_or_edition'}
        for k in ['status','rating','is_canon_compliant']:
            if re.search(r'^\| '+k+r' \|',s,re.M): updates[k]='待核实'
        if re.search(r'^\| author_id \|',s,re.M): updates['author_id']='creator:unknown'
        if re.search(r'^\| creator \|',s,re.M): updates['creator']='待核实'
        if re.search(r'^\| url \|',s,re.M): updates['url']=''
        desc='本条保存「'+label+'」的作品或本地库存线索，尚无法唯一确认版本、发布日期、作者及具体收录内容。当前环境不能访问原E盘副本，且原B站首页链接不是作品来源。下方原文及目录信息仅供后续追溯，不作为公开发行或内容完整性的证明。'
        if p.stem=='xia-mo-qing-chun': desc+=' 原记录将2010年作品泛称洛天依演唱，与洛天依声库2012年发布相矛盾，不能沿用该演唱者断言。'
        for k in ['summary','description']:
            if re.search(r'^\| '+k+r' \|',s,re.M): updates[k]=desc
    else: continue
    archive=original_section(s,keys)
    for k,v in updates.items(): s=field(s,k,v)
    s=re.sub(r'### 描述\s*.*?(?=\n### |\Z)',lambda m:'### 描述\n\n'+desc+'\n',s,flags=re.S)
    if title_m and '待核实' not in title: s=re.sub(r'^## .+$',lambda m:'## '+title+'（待核实线索）',s,count=1,flags=re.M)
    s=s.rstrip()+archive
    p.write_text(s,encoding='utf-8')
    row['change_reason']+='；独立验收P1修复：未证正式字段改待核实，原数值移入明确原导入线索节'
    row['sha256']=hashlib.sha256(s.encode()).hexdigest();row['changed']=True;changed.append(f)

special={
 'events/12th-cinema-screening.md':('十二周年生日会影院观影线索（具体院线待核实）',{'活动名':'十二周年生日会影院观影线索（待核实）','日期':'待核实（生日音乐会日期为2024-07-12）','地点':'待核实'},'官方节目合集可确认2024年7月12日十二周年生日音乐会存在，但不能证明本条影院观影活动的影院数、覆盖地区及实际举行情况。未取得院线名单或主办公告前，不使用「百家影院」作为已确认标题。'),
 'events/13th-dinosaur-park.md':('十三周年生日会中华恐龙园关联活动线索（待核实）',{'活动名':'中华恐龙园关联活动线索（待核实）','日期':'待核实（线上生日会日期为2025-07-12）','地点':'待核实'},'官方回放确认2025年7月12日洛天依十三周年「共鸣之夜·UnL∞ck」生日会，但不能证明该线上节目与中华恐龙园关联活动的实际场地、日期、无人机、游客及院线数量。本条公园活动身份与规模仍待原始公告。'),
}
for f,(title,updates,desc) in special.items():
    p=ROOT/f;old=p.read_text(encoding='utf-8');s=old
    archive=original_section(snapshot[f],['活动名','日期','地点'])
    for k,v in updates.items():s=field(s,k,v)
    s=re.sub(r'^## .+$',lambda m:'## '+title,s,count=1,flags=re.M)
    s=re.sub(r'### 描述\s*.*?(?=\n### |\Z)',lambda m:'### 描述\n\n'+desc+'\n',s,flags=re.S)
    s=s.rstrip()+archive;p.write_text(s,encoding='utf-8');ledger[f]['sha256']=hashlib.sha256(s.encode()).hexdigest();ledger[f]['remaining_issues']=['公园/影院活动的具体身份、举办日期与场地未核实'];changed.append(f)

f='performances/luotianyi-langlang-2019.md';p=ROOT/f;s=p.read_text(encoding='utf-8');s=s.replace('洛天依&朗朗','洛天依&郎朗');p.write_text(s,encoding='utf-8');ledger[f]['sha256']=hashlib.sha256(s.encode()).hexdigest();changed.append(f)

# Keep Markdown table cells on one physical line. Descriptive paragraphs retain ordinary paragraphs.
for f,row in ledger.items():
    p=ROOT/f;s=p.read_text(encoding='utf-8');old=s
    s=re.sub(r'^\| (description|summary) \| (.*?) \|$',lambda m:'| '+m.group(1)+' | '+re.sub(r'\s*\n\s*','<br>',m.group(2))+' |',s,flags=re.M|re.S)
    if f.startswith('relationships/') and not re.search(r'^## ',s,re.M):
        refs=re.findall(r'(?:core|member):([a-z-]+)',s)
        names={'luo-tian-yi':'洛天依','yue-zheng-ling':'乐正绫','yue-zheng-long-ya':'乐正龙牙','yan-he':'言和','mo-qing-xian':'墨清弦','zheng-yu-mo-ke':'徵羽摩柯','xing-chen':'星尘','hai-yi':'海伊','shi-an':'诗岸','xin-hua':'心华'}
        title='与'.join(names.get(r,r) for r in refs[:2])+'的关系记录';first=s.splitlines()[0];s=s.replace(first,first+'\n## '+title,1)
    if s!=old:p.write_text(s,encoding='utf-8');changed.append(f)
    row['sha256']=hashlib.sha256(s.encode()).hexdigest()
LEDGER.write_text(json.dumps(ledger,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'entities-p1-fix-files.json').write_text(json.dumps(sorted(set(changed)),ensure_ascii=False,indent=2),encoding='utf-8')
print('P1/P2 repair files',len(set(changed)))
