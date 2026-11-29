"""Recover the 1,974 identity-matched files without promoting old prose to fact.

Local source snapshots are evidence inputs; this script performs no network
requests. It preserves every non-biographical original section in a visible,
explicitly unverified history block and records every excluded template line.
"""
from __future__ import annotations
import base64
import collections
import difflib
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
SCOPE = '作品及指定投稿对应关系已核对；演唱全阵容与主辅分工未逐项确认；其他字段见核验说明'
RECOVERY_HEADING = '### 原导入线索（未逐项核实）'
PRIMARY_HEADING = '### 原投稿署名与版本信息（来源限定）'
ROLE = re.compile(r'(?:策划|企划|作词|词作|作曲|曲师|词曲(?:编曲)?|编曲|调教|调声|混音|母带|曲绘|画师|插画|绘图|封面|视频|动画|PV|Vocal(?:ist)?|演唱|歌姬|歌手|监制|制作人)\s*[:：]', re.I)
SOURCE_CONFLICTS = {
    'music:neijuanrensheng': '指定投稿标题标为洛天依原创，简介演唱却署名 DeRos刘师宇（MonsterDeRos迪罗斯）；本次不能判断简介沿用人声版staff还是当前音轨的实际演唱，不直接将其加为本版本歌手。',
    'music:guanyunideshikonglvxing': '指定投稿标题标为诗岸原创，简介同时列人声演唱亡海Aries和诗岸调教紫云徽，并列和声花生、夏歌；音轨、主辅人声及版本对应尚未明确，不把这些署名直接合并为当前主唱阵容。',
    'music:xingseyuezhang': '指定投稿标题标为星尘原创，简介先给人声本家链接而后署名演唱影子；可能关联另一人声版本，尚不能把影子直接认作本条星尘音轨的共同主唱。',
}


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='')


def sections(text):
    heads = list(re.finditer(r'^### ([^\r\n]+)\r?$', text, re.M))
    return [(m.group(1), text[m.end():heads[i+1].start() if i+1 < len(heads) else len(text)].strip('\r\n')) for i, m in enumerate(heads)]


def history(original):
    kept = []
    excluded = []
    for heading, body in sections(original):
        if heading == '基本信息':
            continue
        lines = []
        for line in body.splitlines():
            # These sections are imported stock character biographies, not
            # information about the particular song. Keep names/credits
            # elsewhere, and log every omitted nonempty line verbatim.
            stock_singer = heading == '演唱者' and (line.startswith('- **') or re.match(r'^[-*] [^：:]+[：:] .*(?:虚拟歌手|引擎|声线|音色|VOCALOID|Vsinger)', line))
            stock_author = heading == '创作团队' and bool(re.match(r'^[-*]\s*\*\*P主/作者\*\*\s*[:：]', line)) and bool(re.search(r'虚拟歌手|中文VOCALOID|创作者|社团|代表作|擅长|作品风格|Vocaloid', line, re.I))
            if stock_singer or stock_author:
                if line.strip():
                    excluded.append({'section': heading, 'text': line, 'reason': 'Imported general character/author biography template; not song-specific evidence.', 'sha256': hashlib.sha256(line.encode()).hexdigest()})
                continue
            lines.append(line)
        body = '\n'.join(lines).strip()
        if body:
            kept.append({'heading': heading, 'body': body, 'sha256': hashlib.sha256(body.encode()).hexdigest()})
    rendered = RECOVERY_HEADING + '\n\n'
    rendered += '以下逐段保留本库原导入资料，仅供检索与追溯；未逐项核实，可能混有其他演唱版本、错误日期、错误链接、歌词转录或主观解读。它们不属于上述指定投稿已核对的事实。人物/作者通用模板简介已逐行记录于本次修复日志，未作为歌曲事实恢复。\n\n'
    for section in kept:
        rendered += '> 原段落：' + section['heading'] + '\n>\n'
        rendered += '\n'.join('> ' + line if line else '>' for line in section['body'].splitlines()) + '\n\n'
    return rendered, kept, excluded


