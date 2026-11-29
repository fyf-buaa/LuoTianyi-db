"""Bounded continuation after independent semantic-recovery rejection.

Never rewrites earlier auditors' ledgers, evidence, reports or scripts. The
continuation manifest is an explicit overlay on the frozen earlier evidence.
"""
from __future__ import annotations
import argparse, base64, collections, concurrent.futures, datetime, gzip
import hashlib, json, re, time, urllib.request
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
PREFIX='music-continuation'
PRIMARY='原投稿署名与版本信息（来源限定）'
SCOPES=['music','music_non_luotianyi','music_review','suspicious_music']

def read(name):
    return json.loads((OUT/name).read_text(encoding='utf-8'))

def dump(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='')

def digest(raw): return hashlib.sha256(raw).hexdigest()

def table(text):
    block=section(text,'基本信息')
    return {m.group(1).strip():m.group(2).strip() for m in re.finditer(r'^\|\s*([^|]+?)\s*\|\s*([^|]*)\s*\|\s*$',block,re.M) if m.group(1).strip() not in ['字段','------']}

def section(text,heading):
    m=re.search(r'^### '+re.escape(heading)+r'[ \t]*\r?$',text,re.M)
    if not m:return ''
    tail=text[m.end():];n=re.search(r'^### ',tail,re.M)
    return tail[:n.start() if n else len(tail)].strip()

def load_cache():
    cache={}
    with gzip.open(OUT/'music-bilibili-metadata.jsonl.gz','rt',encoding='utf-8') as f:
        for r in map(json.loads,f):
            if r.get('status')=='ok':cache[r['bvid']]=r['response']['data']
    for name in ['acceptance-music-fresh-sources.json','acceptance-music-fresh-extended.json',PREFIX+'-fresh-sources.json']:
        if not (OUT/name).exists():continue
        for r in read(name).get('responses',[]):
            body=r.get('response',{});d=body.get('data')
            if body.get('code')==0 and isinstance(d,dict) and d.get('bvid'):cache[d['bvid']]=d
    return cache

def key(s):return re.sub(r'[^\w\u4e00-\u9fff]','',s.lower())

def contexts(desc,title):
    """Only explicit section markers create persistent attribution scope.

    A STAFF/STF reset ends a previous human/original block. Incidental links
    embedded in prose or in another song's listing never create a new block.
    """
    state=('unscoped','');output=[]
    for raw in desc.splitlines():
        line=raw.strip();clean=line.strip('—-#=【】[]()（） \t')
        if re.fullmatch(r'(?:原曲|原版|原|本家)\s*(?:staff|stf)(?:列表)?[：: ]*',clean,re.I):
            state=('original',line)
        elif re.fullmatch(r'(?:翻调|翻唱|二创|本版|本次|重制)\s*(?:staff|stf|制作人员)(?:列表)?[：: ]*',clean,re.I):
            state=('current','')
        elif re.fullmatch(r'(?:staff|stf|staff列表|制作人员|制作组)[：: ]*',clean,re.I):
            state=('current','')
        elif re.match(r'^(?:人声本家|人聲本家|人声版|人本)(?:[：:\s（(]|$)',clean,re.I) or re.match(r'^[—\-#=\s]*[【\[（(]?(?:人声本家|人聲本家|人声版|人本)(?:[】\]）)]\s*|[：:\s]|$)',line,re.I):
            state=('human',line)
        elif re.match(r'^(?:SV本家|VC本家|Vocaloid本家|Vocaloid本|SV|VC)(?:[：:\s]|$)',clean,re.I) or re.match(r'^[—\-#=\s]*[【\[（(]?(?:SV本家|VC本家|Vocaloid本家|Vocaloid本|SV|VC)(?:[】\]）)]\s*|[：:\s]|$)',line,re.I):
            state=('current','')
        elif state[0]=='original' and line.startswith(('《','【','[')) and key(clean)==key(title):
            state=('current','')
        # A vocalist line can itself explicitly distinguish the VC version.
        # Never attach a preceding human-version label to that inline credit.
        if re.search(r'(?:演唱|歌姬).*(?:VC本家|SV本家)',line,re.I):output.append(('current',line))
        else:output.append(state)
    return output

def contextual_credit(credit,lines,states):
    positions=[i for i,line in enumerate(lines) if line.strip()==credit['source_line'].strip()]
    assert positions,credit
    idx=positions[0];kind,context=states[idx];old=credit.get('context','')
    if kind=='unscoped' and old:
        # Preserve prior explicit alternate-version wording where the source
        # has no unambiguous new section boundary. Do not treat arbitrary prose
        # containing a token such as "VC" or "制作" as an attribution heading.
        is_version=bool(re.search(r'人声|人本|(?:原|本家).{0,5}(?:staff|stf)|VC本家|SV本家',old,re.I))
        inline_original=bool(re.search(r'(?:原|本家).{0,5}(?:staff|stf).*(?:作曲|演唱|作词)',old,re.I))
        exact_marker=old.strip() in [line.strip() for line in lines]
        if is_version and exact_marker and (not inline_original or old.strip()==credit['source_line'].strip()):
            context=old;kind='human_or_alternate_source_label'
    return kind,context

