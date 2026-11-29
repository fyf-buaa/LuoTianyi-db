"""Independent read-only acceptance; never imports the music author's scripts."""
from __future__ import annotations
import collections
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata
import zipfile

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
DIRS = ['music', 'music_non_luotianyi', 'music_review', 'suspicious_music']
CUTOFF = dt.date(2026, 11, 29)
TZ = dt.timezone(dt.timedelta(hours=8))
BV = re.compile(r'BV[A-Za-z0-9]{10}')


def read_json(name):
    return json.loads((OUT / name).read_text(encoding='utf-8-sig'))


def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKC', s).casefold() if c.isalnum())


def names(a):
    vals = [a.get('name', ''), a.get('defaultName', '')]
    vals += re.split(r'[,，、/;；]|\s+&\s+', a.get('additionalNames', ''))
    vals += [x['value'] for x in a.get('names', [])]
    return {norm(v) for v in vals if v}


def section(text, heading):
    m = re.search(r'^### ' + re.escape(heading) + r'\s*$', text, re.M)
    if not m:
        return ''
    end = re.search(r'^### ', text[m.end():], re.M)
    return text[m.end():m.end()+end.start()] if end else text[m.end():]


def fields(text):
    result = {}
    duplicate = []
    for line in section(text, '基本信息').splitlines():
        if not line.strip().startswith('|'):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 2 or cells[0] == '字段' or re.fullmatch(r'[- :]+', cells[0]):
            continue
        if cells[0] in result:
            duplicate.append(cells[0])
        result[cells[0]] = cells[1]
    return result, duplicate


def cleaned_headers(text):
    seen = False
    skip = False
    output = []
    for line in text.splitlines():
        if line.strip() == '| 字段 | 值 |':
            if seen:
                skip = True
                continue
            seen = True
        elif skip and re.fullmatch(r'\|[- :|]+\|', line.strip()):
            skip = False
            continue
        else:
            skip = False
        output.append(line)
    return '\n'.join(output) + '\n'


def remove_added_scope(text):
    text = re.sub(r'\n> 核验状态（2026-11-29）：[^\n]+\n', '', text)
    text = re.sub(r'^### 来源核查记录（2026-11-29）\s*\n.*?(?=^### |\Z)', '', text, flags=re.M|re.S)
    text = re.sub(r'^- \[言和官方角色/账号资料\]\([^\n]+\)\n?', '', text, flags=re.M)
    # A confirmed structural repair moves all exact 来源 bodies to a single
    # final section without dropping or rewriting their contents.
    blocks=[]
    pattern=re.compile(r'^### 来源\s*\n(.*?)(?=^### |\Z)',re.M|re.S)
    for match in pattern.finditer(text):blocks.append(match.group(1).strip())
    text=pattern.sub('',text)
    text+='\n### 来源\n'+'\n\n'.join(blocks)
    text=re.sub(r'^## 曲名待核实（占位记录）\s*\n','',text,flags=re.M)
    return '\n'.join(line.strip() for line in text.splitlines() if line.strip())


SINGERS = {
    '洛天依':'core:luo-tian-yi', '乐正绫':'member:yue-zheng-ling', '言和':'member:yan-he',
    '乐正龙牙':'member:yue-zheng-long-ya', '徵羽摩柯':'member:zheng-yu-mo-ke',
    '墨清弦':'member:mo-qing-xian', '星尘':'member:xing-chen', '心華':'member:xin-hua',
    '诗岸':'member:shi-an', '海伊':'member:hai-yi', '赤羽':'member:chi-yu', '苍穹':'member:cang-qiong',
    '初音ミク':'member:miku', 'GUMI':'member:gumi', '巡音ルカ':'member:luka'
}
REFNAMES = {v:k for k,v in SINGERS.items()}


def singer_ref(name):
    return next((ref for prefix,ref in SINGERS.items() if name.startswith(prefix)), None)


