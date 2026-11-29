"""Reproducible, conservative audit of all four music data directories.

Only structurally certain defects are repaired automatically. Public Bilibili
metadata confirms video identity/publication, not every song credit or release.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import datetime as dt
import hashlib
import gzip
import json
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
DIRS = ('music', 'music_non_luotianyi', 'music_review', 'suspicious_music')
AS_OF = '2026-11-29'
BV = re.compile(r'BV[0-9A-Za-z]{10}')
URL = re.compile(r'https?://[^\s<>\)\]]+')
TZ = dt.timezone(dt.timedelta(hours=8))


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def table(text):
    result = {}
    in_table = False
    for line in text.splitlines():
        if line.strip() == '### 基本信息':
            in_table = True
        elif in_table and line.startswith('#'):
            break
        elif in_table and line.startswith('|'):
            bits = [x.strip() for x in line.split('|')]
            if len(bits) >= 4 and bits[1] != '字段' and not re.fullmatch(r'[-: ]+', bits[1]):
                result[bits[1]] = bits[2]
    return result


def scan():
    if (OUT / 'music-ledger.json').exists():
        raise RuntimeError('Initial ledger already exists. Use music-check.py for read-only post-write validation; do not overwrite review history.')
    entries = []
    support = []
    index = collections.defaultdict(list)
    for directory in DIRS:
        for path in sorted((ROOT / directory).rglob('*')):
            if not path.is_file():
                continue
            relative = path.relative_to(ROOT).as_posix()
            if path.suffix.lower() != '.md':
                row = {'path': relative, 'status': 'support_file_checked'}
                try:
                    parsed = json.loads(path.read_text(encoding='utf-8-sig'))
                    row['json_valid'] = True
                    row['records'] = len(parsed)
                except Exception as error:
                    row.update(json_valid=False, error=str(error))
                support.append(row)
                continue
            raw = path.read_bytes()
            text = raw.decode('utf-8-sig')
            fields = table(text)
            heading = re.search(r'^#\s+([^\r\n]+)', text, re.M)
            source_part = text.split('### 来源', 1)[-1] if '### 来源' in text else ''
            urls = sorted(set(URL.findall(source_part)))
            bvids = sorted(set(BV.findall(text)))
            issues = []
            if not heading or not heading.group(1).startswith('music:'):
                issues.append('invalid_entity_heading')
            if not fields.get('曲名'):
                issues.append('missing_title')
            for key, code in [('P主', 'missing_creator'), ('演唱', 'missing_singer'), ('发行日期', 'missing_release_date')]:
                if not fields.get(key):
                    issues.append(code)
            if not urls:
                issues.append('missing_source_url')
            precise = [u for u in urls if not re.fullmatch(r'https?://(?:www\.)?(?:bilibili\.com|vsinger\.com)/?', u)]
            if not precise:
                issues.append('no_precise_source')
            if len(bvids) > 1:
                issues.append('multiple_video_ids')
            if re.search(r'暂无资料|待补充|待核实|未核实|无法验证|推测', text):
                issues.append('contains_unverified_or_placeholder_text')
            if text.count('| 字段 | 值 |') > 1:
                issues.append('duplicate_table_header')
            if re.search(r'目前|现已|累计播放|播放量超过|超过\d+万', text) or fields.get('播放量'):
                issues.append('undated_volatile_claim')
            for match in re.finditer(r'\b(20\d{2}-\d{2}-\d{2})\b', text):
                try:
                    day = dt.date.fromisoformat(match.group(1))
                    if day > dt.date.fromisoformat(AS_OF):
                        issues.append('future_date_requires_context')
                except ValueError:
                    issues.append('invalid_calendar_date')
            entity = heading.group(1) if heading else None
            row = {
                'path': relative, 'entity': entity,
                'sha256_before': hashlib.sha256(raw).hexdigest(),
                'structural_review': 'complete',
                'external_review': 'pending_video_metadata' if bvids else 'unverified',
                'external_limit': 'Video metadata does not independently verify all song credits, singer, engine, style, or original release.',
                'fields': fields, 'source_urls': urls, 'video_ids': bvids,
                'issues': sorted(set(issues)), 'changes': [],
            }
            if not bvids:
                row['unverified_reason'] = 'No video ID supplied; exact work identity requires independent source discovery.'
            entries.append(row)
            for bvid in bvids:
                index[bvid].append(relative)
    entities = collections.defaultdict(list)
    hashes = collections.defaultdict(list)
    for row in entries:
        entities[row['entity']].append(row['path'])
        hashes[row['sha256_before']].append(row['path'])
    dump(OUT / 'music-ledger.json', {'as_of': AS_OF, 'scope': DIRS, 'entries': entries, 'support_files': support})
    dump(OUT / 'music-video-index.json', dict(sorted(index.items())))
    dump(OUT / 'music-duplicates.json', {
        'entity_collisions': {k: v for k, v in entities.items() if len(v) > 1},
        'identical_files': {k: v for k, v in hashes.items() if len(v) > 1},
    })
    summary = {
        'as_of': AS_OF, 'documents': len(entries), 'support_files': len(support),
        'by_directory': dict(collections.Counter(x['path'].split('/')[0] for x in entries)),
        'unique_entities': len(entities), 'unique_content_hashes': len(hashes),
        'unique_video_ids': len(index),
        'issues': dict(collections.Counter(issue for x in entries for issue in x['issues'])),
    }
    dump(OUT / 'music-summary.json', summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def fetch_one(bvid, delay):
    time.sleep(delay)
    url = 'https://api.bilibili.com/x/web-interface/view?bvid=' + bvid
    checked = dt.datetime.now(TZ).isoformat(timespec='seconds')
    result = {'bvid': bvid, 'source_url': url, 'checked_at': checked}
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.bilibili.com/'})
        with urllib.request.urlopen(req, timeout=20) as response:
            payload = json.load(response)
        result['response'] = payload
        result['status'] = 'ok' if payload.get('code') == 0 else 'api_error'
    except Exception as error:
        result.update(status='network_error', error=str(error))
    return result


def fetch(workers=2, delay=0.5, limit=None):
    index = json.loads((OUT / 'music-video-index.json').read_text(encoding='utf-8'))
    cache = OUT / 'music-bilibili-metadata.jsonl'
    done = set()
    cache_text=''
    compressed=OUT/'music-bilibili-metadata.jsonl.gz'
    if compressed.exists():
        with gzip.open(compressed,'rt',encoding='utf-8') as source:
            cache_text+=source.read()
    if cache.exists():
        cache_text+=cache.read_text(encoding='utf-8')
    if cache_text:
        for line in cache_text.split('\n'):
            try:
                item = json.loads(line)
                done.add(item['bvid'])
            except (json.JSONDecodeError, KeyError):
                pass
    pending = [b for b in index if b not in done]
    if limit:
        pending = pending[:limit]
    print(f'Cached: {len(done)}; queued: {len(pending)}', flush=True)
    status = collections.Counter()
    errors = 0
    with cache.open('a', encoding='utf-8') as output, concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        iterator = iter(pending)
        futures = {}
        for _ in range(workers):
            bvid = next(iterator, None)
            if bvid:
                futures[executor.submit(fetch_one, bvid, delay)] = bvid
        while futures:
            finished, _ = concurrent.futures.wait(futures, return_when=concurrent.futures.FIRST_COMPLETED)
            for future in finished:
                futures.pop(future)
                item = future.result()
                output.write(json.dumps(item, ensure_ascii=False) + '\n')
                output.flush()
                status[item['status']] += 1
                code = item.get('response', {}).get('code')
                if item['status'] == 'network_error' or code in (-412, -352, -509):
                    errors += 1
                else:
                    errors = 0
                if sum(status.values()) % 25 == 0:
                    print(json.dumps({'completed_this_run': sum(status.values()), 'status': dict(status)}, ensure_ascii=False), flush=True)
                if errors >= 3:
                    print('Stopped after three consecutive transport/anti-bot failures; remaining IDs are pending.', flush=True)
                    return
                bvid = next(iterator, None)
                if bvid:
                    futures[executor.submit(fetch_one, bvid, delay)] = bvid
    print(json.dumps({'finished': True, 'status': dict(status)}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['scan', 'fetch'])
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--delay', type=float, default=0.5)
    parser.add_argument('--limit', type=int)
    args = parser.parse_args()
    if args.action == 'scan':
        scan()
    else:
        fetch(args.workers, args.delay, args.limit)