# Exact source labels and role distinctions. No database-only additional
# singer or inferred voicebank is introduced by these decisions.
FIXES={
 'attack':{'演唱':'core:luo-tian-yi, member:yue-zheng-ling, member:yan-he、乐正龙牙、徵羽摩柯、墨清弦'},
 'baijiace':{'演唱':'member:yue-zheng-long-ya, member:yan-he、洛天依、乐正绫、星尘、徵羽摩柯'},
 'everlasting':{'演唱':'洛天依、言和、乐正绫、乐正龙牙、徵羽摩柯、墨清弦（投稿标题“Vsinger全员”；名单与VocaDB交叉）'},
 'chichao-2':{'演唱':'洛天依AI（主唱）','和声':'言和V5 Sweet（原投稿署名）','念白':'言和V5 Normal（原投稿署名）'},
 'chichao-3':{'演唱':'洛天依AI（主唱）','和声':'言和V5 Sweet（原投稿署名）','念白':'言和V5 Normal（原投稿署名）'},
 'fuhua':{'和声':'言和、乐正绫（原投稿署名）','引擎':'ACE Studio（原投稿说明）'},
 'guaiguaimiaomiaowang':{'演唱':'core:luo-tian-yi、言和'},
 'jiuan':{'演唱':'core:luo-tian-yi、言和'},
 'jizhouzhixia':{'演唱':'core:luo-tian-yi、乐正绫'},
 'mingyuetianya-2':{'客演':'言和（原投稿翻唱署名 ft.；主辅分工未细分）'},
 'nanao':{'客演':'乐正绫（原投稿标题 feat.；主辅分工未细分）'},
 'piyingxi':{'客演':'乐正龙牙（原投稿标题 Feat.；主辅分工未细分）'},
 'say-a-good-bye':{'客演':'星尘（原投稿标题 Ft.；主辅分工未细分）'},
 'tonghang':{'演唱':'core:luo-tian-yi, member:yue-zheng-ling、心华'},
 'wohuipeinidaomingtian':{'合唱':'VSINGER ACE 全员（原投稿原文；该行未逐人列名）'},
 'xinmang':{'演唱':'core:luo-tian-yi（主唱）','和声':'乐正绫（原投稿署名）','引擎':'ACE Studio（原投稿说明）'},
 'zhongyanshimo':{'和声':'星尘（原投稿署名）'},
 'zhongyanshimo-2':{'和声':'星尘（原投稿署名）'},
 'elongdeguodu':{'演唱':'member:yue-zheng-long-ya、徵羽摩柯'},
 'fanshizhiren':{'和声':'洛天依、言和（原投稿署名）'},
 'haowawaji':{'念白':'言和、洛天依（原投稿“友情念白”）'},
 'heianshenpan':{'剧情人声':'洛天依（尽远·斯诺克；原投稿署名为“剧情…Vocal”）'},
 'hengshupiedianzhe':{'和声':'赤羽（原投稿署名）'},
 'huafenzheng':{'演唱':'member:shi-an、海伊'},
 'huangjie':{'和声':'洛天依（原投稿署名）','引擎':'ACE Studio（原投稿说明）'},
 'jiaolvzhongdunvhai':{'客演':'洛天依（原投稿标题 feat.；主辅分工未细分）'},
 'mangguojiamianxiansheng':{'演唱':'member:shi-an、洛天依'},
 'mengyouji-2':{'和声':'洛天依、乐正绫（原投稿署名）'},
 'mingyunzhicheng':{'和声':'星尘、诗岸、海伊、苍穹、永夜Minus、夏语遥（原投稿署名）'},
 'wanmeidezhenkong':{'演唱':'member:xing-chen、诗岸'},
 'wulai':{'演唱':'member:shi-an, member:hai-yi、赤羽'},
 'xiandinghuaqi':{'演唱':'core:luo-tian-yi（本表指定投稿）'},
 'yiluoliumeng':{'演唱':'member:xin-hua、星尘'},
 'zhangpingchuan':{'演唱':'赤羽、江上曜、Minus（原投稿“领衔主演”；Minus兼念白）','伴唱':'星尘、诗岸、雲宇光、苍穹（原投稿署名）'},
}