def primary_facts(data, source_url, original):
    desc = data.get('desc') or ''
    credit_lines = []
    version_cues = []
    vocal_lines = []
    context = ''
    for raw in desc.splitlines():
        line = raw.strip()
        if not line:
            continue
        if re.search(r'人声本家|人本|人声版|VC本家|SV本家|(?:VC|SV)(?:版|版本)|^[^\w\u4e00-\u9fff]{0,12}(?:SV|VC|VOCALOID|Synthesizer\s*V)(?:[^\w\u4e00-\u9fff]|$)', line, re.I):
            context = line[:160]
        elif re.search(r'原(?:曲|版|唱)?.{0,10}(?:staff|制作|信息)|(?:staff).{0,10}原(?:曲|版)', line, re.I):
            context = line[:120]
        elif re.match(r'^(?:翻唱|本版|本次|重制).{0,10}(?:staff|STAFF|制作|信息)', line):
            context = line[:120]
        match = ROLE.search(line)
        if match:
            # Credit names and roles are factual metadata, not lyrics or
            # promotional prose. Keep the source's original role distinctions.
            # Keep the entire factual credit line: cropping at the first
            # recognized role can remove 作曲 from 作曲编曲, vc from vc歌姬,
            # or a relay-part label. Context markers remain visible as well.
            value = line
            if value and len(value) <= 1000:
                credit_lines.append({'context': context, 'text': value, 'source_line': raw})
        if re.search(r'(?:歌姬|演唱|歌手|Vocal(?:ist)?|翻唱)\s*[:：]|feat\.', line, re.I):
            vocal_lines.append({'context': context, 'text': line})
        if re.search(r'第[一二三四五六七八九十\d]+(?:版|弹)|重(?:制|置)|修复|原(?:曲|版)|翻唱|接龙|应援|心绫之旅', line):
            version_cues.append(line)
    # An original paragraph can remain unverified while an exact factual
    # fragment is directly attributable to the cached primary description.
    # Substring overlap cannot establish a paraphrase's meaning or turn a
    # lyric excerpt into a background fact. Preserve such original text only
    # in the explicitly unverified history block.
    matches = []
    # C204 has a paraphrased but explicit primary-source explanation, and is
    # an independently identified over-removal example.
    explicit = []
    if data.get('bvid') == 'BV1DV411x7KQ':
        assert '应援歌曲第二弹' in desc and '时间机器' in desc
        explicit = ['该投稿说明将《C204》列为“心绫之旅”应援歌曲第二弹。', '该投稿说明将曲名 C204 解释为一则时空穿越者传闻中的时间机器名称。']
    elif data.get('bvid') == 'BV1nx411m7jz':
        assert 'PV是言和洛天依版' in desc
        explicit = ['本条投稿说明明确演唱为文劲松、洛天依；另注明PV画面为言和/洛天依版，部分字幕不一致。PV画面使用的旧版歌手不并入本次音轨演唱字段。']
    text = PRIMARY_HEADING + '\n\n'
    text += '以下信息据[本条指定投稿说明](' + source_url + ')记录，仅表示投稿者的署名或版本说明；原曲、翻唱、PV旧版、主唱与辅助人声按来源原有措辞区分，不据此宣称演唱全阵容已穷尽。\n\n'
    for note in explicit:
        text += '- ' + note + '\n'
    seen = set()
    for item in credit_lines:
        key = (item['context'], item['text'])
        if key in seen:
            continue
        seen.add(key)
        context_note = '（来源上下文：' + item['context'] + '）' if item['context'] else ''
        text += '- 投稿署名' + context_note + '：' + item['text'] + '\n'
    if version_cues:
        cues = sorted(set(token for line in version_cues for token in re.findall(r'第[一二三四五六七八九十\d]+(?:版|弹)|重制|重置|修复|原曲|原版|翻唱|接龙|应援|心绫之旅', line)))
        if cues:
            text += '- 投稿说明涉及的版本/企划标记：' + '、'.join(cues) + '；具体关联按原投稿上下文理解，不能自动等同本库原导入版本。\n'
    if not credit_lines and not matches and not explicit:
        text += '该投稿说明未提取出可安全结构化的制作署名；本条不据数据库题名匹配推断其他背景、阵容或版本事实。\n'
    return text + '\n', {'credit_lines': credit_lines, 'vocal_lines': vocal_lines, 'version_cue_lines': version_cues, 'exact_original_fragments_supported': matches, 'explicit_source_summaries': explicit}


