"""Localized continuation repair. This is author QA, not independent acceptance."""
from pathlib import Path
import collections, hashlib, json, re

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
LEDGER = OUT / 'entities-ledger.json'
ledger = json.loads(LEDGER.read_text(encoding='utf-8'))
before = {f: (ROOT / f).read_text(encoding='utf-8') for f in ledger}
snapshot = OUT / 'entities-finish-before.json'
if snapshot.exists():
    raise SystemExit('Continuation snapshot already exists; inspect before rerunning.')
snapshot.write_text(json.dumps(before, ensure_ascii=False, indent=2), encoding='utf-8')
reasons = collections.defaultdict(list)

def setfield(s, k, v):
    pat = r'^\| ' + re.escape(k) + r' \| .*? \|$'
    if len(re.findall(pat, s.split('### 描述')[0], re.M)) != 1:
        raise ValueError('Expected one active field: ' + k)
    return re.sub(pat, lambda _: '| ' + k + ' | ' + v + ' |', s, count=1, flags=re.M)

def change(f, s, reason):
    if s != current[f]:
        current[f] = s
        reasons[f].append(reason)

current = dict(before)
for f, s in before.items():
    active = s.split('### 原导入线索')[0]
    bad = [line for line in active.splitlines() if line.startswith('|') and line.count('|') != 3]
    if not bad:
        continue
    if not f.startswith(('fanworks/', 'merchandise/')):
        raise ValueError('Unexpected malformed table outside known repair: ' + f)
    prefix, rest = s.split('### 基本信息', 1)
    table, suffix = rest.split('### 描述', 1)
    rows = []
    recovered_status = None
    for line in table.splitlines():
        if not line.startswith('|'):
            continue
        if line.count('|') != 3:
            m = re.search(r'<br>\| 核验状态 \| ([^|]+) \|$', line)
            if not m:
                raise ValueError('Unexpected malformed row: ' + f)
            recovered_status = m.group(1).strip()
            continue
        rows.append(line)
    keys = [line.split('|')[1].strip() for line in rows]
    if len(keys) != len(set(keys)) or recovered_status is None:
        raise ValueError('Unexpected table state: ' + f)
    rows.append('| 核验状态 | ' + recovered_status + ' |')
    new = prefix + '### 基本信息\n' + '\n'.join(rows) + '\n\n### 描述' + suffix
    change(f, new, '修复跨行正则造成的旧描述重复/核验状态黏连，旧断言只保留于原导入线索')

# Secondary-source precision is useful as a lead, but must not read as primary confirmation.
primary_event = re.compile(r'https://vsinger\.com/news/|https://www\.bilibili\.com/video/|collectiondetail\?sid=')
for f, row in ledger.items():
    if not f.startswith(('events/', 'performances/', 'timeline/')) or row['fact_review'] == '无法核实':
        continue
    if any(primary_event.search(u) for u in row.get('sources', [])):
        continue
    s = current[f]
    m = re.search(r'^\| 日期 \| (.*?) \|$', s, re.M)
    if not m or '待核实' in m.group(1) or not re.search(r'\d{4}-\d{2}-\d{2}', m.group(1)):
        continue
    s = setfield(s, '日期', m.group(1) + '（二手资料记载，待原始公告复核）')
    for k in ['地点', '场地']:
        m = re.search(r'^\| ' + k + r' \| (.*?) \|$', s, re.M)
        if m and not re.search(r'待核|另核', m.group(1)):
            s = setfield(s, k, m.group(1) + '（二手资料记载，待原始公告复核）')
    s = s.replace('### 描述\n\n', '### 描述\n\n据所列二手资料，', 1)
    change(f, s, '将仅由二手资料支持的精确日期/地点在正式字段及正文就地限定')
    row['remaining_issues'] = list(dict.fromkeys(row.get('remaining_issues', []) + ['精确日期/地点目前为二手资料记录，待原始公告复核']))