def fresh():
    plan={r['entity']:r for r in read('music-match-plan.json')['matches']}
    errors=read('acceptance-music-semantic-check-results.json')['errors']
    ledger={r['path']:r for r in read('music-ledger.json')['entries']}
    bvs={ledger[r['path']]['fields_after']['视频ID'] for r in errors}
    for name in FIXES:
        p=plan['music:'+name]
        assert len(p['original_bilibili_pvs'])==1,(name,p['original_bilibili_pvs'].keys())
        bvs.update(p['original_bilibili_pvs'])
    bvs.add('BV1HF411J7rZ')
    targets=['https://api.bilibili.com/x/web-interface/view?bvid='+b for b in sorted(bvs)]
    targets+=['https://vocadb.net/api/songs/'+str(plan['music:'+n]['vocadb_id'])+'?fields=Artists,PVs,Names' for n in ['1282','attack','baijiace','everlasting']]
    def one(url):
        stamp=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()
        result={'url':url,'checked_at':stamp}
        for attempt in range(2):
            try:
                req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; LuoTianyi-db factual audit)','Accept':'application/json'})
                with urllib.request.urlopen(req,timeout=25) as response:
                    raw=response.read();result.update(http_status=response.status,raw_sha256=digest(raw),response=json.loads(raw))
                return result
            except Exception as e:result['error']=str(e);time.sleep(.4)
        return result
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(one,targets))
    dump(PREFIX+'-fresh-sources.json',{'as_of':'2026-11-29','source_scope':'Fresh exact primary upload endpoints; four independently retrievable database identities. HTTP success does not verify every claim.','responses':results})
    print(json.dumps({'endpoints':len(results),'http_200':sum(r.get('http_status')==200 for r in results),'bilibili_code_0':sum(r.get('response',{}).get('code')==0 for r in results)},ensure_ascii=False))

def patch_fields(text,changes):
    m=re.search(r'^### 基本信息[ \t]*\r?$',text,re.M);assert m
    n=re.search(r'^### ',text[m.end():],re.M);end=m.end()+n.start() if n else len(text)
    block=text[m.end():end]
    for field,value in changes.items():
        pattern=r'^(\| '+re.escape(field)+r' \| )[^\r\n]*( \|)$'
        if re.search(pattern,block,re.M):block=re.sub(pattern,lambda z:z[1]+value+z[2],block,count=1,flags=re.M)
        else:block=block.rstrip()+'\n| '+field+' | '+value+' |\n\n'
    return text[:m.end()]+block+text[end:]

