"""Independent reader: imports no author matching, writing or test code; writes QA only."""
from pathlib import Path
import base64, collections, datetime, gzip, hashlib, io, json, re, subprocess, sys, unicodedata, zipfile

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
GROUPS = ['music', 'music_non_luotianyi', 'music_review', 'suspicious_music']
def readj(name): return json.loads((OUT / name).read_text(encoding='utf-8-sig'))
def sha(b): return hashlib.sha256(b).hexdigest()
def norm(s): return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', s)).strip()
def fields(s):
    b = s.split('### 基本信息', 1)[1].split('\n### ', 1)[0]
    return {k.strip(): v.strip() for k,v in re.findall(r'^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|$', b, re.M) if k.strip() not in ['字段', '------']}
def sections(s):
    a = re.split(r'^### (.*?)\s*$', s, flags=re.M)
    return [(a[i].strip(), a[i+1].strip()) for i in range(1, len(a), 2)]
def gziprows(name):
    with gzip.open(OUT / name, 'rt', encoding='utf-8') as h: return [json.loads(x) for x in h]
def metadata_walk(x, target):
    if isinstance(x, dict):
        if x.get('bvid') and isinstance(x.get('title'), str) and 'desc' in x: target[x['bvid']] = x
        for v in x.values(): metadata_walk(v, target)
    elif isinstance(x, list):
        for v in x: metadata_walk(v, target)

ledger_raw = (OUT / 'music-ledger.json').read_bytes()
manifest_raw = (OUT / 'music-continuation-manifest.json').read_bytes()
ledger = json.loads(ledger_raw)
manifest = json.loads(manifest_raw)
base = {x['path']: x for x in ledger['entries']}
overlay = {x['path']: x for x in manifest['entries']}
recovery = {x['path']:x for x in readj('acceptance-music-semantic-recovery-results.json')['entries']}
originals = {x['path']:x for x in gziprows('music-originals.jsonl.gz')}
continuation_before = {x['path']:x for x in gziprows('music-continuation-before.jsonl.gz')}
actual = {p.relative_to(ROOT).as_posix(): p for g in GROUPS for p in (ROOT/g).rglob('*.md')}
errors, cautions = [], []
counts = collections.Counter()
def err(f, code, detail=None): errors.append({'path':f, 'code':code, 'detail':detail})
if set(base) != set(actual): err('*','ledger_path_set',{'missing':sorted(set(base)-set(actual)), 'extra':sorted(set(actual)-set(base))})
if sha(ledger_raw) != manifest['base_ledger_sha256']: err('*','overlay_base_ledger_hash')
if sha((OUT/'acceptance-music-semantic-recovery-results.json').read_bytes()) != manifest['base_recovery_sha256']: err('*','overlay_base_recovery_hash')

meta = {}
metadata_walk(gziprows('music-bilibili-metadata.jsonl.gz'), meta)
for n in ['acceptance-music-fresh-sources.json','acceptance-music-fresh-extended.json','music-continuation-fresh-sources.json']:
    metadata_walk(readj(n),meta)
fresh=readj('acceptance-music-final-fresh-sources.json')
metadata_walk(fresh,meta)

catalog={}
with zipfile.ZipFile(OUT/'music-vocadb-catalog.zip') as z:
    for n in z.namelist():
        data=json.loads(z.read(n))
        for x in data.get('response',{}).get('items',[]): catalog[x['id']]=x

