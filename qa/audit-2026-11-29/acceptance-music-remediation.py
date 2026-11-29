"""Apply only the independent acceptor's 23 confirmed remediation locations.

This is a localized repair script, not an independent acceptance result. The
independent acceptor rechecks the resulting business files and evidence.
"""
from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import re

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='')


def main():
    request = json.loads((OUT / 'acceptance-music-remediation-request.json').read_text(encoding='utf-8'))
    ledger = json.loads((OUT / 'music-ledger.json').read_text(encoding='utf-8'))
    rows = {r['path']: r for r in ledger['entries']}
    evidence = [
        'https://www.bilibili.com/video/BV1qz4y1k7tV/',
        'https://api.bilibili.com/x/web-interface/view?bvid=BV1qz4y1k7tV',
        'https://vocadb.net/S/304589',
    ]
    corrections = {
        'music:yuhuibu': {
            'original_claim': '言和',
            'bvid': 'BV1qz4y1k7tV',
            'vocadb_id': 304589,
            'verified_singer_refs': ['member:yan-he', 'member:yue-zheng-long-ya'],
            'reason': 'Both the original video title and VocaDB explicitly credit 言和 and 乐正龙牙. This overrides only the incomplete inherited singer claim for the identified 2020-11-30 cover upload, not another version or its first-release date.',
            'evidence_urls': evidence,
            'independent_request': 'qa/audit-2026-11-29/acceptance-music-remediation-request.json',
        }
    }
    dump(OUT / 'music-singer-corrections.json', corrections)
    changes = []
    for item in request['defects']:
        path = ROOT / item['path']
        before_raw = path.read_bytes()
        before = before_raw.decode('utf-8-sig')
        after = before
        row = rows[item['path']]
        localized = []
        code = item['code']
        if code == 'required_heading':
            starts = list(re.finditer(r'^### 来源[ \t]*\r?$', after, re.M))
            if len(starts) != 2:
                raise ValueError(f'Expected exactly two source headings: {item["path"]}')
            pieces = []
            spans = []
            for match in starts:
                body_start = after.find('\n', match.end()) + 1
                following = re.search(r'^#{1,3} ', after[body_start:], re.M)
                end = body_start + following.start() if following else len(after)
                pieces.append(after[body_start:end].strip('\r\n'))
                spans.append((match.start(), end))
            for start, end in reversed(spans):
                after = after[:start] + after[end:]
            after = after.rstrip() + '\n\n### 来源\n\n' + '\n\n'.join(pieces) + '\n'
            assert len(re.findall(r'^### 来源\s*$', after, re.M)) == 1
            for piece in pieces:
                assert piece in after
            localized.append({'field': 'source_sections', 'old': pieces, 'new': 'One final exact 来源 section containing both original bodies, unchanged.', 'reason': 'Two inherited exact 来源 headings prevented an unambiguous native section; all source text and links retained.', 'evidence_urls': []})
            row['structural_change'] = True
        elif code == 'vocalist_set_mismatch':
            old = '| 演唱 | 言和 |'
            new = '| 演唱 | 言和、乐正龙牙（本条翻唱版本） |'
            if after.count(old) != 1:
                raise ValueError('Singer repair target drifted')
            after = after.replace(old, new, 1)
            localized.append({'field': '演唱', 'old': '言和', 'new': '言和、乐正龙牙（本条翻唱版本）', 'reason': corrections[row['entity']]['reason'], 'evidence_urls': evidence})
            old = '| 发行日期 | 2020-11-30 |'
            new = '| 发行日期 | 2020-11-30（本条翻唱投稿版本；非原曲初版日） |'
            assert after.count(old) == 1
            after = after.replace(old, new, 1)
            localized.append({'field': '发行日期', 'old': '2020-11-30', 'new': '2020-11-30（本条翻唱投稿版本；非原曲初版日）', 'reason': 'The identified source is explicitly a cover; its upload date does not establish the original song\'s earliest release.', 'evidence_urls': evidence})
            old = '| 标签 | 独唱, VOCALOID |'
            new = '| 标签 | VOCALOID |'
            assert after.count(old) == 1
            after = after.replace(old, new, 1)
            localized.append({'field': '标签', 'old': '独唱, VOCALOID', 'new': 'VOCALOID', 'reason': 'Remove the inherited solo label that contradicts the same confirmed two-singer cover credits; do not infer additional genre tags.', 'evidence_urls': evidence})
            old = '本条对应 VocaDB 收录的《迂回步》'
            new = '本条仅对应2020年11月30日投稿的言和、乐正龙牙翻唱版本，即 VocaDB 收录的《迂回步》'
            assert after.count(old) == 1
            after = after.replace(old, new, 1)
            localized.append({'field': 'version_scope_note', 'old': old, 'new': new, 'reason': 'Bound the repaired singer credits and date to the exact identified cover upload.', 'evidence_urls': evidence})
            row.pop('unverified_reason', None)
            row['identity_correction'] = corrections[row['entity']]
        elif code == 'unresolved_banner_absent':
            assert not re.search(r'^## ', after, re.M)
            first, rest = after.split('\n', 1)
            heading = '## 曲名待核实（占位记录）'
            banner = '> 核验状态（2026-11-29）：本条已完成结构审查，尚未完成作品身份与全部事实核验。以下表格及原有正文为历史收录信息，不能视为已确认事实；未检索到匹配不代表作品不存在。'
            after = first + '\n' + heading + '\n\n' + banner + '\n\n' + rest.lstrip('\r\n')
            localized.extend([
                {'field': 'placeholder_title', 'old': None, 'new': heading, 'reason': 'Add a neutral document title without inventing a work title or changing the entity ID or factual table.', 'evidence_urls': []},
                {'field': 'verification_status', 'old': None, 'new': banner, 'reason': 'The inherited prose and table were previously missing the required explicit unresolved scope banner because no second-level title existed.', 'evidence_urls': []},
            ])
            row['structural_change'] = True
        else:
            raise ValueError(code)
        if after == before:
            raise ValueError('Repair made no change: ' + item['path'])
        path.write_text(after, encoding='utf-8', newline='')
        verified_raw = path.read_bytes()
        assert verified_raw.decode('utf-8') == after
        row.setdefault('changes', []).extend(localized)
        row['sha256_after'] = hashlib.sha256(verified_raw).hexdigest()
        row['changed'] = row['sha256_before'] != row['sha256_after']
        row['remediation_request'] = 'qa/audit-2026-11-29/acceptance-music-remediation-request.json'
        changes.append({'path': item['path'], 'code': code, 'sha256_before_remediation': hashlib.sha256(before_raw).hexdigest(), 'sha256_after_remediation': row['sha256_after'], 'localized_changes': localized, 'text_before_remediation': before, 'text_after_remediation': after})
    spec = importlib.util.spec_from_file_location('enrich', OUT / 'music-enrich.py')
    enrich = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(enrich)
    for item in changes:
        row = rows[item['path']]
        row['fields_after'] = enrich.audit.table(item['text_after_remediation'])
        row['final_field_differences'] = {k: {'old': row['fields'].get(k), 'new': row['fields_after'].get(k)} for k in row['fields'].keys() | row['fields_after'].keys() if row['fields'].get(k) != row['fields_after'].get(k)}
        row['substantive_fact_change'] = any(k not in {'核验状态', 'VocaDB', '播放量查询时间'} for k in row['final_field_differences']) or any(c['field'] == 'singer_biography_yanhe' for c in row['changes'])
        row['status_only_change'] = not row.get('structural_change') and not row['substantive_fact_change'] and not row.get('source_video_checks')
    dump(OUT / 'music-ledger.json', ledger)
    dump(OUT / 'acceptance-music-remediation-results.json', {'as_of': '2026-11-29', 'author_is_independent_acceptor': False, 'requested_locations': len(request['defects']), 'repaired_locations': len(changes), 'changes': changes})
    print(json.dumps({'repaired_locations': len(changes), 'duplicate_source_locations': sum(c['code'] == 'required_heading' for c in changes), 'singer_locations': sum(c['code'] == 'vocalist_set_mismatch' for c in changes), 'missing_banner_locations': sum(c['code'] == 'unresolved_banner_absent' for c in changes)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