def apply():
    manifest_path=OUT/(PREFIX+'-manifest.json')
    if manifest_path.exists():raise RuntimeError('Continuation is already applied. Run check; never replay a completed mutation.')
    ledger=read('music-ledger.json')['entries'];plans={r['entity']:r for r in read('music-match-plan.json')['matches']};cache=load_cache()
    fresh_by_bv={r['response']['data']['bvid']:r for r in read(PREFIX+'-fresh-sources.json')['responses'] if r.get('response',{}).get('code')==0 and isinstance(r.get('response',{}).get('data'),dict) and r['response']['data'].get('bvid')}
    records=read('acceptance-music-semantic-recovery-results.json')['entries'];oldrecords={r['path']:r for r in records}
    downgraded=set(read('music-downgraded-identities.json'))
    assert not downgraded.intersection('music:'+n for n in FIXES)
    changes={};snapshots=[];context_total=0;review=[]
    def remember(path,text,kind,detail):
        if path not in changes:
            raw=(ROOT/path).read_bytes();snapshots.append({'path':path,'raw_base64':base64.b64encode(raw).decode(),'sha256':digest(raw)})
            changes[path]={'path':path,'entity':next(r['entity'] for r in ledger if r['path']==path),'sha256_before_continuation':digest(raw),'changes':[]}
        changes[path]['changes'].append({'kind':kind,**detail})
        (ROOT/path).write_text(text,encoding='utf-8',newline='')
    # Re-evaluate every one of the 1,974 source summaries, not just rejected examples.
    for row in ledger:
        path=row['path'];record=oldrecords.get(path)
        if not record:continue
        bv=record['primary_bvid'];d=cache[bv];lines=d.get('desc','').splitlines();states=contexts(d.get('desc',''),row['fields_after'].get('曲名',''))
        current=(ROOT/path).read_text(encoding='utf-8-sig');primary=section(current,PRIMARY);replacement=primary;newcredits=[];updates=[]
        for c in record['primary_extraction']['credit_lines']:
            item=dict(c);positions=[i for i,line in enumerate(lines) if line.strip()==c['source_line'].strip()]
            assert positions,(path,c)
            idx=positions[0];kind,context=states[idx];item['context']=context
            item['source_section_kind']=kind;newcredits.append(item)
            if context!=c.get('context',''):
                oldnote='（来源上下文：'+c['context']+'）' if c.get('context') else ''
                newnote='（来源上下文：'+context+'）' if context else ''
                old='- 投稿署名'+oldnote+'：'+c['text'];new='- 投稿署名'+newnote+'：'+c['text']
                assert old in replacement,(path,old)
                replacement=replacement.replace(old,new,1);updates.append({'source_line':c['source_line'],'old_context':c.get('context',''),'new_context':context,'source_section_kind':kind})
        if updates:
            after=current.replace(primary,replacement,1);context_total+=len(updates)
            remember(path,after,'source_context_correction',{'primary_bvid':bv,'credit_context_changes':updates})
            changes[path]['primary_extraction']={**record['primary_extraction'],'credit_lines':newcredits}
    # Only selected primary-supported corrections. Other conflicts remain candidates.
    for name,fields in FIXES.items():
        entity='music:'+name;p=plans[entity];bv=next(iter(p['original_bilibili_pvs']));d=cache[bv]
        if bv not in fresh_by_bv:raise RuntimeError('Fresh primary response missing: '+bv)
        assert p['match_rule']=='exact_title_and_same_bilibili_video' or name in ['attack','baijiace']
        source='https://www.bilibili.com/video/'+bv+'/'
        relevant=[line.strip() for line in d.get('desc','').splitlines() if re.search(r'演唱|主唱|和声|合唱|念白|伴唱|Vocal|歌手|领衔主演|剧情：|^歌：|^唱_',line,re.I) and len(line)<500]
        # The primary title is retained in full; staff excerpts retain raw roles.
        for path in p['paths']:
            current=(ROOT/path).read_text(encoding='utf-8-sig');before=table(current)
            actual=dict(fields)
            if not before.get('视频ID'):actual['视频ID']=bv
            tags=before.get('标签','')
            if any(k in fields for k in ['演唱','和声','客演','合唱','伴唱','念白','剧情人声']) and '独唱' in tags:
                if name not in ['xiandinghuaqi']:
                    actual['标签']=re.sub(r'(^|[,，、]\s*)独唱(?=\s*[,，、]|$)','',tags).strip(' ,，、')
            after=patch_fields(current,actual)
            after=after.replace('以下表格及原有正文为历史收录信息，不能视为已确认事实','除本次接续中逐项引证的演唱/人声分工字段外，其他表格字段及原有正文仍为历史收录信息，不能视为已确认事实',1)
            heading='### 演唱与版本补核（2026-11-29接续）'
            note=heading+'\n\n本次仅按本表指定投稿修正演唱或主辅人声字段，不代表创作团队、最早发行日、引擎及其他原导入文字已全面核实。此前正文中的旧阵容描述仍作为历史线索保留；与正式字段不一致时，以本节明确引用的投稿署名为准。\n\n'
            note+='- 指定投稿标题：“'+d['title']+'”；投稿者“'+d['owner']['name']+'”（UID '+str(d['owner']['mid'])+'）。\n'
            note+='- [原投稿]('+source+')；[VocaDB对应作品记录]('+p['vocadb_url']+')。数据库列示阵容仅用于交叉核对，主唱、客演、和声、念白或剧情角色以投稿原文区分。\n'
            for line in relevant:note+='- 投稿原文：'+line+'\n'
            if not relevant or name in ['everlasting','baijiace']:
                note+='- 阵容依据：原投稿标题的歌手列名/全员标注与上述作品的数据库阵容交叉核对；未把数据库中的声库版本细分当作已逐项核声。\n'
            note+='\n'
            m=re.search(r'^### 来源[ \t]*$',after,re.M);assert m,path
            after=after[:m.start()]+note+after[m.start():]
            remember(path,after,'primary_supported_formal_field_correction',{'primary_bvid':bv,'identity_match_rule':p['match_rule'],'fresh_source_url':fresh_by_bv[bv]['url'],'vocadb_url':p['vocadb_url'],'original_primary_pv':p['original_bilibili_pvs'][bv],'field_changes':{k:{'old':before.get(k),'new':v} for k,v in actual.items() if before.get(k)!=v},'primary_excerpt':relevant,'primary_title':d['title']})
        review.append({'entity':entity,'decision':'corrected_selected_source_explicit_vocal_roles','paths':p['paths'],'primary_bvid':bv})
    for path,row in changes.items():
        raw=(ROOT/path).read_bytes();row['sha256_after_continuation']=digest(raw);row['fields_after_continuation']=table(raw.decode('utf-8'))
    with gzip.open(OUT/(PREFIX+'-before.jsonl.gz'),'wt',encoding='utf-8') as f:
        for row in snapshots:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    conflict_reviews=[]
    for c in read('music-singer-conflicts.json'):
        entity=c['entity'];p=plans[entity]
        selected=next((r for r in review if r['entity']==entity),None)
        reason='Multiple original-video references can identify different performance versions; no automatic merge.' if len(p.get('original_video_ids',[]))>1 else 'Primary title/explicit role alone does not establish every extra database vocalist or remove an inherited singer; version and/or creator review remains necessary.'
        if entity in downgraded:reason='Protected prior identity downgrade; no identity promotion or singer replacement permitted without new resolving evidence.'
        bvs=c['candidate_video_ids'];available=[b for b in bvs if b in cache]
        conflict_reviews.append({'entity':entity,'paths':c['paths'],'original_singer':c['original_singer'],'database_labels':[r['name'] for r in c['database_vocalists']], 'primary_titles':{b:cache[b]['title'] for b in available},'match_rule':p['match_rule'],'decision':selected['decision'] if selected else 'retained_unresolved','reason': 'Primary raw title/credit roles, exact selected upload and database original-PV identity reviewed; see file deltas.' if selected else reason})
    segment_reviews=[]
    for r in read('acceptance-music-vocalist-segment-candidates.json'):
        line=r['line'];text=r['raw_segment'];entity=r['entity'];p=r['path'];bv=r['bvid'];d=cache[bv];positions=[i for i,l in enumerate(d.get('desc','').splitlines()) if l.strip()==line.strip()];states=contexts(d.get('desc',''),table((ROOT/p).read_text(encoding='utf-8-sig')).get('曲名',''));kinds=[states[i][0] for i in positions]
        if re.search(r'\boff\s*vocal\b',line,re.I):decision='instrumental_resource_not_singer'
        elif entity in ['music:neijuanrensheng','music:guanyunideshikonglvxing','music:xingseyuezhang']:decision='explicit_title_description_version_conflict_retained'
        elif re.search(r'V家.*人本|vc歌姬',line,re.I) or entity in ['music:meijianxinshang','music:emofictionist','music:jinxihexi']:decision='source_separates_human_and_virtual_versions_no_roster_merge'
        elif 'original' in kinds or 'human' in kinds:decision='alternate_original_or_human_version_no_roster_merge'
        elif entity in ['music:jingguang','music:lianjinshaonvrizhi','music:miju','music:poxiaojiangzhi','music:weizhanersheng','music:miaowubupa','music:yuxingzhiyue']:decision='fictional_role_or_character_alias_not_additional_vocal_performer'
        elif entity in ['music:buzhisuoyun','music:lianchuishenyuan']:decision='known_formal_correction_present_and_preserved'
        else:decision='source_label_engine_suffix_account_mention_or_credit_delimiter_not_additional_singer'
        segment_reviews.append({**r,'new_source_section_kinds':kinds,'decision':decision,'scope':'Candidate-specific review of the visible source segment; full audio roster not claimed.'})
    manifest={'as_of':'2026-11-29','author_is_independent_acceptor':False,'base_ledger':'music-ledger.json','base_recovery':'acceptance-music-semantic-recovery-results.json','base_ledger_sha256':digest((OUT/'music-ledger.json').read_bytes()),'base_recovery_sha256':digest((OUT/'acceptance-music-semantic-recovery-results.json').read_bytes()),'source_context_credit_changes':context_total,'changed_documents':len(changes),'formal_correction_entities':len(FIXES),'formal_correction_documents':sum(len(plans['music:'+n]['paths']) for n in FIXES),'protected_downgraded_identities':sorted(downgraded),'entries':list(changes.values()),'conflict_reviews':conflict_reviews,'segment_reviews':segment_reviews,'independent_acceptance_pending':True}
    dump(PREFIX+'-manifest.json',manifest)
    print(json.dumps({k:v for k,v in manifest.items() if k not in ['entries','conflict_reviews','segment_reviews','protected_downgraded_identities']},ensure_ascii=False,indent=2))