def claimed_singers(value):
    value=re.sub(r'[（(](?:本条翻唱版本|本条指定投稿|原投稿第二棒署名；角色全名/声库版本未确认)[）)]','',value)
    refs = set(re.findall(r'(?:core|member):[a-z0-9-]+',value))
    remainder = re.sub(r'(?:core|member):[a-z0-9-]+','',value)
    aliases = {**SINGERS, '心华':'member:xin-hua', '星塵':'member:xing-chen',
               '初音未来':'member:miku', '初音未來':'member:miku',
               '樂正綾':'member:yue-zheng-ling', '樂正龍牙':'member:yue-zheng-long-ya',
               '猫村':'source:nekomura_credit','文劲松':'source:wen_jinsong_credit'}
    for name,ref in sorted(aliases.items(),key=lambda p:len(p[0]),reverse=True):
        if name.casefold() in remainder.casefold():
            refs.add(ref)
            remainder = re.sub(re.escape(name)+r'(?:\s*(?:Infinity|AI|V[345]|\([^)]*\)))?', '', remainder, flags=re.I)
    unknown = ''.join(c for c in remainder if c.isalnum())
    return refs, unknown


def metadata_day(d):
    return dt.datetime.fromtimestamp(d['pubdate'], TZ).date().isoformat()