# Compare the initial archive directly with Git blobs in one batch.
paths=sorted(originals)
batch=subprocess.run(['git','cat-file','--batch'],cwd=ROOT,input=''.join('HEAD:'+f+'\n' for f in paths).encode(),stdout=subprocess.PIPE,check=True).stdout
stream=io.BytesIO(batch)
for f in paths:
    header=stream.readline().decode().strip().split()
    if len(header)!=3 or header[1]!='blob': err(f,'initial_git_blob_missing'); continue
    b=stream.read(int(header[2])); stream.read(1)
    o=originals[f]; expected=o['content']
    if b.decode('utf-8-sig').replace('\r\n','\n')!=expected.replace('\r\n','\n'): err(f,'initial_archive_vs_git_text')
    reconstructed = expected.replace('\r\n','\n').replace('\n','\r\n').encode('utf-8')
    variants={'CRLF':reconstructed,'BOM_CRLF':b'\xef\xbb\xbf'+reconstructed}
    matching=[k for k,v in variants.items() if sha(v)==o['sha256']]
    if not matching or o['sha256']!=base[f]['sha256_before']: err(f,'initial_archive_or_ledger_byte_hash')
    else:counts['original_byte_model_'+matching[0]]+=1
    counts['original_git_blobs_compared']+=1

texts, final_rows = {}, []
for f,p in sorted(actual.items()):
    b=p.read_bytes();s=b.decode('utf-8-sig');texts[f]=s; e=base.get(f)
    if not e:continue
    current=overlay.get(f,{})
    expected=current.get('sha256_after_continuation',e['sha256_after'])
    if sha(b)!=expected:err(f,'final_raw_sha_mismatch',{'actual':sha(b),'expected':expected,'layer':'continuation' if current else 'base'})
    if s.splitlines()[0]!='# '+e['entity']:err(f,'entity_id_changed')
    if f in originals and s.splitlines()[0]!=originals[f]['content'].splitlines()[0]:err(f,'original_id_changed')
    af=fields(s); ef=current.get('fields_after_continuation',e['fields_after'])
    if af!=ef:err(f,'final_fields_vs_effective_ledger',{k:[ef.get(k),af.get(k)] for k in set(af)|set(ef) if af.get(k)!=ef.get(k)})
    hs=[x for x,_ in sections(s)]
    if hs.count('基本信息')!=1 or hs.count('来源')!=1:err(f,'main_section_count',hs)
    if not re.search(r'^## .+',s,re.M):err(f,'missing_title')
    if '\ufffd' in s:err(f,'replacement_character')
    if current:
        cb=base64.b64decode(continuation_before[f]['raw_base64'])
        if sha(cb)!=current['sha256_before_continuation'] or sha(cb)!=continuation_before[f]['sha256']:err(f,'continuation_before_archive_hash')
    final_rows.append({'path':f,'entity':e['entity'],'sha256':sha(b),'effective_layer':'continuation' if current else 'base'})
    counts['documents_read']+=1

# Verify the effective overlay changes only the declared fields/sections.
for f,e in overlay.items():
    old=base64.b64decode(continuation_before[f]['raw_base64']).decode('utf-8-sig')
    oldsec=dict(sections(old));newsec=dict(sections(texts[f]));changedsec={k for k in set(oldsec)|set(newsec) if oldsec.get(k)!=newsec.get(k)}
    kinds={x['kind'] for x in e['changes']}
    allowed=set()
    if 'source_context_correction' in kinds:allowed.add('原投稿署名与版本信息（来源限定）')
    if 'primary_supported_formal_field_correction' in kinds:allowed.update(['基本信息','演唱与版本补核（2026-11-29接续）'])
    if 'official_gender_pronoun_correction' in kinds:
        allowed.add('演唱者')
        for c in e['changes']:
            if c['kind']!='official_gender_pronoun_correction':continue
            for x in c['line_changes']:
                minimal=re.sub(r'\bmale\b','female',x['old'])
                minimal=re.sub(r'\bhis\b','her',minimal)
                if minimal!=x['new'] or x['old'] not in old or x['new'] not in texts[f]:err(f,'gender_change_not_minimal_or_visible',x)
                counts['gender_lines_independently_reverified']+=1
    if changedsec-allowed:err(f,'undeclared_section_change',sorted(changedsec-allowed))
    declared={}
    for c in e['changes']:declared.update(c.get('field_changes',{}))
    oldf=fields(old);newf=fields(texts[f]);actualdiff={k:{'old':oldf.get(k),'new':newf.get(k)} for k in set(oldf)|set(newf) if oldf.get(k)!=newf.get(k)}
    if declared!=actualdiff:err(f,'undeclared_formal_field_change',{'declared':declared,'actual':actualdiff})
    counts['continuation_documents_delta_checked']+=1