def check():
    manifest=read(PREFIX+'-manifest.json');errors=[];ledger=read('music-ledger.json')['entries'];overlay={r['path']:r for r in manifest['entries']};entities=set();files=[]
    for directory in SCOPES:
        for path in (ROOT/directory).rglob('*.md'):
            raw=path.read_bytes();text=raw.decode('utf-8-sig');rel=path.relative_to(ROOT).as_posix();files.append(rel)
            m=re.match(r'^#\s+(\S+)',text)
            if m:entities.add(m[1])
            if re.findall(r'^### 来源\s*$',text,re.M).__len__()>1:errors.append([rel,'duplicate_source_heading'])
    for row in ledger:
        path=row['path'];o=overlay.get(path);want=o['sha256_after_continuation'] if o else row['sha256_after']
        if digest((ROOT/path).read_bytes())!=want:errors.append([path,'overlay_or_base_hash_mismatch'])
    before={}
    with gzip.open(OUT/(PREFIX+'-before.jsonl.gz'),'rt',encoding='utf-8') as f:
        for r in map(json.loads,f):before[r['path']]=r
    for p,o in overlay.items():
        raw=base64.b64decode(before[p]['raw_base64']);current=(ROOT/p).read_text(encoding='utf-8-sig');old=raw.decode('utf-8-sig')
        if digest(raw)!=o['sha256_before_continuation']:errors.append([p,'before_snapshot_hash'])
        # Existing unique history and every original source link must survive.
        for h in re.findall(r'^### (.+)$',old,re.M):
            expected=section(old,h)
            for c in o['changes']:
                if c['kind']=='official_gender_pronoun_correction':
                    for line in c['line_changes']:expected=expected.replace(line['old'],line['new'])
            if h not in ['基本信息',PRIMARY] and expected not in section(current,h):errors.append([p,'unintended_content_change',h])
        if any(k in p for k in ['1282']):pass
    for ent in manifest['protected_downgraded_identities']:
        for row in ledger:
            if row['entity']==ent and row['path'] in overlay:errors.append([row['path'],'protected_downgrade_changed'])
    results={'as_of':'2026-11-29','author_self_check_only':True,'files':len(files),'unique_entities':len(entities),'base_identity_cross_checked_documents':sum(r['external_review']=='identity_and_original_video_cross_checked' for r in ledger),'base_identity_cross_checked_entities':len({r['entity'] for r in ledger if r['external_review']=='identity_and_original_video_cross_checked'}),'new_official_records':5,'continuation_changed_documents':len(overlay),'formal_correction_entities':manifest['formal_correction_entities'],'formal_correction_documents':manifest['formal_correction_documents'],'context_credit_changes':manifest['source_context_credit_changes'],'reviewed_prior_conflicts':len(manifest['conflict_reviews']),'retained_unresolved_conflict_entities':sum(r['decision']=='retained_unresolved' for r in manifest['conflict_reviews']),'reviewed_vocal_segments':len(manifest['segment_reviews']),'protected_downgrades':len(manifest['protected_downgraded_identities']),'errors':errors,'status':'pass_author_bounded_checks' if not errors else 'fail'}
    dump(PREFIX+'-check-results.json',results);print(json.dumps(results,ensure_ascii=False,indent=2))