def main():
    defects = []
    notes = []
    counts = collections.Counter()
    rows = read_json('music-ledger.json')['entries']
    ledger = read_json('music-ledger.json')
    original_rows = []
    with gzip.open(OUT/'music-originals.jsonl.gz', 'rt', encoding='utf-8') as f:
        original_rows = list(map(json.loads, f))
    originals = {r['path']:r for r in original_rows}
    actual = {p.relative_to(ROOT).as_posix() for directory in DIRS for p in (ROOT/directory).rglob('*.md')}
    listed = [r['path'] for r in rows]
    def issue(path, code, detail, severity='P2'):
        defects.append({'path':path, 'code':code, 'detail':detail, 'severity':severity})
    if len(listed) != len(set(listed)) or set(listed) != actual:
        issue('*', 'document_coverage', {'actual':len(actual), 'ledger':len(rows), 'missing':sorted(actual-set(listed)), 'extra':sorted(set(listed)-actual)}, 'P1')
    if len(original_rows) != len(originals) or set(originals) != {r['path'] for r in rows if not r.get('new_record')}:
        issue('*', 'original_backup_coverage', {'rows':len(original_rows), 'unique_paths':len(originals)}, 'P1')

    # Independently compare the complete original prose against Git's tracked
    # baseline in one cat-file batch. The original checkout uses CRLF, while
    # Git and the gzip textual archive store normalized LF content.
    tree = subprocess.check_output(['git','ls-tree','-r','-z','HEAD','--',*DIRS], cwd=ROOT)
    tree_files = {}
    for entry in tree.split(b'\0'):
        if entry:
            meta,path = entry.split(b'\t',1)
            mode,kind,oid = meta.split()
            if kind == b'blob':
                tree_files[path.decode('utf-8')] = oid.decode()
    requests = [(p,tree_files[p]) for p in originals if p in tree_files]
    raw_batch = subprocess.run(['git','cat-file','--batch'], input=''.join(oid+'\n' for p,oid in requests).encode(), stdout=subprocess.PIPE, check=True, cwd=ROOT).stdout
    offset = 0
    for path,oid in requests:
        end = raw_batch.index(b'\n', offset)
        meta = raw_batch[offset:end].split()
        size = int(meta[2]); raw = raw_batch[end+1:end+1+size]; offset = end+2+size
        baseline = raw.decode('utf-8-sig').replace('\r\n','\n')
        if baseline != originals[path]['content']:
            issue(path,'original_prose_differs_from_git','Archive text differs from tracked baseline; inspect pre-existing edits.','P1')
        else:
            counts['original_texts_equal_git_baseline'] += 1
    if len(requests) != len(originals):
        issue('*','original_not_in_git',sorted(set(originals)-set(tree_files)))

    manifest = read_json('music-vocadb-catalog-manifest.json')
    catalog = {}
    catalog_sources = {}
    with zipfile.ZipFile(OUT/'music-vocadb-catalog.zip') as z:
        if {r['archive_entry'] for r in manifest} != set(z.namelist()):
            issue('*','catalog_manifest_coverage','Manifest/ZIP membership differs.','P1')
        for item in manifest:
            raw = z.read(item['archive_entry'])
            if hashlib.sha256(raw).hexdigest() != item['sha256']:
                issue(item['archive_entry'],'catalog_manifest_hash','Raw archived response hash mismatch.','P1')
            payload = json.loads(raw)
            if payload.get('source_url') != item['source_url'] or payload.get('checked_at') != item['checked_at']:
                issue(item['archive_entry'],'catalog_manifest_metadata','URL or timestamp differs.','P1')
            songs = payload.get('response',{}).get('items',[])
            if len(songs) != item['records']:
                issue(item['archive_entry'],'catalog_record_count',len(songs))
            for song in songs:
                catalog[song['id']] = song
                catalog_sources[song['id']] = item['archive_entry']
    metadata = {}
    metadata_attempts = 0
    with gzip.open(OUT/'music-bilibili-metadata.jsonl.gz','rt',encoding='utf-8') as f:
        for line in f:
            item = json.loads(line); metadata_attempts += 1
            if item['bvid'] not in metadata or item.get('status') == 'ok':
                metadata[item['bvid']] = item
            if item.get('status') == 'ok':
                d = item.get('response',{}).get('data',{})
                if item.get('response',{}).get('code') != 0 or d.get('bvid') != item['bvid']:
                    issue('*','successful_metadata_invalid',{'bvid':item['bvid'],'source_url':item.get('source_url')},'P1')
            if item.get('source_url') != 'https://api.bilibili.com/x/web-interface/view?bvid='+item['bvid']:
                issue('*','metadata_source_url_mismatch',item['bvid'])
    plans = {m['entity']:m for m in read_json('music-match-plan.json')['matches']}
    name_map = json.loads((ROOT/'creator-name-map.json').read_text(encoding='utf-8-sig'))
    creator_cache = {}
    def creator_aliases(ref):
        slug = ref.split(':')[-1]
        if slug not in creator_cache:
            vals = [slug, name_map.get(slug,'')]
            cp = ROOT/'creators'/(slug+'.md')
            if cp.exists():
                ct = cp.read_text(encoding='utf-8-sig'); cf,_ = fields(ct)
                vals += [cf.get('昵称',''),cf.get('别名','')]
                mt = re.search(r'^##\s+(.+)',ct,re.M)
                if mt: vals.append(mt.group(1))
            creator_cache[slug] = {norm(x) for v in vals for x in re.split(r'[,，、/;；]|\s*\([^)]*\)\s*',v) if x}
        return creator_cache[slug]
    details = []
    accepted_entities = set()
    risk = {'short_or_common_titles':[], 'cover_remix_or_version':[], 'singer_evidence_in_description':[], 'changed_BV':[], 'longest_original_prose':[], 'uploader_name_disagreements':[], 'precise_non_bilibili_sources':[]}
    entity_copies = collections.defaultdict(list)
    downgrades = set(read_json('music-downgraded-identities.json'))
    gender_paths = []
    engine_paths = []
    required = {'曲名','演唱','发行日期','首发平台','引擎','风格','标签'}
    changes_by_field = collections.Counter()
    for row in rows:
        path = row['path']; entity_copies[row['entity']].append(path)
        raw = (ROOT/path).read_bytes(); text = raw.decode('utf-8-sig'); f,dups = fields(text)
        if hashlib.sha256(raw).hexdigest() != row['sha256_after']:
            issue(path,'final_hash','Final bytes differ from ledger.','P1')
        if '\ufffd' in text or '\x00' in text:
            issue(path,'corrupt_unicode','Replacement or NUL character.','P1')
        for h in ['基本信息','来源']:
            if len(re.findall(r'^### '+h+r'\s*$',text,re.M)) != 1:
                issue(path,'required_heading',h)
        if required - set(f): issue(path,'required_fields',sorted(required-set(f)))
        if dups: issue(path,'duplicate_basic_fields',dups)
        if sum(line.strip()=='| 字段 | 值 |' for line in section(text,'基本信息').splitlines()) != 1:
            issue(path,'basic_header_count','Basic information requires a single header.')
        if f != row['fields_after']:
            issue(path,'ledger_final_fields',{'different':[k for k in f.keys()|row['fields_after'].keys() if f.get(k)!=row['fields_after'].get(k)]})
        isnew = bool(row.get('new_record'))
        old = '' if isnew else originals[path]['content']
        of,_ = fields(old)
        if not isnew:
            archive = originals[path]
            if archive['sha256'] != row['sha256_before']:
                issue(path,'before_sha_vs_archive','Ledger and original backup raw hash differ.','P1')
            reconstructed = [old.encode(),old.replace('\n','\r\n').encode(),('\ufeff'+old).encode(),('\ufeff'+old.replace('\n','\r\n')).encode()]
            if not any(hashlib.sha256(candidate).hexdigest()==archive['sha256'] for candidate in reconstructed):
                issue(path,'original_backup_bytes_unreconstructible','Neither LF/CRLF with/without BOM matches original raw SHA.','P1')
            if old.splitlines()[0] != text.splitlines()[0]: issue(path,'entity_id_changed','First entity header differs.','P1')
            if of != row['fields']: issue(path,'ledger_original_fields','Basic information disagrees with original archive.')
        elif text.splitlines()[0] != '# '+row['entity']:
            issue(path,'new_entity_id','Header and ledger entity differ.','P1')
        diffs = {k:{'old':of.get(k),'new':f.get(k)} for k in of.keys()|f.keys() if of.get(k)!=f.get(k)}
        if diffs != row.get('final_field_differences'):
            issue(path,'field_diff_incomplete',{'keys':sorted(diffs),'ledger_keys':sorted(row.get('final_field_differences',{}))})
        for k in diffs: changes_by_field[k] += 1
        verified = row['external_review'] == 'identity_and_original_video_cross_checked'
        if verified:
            accepted_entities.add(row['entity']); counts['existing_cross_checked_documents'] += 1
            if '> 核验状态（2026-11-29）' in text: issue(path,'contradictory_status','Verified and unresolved banner coexist.','P1')
            if '其他未单独引证字段仍保留原始收录值，待逐项核实' not in text:
                issue(path,'verified_scope_absent','Unverified fields need explicit bounds.')
            m = re.search(r'https://vocadb\.net/S/(\d+)', f.get('VocaDB',''))
            sid = int(m[1]) if m else None; song = catalog.get(sid)
            bvid = f.get('视频ID'); cache = metadata.get(bvid,{}); data = cache.get('response',{}).get('data',{})
            item = {'path':path,'entity':row['entity'],'vocadb_id':sid,'bvid':bvid,'rule':row.get('identity_confidence'),'primary_title':data.get('title'),'primary_uid':data.get('owner',{}).get('mid')}
            details.append(item)
            if not song or cache.get('status') != 'ok':
                issue(path,'matched_evidence_missing',item,'P1'); continue
            # Resolve the exact PV again from the archived full song object.
            pvs = [pv for pv in song.get('pvs',[]) if pv.get('service')=='Bilibili' and bvid in BV.findall(pv.get('url','')+pv.get('extendedMetadata',{}).get('json',''))]
            pvs = [pv for pv in pvs if pv.get('pvType')=='Original' and not pv.get('disabled')]
            if len(pvs)!=1: issue(path,'original_pv_not_unique',len(pvs),'P1')
            pv = pvs[0] if pvs else {}
            if norm(f.get('曲名','')) not in names(song): issue(path,'matched_title_not_database_alias',item,'P1')
            if not norm(f.get('曲名','')) or norm(f['曲名']) not in norm(data.get('title','')):
                issue(path,'primary_title_disagrees',item,'P1')
            if norm(pv.get('name','')) != norm(data.get('title','')):
                issue(path,'pv_live_title_disagrees',item,'P1')
            plan = plans.get(row['entity'],{})
            oldbvs = set(BV.findall(old))
            producer_names = set().union(*(names(a.get('artist',{})) for a in song.get('artists',[]) if 'Producer' in a.get('categories','')))
            aliases = set().union(*(creator_aliases(c.strip()) for c in of.get('P主','').split(',') if c.strip()))
            creator_agrees = bool(producer_names & aliases)
            if bvid not in oldbvs and not creator_agrees:
                issue(path,'neither_original_BV_nor_creator_match',{'entity':row['entity'],'creator_aliases':sorted(aliases),'database_producers':sorted(producer_names)},'P1')
            if bvid not in oldbvs and norm(pv.get('author','')) != norm(data.get('owner',{}).get('name','')):
                issue(path,'new_BV_uploader_not_crosschecked',item,'P1')
            if norm(pv.get('author','')) != norm(data.get('owner',{}).get('name','')):
                risk['uploader_name_disagreements'].append(item)
            vocalists = [a for a in song.get('artists',[]) if 'Vocalist' in a.get('categories','')]
            refs = {singer_ref(a.get('name','')) for a in vocalists}
            final_refs, unknown_singer = claimed_singers(f.get('演唱',''))
            independently_confirmed_primary_extras={
                'music:buzhisuoyun':{'source:nekomura_credit'},
                'music:lianchuishenyuan':{'source:wen_jinsong_credit'},
            }.get(row['entity'],set())
            if None in refs or not refs or refs|independently_confirmed_primary_extras != final_refs or unknown_singer:
                issue(path,'vocalist_set_mismatch',{'database':[(a.get('name'),a.get('isSupport')) for a in vocalists],'final':f.get('演唱')})
            titletext = data.get('title','').replace('心华','心華').replace('初音未来','初音ミク')
            creditlines = [line for line in data.get('desc','').splitlines() if re.search(r'(?:演唱|歌手|Vocal(?:ist)?|歌唱)',line,re.I)]
            singertext = (titletext+'\n'+'\n'.join(creditlines)).replace('心华','心華').replace('初音未来','初音ミク')
            if not all(REFNAMES.get(ref,'\x00') in singertext for ref in refs):
                issue(path,'primary_singer_evidence_absent',item,'P1')
            elif not all(REFNAMES.get(ref,'\x00') in titletext for ref in refs):
                risk['singer_evidence_in_description'].append({**item,'credit_lines':creditlines})
            day = metadata_day(data)
            if f.get('B站投稿日期') != day or row.get('source_publication_date') != day:
                issue(path,'published_day_mismatch',{'expected':day,'actual':f.get('B站投稿日期')},'P1')
            if f.get('播放量') != str(data.get('stat',{}).get('view','')) or f.get('播放量查询时间') != cache.get('checked_at'):
                issue(path,'view_snapshot_mismatch',item)
            if '发行日期' in diffs and (not f.get('发行日期','').startswith(day) or (song.get('publishDate') or '')[:10] != day):
                issue(path,'release_correction_not_two_source',{'change':diffs['发行日期'],'primary':day,'catalog':song.get('publishDate')},'P1')
            sources = section(text,'来源')
            for previous_bv in oldbvs-{bvid}:
                supporting_lines=[line for line in sources.splitlines() if previous_bv in line and '未作当前事实证据' not in line]
                if supporting_lines: issue(path,'old_wrong_BV_still_supporting_source',{'bvid':previous_bv,'lines':supporting_lines},'P1')
            if len(norm(f['曲名'])) <= 3: risk['short_or_common_titles'].append(item)
            if song.get('songType') not in ('Original','Unspecified') or song.get('originalVersionId') or re.search(r'cover|remix|翻唱|翻调|重制|ver[.\s]|live|现场|舞台',data.get('title',''),re.I):
                risk['cover_remix_or_version'].append({**item,'song_type':song.get('songType'),'original_version_id':song.get('originalVersionId')})
            if of.get('视频ID') and of.get('视频ID') != bvid: risk['changed_BV'].append(item)
            if any(not any(host in u for host in ['bilibili.com','vocadb.net']) for u in row.get('source_urls',[])):
                risk['precise_non_bilibili_sources'].append({**item,'original_sources':row.get('source_urls',[])})
            item['original_prose_length'] = len(old)
        elif not isnew:
            counts['unresolved_documents'] += 1
            if '> 核验状态（2026-11-29）：' not in text:
                issue(path,'unresolved_banner_absent','Inherited body must be explicitly unconfirmed.')
            # Recover every inherited word after removing only the declared
            # structural/status/source additions and the certain gender fix.
            expected = cleaned_headers(old)
            if 'Vsinger旗下女性虚拟歌手，官方角色介绍称其具有略带中性的声线。' in text:
                expected = '\n'.join('- **yan-he**（言和）：Vsinger旗下女性虚拟歌手，官方角色介绍称其具有略带中性的声线。' if line.startswith('- **') and re.search(r'yan-he|yanhe|言和',line) and re.search(r'男性|男歌手',line) else line for line in expected.splitlines())+'\n'
            if remove_added_scope(expected) != remove_added_scope(text):
                issue(path,'unresolved_original_prose_changed','Changes exceed declared table/status/source/gender operations.','P1')
            if row['entity'] in downgrades:
                counts['downgraded_files_original_fields_restored'] += 1
                if of != f: issue(path,'downgraded_fields_not_restored',diffs,'P1')
        if isnew:
            bvid=f.get('视频ID',''); cache=metadata.get(bvid,{}); data=cache.get('response',{}).get('data',{})
            sourceids=[int(m) for url in row.get('evidence_urls',[]) for m in re.findall(r'vocadb\.net/S/(\d+)',url)]
            song=catalog.get(sourceids[0],{}) if len(sourceids)==1 else {}
            expected={singer_ref(a.get('name','')) for a in song.get('artists',[]) if 'Vocalist' in a.get('categories','') and not a.get('isSupport')}
            supporting=[a.get('name','') for a in song.get('artists',[]) if 'Vocalist' in a.get('categories','') and a.get('isSupport')]
            final,unknown=claimed_singers(f.get('演唱',''))
            pvs=[pv for pv in song.get('pvs',[]) if pv.get('service')=='Bilibili' and bvid in BV.findall(pv.get('url','')+pv.get('extendedMetadata',{}).get('json','')) and pv.get('pvType')=='Original' and not pv.get('disabled')]
            if cache.get('status')!='ok' or data.get('owner',{}).get('mid')!=36081646 or f.get('官方投稿账号')!='洛天依 / UID 36081646':
                issue(path,'new_official_account_not_proven',bvid,'P1')
            if not song or not expected or None in expected or expected!=final or unknown or norm(f.get('曲名','')) not in names(song) or len(pvs)!=1:
                issue(path,'new_official_work_not_crosschecked',{'bvid':bvid,'vocadb_ids':sourceids,'singers':sorted(str(x) for x in expected)},'P1')
            if any(name not in section(text,'核验说明') for name in supporting) or (supporting and '不等同于主唱' not in text):
                issue(path,'new_supporting_singer_unqualified',supporting)
            if data and (f.get('B站投稿日期')!=metadata_day(data) or f.get('播放量')!=str(data.get('stat',{}).get('view','')) or f.get('播放量查询时间')!=cache.get('checked_at')):
                issue(path,'new_official_metadata_values',bvid,'P1')
            if f.get('发行日期') or f.get('引擎') or 'B站投稿日期不自动等于歌曲首次发行日' not in text:
                issue(path,'new_record_unqualified_first_release_or_engine','Unproven earliest date/engine must stay blank and scope must remain explicit.','P1')
            if any(bvid in x['content'] for x in original_rows):
                issue(path,'new_BV_already_in_original_collection',bvid)
        for check in row.get('source_video_checks',[]):
            item=metadata.get(check['bvid'],{})
            if check.get('status')=='metadata_accessible':
                d=item.get('response',{}).get('data',{})
                if item.get('status')!='ok' or check.get('title')!=d.get('title') or check.get('uid')!=d.get('owner',{}).get('mid') or check.get('video_publication_date')!=metadata_day(d):
                    issue(path,'source_metadata_note_mismatch',check,'P1')
        for key in ['发行日期','B站投稿日期']:
            value = f.get(key,'')
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}',value):
                try:
                    date = dt.date.fromisoformat(value)
                    if date > CUTOFF: issue(path,'future_date_unqualified',{'field':key,'date':value},'P1')
                except ValueError: issue(path,'invalid_calendar_date',{'field':key,'date':value},'P1')
        bad_gender = [line for line in text.splitlines() if line.startswith('- **') and re.search(r'yan-he|yanhe|言和',line) and re.search(r'男性|男歌手',line)]
        if bad_gender: issue(path,'male_yanhe_template_remains',bad_gender,'P1')
        gender = any(c['field']=='singer_biography_yanhe' for c in row.get('changes',[]))
        if gender:
            gender_paths.append(path)
            if 'Vsinger旗下女性虚拟歌手，官方角色介绍称其具有略带中性的声线。' not in text:
                issue(path,'gender_change_not_in_body','Ledger correction absent from current prose.')
            if not re.search(r'(?m)^- \*\*[^\n]*(?:yan-he|yanhe|言和)[^\n]*(?:男性|男歌手)',old):
                issue(path,'gender_change_not_original_defect','No original male-character template.')
        engine = f.get('引擎','')
        if 'VocaDB声库类型' in engine:
            engine_paths.append(path)
            sid = int(re.search(r'/S/(\d+)',f.get('VocaDB',''))[1]); song = catalog[sid]
            types = sorted({a.get('artist',{}).get('artistType','') for a in song.get('artists',[]) if 'Vocalist' in a.get('categories','')})
            if not engine.startswith('待核实（原收录 '+of.get('引擎','')+'；') or not all(t in engine for t in types):
                issue(path,'engine_qualification_or_catalog_type',{'final':engine,'expected_types':types},'P1')
        factual = isnew or any(k not in {'核验状态','VocaDB','播放量查询时间'} for k in diffs) or gender
        structural = sum(line.strip()=='| 字段 | 值 |' for line in old.splitlines()) > 1 if not isnew else False
        if structural: counts['structural_repeated_header_repairs'] += 1
        if isnew: category = 'new_official_records'
        elif factual: category = 'existing_substantive_fact_correction'
        elif structural: category = 'structure_plus_scope_note_without_fact_replacement'
        elif row.get('source_video_checks'): category = 'source_metadata_and_scope_note_only'
        else: category = 'scope_note_only'
        counts[category] += 1
        counts['documents_read'] += 1
    counts['cross_checked_entities'] = len(accepted_entities)
    counts['gender_corrections'] = len(gender_paths)
    counts['qualified_engine_conflicts'] = len(engine_paths)
    risk['longest_original_prose'] = sorted(details,key=lambda d:d.get('original_prose_length',0),reverse=True)[:30]
    # Validate all supporting JSON artifacts against exact expected paths and
    # the author's raw hash, then compare inherited semantic JSON to Git.
    actual_support = {p.relative_to(ROOT).as_posix() for d in DIRS for p in (ROOT/d).rglob('*.json')}
    listed_support = [x['path'] for x in ledger['support_files']]
    if set(listed_support)!=actual_support or len(set(listed_support))!=len(listed_support):
        issue('*','support_coverage',{'actual':sorted(actual_support),'listed':listed_support},'P1')
    for record in ledger['support_files']:
        path=record['path']; raw=(ROOT/path).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=record.get('sha256_after'): issue(path,'support_hash','Mismatch.','P1')
        try: obj=json.loads(raw.decode('utf-8-sig'))
        except Exception as err: issue(path,'support_invalid_json',str(err),'P1'); continue
        if obj.get('_audit_2026_11_29',{}).get('status')!='historical_verification_output_not_independent_current_evidence':
            issue(path,'legacy_support_scope','Legacy certainty labels need audit limits.','P1')
        orig=subprocess.check_output(['git','show','HEAD:'+path],cwd=ROOT).decode('utf-8-sig')
        orig=orig.replace('》"用1000次遗忘换一个真实的记忆"【MV】','》“用1000次遗忘换一个真实的记忆”【MV】')
        try: origobj=json.loads(orig)
        except Exception as err: issue(path,'legacy_support_original_unreadable',str(err)); continue
        now={k:v for k,v in obj.items() if k!='_audit_2026_11_29'}
        if now!=origobj: issue(path,'support_unrelated_values_changed','Unexpected semantic changes beyond scope and known quote repair.','P1')
    counts['support_json_files']=len(listed_support)
    duplicates = {entity:paths for entity,paths in entity_copies.items() if len(paths)>1}
    inconsistent_duplicates=[]
    for entity,paths in duplicates.items():
        values={json.dumps(fields((ROOT/p).read_text(encoding='utf-8-sig'))[0],ensure_ascii=False,sort_keys=True) for p in paths}
        if len(values)>1:
            inconsistent_duplicates.append({'entity':entity,'paths':paths})
            oldvalues={json.dumps(fields(originals[p]['content'])[0],ensure_ascii=False,sort_keys=True) for p in paths if p in originals}
            if len(oldvalues)==1:issue('*','new_duplicate_entity_field_disagreement',{'entity':entity,'paths':paths})
    notes.append({'kind':'preexisting_duplicate_entities_current_fields_differ','count':len(inconsistent_duplicates),'examples':inconsistent_duplicates[:10]})
    finding_register=OUT/'acceptance-music-findings.json'
    if finding_register.exists():
        for finding in json.loads(finding_register.read_text(encoding='utf-8'))['findings']:
            if not finding.get('status','').startswith('closed_'):
                issue('*',finding['code'],finding.get('description','Open independent semantic finding.'),finding['severity'])
    result={
        'as_of':CUTOFF.isoformat(),'independent_author_scripts_imported_or_run':False,
        'complete_markdown_coverage':set(listed)==actual and len(listed)==len(actual),
        'counts':dict(counts),'unique_entities':len(entity_copies),'initial_files':len(originals),
        'catalog_pages_rehashed':len(manifest),'catalog_unique_songs':len(catalog),
        'metadata_attempts_read':metadata_attempts,'metadata_unique_BVs':len(metadata),
        'metadata_statuses':dict(collections.Counter(x.get('status') for x in metadata.values())),
        'field_change_counts_independently_recomputed':dict(changes_by_field),
        'defects':defects,'defect_counts':dict(collections.Counter(d['code'] for d in defects)),
        'notes':notes,'risk_candidates_counts':{k:len(v) for k,v in risk.items()},
        'status':'fail_pending_corrections' if defects else 'local_checks_pass_external_and_semantic_sampling_pending',
        'factual_scope':'Full local coverage and cached-evidence linkage are not fresh external verification of every factual sentence.'
    }
    (OUT/'acceptance-music-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'acceptance-music-risk-candidates.json').write_text(json.dumps(risk,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['defects','notes']},ensure_ascii=False,indent=2))
    print('FIRST_DEFECTS',json.dumps(defects[:15],ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