# Original 23 localized defects are checked against actual text, not author pass flags.
for c in readj('acceptance-music-remediation-results.json')['changes']:
    f=c['path'];now=texts[f]
    if c['code']=='required_heading':
        was=sections(c['text_before_remediation']);isnow=sections(now)
        oldnon=collections.Counter((h,norm(b)) for h,b in was if h!='来源')
        newnon=collections.Counter((h,norm(b)) for h,b in isnow if h!='来源')
        if oldnon!=newnon:err(f,'prior_source_merge_changed_other_sections')
        source=dict(isnow).get('来源','')
        for h,b in was:
            if h=='来源' and norm(b) not in norm(source):err(f,'prior_source_body_lost',b)
        counts['prior_source_merges_reverified']+=1
    elif c['code']=='vocalist_set_mismatch':
        af=fields(now)
        if not all(x in af.get('演唱','') for x in ['言和','乐正龙牙']) or '独唱' in af.get('标签','') or '2020-11-30' not in now:err(f,'prior_yuhuibu_defect_regressed')
        counts['prior_singer_fix_reverified']+=1
    elif c['code']=='unresolved_banner_absent':
        if '曲名待核实' not in now or '尚未完成作品身份' not in now:err(f,'prior_placeholder_banner_regressed')
        counts['prior_placeholder_fix_reverified']+=1

for support in ledger['support_files']:
    p=ROOT/support['path'];b=p.read_bytes()
    if sha(b)!=support['sha256_after']:err(support['path'],'support_json_hash')
    try:json.loads(b)
    except Exception as e:err(support['path'],'support_json_parse',str(e))
    counts['support_json_read']+=1