def refine():
    """Conservative read-back repair; preserve explicit old version labels."""
    manifest=read(PREFIX+'-manifest.json');overlay={r['path']:r for r in manifest['entries']}
    records={r['path']:r for r in read('acceptance-music-semantic-recovery-results.json')['entries']}
    ledger={r['path']:r for r in read('music-ledger.json')['entries']};cache=load_cache();snapshots={}
    with gzip.open(OUT/(PREFIX+'-before.jsonl.gz'),'rt',encoding='utf-8') as f:
        for r in map(json.loads,f):snapshots[r['path']]=r
    changed_now=0
    for path,record in records.items():
        oldrow=overlay.get(path);current=(ROOT/path).read_text(encoding='utf-8-sig');primary=section(current,PRIMARY);replacement=primary
        d=cache[record['primary_bvid']];lines=d.get('desc','').splitlines();states=contexts(d.get('desc',''),ledger[path]['fields_after'].get('曲名',''))
        activecredits=oldrow.get('primary_extraction',{}).get('credit_lines',record['primary_extraction']['credit_lines']) if oldrow else record['primary_extraction']['credit_lines']
        newcredits=[];updates=[]
        for old,active in zip(record['primary_extraction']['credit_lines'],activecredits):
            kind,context=contextual_credit(old,lines,states);item={**old,'context':context,'source_section_kind':kind};newcredits.append(item)
            if context!=active.get('context',''):
                def render(c):return '- 投稿署名'+('（来源上下文：'+c['context']+'）' if c.get('context') else '')+'：'+c['text']
                before=render(active);after=render(item);assert before in replacement,(path,before)
                replacement=replacement.replace(before,after,1)
            if context!=old.get('context',''):updates.append({'source_line':old['source_line'],'old_context':old.get('context',''),'new_context':context,'source_section_kind':kind})
        after=current.replace(primary,replacement,1)
        if after!=current:
            if path not in snapshots:
                raw=(ROOT/path).read_bytes();snapshots[path]={'path':path,'raw_base64':base64.b64encode(raw).decode(),'sha256':digest(raw)}
            (ROOT/path).write_text(after,encoding='utf-8',newline='');changed_now+=1
        row=oldrow or {'path':path,'entity':ledger[path]['entity'],'sha256_before_continuation':snapshots[path]['sha256'] if path in snapshots else digest((ROOT/path).read_bytes()),'changes':[]}
        row['changes']=[r for r in row['changes'] if r['kind']!='source_context_correction']
        if updates:row['changes'].insert(0,{'kind':'source_context_correction','primary_bvid':record['primary_bvid'],'credit_context_changes':updates})
        if row['changes']:
            row['primary_extraction']={**record['primary_extraction'],'credit_lines':newcredits}
            vocal=[]
            for c in record['primary_extraction'].get('vocal_lines',[]):
                original={'source_line':c['text'],'text':c['text'],'context':c.get('context','')}
                kind,context=contextual_credit(original,lines,states);vocal.append({**c,'context':context,'source_section_kind':kind})
            row['primary_extraction']['vocal_lines']=vocal
            raw=(ROOT/path).read_bytes();row['sha256_after_continuation']=digest(raw);row['fields_after_continuation']=table(raw.decode('utf-8'));overlay[path]=row
        elif path in overlay:
            assert (ROOT/path).read_bytes()==base64.b64decode(snapshots[path]['raw_base64']),(path,'restoration not exact')
            del overlay[path]
    manifest['entries']=list(overlay.values());manifest['changed_documents']=len(overlay);manifest['source_context_credit_changes']=sum(len(c['credit_context_changes']) for r in overlay.values() for c in r['changes'] if c['kind']=='source_context_correction')
    for r in manifest['segment_reviews']:
        record=records[r['path']];d=cache[r['bvid']];lines=d.get('desc','').splitlines();states=contexts(d.get('desc',''),ledger[r['path']]['fields_after'].get('曲名',''))
        old=next((c for c in record['primary_extraction']['credit_lines'] if c['source_line'].strip()==r['line'].strip()),{'source_line':r['line'],'text':r['line'],'context':''})
        kind,context=contextual_credit(old,lines,states);r['new_source_section_kinds']=[kind];r['source_context_after_refinement']=context
        if (kind in ['original','human','human_or_alternate_source_label']) and r['decision']=='source_label_engine_suffix_account_mention_or_credit_delimiter_not_additional_singer':r['decision']='alternate_original_or_human_version_no_roster_merge'
    manifest['refinement']='Preserve existing explicit alternate-version qualifiers unless an anchored STAFF/current-version boundary supersedes them; retain inline VC and original-staff distinctions.'
    dump(PREFIX+'-manifest.json',manifest)
    with gzip.open(OUT/(PREFIX+'-before.jsonl.gz'),'wt',encoding='utf-8') as f:
        for path in overlay:f.write(json.dumps(snapshots[path],ensure_ascii=False)+'\n')
    print(json.dumps({'readback_refined_documents':changed_now,'final_changed_documents':len(overlay),'final_context_changes':manifest['source_context_credit_changes']},ensure_ascii=False))