def recover(original, current, primary, row):
    # The recovery is repeatable and preserves localized corrected table values.
    for heading in (PRIMARY_HEADING, RECOVERY_HEADING):
        current = re.sub(re.escape(heading) + r'\n.*?(?=^### |\Z)', '', current, flags=re.M | re.S)
    current = re.sub(r'^\| 核验状态 \|[^\r\n]*$', '| 核验状态 | ' + SCOPE + ' |', current, flags=re.M)
    current = current.replace('作品身份以题名、创作者和原投稿对应关系交叉确认', '作品与指定投稿的对应关系以题名、创作者和投稿信息交叉核对')
    current = current.replace('原有未经来源支持的创作动机、情节解读、歌手与作者模板简介已移至本次审计原文备份，不作为事实正文。', '演唱全阵容、主辅分工及角色/声库版本未逐项确认；数据库列示的歌手可能只是主源阵容的子集。原导入独特信息与歌词已在下方作为未核历史线索恢复；来源可直接支持的署名另列，人物/作者模板简介的排除可逐项追溯。')
    archive, kept, excluded = history(original)
    primary_text, primary_details = primary_facts(primary, 'https://www.bilibili.com/video/' + primary['bvid'] + '/', original)
    source_match = re.search(r'^### 来源[ \t]*$', current, re.M)
    if not source_match:
        raise ValueError('No unique final source section: ' + row['path'])
    source_text = current[source_match.end():].strip()
    source_text = re.sub(r'^- \[历史导入参考链接，可能错误或对应其他版本，未作当前事实证据\]\([^\n]+\)\n?', '', source_text, flags=re.M).strip()
    main = current[:source_match.start()].rstrip()
    original_urls = []
    for heading, body in sections(original):
        if heading == '来源':
            for url in re.findall(r'https?://[^\s<>\)]+', body):
                if url not in original_urls:
                    original_urls.append(url)
    restored_urls = []
    for url in original_urls:
        if url not in source_text:
            source_text += '\n- [历史导入参考链接，可能错误或对应其他版本，未作当前事实证据](' + url + ')'
            restored_urls.append(url)
    text = main + '\n\n' + primary_text + archive + '### 来源\n\n' + source_text + '\n'
    return text, {'original_sections_preserved': kept, 'excluded_biography_template_lines': excluded, 'restored_source_urls': restored_urls, 'all_original_source_urls': original_urls, 'primary_extraction': primary_details}


