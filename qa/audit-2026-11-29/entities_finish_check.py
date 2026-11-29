"""Full-file author read-back after continuation edits; never independent acceptance."""
from pathlib import Path
import collections, hashlib, json, re

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
ledger = json.loads((OUT / 'entities-ledger.json').read_text(encoding='utf-8'))
baseline = json.loads((OUT / 'entities-finish-before.json').read_text(encoding='utf-8'))
log = json.loads((OUT / 'entities-finish-change-log.json').read_text(encoding='utf-8'))
changed = {x['file']: x for x in log}
groups = ['core', 'members', 'timeline', 'events', 'performances', 'merchandise', 'media', 'lore', 'relationships', 'fanworks', 'fandom']
actual = {p.relative_to(ROOT).as_posix() for g in groups for p in (ROOT / g).glob('*.md')}
issues = []
rows = []
readback = {}
seen_ids = {}
for f, row in ledger.items():
    s = (ROOT / f).read_text(encoding='utf-8')
    active = s.split('### 原导入线索')[0]
    digest = hashlib.sha256(s.encode()).hexdigest()
    if digest != row['sha256']:
        issues.append([f, 'ledger_hash_mismatch'])
    if s.splitlines()[0] != baseline[f].splitlines()[0]:
        issues.append([f, 'stable_entity_id_changed'])
    ident = s.splitlines()[0]
    if ident in seen_ids:
        issues.append([f, 'duplicate_entity_id', seen_ids[ident]])
    seen_ids[ident] = f
    table = active.split('### 基本信息', 1)[1].split('### 描述', 1)[0]
    table_rows = [x for x in table.splitlines() if x.startswith('|')]
    keys = []
    for line in table_rows:
        if line.count('|') != 3:
            issues.append([f, 'invalid_two_column_table', line])
        else:
            keys.append(line.split('|')[1].strip())
    for k, n in collections.Counter(keys).items():
        if n > 1:
            issues.append([f, 'duplicate_active_field', k])
    if any(line.strip() and not line.startswith('|') for line in table.splitlines()):
        issues.append([f, 'orphan_text_in_basic_info_table'])
    if '\ufffd' in s:
        issues.append([f, 'replacement_character'])
    if f in changed:
        readback[f] = s
        if digest != changed[f]['after_sha256']:
            issues.append([f, 'continuation_writeback_hash_mismatch'])
        if '### 原导入线索' in baseline[f] and s.split('### 原导入线索', 1)[1] != baseline[f].split('### 原导入线索', 1)[1]:
            issues.append([f, 'original_import_archive_changed'])
    rows.append({'file': f, 'sha256': digest, 'continuation_changed': f in changed, 'bytes': len(s.encode())})
if set(ledger) != actual:
    issues.append(['*', 'scope_mismatch', {'missing': sorted(actual - set(ledger)), 'extra': sorted(set(ledger) - actual)}])
if len(actual) != 184 or len(changed) != 75:
    issues.append(['*', 'unexpected_file_count', len(actual), len(changed)])
result = {
    'author_selfcheck_only': True,
    'independent_acceptance': 'pending_other_author',
    'checked_at': '2026-11-29 Asia/Shanghai',
    'full_scope_files_read': len(rows),
    'continuation_changed_files_read': len(readback),
    'stable_ids_preserved': not any('id_' in x[1] or 'entity_id' in x[1] for x in issues),
    'fact_review_statuses': dict(collections.Counter(x['fact_review'] for x in ledger.values())),
    'files_with_remaining_issues': sum(bool(x['remaining_issues']) for x in ledger.values()),
    'remaining_issue_entries': sum(len(x['remaining_issues']) for x in ledger.values()),
    'issues': issues,
    'passed': not issues,
    'files': rows,
}
(OUT / 'entities-finish-readback.json').write_text(json.dumps(readback, ensure_ascii=False, indent=2), encoding='utf-8')
(OUT / 'entities-finish-check-results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({k: v for k, v in result.items() if k != 'files'}, ensure_ascii=False, indent=2))
print('CHANGED FILE READ-BACKS')
for f, s in readback.items():
    print(f, hashlib.sha256(s.encode()).hexdigest(), len(s.encode()))
raise SystemExit(0 if not issues else 1)