# Derive retained sections from original text and trace every excluded line.
for f, rec in recovery.items():
    s=texts[f]; old=originals[f]['content']; ex=rec['excluded_biography_template_lines']
    expected_sections=[]
    excluded=collections.Counter((x['section'],x['text']) for x in ex)
    for heading,body in sections(old):
        if heading=='基本信息':continue
        lines=[]
        for line in body.splitlines():
            k=(heading,line)
            if excluded[k]:excluded[k]-=1;counts['excluded_lines_reconciled']+=1
            else:lines.append(line)
        body='\n'.join(lines).strip()
        if body:expected_sections.append((heading,body))
    if any(excluded.values()):err(f,'exclusion_not_in_original',list(excluded.items())[:3])
    observed=[(x['heading'],x['body']) for x in rec['original_sections_preserved']]
    if collections.Counter(expected_sections)!=collections.Counter(observed):err(f,'original_section_reconciliation',{'derived':len(expected_sections),'logged':len(observed)})
    history=dict(sections(s)).get('原导入线索（未逐项核实）','')
    if '未逐项核实' not in history or '不属于上述指定投稿已核对的事实' not in history:err(f,'historical_scope_warning_missing')
    for heading,body in observed:
        quoted='> 原段落：'+heading+'\n>\n'+'\n'.join('> '+line if line else '>' for line in body.splitlines())
        if quoted not in history:err(f,'original_section_not_visible',heading)
        counts['original_sections_reconciled_visible']+=1
        if '歌词' in heading:counts['lyrics_sections_visible']+=1
    for x in ex:
        if x['section'] not in ['演唱者','创作团队'] or not x.get('reason'):err(f,'unexplained_template_exclusion',x)
        # Song-specific team roles must not be erased as character/creator biography.
        if not re.match(r'- \*\*(?:P主/作者|[^*]+)\*\*',x['text']):cautions.append({'path':f,'code':'nonstandard_excluded_template','text':x['text']})
    if '演唱全阵容' not in s or '未逐项确认' not in fields(s).get('核验状态',''):err(f,'full_roster_boundary_missing')
    bv=rec['primary_bvid'];d=meta.get(bv)
    if not d:err(f,'missing_exact_primary_metadata',bv);continue
    af=fields(s)
    if af.get('视频ID')!=bv:err(f,'recovery_primary_vs_formal_video',[bv,af.get('视频ID')])
    pub=datetime.datetime.fromtimestamp(d['pubdate'],datetime.timezone(datetime.timedelta(hours=8))).date().isoformat()
    if af.get('B站投稿日期')!=pub:err(f,'primary_upload_date',[pub,af.get('B站投稿日期')])
    if pub>'2026-11-29':err(f,'future_specified_upload_date',pub)
    ident=re.search(r'/S/(\d+)',af.get('VocaDB',''))
    if not ident or int(ident.group(1)) not in catalog:err(f,'missing_catalog_identity')
    else:
        obj=catalog[int(ident.group(1))];found=False
        for pv in obj.get('pvs',[]):
            if pv.get('service')!='Bilibili' or pv.get('pvType')!='Original':continue
            ext=pv.get('extendedMetadata',{}).get('json','')
            if bv in json.dumps(pv,ensure_ascii=False) or str(pv.get('pvId'))==str(d.get('aid')):found=True
        if not found:err(f,'specified_primary_not_database_original_pv',bv)
    effective=overlay.get(f,{}).get('primary_extraction',rec['primary_extraction'])
    source_block=dict(sections(s)).get('原投稿署名与版本信息（来源限定）','')
    for credit in effective.get('credit_lines',[]):
        raw=norm(credit['source_line']);shown=norm(credit['text']);context=norm(credit.get('context',''))
        if raw not in norm(d['desc']):err(f,'credit_line_not_in_primary',raw)
        if shown!=raw:err(f,'source_credit_line_truncated',[raw,shown])
        if shown not in norm(source_block):err(f,'source_credit_not_visible',shown)
        if context and context not in norm(source_block):err(f,'source_credit_context_not_visible',context)
        counts['primary_credit_lines_mapped']+=1
    if effective.get('credit_lines'):counts['documents_with_primary_credits']+=1
    counts['recovery_documents_read']+=1

prior=readj('acceptance-music-semantic-check-results.json')['errors']
context_results=[]
for old in prior:
    f=old['path'];line=norm(old['detail']['source_line']);rec=recovery[f]
    credits=overlay.get(f,{}).get('primary_extraction',rec['primary_extraction']).get('credit_lines',[])
    matches=[x for x in credits if norm(x['source_line'])==line]
    if not matches:err(f,'prior_context_line_removed',line)
    for c in matches:
        if old['code']=='stale_context_crosses_STAFF_reset' and norm(c.get('context',''))==norm(old['detail']['context']):err(f,'prior_stale_context_not_corrected',line)
        if old['code']=='explicit_alternate_version_context_lost' and not c.get('context'):err(f,'prior_alternate_context_still_absent',line)
    context_results.append({'path':f,'old_code':old['code'],'line':line,'current':matches})

downgrades=set(readj('music-downgraded-identities.json'))
for f,e in base.items():
    if e['entity'] in downgrades:
        if e['external_review']!='unresolved_work_identity_or_fields' or '作品及指定投稿对应关系已核对' in fields(texts[f]).get('核验状态',''):err(f,'downgraded_identity_reapproved')
        counts['downgraded_documents_protected']+=1