def reverse_vocalist_review(primary, row, parser, details):
    """Produce bidirectional candidates, never infer a full roster from a hit."""
    fields = row['fields_after']
    formal = parser(fields.get('演唱', ''))
    separately_featured = parser(fields.get('客演署名（原投稿标题）', ''))
    source_claims = []
    candidates = set()
    for item in details['primary_extraction']['vocal_lines']:
        line = item['text']
        matches = list(ROLE.finditer(line))
        for index, match in enumerate(matches):
            if not re.search(r'歌姬|演唱|歌手|vocal', match.group(0), re.I):
                continue
            value = line[match.end():matches[index+1].start() if index+1 < len(matches) else len(line)].strip(' ，,；;|')
            context = item['context']
            prefix = line[max(0, match.start()-20):match.start()]
            historical = bool(re.search(r'原(?:曲|版|唱)?.{0,10}(?:staff|制作|信息)|原曲演唱|原唱|PV是|PV.{0,8}版', context + prefix, re.I))
            names = parser(value)
            extra = names - formal - separately_featured
            source_claims.append({'role': match.group(0).rstrip('：: '), 'value': value, 'source_context': context, 'historical_or_other_version_context': historical, 'recognized_labels': sorted(names), 'unrecognized_or_role_detail_requires_review': not bool(names) and bool(value), 'additional_labels_beyond_formal_fields': sorted(extra)})
            if not historical:
                candidates |= extra
    title = primary.get('title', '')
    for work_name in (fields.get('曲名', ''), row.get('fields', {}).get('曲名', '')):
        if work_name:
            title = re.sub(re.escape(work_name), '', title, flags=re.I)
    title_names = parser(title)
    title_extras = title_names - formal - separately_featured
    candidates |= title_extras
    return {'path': row['path'], 'entity': row['entity'], 'primary_bvid': primary['bvid'], 'sha256_after': row['sha256_after'], 'formal_singer_labels': sorted(formal), 'separate_featured_labels': sorted(separately_featured), 'explicit_credit_claims': source_claims, 'source_title_after_exact_work_name_removed': title, 'title_additional_label_candidates': sorted(title_extras), 'additional_label_candidates_needing_role_or_version_review': sorted(candidates), 'confirmed_source_conflict_pending': SOURCE_CONFLICTS.get(row['entity']), 'completeness': 'not_claimed; parser cannot establish all humans, aliases, parts, soundbanks or supporting vocals', 'decision': 'source-qualified known corrections plus visible unresolved full-roster scope; remaining automatic candidates require manual role/version review'}