def gender():
    """Minimal fix for the independent acceptor's eleven active Yanhe lines."""
    manifest=read(PREFIX+'-manifest.json');overlay={r['path']:r for r in manifest['entries']};ledger={r['path']:r for r in read('music-ledger.json')['entries']};snapshots={}
    with gzip.open(OUT/(PREFIX+'-before.jsonl.gz'),'rt',encoding='utf-8') as f:
        for r in map(json.loads,f):snapshots[r['path']]=r
    findings=[]
    for directory in SCOPES:
        for path in (ROOT/directory).rglob('*.md'):
            text=path.read_text(encoding='utf-8-sig');active=re.split(r'^### 原导入',text,flags=re.M)[0]
            singer=section(active,'演唱者');linechanges=[]
            for line in singer.splitlines():
                label=re.match(r'^([-*]\s+\*\*(?:member:)?yan-he\*\*)(.*)$',line,re.I)
                if not label:continue
                body=label[2]
                if not re.search(r'\b(?:male|his)\b',body,re.I):continue
                newbody=re.sub(r'\bmale\b','female',body)
                newbody=re.sub(r'\bhis\b','her',newbody)
                new=label[1]+newbody
                if new!=line:linechanges.append({'old':line,'new':new})
            if linechanges:findings.append((path,text,linechanges))
    if not findings:
        print('No active Yanhe male/pronoun defects remain.');return
    assert len(findings)==11,{'candidate_count':len(findings),'paths':[str(p) for p,t,v in findings[:15]]}
    for path,text,linechanges in findings:
        rel=path.relative_to(ROOT).as_posix();raw=path.read_bytes()
        if rel not in snapshots:snapshots[rel]={'path':rel,'raw_base64':base64.b64encode(raw).decode(),'sha256':digest(raw)}
        row=overlay.get(rel) or {'path':rel,'entity':ledger[rel]['entity'],'sha256_before_continuation':digest(raw),'changes':[]}
        for c in linechanges:text=text.replace(c['old'],c['new'],1)
        path.write_text(text,encoding='utf-8',newline='')
        row['changes'].append({'kind':'official_gender_pronoun_correction','requested_by':'independent_music_acceptor','source_evidence':'music-yanhe-official-evidence.json','evidence_urls':['https://vsinger.com/vsinger','https://api.bilibili.com/x/web-interface/card?mid=406948276'],'line_changes':linechanges})
        row['sha256_after_continuation']=digest(path.read_bytes());row['fields_after_continuation']=table(text);overlay[rel]=row
    manifest['entries']=list(overlay.values());manifest['changed_documents']=len(overlay);manifest['independent_requested_gender_fix_documents']=len(findings)
    dump(PREFIX+'-manifest.json',manifest)
    with gzip.open(OUT/(PREFIX+'-before.jsonl.gz'),'wt',encoding='utf-8') as f:
        for rel in overlay:f.write(json.dumps(snapshots[rel],ensure_ascii=False)+'\n')
    print(json.dumps({'minimal_gender_pronoun_files':len(findings),'total_changed_documents':len(overlay),'paths':[p.relative_to(ROOT).as_posix() for p,t,c in findings]},ensure_ascii=False,indent=2))