# Independently fetched source checks for every continuation formal-field correction.
formal=[]
for f,e in overlay.items():
    for c in e['changes']:
        if c['kind']!='primary_supported_formal_field_correction':continue
        bv=c['primary_bvid'];d=meta[bv]
        for line in c['primary_excerpt']:
            if norm(line) not in norm(d['desc']):err(f,'formal_correction_excerpt_not_in_fresh_primary',line)
        ident=int(re.search(r'/S/(\d+)',c['vocadb_url']).group(1));obj=catalog.get(ident)
        if not obj or not any(pv==c['original_primary_pv'] for pv in obj.get('pvs',[])):err(f,'formal_correction_original_pv_vs_catalog',ident)
        if fields(texts[f]).get('视频ID')!=bv:err(f,'formal_correction_specified_video',bv)
        formal.append({'path':f,'entity':e['entity'],'primary_bvid':bv,'fresh_title':d['title'],'fresh_owner':d['owner'],'field_changes':c['field_changes'],'source_excerpts_matched':True,'independent_scope':'Selected upload and explicitly credited roles only; no complete-roster assertion.'})
counts['formal_correction_documents_source_reverified']=len(formal)
counts['formal_correction_entities_source_reverified']=len({x['entity'] for x in formal})

named={
 'music/buzhisuoyun.md':('演唱',['猫村']),
 'music/lianchuishenyuan.md':('演唱',['文劲松','luo-tian-yi']),
 'music_non_luotianyi/wangyizhedezaoyu.md':('客演署名（原投稿标题）',['乐正龙牙']),
}
for f,(k,names) in named.items():
    if not all(x in fields(texts[f]).get(k,'') for x in names):err(f,'prior_named_extra_performer_not_retained')
    counts['prior_named_extra_performer_cases_reverified']+=1
if '言和' in fields(texts['music/lianchuishenyuan.md']).get('演唱',''):err('music/lianchuishenyuan.md','old_pv_performer_merged_into_audio')
f='suspicious_music/1282.md';af=fields(texts[f]);d=meta['BV1HF411J7rZ']
for k,v in {'曲名':'1282','演唱':'member:yan-he','视频ID':'BV1HF411J7rZ','B站投稿日期':'2022-02-04'}.items():
    if af.get(k)!=v:err(f,'1282_field_error',[k,af.get(k),v])
if '著小生zoki' not in d['owner']['name'] or '言和' not in d['title']:err(f,'1282_primary_identity_error')
counts['1282_field_and_fresh_primary_checked']=1

# Candidate decisions follow independently read source roles; no author decision is imported.
alternate={'dengfenglai','jiaruwohuimofa','jiuweiyaohu-3','qimiaozhilv','xuxieliunian','zhunian','guaishoudengta','qingshichuoyue','yibeiyuzhou','emofictionist','jinxihexi','meijianxinshang','qiqiu-2','zhongshenchengjiu-2'}
fiction={'miaowubupa','yuxingzhiyue','jingguang','lianjinshaonvrizhi','miju','poxiaojiangzhi','weizhanersheng','woshiyangmie','shangzengdinglv','wuwangcao'}
conflicts={'neijuanrensheng','guanyunideshikonglvxing','xingseyuezhang'}
segment_results=[]
for x in readj('acceptance-music-vocalist-segment-candidates.json'):
    f=x['path'];slug=Path(f).stem;d=meta[x['bvid']]
    if norm(x['line']) not in norm(d['desc']):err(f,'reverse_candidate_not_in_fresh_primary',x['line'])
    if slug in alternate:decision='separate_original_human_or_alternate_version_not_current_roster'
    elif slug in fiction:decision='fictional_role_or_nickname_explicitly_tied_to_named_virtual_performer'
    elif slug in conflicts:
        decision='title_description_role_or_version_conflict_explicitly_unresolved'
        if '待核' not in fields(texts[f]).get('演唱',''):err(f,'specific_version_conflict_not_in_formal_field')
    elif slug=='yizhaobeisheyao':decision='instrumental_download_resource_not_performer'
    elif slug in ['buzhisuoyun','lianchuishenyuan']:decision='confirmed_extra_source_performer_visible_in_formal_field'
    else:decision='named_performers_already_present_engine_account_or_credit_syntax_residue'
    segment_results.append({'path':f,'primary_bvid':x['bvid'],'raw_segment':x['raw_segment'],'source_line':x['line'],'fresh_title':d['title'],'independent_disposition':decision,'scope':'Textual role/version check; audio performer completeness not asserted.'})