def main():
    ledger = json.loads((OUT / 'music-ledger.json').read_text(encoding='utf-8'))
    with gzip.open(OUT / 'music-originals.jsonl.gz', 'rt', encoding='utf-8') as stream:
        originals = {r['path']: r for r in map(json.loads, stream)}
    metadata = {}
    with gzip.open(OUT / 'music-bilibili-metadata.jsonl.gz', 'rt', encoding='utf-8') as stream:
        for r in map(json.loads, stream):
            if r.get('status') == 'ok':
                metadata[r['bvid']] = r
    # Use the independent reviewer's newer responses when supplied, without
    # mutating the initial source cache or claiming it was freshly fetched here.
    for name in ('acceptance-music-fresh-sources.json', 'acceptance-music-fresh-extended.json'):
        source_path = OUT / name
        if source_path.exists():
            data = json.loads(source_path.read_text(encoding='utf-8'))
            for response in data.get('responses', []):
                body = response.get('response', {})
                if body.get('code') == 0 and isinstance(body.get('data'), dict) and body['data'].get('bvid'):
                    metadata[body['data']['bvid']] = {'response': body, 'source_url': response['url'], 'checked_at': response.get('checked_at'), 'cache_file': name}
    spec = importlib.util.spec_from_file_location('enrich', OUT / 'music-enrich.py')
    enrich = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(enrich)
    results = []
    reverse_reviews = []
    snapshot = OUT / 'acceptance-music-semantic-before.jsonl.gz'
    already = snapshot.exists()
    snapshot_hashes = {}
    if already:
        with gzip.open(snapshot, 'rt', encoding='utf-8') as prior:
            snapshot_hashes = {r['path']: r['sha256'] for r in map(json.loads, prior)}
    stream = gzip.open(snapshot, 'wt', encoding='utf-8') if not already else None
    try:
        for row in ledger['entries']:
            if row['external_review'] != 'identity_and_original_video_cross_checked':
                continue
            path = ROOT / row['path']
            before_raw = path.read_bytes()
            before = before_raw.decode('utf-8-sig')
            if stream:
                stream.write(json.dumps({'path': row['path'], 'raw_base64': base64.b64encode(before_raw).decode(), 'sha256': hashlib.sha256(before_raw).hexdigest()}, ensure_ascii=False) + '\n')
            primary = metadata[row['fields_after']['视频ID']]
            after, details = recover(originals[row['path']]['content'], before, primary['response']['data'], row)
            extra = []
            if row['entity'] == 'music:buzhisuoyun':
                assert '歌姬：猫村 言和 乐正绫' in primary['response']['data']['desc']
                singer = enrich.audit.table(after)['演唱']
                if '猫村' not in singer:
                    after = after.replace('| 演唱 | ' + singer + ' |', '| 演唱 | ' + singer + '、猫村（原投稿第二棒署名；角色全名/声库版本未确认） |', 1)
                extra = ['source-label:猫村']
            elif row['entity'] == 'music:lianchuishenyuan':
                assert '演唱：文劲松/洛天依' in primary['response']['data']['desc']
                after = after.replace('| 演唱 | core:luo-tian-yi |', '| 演唱 | 文劲松、core:luo-tian-yi（本条指定投稿） |', 1)
                after = after.replace('| 标签 | 独唱, VOCALOID |', '| 标签 | VOCALOID |', 1)
                extra = ['human-label:文劲松']
            elif row['entity'] == 'music:wangyizhedezaoyu':
                assert 'feat.乐正龙牙' in primary['response']['data']['title']
                after = after.replace('| 标签 | 独唱, VOCALOID |', '| 标签 | VOCALOID |', 1)
                basic_end = re.search(r'^### (?!基本信息)', after, re.M)
                if '| 客演署名（原投稿标题） |' not in after:
                    after = after[:basic_end.start()].rstrip() + '\n| 客演署名（原投稿标题） | 乐正龙牙（feat.；具体主唱/辅助人声分工待核实，VocaDB未列） |\n\n' + after[basic_end.start():]
            if row['entity'] in SOURCE_CONFLICTS:
                note = SOURCE_CONFLICTS[row['entity']]
                after = after.replace('| 核验状态 | ' + SCOPE + ' |', '| 核验状态 | 标题/简介阵容与版本待核；' + SCOPE + ' |', 1)
                singer = enrich.audit.table(after).get('演唱', '')
                if '据投稿标题；简介阵容/版本待核' not in singer:
                    after = after.replace('| 演唱 | ' + singer + ' |', '| 演唱 | ' + singer + '（据投稿标题；简介阵容/版本待核） |', 1)
                after = after.replace(PRIMARY_HEADING + '\n\n', PRIMARY_HEADING + '\n\n**来源阵容/版本冲突待核：**' + note + '\n\n', 1)
                row['source_roster_conflict'] = {'status': 'unresolved_title_description_version_conflict', 'detail': note, 'source_url': primary['source_url']}
            if after != before:
                path.write_text(after, encoding='utf-8', newline='')
            raw = path.read_bytes()
            assert raw.decode('utf-8') == after
            row['fields_after'] = enrich.audit.table(after)
            row['sha256_after'] = hashlib.sha256(raw).hexdigest()
            row['changed'] = row['sha256_before'] != row['sha256_after']
            row['final_field_differences'] = {k: {'old': row['fields'].get(k), 'new': row['fields_after'].get(k)} for k in row['fields'].keys() | row['fields_after'].keys() if row['fields'].get(k) != row['fields_after'].get(k)}
            row['source_confirmed_additional_vocalist_labels'] = extra
            row['vocalist_review'] = {'scope': 'Primary explicit credit/title candidates scanned in both directions; full roster, role and voicebank-version completeness is not confirmed.', 'status': 'full_roster_not_confirmed', 'primary_bvid': primary['response']['data']['bvid'], 'source_url': primary['source_url'], 'known_additional_labels': extra, 'featured_role_unresolved': row['entity'] == 'music:wangyizhedezaoyu'}
            for field in ('演唱全阵容与主辅分工', '角色/声库版本'):
                if field not in row['unresolved_fields']:
                    row['unresolved_fields'].append(field)
            if not any(c['field'] == 'semantic_history_recovery' for c in row['changes']):
                row['changes'].append({'field': 'semantic_history_recovery', 'old': 'Original non-basic sections only in gzip backup; other-video source links omitted.', 'new': 'Original non-biographical sections visibly preserved as explicitly unverified history; old links restored as unverified; primary factual credit/version statements source-qualified.', 'reason': 'Independent acceptance P1: blanket replacement removed useful song-specific and directly source-supported information.', 'evidence_urls': [primary['source_url']], 'details_file': 'qa/audit-2026-11-29/acceptance-music-semantic-recovery-results.json', 'original_sha256': originals[row['path']]['sha256']})
            if extra or row['entity'] == 'music:wangyizhedezaoyu':
                if not any(c['field'] == 'source_vocalist_reverse_correction' for c in row['changes']):
                    row['changes'].append({'field': 'source_vocalist_reverse_correction', 'old': enrich.audit.table(before).get('演唱'), 'new': row['fields_after'].get('演唱'), 'reason': 'Primary-source roster includes an omitted current vocalist, or explicitly names a featured voice whose role is unresolved; preserve original-version/PV distinctions.', 'evidence_urls': [primary['source_url']]})
            row['substantive_fact_change'] = any(k not in {'核验状态', 'VocaDB', '播放量查询时间'} for k in row['final_field_differences']) or any(c['field'] == 'singer_biography_yanhe' for c in row['changes'])
            result = {'path': row['path'], 'entity': row['entity'], 'sha256_before_recovery': snapshot_hashes.get(row['path'], hashlib.sha256(before_raw).hexdigest()), 'sha256_after_recovery': row['sha256_after'], 'original_sha256': originals[row['path']]['sha256'], 'primary_bvid': primary['response']['data']['bvid'], 'primary_source_url': primary['source_url'], 'primary_cache': primary.get('cache_file', 'music-bilibili-metadata.jsonl.gz'), **details}
            results.append(result)
            reverse_reviews.append(reverse_vocalist_review(primary['response']['data'], row, enrich.singer_claim_refs, result))
    finally:
        if stream:
            stream.close()
    assert len(results) == 1974
    dump(OUT / 'music-ledger.json', ledger)
    summary = {'as_of': '2026-11-29', 'affected_documents': len(results), 'affected_entities': len({r['entity'] for r in results}), 'visible_history_blocks': len(results), 'primary_source_sections': len(results), 'kept_original_sections': sum(len(r['original_sections_preserved']) for r in results), 'excluded_template_lines_logged': sum(len(r['excluded_biography_template_lines']) for r in results), 'original_lyrics_sections_visibly_restored': sum(any(s['heading'] == '歌词' for s in r['original_sections_preserved']) for r in results), 'restored_missing_source_urls': sum(len(r['restored_source_urls']) for r in results), 'documents_with_extracted_primary_credits': sum(bool(r['primary_extraction']['credit_lines']) for r in results), 'full_vocalist_roster_claimed': False, 'known_extra_vocalist_paths': ['music/buzhisuoyun.md', 'music/lianchuishenyuan.md'], 'featured_role_unresolved_paths': ['music_non_luotianyi/wangyizhedezaoyu.md'], 'independent_acceptance_pending': True}
    dump(OUT / 'acceptance-music-semantic-recovery-results.json', {'summary': summary, 'entries': results})
    dump(OUT / 'music-source-vocalist-review.json', {'as_of': '2026-11-29', 'documents': len(reverse_reviews), 'entities': len({r['entity'] for r in reverse_reviews}), 'method': 'All selected primary descriptions scanned for explicit singing-role credits; known aliases also compared in the primary title after exact work-name removal. Candidates retain original/PV/featured distinctions and do not prove a complete roster.', 'automatic_candidate_documents': sum(bool(r['additional_label_candidates_needing_role_or_version_review']) for r in reverse_reviews), 'confirmed_source_conflict_documents': sum(bool(r['confirmed_source_conflict_pending']) for r in reverse_reviews), 'entries': reverse_reviews})
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