def followup():
    """Four exact independently confirmed current-vs-human-link boundaries."""
    targets={'music/mosi.md':5,'music/sanxiaming.md':8,'music_review/batch_088/sanxiaming.md':8,'music_non_luotianyi/wuwangcao.md':7}
    manifest=read(PREFIX+'-manifest.json');overlay={r['path']:r for r in manifest['entries']};ledger={r['path']:r for r in read('music-ledger.json')['entries']};records={r['path']:r for r in read('acceptance-music-semantic-recovery-results.json')['entries']};snapshots={}
    with gzip.open(OUT/(PREFIX+'-before.jsonl.gz'),'rt',encoding='utf-8') as f:
        for r in map(json.loads,f):snapshots[r['path']]=r
    for rel,expected_count in targets.items():
        path=ROOT/rel;raw=path.read_bytes();text=path.read_text(encoding='utf-8-sig');oldrow=overlay.get(rel);record=records[rel]
        extraction=oldrow.get('primary_extraction',record['primary_extraction']) if oldrow else record['primary_extraction']
        if any(c.get('requested_by')=='independent_music_acceptor_followup' for c in (oldrow or {}).get('changes',[])):continue
        if rel not in snapshots:snapshots[rel]={'path':rel,'raw_base64':base64.b64encode(raw).decode(),'sha256':digest(raw)}
        row=oldrow or {'path':rel,'entity':ledger[rel]['entity'],'sha256_before_continuation':digest(raw),'changes':[]};newcredits=[];updates=[];markers=set()
        for c in extraction['credit_lines']:
            context=c.get('context','');item=dict(c)
            if re.search(r'人声本家',context):
                old='- 投稿署名（来源上下文：'+context+'）：'+c['text'];new='- 投稿署名：'+c['text'];assert old in text,(rel,old)
                text=text.replace(old,new,1);item['context']='';item['source_section_kind']='current_virtual_performance_after_separate_human_link';markers.add(context);updates.append({'source_line':c['source_line'],'old_context':context,'new_context':'','source_section_kind':item['source_section_kind']})
            newcredits.append(item)
        assert len(updates)==expected_count,(rel,len(updates),expected_count)
        source_url='https://www.bilibili.com/video/'+record['primary_bvid']+'/'
        note='\n'.join('- 原投稿另列的人声版本入口（源文）：'+s+'。该入口与下列当前虚拟歌手署名分开记录，不作为这些署名的版本限定。' for s in sorted(markers))+'\n\n'
        pos=text.index('- 投稿署名',text.index('### '+PRIMARY));text=text[:pos]+note+text[pos:]
        path.write_text(text,encoding='utf-8',newline='');newvocal=[{**c,'context':'' if c.get('context') in markers else c.get('context','')} for c in extraction.get('vocal_lines',[])]
        row['primary_extraction']={**extraction,'credit_lines':newcredits,'vocal_lines':newvocal};row['changes'].append({'kind':'source_context_correction','requested_by':'independent_music_acceptor_followup','primary_bvid':record['primary_bvid'],'independent_primary_cache':'acceptance-music-final-fresh-sources.json','credit_context_changes':updates});row['sha256_after_continuation']=digest(path.read_bytes());row['fields_after_continuation']=table(text);overlay[rel]=row
    manifest['entries']=list(overlay.values());manifest['changed_documents']=len(overlay);manifest['source_context_credit_changes']=sum(len(c['credit_context_changes']) for r in overlay.values() for c in r['changes'] if c['kind']=='source_context_correction');manifest['independent_requested_followup_context_documents']=4
    dump(PREFIX+'-manifest.json',manifest)
    with gzip.open(OUT/(PREFIX+'-before.jsonl.gz'),'wt',encoding='utf-8') as f:
        for rel in overlay:f.write(json.dumps(snapshots[rel],ensure_ascii=False)+'\n')
    print(json.dumps({'followup_context_documents':4,'final_documents':len(overlay),'final_context_credit_changes':manifest['source_context_credit_changes']},ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['fresh','apply','refine','gender','followup','check']);args=p.parse_args();globals()[args.action]()