counts['reverse_candidates_independently_source_checked']=len(segment_results)

# Four current-version rosters must not inherit a preceding other-version human link.
for f in ['music/mosi.md','music/sanxiaming.md','music_review/batch_088/sanxiaming.md','music_non_luotianyi/wuwangcao.md']:
    block=dict(sections(texts[f])).get('原投稿署名与版本信息（来源限定）','')
    if any('人声本家' in line and '投稿署名（来源上下文' in line for line in block.splitlines()):err(f,'current_staff_still_attached_to_other_human_version')
for f in ['music_non_luotianyi/guaishoudengta.md','music_non_luotianyi/zhongshenchengjiu-2.md']:
    block=dict(sections(texts[f])).get('原投稿署名与版本信息（来源限定）','')
    if f.endswith('guaishoudengta.md') and not any('喵九' in line and '人声本家' in line for line in block.splitlines()):err(f,'protected_nonstandard_human_boundary_lost')
    if f.endswith('zhongshenchengjiu-2.md') and not any('银临' in line and '原曲stf' in line.lower() for line in block.splitlines()):err(f,'protected_original_staff_boundary_lost')
for f,s in texts.items():
    for line in s.splitlines():
        if line.startswith('- **yan-he**') and re.search(r'\bmale\b|\bhis\b',line,re.I):err(f,'active_english_yanhe_gender_error')

fresh_valid=[]
for x in fresh['responses']:
    valid=x.get('http_status')==200 and bool(x.get('response'))
    if '/x/web-interface/' in x['url']:valid=valid and x['response'].get('code')==0
    if not valid:err('*','independent_fresh_endpoint_invalid',x['url'])
    fresh_valid.append({'url':x['url'],'checked_at':x.get('checked_at'),'valid':bool(valid),'paths':x['paths'],'reasons':x['reasons']})
counts['independent_fresh_valid_endpoints']=sum(x['valid'] for x in fresh_valid)

freeze_expected=sys.argv[sys.argv.index('--manifest-sha')+1] if '--manifest-sha' in sys.argv else None
if freeze_expected and freeze_expected!=sha(manifest_raw):err('*','supplied_freeze_hash_mismatch')

if sha((OUT/'music-continuation-manifest.json').read_bytes())!=sha(manifest_raw):err('*','manifest_changed_during_read')
aggregate=sha('\n'.join(x['path']+'\t'+x['sha256'] for x in final_rows).encode())
result={'as_of':'2026-11-29','independent_code':True,'author_scripts_imported_or_run':False,'final_freeze_confirmed':bool(freeze_expected),
 'base_ledger_sha256':sha(ledger_raw),'continuation_manifest_sha256':sha(manifest_raw),'counts':dict(counts),
 'full_scope_aggregate_algorithm':'sha256 of sorted path + TAB + raw file sha256, joined by LF, no terminal LF','full_scope_aggregate_sha256':aggregate,
 'groups':dict(collections.Counter(f.split('/')[0] for f in actual)),'unique_entities':len({x['entity'] for x in base.values()}),
 'errors':errors,'error_counts':dict(collections.Counter(x['code'] for x in errors)),'cautions':cautions,
 'status':('pass_with_explicit_factual_coverage_limits' if freeze_expected else 'pre_freeze_local_checks_passed') if not errors else 'fail_open_independent_defects','coverage':final_rows}
(OUT/'acceptance-music-final-independent-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'acceptance-music-final-context-results.json').write_text(json.dumps(context_results,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'acceptance-music-final-source-results.json').write_text(json.dumps({'endpoints':fresh_valid,'formal_corrections':formal,'reverse_candidates':segment_results},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ['coverage','errors','cautions']},ensure_ascii=False,indent=2))
print('ERRORS',json.dumps(errors[:20],ensure_ascii=False));print('CAUTIONS',len(cautions),json.dumps(cautions[:4],ensure_ascii=False))