titles = {
    'timeline/10th-anniversary-concert.md': '十周年线上生日会（ACE AI内测另记）',
    'timeline/ming-lab-talk-voice.md': '十一周年生日会语音互动（Talk首次使用时间待核实）',
    'timeline/moments-album.md': '首张官方数字专辑《Moments》上线',
    'timeline/xs-ai-voicebank.md': 'X Studio AI声库公测',
    'timeline/cctv-everlasting-classics.md': '参加央视《经典咏流传》',
    'timeline/hunan-tv-dabut.md': '湖南卫视小年夜春晚演出',
    'timeline/voice-of-heaven-tv.md': '参加浙江卫视《天赐的声音》',
    'timeline/cctv-spring-gala-2021.md': '央视春晚首秀《听我说》',
    'timeline/first-hologram.md': '韩国SeeU同人音乐会客串演出（2013）',
    'timeline/copyright-transfer.md': 'VCP五名角色著作权转至上海禾念',
}
for f, title in titles.items():
    s = re.sub(r'^## .+$', lambda _: '## ' + title, current[f], count=1, flags=re.M)
    s = setfield(s, '事件', title)
    change(f, s, '使标题/事件名与正文证据边界一致，撤下未经限定的首秀/内测/权利方标签')
ledger['timeline/ming-lab-talk-voice.md']['remaining_issues'] = ['Talk具体首次使用日期和技术提供方仍需原始技术公告']

f = 'performances/liu-guang-xie-zou-2025.md'
s = setfield(current[f], '日期', '2025-07-19—2025-08-23（官方回放确认首段）；2025-12-27武汉、2026-02-07无锡（二手年表记载，待原始公告复核）')
s = setfield(s, '场地', '北京、成都、广州、上海（官方回放确认首段城市）；武汉、无锡（二手年表记载，具体场馆待核）')
change(f, s, '分开官方回放确认的首段与仅由二手年表记载的后续场次')
ledger[f]['fact_review'] = '部分核实'
ledger[f]['remaining_issues'] = ['武汉/无锡后续场次日期及各站精确场馆待原始公告复核']

f = 'performances/cctv-spring-festival-2021.md'
change(f, setfield(current[f], '场地', '总台春晚舞台（具体录制演播厅待原始节目资料核实）'), '撤下未有逐项来源的CCTV一号演播大厅精确场地')
ledger[f]['remaining_issues'] = ['具体录制演播厅待原始节目资料核实']

f = 'timeline/putong-disco-milestone.md'
change(f, current[f].replace('中文VOCALOID首首达成', '中文VOCALOID首支达成'), '修正文句重字')

f = 'merchandise/v3-limited-edition.md'
change(f, setfield(current[f], 'release_date', '2012-07-12（声库发行日；限定版商品节点据二手资料）'), '区分声库发行日与限定商品证据精度')

f = 'members/miku.md'
primary = json.loads((OUT / 'entities-finish-primary-piapro.json').read_text(encoding='utf-8'))
assert primary['http_status'] == 200 and '初音ミク V6 RELEASE: 2026.4.14' in primary['text']
assert '初音ミク V4 CHINESE RELEASE: 2017.9.7' in primary['text']
s = current[f].replace('V4 中文（2017-09-05）', 'V4 中文（2017-09-07，Piapro现行产品表）')
s = s.replace('NT Ver.2（2025）', 'NT Ver.2（2025）；VOCALOID 6（2026-04-14）')
s = s.replace('后有V3、V4X、中文声库、NT及Super Pack等产品。', '后有V3、V4X、中文声库、NT及Super Pack等产品；Piapro现行官方产品表列V4中文发布日期为2017年9月7日，并列出2026年4月14日的V6产品。')
change(f, s, '按重新获取的Piapro官方产品表纠正V4中文日期并补充2026年V6产品')
ledger[f]['remaining_issues'] = ['产品清单按2026-11-29官网可见内容更新，不代表逐项复核全部地区版本/交付节点']

changed = sorted(f for f in current if current[f] != before[f])
for f in changed:
    s = current[f]
    assert s.splitlines()[0] == before[f].splitlines()[0], f
    (ROOT / f).write_text(s, encoding='utf-8')
    row = ledger[f]
    row['sha256'] = hashlib.sha256(s.encode()).hexdigest()
    row['change_reason'] += '；接续修复：' + '；'.join(reasons[f])
    row['changed'] = True
    row['document_sources'] = re.findall(r'\]\((https?://[^)]+)\)', s.split('### 原导入线索')[0])
LEDGER.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding='utf-8')
(OUT / 'entities-finish-change-log.json').write_text(json.dumps([
    {'file': f, 'reasons': reasons[f], 'before_sha256': hashlib.sha256(before[f].encode()).hexdigest(),
     'after_sha256': ledger[f]['sha256']} for f in changed
], ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'changed_files': len(changed), 'reasons': dict(collections.Counter(r for v in reasons.values() for r in v)), 'files': changed}, ensure_ascii=False, indent=2))
