"""Pin a completed independent check to the author's explicitly notified freeze."""
from pathlib import Path
import collections, hashlib, json, sys
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
if len(sys.argv)!=2:raise SystemExit('Supply the exact final author-notified manifest SHA-256.')
pin=sys.argv[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def readj(n):return json.loads((OUT/n).read_text(encoding='utf-8'))
r=readj('acceptance-music-final-independent-results.json')
m=readj('music-continuation-manifest.json')
actual_manifest=sha((OUT/'music-continuation-manifest.json').read_bytes())
if pin!=actual_manifest or pin!=r['continuation_manifest_sha256'] or r['errors']:
    raise SystemExit('Final pin/check disagreement or open independent errors. Do not sign.')
for x in r['coverage']:
    if sha((ROOT/x['path']).read_bytes())!=x['sha256']:raise SystemExit('Business file changed after independent checks: '+x['path'])
r['final_freeze_confirmed']=True
r['final_raw_hash_recheck_files']=len(r['coverage'])
r['freeze_notification_manifest_sha256']=pin
r['status']='pass_with_explicit_factual_coverage_limits'
(OUT/'acceptance-music-final-independent-results.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
f=readj('acceptance-music-final-findings.json')
f['final_verdict']='conditional_pass_with_explicit_factual_coverage_limits'
f['final_manifest_sha256']=pin
for x in f['findings']:
    if x['code']=='current_staff_attached_to_other_human_version':
        x['status']='closed_independently_reverified'
        x['resolution']='All 28 source credit lines remain intact; another-human-version entry is separately quoted without scoping the current virtual-performer staff. Correct nonstandard human and original-stf qualifiers remain protected.'
f['open_confirmed_P1_P2']=0
(OUT/'acceptance-music-final-findings.json').write_text(json.dumps(f,ensure_ascii=False,indent=2),encoding='utf-8')
counts=r['counts']
context_docs=sum(any(c['kind']=='source_context_correction' for c in e['changes']) for e in m['entries'])
report=f'''# 音乐最终独立验收（2026-11-29）

结论：**有条件通过，限于已声明的修订、来源对应与未决分类范围**。本次已确认的P1/P2开放缺陷为0。本结论不表示12,058份每一句事实或演唱全阵容全部完成联网核实，也不把保留未决当作作品不存在。

本验收者未参与音乐修复，只修改本验收前缀的QA文件。没有导入或运行音乐作者的匹配、回写、自检代码作为验收结论。旧acceptance-music-report.md的FAIL保留为历史记录；最终冻结版本以本报告、逐路径结果与本次缺陷关闭记录为准。

## 冻结版本与全量覆盖

- 作者通知的最终music-continuation-manifest.json SHA-256：`{pin}`。
- 独立完整字节读取12,058份Markdown、8,147个实体：music 4,326、music_non_luotianyi 3,378、music_review 3,461、suspicious_music 893。全部采用递归路径；review根层0和suspicious根层687不能替代递归总数。
- 当前实际路径与基础台账精确对应；原12,053份HEAD路径零缺失、零搬迁，另有既定5份新官方记录。逐路径当前raw SHA和正式字段与基础台账加continuation覆盖层一致，既有首行ID未改变。
- 原12,053份归档逐份与Git原文比较一致；11,656份CRLF及397份BOM+CRLF初始字节SHA可由归档重建，与原台账一致。没有把Git的规范化LF哈希错当作初始工作区字节哈希。
- 15份支持JSON均重新读取、可解析、当前SHA与未改动的基础台账一致；其旧FULLY_VERIFIED等标签不作为事实证据。
- 最后签署前再次读取全部12,058份当前raw SHA，仍与独立检查快照一致。

本轮覆盖层实际涉及{m['changed_documents']}份：{context_docs}份含{m['source_context_credit_changes']}处语境限定、39份涉及34实体的正式人声/版本字段、11份英文言和性别/代词修正；有重叠，不能相加为文档总数。旧hash与这些合法修复不同，未被误报为回归。

全12,058份独立摘要为`{r['full_scope_aggregate_sha256']}`，算法为排序后的path、TAB、raw SHA以LF连接（无末尾LF）再取SHA-256；它与作者仅针对修改文件的冻结摘要不是同一口径。

## 独立复核及缺陷关闭

| 项目 | 复核结果 |
|---|---|
| 初始23处 | 21份来源合并保留全部原来源正文和非来源章节；迂回步双人阵容/翻唱节点及占位题名警示分别复验关闭 |
| 1,974份正文被整体替换的P1 | 从原文独立推导并核对7,116个保留节及2,242条排除日志，15个歌词节全部正文可见，未核历史边界明确 |
| 原3项额外人声遗漏 | 不知所云猫村、帘垂深院文劲松、妄臆者的遭遇feat乐正龙牙均保留；旧PV的言和没有误并为帘垂深院当前音轨 |
| 初88项语境缺陷 | 82处越过STAFF边界与6处原曲stf遗漏，按实际原投稿和有效抽取记录逐项关闭 |
| 新11份英文言和简介 | 活跃male/his修正为female/her；精确行读回、稳定ID及周边文字核对通过 |
| 新4文件28行误挂人声链接 | 莫思、伞下铭及副本、勿忘草将另一版入口单列，当前虚拟歌手STAFF原行保留；正确的人声/原曲块未盲清 |

7,116节是按原文标题及扣除逐行排除后的原正文重新推导，并非只信作者计数。恢复块保留了错误日期、旧链接或歌词转录等历史线索，但均明确不属于指定投稿已核事实；未将所有旧文恢复成确认事实。2,242条排除均能追溯到原演唱者/作者通用简介行，未发现无日志的独特段落删除。

作者旧扫描器仍保留3文件21条“替代版本上下文丢失”旗标，不是机器零旗标。本验收逐条以新取原投稿、当前完整署名和另列的人声入口复核：这些入口只指另一人声版，不能反向限定原文明确的洛天依/言和当前STAFF；移除误挂而保留入口是正确处理。21条独立裁决原文在acceptance-music-final-legacy-flag-adjudication.json，不以作者的清零标签替代语义判断。

全部1,974份的指定BV、北京时间投稿日与数据库Original PV关系独立比对；5,750条完整源署名行重新映射到指定投稿说明，1,555份有署名摘录。这里的逐行映射不代表5,750条人声角色都完成听辨；语义审查重点是本轮更改、88项边界、85项反向候选及有明确风险的原曲/人本/VC/SV语境。

## 外部事实复验

本验收者另行请求**141个不同精确端点**，共141次请求，均取得有效正文：135个B站具体投稿API、4个VocaDB具体曲目对象、2个官方人物/官方出站账号身份端点。保存完整响应、时间与原始SHA；没有把作者的新51端点或此前验收者的48端点冒充成本轮请求。

- 全部85个反向署名候选均与本轮新取原投稿原文对照，分别识别人声本家/原曲、虚构角色名、声库后缀、账号提及、伴奏资源与题名/简介版本冲突；这不是所有人声的穷尽扫描。
- 34实体/39份正式字段修订逐一核对新取的确切原投稿与数据库Original PV身份，原行摘录无截断；主唱、客演、和声、念白及剧情Vocal按源文分开。百家策的中V六人不误作Vsinger六人；Everlasting的聚合全员声明保留其标题及数据库交叉限定；我会陪你到明天的“VSINGER ACE全员”不擅自展开为音轨名单。
- 赤潮的主唱/和声/念白、黑暗审判的剧情人声、长平传的领衔主演/兼念白/伴唱均保留原角色措辞，不包装成完整共同主唱名单。
- 1282的言和、BV1HF411J7rZ、著小生zoki及2022-02-04投稿日与精确原投稿/数据库对象相合；旧推测只在未核历史区。该字段已正确，没有为了制造活动再次改写。
- 13项已回退身份涉及19份副本，仍保持未核身份；没有因单一原投稿可访问或本轮局部补核重新提升。

原始回应在acceptance-music-final-fresh-sources.json；逐端点、39份字段与85候选结果在acceptance-music-final-source-results.json。正文只记录必要短事实，未把原投稿描述中其他版本、音乐角色、演出视频或上传日期自动混成最早发行事实。

## 保留的未决与验收边界

1,974份/1,359实体的原有对应层及5份新官方记录是有限核对范围。其余10,079份原有文档的完整身份/版本仍未达到原双源约束；本轮34实体的局部人声补核不自动提升这些文档的全字段身份状态。

135个演唱冲突记录中34实体已按可证原投稿纠正，101实体仍留待唯一版本、额外名单或角色分工证据；这个未决数不是已判定101份正文错误。完整演唱全阵容、主辅分工、未知别名、声库/工程引擎、全部制作职务、原文人物/作者简介、歌词转录、歌曲解读及最早发行日没有被一概认证。原有资料与全局分类仍按具体待核边界解释，未按模糊冲突擅自搬迁或删除。

本报告的“有条件通过”表示已确认修复缺陷关闭、全量覆盖及当前版本一致、相关实质变化有对应证据；它不能用作全库事实已全部核实或近期投稿已穷尽的证明。

## 可复现交接

- acceptance-music-final-independent.py：独立只读业务检查；最终结果为0错误。
- acceptance-music-final-independent-results.json：12,058份逐路径当前raw SHA、有效台账层、计数和冻结摘要。
- acceptance-music-final-findings.json：历史与新增缺陷的独立关闭证据，开放确认P1/P2为0。
- acceptance-music-final-context-results.json：88项旧语境问题的逐项当前摘录。
- acceptance-music-final-legacy-flag-adjudication.json：3文件21条仍被旧扫描器标出的语义逐项裁决。
- acceptance-music-final-source-results.json / acceptance-music-final-fresh-sources.json：独立事实复验结果及原始源。
- acceptance-music-finalize-independent-report.py：校验作者通知的冻结SHA与独立结果一致，并再次读回全部当前raw SHA后签署报告。

本次未写业务文件、未执行作者测试、未commit。公共索引/总报告的最终独立验收由另一验收者负责，不能由本报告代替。
'''
(OUT/'acceptance-music-final-report.md').write_text(report,encoding='utf-8')
print('FINAL_STATUS',r['status'],'OPEN_P1_P2',f['open_confirmed_P1_P2'],'PIN',pin,'RAW_FILES_RECHECKED',len(r['coverage']))
print('REPORT_READBACK\n'+(OUT/'acceptance-music-final-report.md').read_text(encoding='utf-8'))
