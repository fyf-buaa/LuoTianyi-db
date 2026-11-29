"""Match exact song identities; generate a reviewable plan before modifications."""
from __future__ import annotations
import collections
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import unicodedata
import gzip
import sys
import zipfile

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location('music_audit', OUT / 'music-audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def norm(value):
    return ''.join(x for x in unicodedata.normalize('NFKC', value).casefold() if x.isalnum())


def names(artist):
    values = [artist.get('name', ''), artist.get('defaultName', '')]
    values += re.split(r'[,，、/;；]|\s+\&\s+', artist.get('additionalNames', ''))
    values += [x['value'] for x in artist.get('names', [])]
    return {norm(x) for x in values if x}


def creator_names(slug):
    slug = slug.split(':')[-1]
    result = {norm(slug)}
    path = ROOT / 'creators' / (slug + '.md')
    if path.exists():
        text = path.read_text(encoding='utf-8-sig')
        fields = audit.table(text)
        vals = [fields.get('昵称', ''), fields.get('别名', '')]
        title = re.search(r'^##\s+(.+)', text, re.M)
        if title:
            vals.append(title.group(1))
        for value in vals:
            result.update(norm(x) for x in re.split(r'[,，、/;；]|\s*\([^)]*\)\s*', value) if x)
    name_map = json.loads((ROOT / 'creator-name-map.json').read_text(encoding='utf-8-sig'))
    if slug in name_map:
        result.add(norm(name_map[slug]))
    return result - {''}


def songs():
    result = {}
    archive = OUT / 'music-vocadb-catalog.zip'
    if archive.exists():
        with zipfile.ZipFile(archive) as source:
            for filename in source.namelist():
                payload = json.loads(source.read(filename))
                result.update({x['id']: x for x in payload.get('response',{}).get('items',[])})
    for path in sorted(OUT.glob('music-vocadb-artist*-start*.json')):
        payload = json.loads(path.read_text(encoding='utf-8'))
        result.update({x['id']: x for x in payload.get('response', {}).get('items', [])})
    return result


def song_bvs(song):
    found = {}
    for pv in song.get('pvs', []):
        if pv.get('service') != 'Bilibili':
            continue
        text = pv.get('url', '') + pv.get('extendedMetadata', {}).get('json', '')
        for bvid in audit.BV.findall(text):
            found[bvid] = pv
    return found


def plan():
    ledger = json.loads((OUT / 'music-ledger.json').read_text(encoding='utf-8'))
    by_entity = collections.defaultdict(list)
    for row in ledger['entries']:
        by_entity[row['entity']].append(row)
    catalog = songs()
    by_name = collections.defaultdict(set)
    by_bv = collections.defaultdict(set)
    for key, song in catalog.items():
        for name in names(song):
            by_name[name].add(key)
        for bv in song_bvs(song):
            by_bv[bv].add(key)
    planned = []
    counts = collections.Counter()
    for entity, copies in by_entity.items():
        row = copies[0]
        title = norm(row['fields'].get('曲名', ''))
        title_candidates = by_name.get(title, set())
        bv_candidates = set().union(*(by_bv.get(b, set()) for b in row['video_ids'])) if row['video_ids'] else set()
        exact_bv = title_candidates & bv_candidates
        aliases = set().union(*(creator_names(c.strip()) for c in row['fields'].get('P主', '').split(',') if c.strip()))
        creator_candidates = set()
        for key in title_candidates:
            producers = [a for a in catalog[key].get('artists', []) if 'Producer' in a.get('categories', '')]
            if any(aliases & names(a.get('artist', {})) for a in producers):
                creator_candidates.add(key)
        matched = None
        rule = None
        if len(exact_bv) == 1:
            matched = next(iter(exact_bv))
            rule = 'exact_title_and_same_bilibili_video'
        elif len(creator_candidates) == 1:
            matched = next(iter(creator_candidates))
            rule = 'exact_title_and_creator_alias'
        if matched:
            song = catalog[matched]
            result = {
                'entity': entity, 'paths': [x['path'] for x in copies], 'title': row['fields'].get('曲名'),
                'original_fields': row['fields'], 'match_rule': rule,
                'vocadb_id': matched, 'vocadb_url': f'https://vocadb.net/S/{matched}',
                'vocadb_title': song.get('name'), 'vocadb_artist_string': song.get('artistString'),
                'vocadb_publish_date': song.get('publishDate'),
                'vocalists': [{k: a.get('artist', {}).get(k) for k in ['id', 'name', 'artistType']} for a in song.get('artists', []) if 'Vocalist' in a.get('categories', '')],
                'original_bilibili_pvs': {b: p for b, p in song_bvs(song).items() if p.get('pvType') == 'Original' and not p.get('disabled')},
                'original_video_ids': row['video_ids'],
            }
            planned.append(result)
            counts[rule] += 1
        else:
            counts['unmatched_or_ambiguous'] += 1
    audit.dump(OUT / 'music-match-plan.json', {'as_of': audit.AS_OF, 'catalog_songs': len(catalog), 'counts': dict(counts), 'matches': planned})
    missing_bvs = sorted({b for x in planned for b in x['original_bilibili_pvs']})
    index_path = OUT / 'music-video-index.json'
    index = json.loads(index_path.read_text(encoding='utf-8'))
    for row in planned:
        for b in row['original_bilibili_pvs']:
            index.setdefault(b, [])
    audit.dump(index_path, index)
    print(json.dumps({'counts':dict(counts),'new_total_bvs':len(index),'plan_examples':planned[:2]},ensure_ascii=False,indent=2))


def metadata_rows():
    raw=OUT/'music-bilibili-metadata.jsonl'
    compressed=OUT/'music-bilibili-metadata.jsonl.gz'
    if compressed.exists():
        with gzip.open(compressed,'rt',encoding='utf-8') as source:
            for line in source:
                if line.strip():
                    yield json.loads(line)
    if raw.exists():
        with raw.open(encoding='utf-8') as source:
            for line in source:
                if line.strip():
                    yield json.loads(line)


def metadata():
    result = {}
    for item in metadata_rows():
        if item.get('status') == 'ok':
            result[item['bvid']] = item
    return result


def singer_ref(name):
    mapping = {
        '洛天依': 'core:luo-tian-yi', '乐正绫': 'member:yue-zheng-ling', '言和': 'member:yan-he',
        '乐正龙牙': 'member:yue-zheng-long-ya', '徵羽摩柯': 'member:zheng-yu-mo-ke',
        '墨清弦': 'member:mo-qing-xian', '星尘': 'member:xing-chen', '心華': 'member:xin-hua',
        '诗岸': 'member:shi-an', '海伊': 'member:hai-yi', '赤羽': 'member:chi-yu', '苍穹': 'member:cang-qiong',
        '初音ミク': 'member:miku', 'GUMI': 'member:gumi', '巡音ルカ': 'member:luka',
    }
    for prefix, ref in mapping.items():
        if name and name.startswith(prefix):
            return ref
    return None


def singer_claim_refs(value):
    """Resolve known native IDs and Chinese/Japanese vocalist aliases alike."""
    result = set(re.findall(r'(?:core|member):[a-z0-9-]+', value or ''))
    aliases = {
        '洛天依':'core:luo-tian-yi', '乐正绫':'member:yue-zheng-ling', '言和':'member:yan-he',
        '乐正龙牙':'member:yue-zheng-long-ya', '徵羽摩柯':'member:zheng-yu-mo-ke',
        '墨清弦':'member:mo-qing-xian', '星尘':'member:xing-chen',
        '心華':'member:xin-hua', '心华':'member:xin-hua', '诗岸':'member:shi-an',
        '海伊':'member:hai-yi', '赤羽':'member:chi-yu', '苍穹':'member:cang-qiong',
        '初音ミク':'member:miku', '初音未来':'member:miku', 'gumi':'member:gumi',
        '巡音ルカ':'member:luka', '巡音流歌':'member:luka',
        '猫村':'source-label:猫村', '文劲松':'human-label:文劲松',
    }
    folded = (value or '').casefold()
    for alias, ref in aliases.items():
        if alias.casefold() in folded:
            result.add(ref)
    return result


def eligible():
    plans = json.loads((OUT / 'music-match-plan.json').read_text(encoding='utf-8'))['matches']
    cache = metadata()
    correction_path = OUT / 'music-singer-corrections.json'
    corrections = json.loads(correction_path.read_text(encoding='utf-8')) if correction_path.exists() else {}
    accepted = {}
    rejected = collections.Counter()
    for match in plans:
        title = norm(match['title'])
        options = []
        for bvid, pv in match['original_bilibili_pvs'].items():
            item = cache.get(bvid)
            if not item:
                continue
            data = item['response']['data']
            # A database PV identity and its live title must agree, and the
            # work's supplied title must be present. No fuzzy title matching.
            if not title or title not in norm(data['title']):
                continue
            if norm(pv.get('name', '')) != norm(data['title']):
                continue
            same_bv = bvid in match['original_video_ids']
            owner_agrees = norm(pv.get('author', '')) == norm(data.get('owner', {}).get('name', ''))
            if not same_bv and not owner_agrees:
                continue
            refs = [singer_ref(v.get('name', '')) for v in match['vocalists']]
            if not refs or any(ref is None for ref in refs):
                continue
            expected = set(refs)
            original_claim = match['original_fields'].get('演唱', '')
            claimed = singer_claim_refs(original_claim)
            if original_claim.strip() and claimed != expected:
                # Only an independently requested, exact-video correction can
                # supersede an incomplete inherited vocalist claim. Original
                # fields remain unchanged in the plan and provenance ledger.
                correction = corrections.get(match['entity'], {})
                corrected = (
                    correction.get('original_claim') == original_claim
                    and correction.get('bvid') == bvid
                    and match.get('vocadb_url') == f"https://vocadb.net/S/{correction.get('vocadb_id')}"
                    and set(correction.get('verified_singer_refs', [])) == expected
                    and bool(correction.get('evidence_urls'))
                    and bool(correction.get('independent_request'))
                )
                if not corrected:
                    rejected['singer_conflict'] += 1
                    continue
            # Explicit singer in the original title provides the second source
            # for at least one vocalist. All other credits remain unresolved.
            singer_names = {
                'core:luo-tian-yi':'洛天依', 'member:yue-zheng-ling':'乐正绫', 'member:yan-he':'言和',
                'member:yue-zheng-long-ya':'乐正龙牙','member:zheng-yu-mo-ke':'徵羽摩柯','member:mo-qing-xian':'墨清弦',
                'member:xing-chen':'星尘','member:xin-hua':'心華','member:shi-an':'诗岸','member:hai-yi':'海伊',
                'member:chi-yu':'赤羽','member:cang-qiong':'苍穹','member:miku':'初音ミク','member:gumi':'GUMI','member:luka':'巡音ルカ',
            }
            singer_text = data['title'] + '\n' + '\n'.join(re.findall(r'(?:演唱|歌手|Vocal(?:ist)?|歌唱)[^\n]{0,200}',data.get('desc',''),re.I))
            singer_text = singer_text.replace('心华','心華').replace('初音未来','初音ミク')
            explicit = all(singer_names.get(ref,'\x00') in singer_text for ref in expected)
            if not explicit:
                rejected['singer_not_explicit_in_video_title'] += 1
                continue
            published = dt.datetime.fromtimestamp(data['pubdate'], audit.TZ).date().isoformat()
            vdb_date = (match.get('vocadb_publish_date') or '')[:10]
            if published > audit.AS_OF:
                rejected['after_audit_cutoff'] += 1
                continue
            options.append((bvid, pv, item, ', '.join(dict.fromkeys(refs)), published, vdb_date))
        if len(options) == 1:
            bvid, pv, item, refs, day, vdb_day = options[0]
            accepted[match['entity']] = {
                'match': match, 'bvid': bvid, 'metadata': item, 'singer_refs': refs,
                'bilibili_publication_date': day, 'agreed_release_date': day if day == vdb_day else None,
                'identity_confidence': 'high' if match['match_rule'] == 'exact_title_and_same_bilibili_video' else 'medium_high',
            }
        else:
            rejected['no_unique_verified_original_pv'] += 1
    return accepted, rejected


def set_field(text, key, value, changes, reason, evidence):
    pattern = re.compile(r'^\|\s*' + re.escape(key) + r'\s*\|[^\r\n]*$', re.M)
    basic = text.index('### 基本信息')
    next_heading = re.search(r'^### ', text[basic + 4:], re.M)
    stop = basic + 4 + next_heading.start() if next_heading else len(text)
    section = text[basic:stop]
    old_match = pattern.search(section)
    old = audit.table(text).get(key)
    if old == value:
        return text
    row = f'| {key} | {value} |'
    if old_match:
        section = pattern.sub(lambda _: row, section)
        text = text[:basic] + section + text[stop:]
    else:
        text = text[:basic] + section.rstrip() + '\n' + row + '\n\n' + text[stop:]
    changes.append({'field': key, 'old': old, 'new': value, 'reason': reason, 'evidence_urls': evidence})
    return text


def apply(pilot=False):
    ledger = json.loads((OUT / 'music-ledger.json').read_text(encoding='utf-8'))
    recovery_spec = importlib.util.spec_from_file_location('semantic_recovery', OUT / 'music-semantic-recovery.py')
    recovery = importlib.util.module_from_spec(recovery_spec)
    recovery_spec.loader.exec_module(recovery)
    accepted, rejected = eligible()
    if pilot:
        chosen = {'music:11-59-pm', 'music:21', 'music:aidehuaerzi', 'music:bazudemoriwuyuzhangyuyuzhizhu'}
        accepted = {k: v for k, v in accepted.items() if k in chosen}
    archive_path = OUT / 'music-originals.jsonl.gz'
    previous = set()
    original_text = {}
    if archive_path.exists():
        with gzip.open(archive_path, 'rt', encoding='utf-8') as source:
            for line in source:
                archived = json.loads(line)
                previous.add(archived['path'])
                original_text[archived['path']] = archived['content']
    altered = 0
    with gzip.open(archive_path, 'at', encoding='utf-8') as archive:
        for row in ledger['entries']:
            if row.get('new_record'):
                continue
            verified = accepted.get(row['entity'])
            if pilot and not verified:
                continue
            if not pilot and row['external_review'] == 'identity_and_original_video_cross_checked':
                continue
            path = ROOT / row['path']
            text = path.read_text(encoding='utf-8-sig')
            old = text
            changes = row['changes']
            if row['path'] not in previous:
                archive.write(json.dumps({'path':row['path'],'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'content':text},ensure_ascii=False)+'\n')
                previous.add(row['path'])
            # Repeated header pairs embedded after real rows are pure format
            # corruption, and can be fixed independently of factual verification.
            seen_header = False
            lines = []
            skip_separator = False
            for line in text.splitlines():
                if line.strip() == '| 字段 | 值 |':
                    if seen_header:
                        skip_separator = True
                        continue
                    seen_header = True
                elif skip_separator and re.fullmatch(r'\|[- :|]+\|',line.strip()):
                    skip_separator = False
                    continue
                else:
                    skip_separator = False
                lines.append(line)
            text = '\n'.join(lines) + '\n'
            if text != old and text.count('| 字段 | 值 |') < old.count('| 字段 | 值 |'):
                changes.append({'field':'markdown_table','old':'repeated table header','new':'one table header','reason':'Duplicate header after data rows is formatting corruption.','evidence_urls':[]})
            if verified:
                data = verified['metadata']['response']['data']
                match = verified['match']
                video_url = 'https://www.bilibili.com/video/' + verified['bvid'] + '/'
                evidence = [match['vocadb_url'], video_url, verified['metadata']['source_url']]
                text = set_field(text,'视频ID',verified['bvid'],changes,'VocaDB original PV identity agrees with live Bilibili title and uploader.',evidence)
                text = set_field(text,'B站投稿日期',verified['bilibili_publication_date'],changes,'Bilibili pubdate converted to Asia/Shanghai; distinct from first release.',evidence)
                text = set_field(text,'VocaDB',match['vocadb_url'],changes,'Exact work identity matched; source added.',evidence)
                old_date = audit.table(text).get('发行日期','')
                if verified['agreed_release_date'] and (not old_date or (re.fullmatch(r'20\d\d-\d\d-\d\d',old_date) and old_date>audit.AS_OF)):
                    text = set_field(text,'发行日期',verified['agreed_release_date'],changes,'VocaDB publication day and original Bilibili pubdate agree.',evidence)
                if not audit.table(text).get('演唱'):
                    text = set_field(text,'演唱',verified['singer_refs'],changes,'Database vocalists and explicit original-video singer agree.',evidence)
                # Give volatile counts a timestamp instead of presenting an
                # old rounded number as the current count.
                text = set_field(text,'播放量',str(data.get('stat',{}).get('view','')),changes,'Live API count at stated timestamp.',[verified['metadata']['source_url']])
                text = set_field(text,'播放量查询时间',verified['metadata']['checked_at'],changes,'Timestamp of the cached API response.',[verified['metadata']['source_url']])
                text = set_field(text,'核验状态',recovery.SCOPE,changes,'Identity correspondence does not establish a complete vocalist roster, role assignment, or all other fields.',evidence)
                # Existing AI-generated biographies, song interpretations and
                # promotional language are not supported merely by an API hit.
                body_start = re.search(r'^### (?!基本信息)',text,re.M)
                body = (
                    '### 歌曲背景\n\n'
                    f'本条对应 VocaDB 收录的《{match["vocadb_title"]}》（{match["vocadb_artist_string"]}）。'
                    f'原投稿视频标题为“{data["title"]}”，投稿者为“{data["owner"]["name"]}”，'
                    f'B站投稿日期为 {verified["bilibili_publication_date"]}（北京时间）。\n\n'
                    '### 核验说明\n\n'
                    f'核验截止日期：{audit.AS_OF}。作品身份以题名、创作者和原投稿对应关系交叉确认，匹配级别：'+('高' if verified['identity_confidence']=='high' else '较高')+'。'
                    'B站投稿日期仅指该视频，不自动等于原曲最早发行日。'
                    '表内作词、作曲、编曲、调教、风格、标签及其他未单独引证字段仍保留原始收录值，待逐项核实。'
                    '原有未经来源支持的创作动机、情节解读、歌手与作者模板简介已移至本次审计原文备份，不作为事实正文。\n\n'
                    '### 来源\n\n'
                    f'- [bilibili 原投稿]({video_url})\n'
                    f'- [VocaDB 作品记录]({match["vocadb_url"]})\n'
                    f'- [bilibili 元数据]({verified["metadata"]["source_url"]})\n'
                )
                # Retain other existing precise references for future audit.
                for url in row['source_urls']:
                    if url not in evidence and not re.fullmatch(r'https?://(?:www\.)?bilibili\.com/?',url):
                        other_bvs = audit.BV.findall(url)
                        if other_bvs and verified['bvid'] not in other_bvs:
                            # Wrong/other-version references remain in the audit
                            # ledger and original archive, not supporting sources.
                            continue
                        body += f'- [原条目参考资料，尚未逐项验证]({url})\n'
                if body_start:
                    text = text[:body_start.start()] + body
                else:
                    text += '\n' + body
                # Keep all unique imported information visible as explicitly
                # unverified history, and attribute factual primary credits.
                # Never silently discard other-version video references.
                text, recovery_details = recovery.recover(original_text.get(row['path'], old), text, data, row)
                row['external_review'] = 'identity_and_original_video_cross_checked'
                row['identity_confidence'] = verified['identity_confidence']
                row['evidence_urls'] = evidence
                row['evidence_accessed_at'] = verified['metadata']['checked_at']
                row['source_publication_date'] = verified['bilibili_publication_date']
                row['unresolved_fields'] = ['演唱全阵容与主辅分工','角色/声库版本','作词','作曲','编曲','调教','风格','标签','其他未单独引证的字段']
                if old_date and old_date != verified['agreed_release_date']:
                    row['unresolved_fields'].append('发行日期与原投稿日期/数据库日期存在差异，可能属于其他版本')
                changes.append({'field':'descriptive_sections','old':'original descriptive prose archived by path','new':'source-bounded work identity and verification scope','reason':'Original descriptive templates were not supported by cited work sources.','evidence_urls':evidence})
            elif not pilot:
                # Explicitly label all remaining inherited fields and prose as
                # unverified; absence from this catalog does not mean nonexistence.
                warning = (
                    f'> 核验状态（{audit.AS_OF}）：本条已完成结构审查，尚未完成作品身份与全部事实核验。'
                    '以下表格及原有正文为历史收录信息，不能视为已确认事实；未检索到匹配不代表作品不存在。\n\n'
                )
                title_end = re.search(r'^## [^\n]+\n',text,re.M)
                if title_end and '> 核验状态（2026-11-29）' not in text:
                    text = text[:title_end.end()] + '\n' + warning + text[title_end.end():].lstrip('\n')
                    changes.append({'field':'verification_status','old':None,'new':'structurally reviewed; inherited factual claims unverified','reason':'No sufficiently constrained two-source work identity match.','evidence_urls':[]})
                row['external_review'] = 'unresolved_work_identity_or_fields'
                row['unresolved_fields'] = ['作品身份','演唱','发行日期','创作团队','歌曲背景','引擎','风格','标签','动态播放量']
                row['evidence_urls'] = row['source_urls']
                row['evidence_accessed_at'] = None
                row['unverified_reason'] = 'Existing references and cached metadata do not provide a unique two-source title/creator/singer/original-video match.'
            if text != old:
                path.write_text(text,encoding='utf-8',newline='')
                altered += 1
            row['absolute_path'] = str(path.resolve())
            row['changed'] = bool(changes)
            row['sha256_after'] = hashlib.sha256(path.read_bytes()).hexdigest()
            row['fields_after'] = audit.table(text)
    audit.dump(OUT / 'music-ledger.json',ledger)
    audit.dump(OUT / ('music-pilot-summary.json' if pilot else 'music-enrichment-summary.json'),{
        'as_of':audit.AS_OF,'modified_this_run':altered,'eligible_entities':len(accepted),'eligibility_rejections':dict(rejected),
        'external_status_counts':dict(collections.Counter(r['external_review'] for r in ledger['entries'])),
    })
    print(json.dumps({'modified_this_run':altered,'eligible_entities':len(accepted),'rejected':dict(rejected)},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    action = sys.argv[1] if len(sys.argv) > 1 else 'plan'
    if action == 'plan':
        plan()
    elif action in ('apply','pilot'):
        apply(action == 'pilot')
