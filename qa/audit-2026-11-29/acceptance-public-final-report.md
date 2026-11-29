# 公共文件及总报告最终独立验收（2026-11-29）

结论：**通过，限于公共工具、导航/统计、分类、历史保留及总报告明确声明的事实覆盖边界。** 当前开放确认公共P1/P2为0，另发现的P3历史字节保留问题也已独立复验关闭。该结论不表示12,883份业务资料的每句话均完成外部事实核实。

签署：2026-11-29T17:06:20.487464+08:00（Asia/Shanghai）。验收者为 `public_independent_acceptance`，未参与公共作者修订。实际业务外验由各组不同验收者负责；本验收没有重做音乐、实体或专辑全文事实外验，没有写业务正文、改LICENSE或commit。

## 固定接受版本

- 公共作者：**revision5，47个固定交付路径**；逐路径实际SHA全部匹配。
- `public-freeze-manifest.json` SHA-256：`d3761791d7f3ba01dd368e94423fb6320aab7179687eceaf94077653eb22a58e`。
- 音乐81份覆盖层 `music-continuation-manifest.json` SHA-256：`d68ba26bf3e9ccaafed4b19c4cd38fcd93cab7b96642d9801f1b9193d2ce7223`。
- 已接受的总报告为该冻结清单中的 `final-audit-report.md`。作者输入保留“待独验”的签署前状态；本报告及 `acceptance-public-final-results.json` 是覆盖该47路径版本的最终独立结论，无需为回写验收自身而循环改写固定输入。

revision4到revision5只改变两份历史JSON、历史修复SHA、总/公共报告的P3尾注并增加一份字节保留证据；业务、工具及测试没有漂移。最新总报告的P3尾注和已签正式音乐/实体状态均已读回核对。

## 独立完成的覆盖与检查

32份活跃公共文件逐一完成语义/行为审阅。每份独立说明及当前SHA见 `acceptance-public-final-coverage.json` 的 `active_public_independent_semantic_review`，不是照抄公共作者的review_notes。范围包括README/todo/CLOSURE/许可、5个bin脚本、2个根指标脚本、全部qa/tests、索引/映射和当前QA入口。

独立完整字节/解析快照于16:52:52读取15,350份非运行时内容，另排除65份Git/缓存；无未分类路径，JSON/Python/GZ/ZIP完整性检查没有未解释的错误。2份故意损坏的历史JSON原件保留为原始证据，不伪称它们能解析。全量证据见 `acceptance-public-local-initial-coverage.json` 和 `acceptance-public-local-initial-results.json`。该次实际记录的两份CRLF问题已在本次原字节复验关闭；当时45路径断言遇到合法revision4的46路径，是验收器阶段计数失配，保留原输出并由本次精确47路径签署取代。

最终签署前重新列举的固定路径快照为15,358份内容，另65份排除；业务12,883、活跃公共32、当前QA553、历史业务备份1,103、旧任务/测试641、历史pipeline110、旧music JSON15、公共前快照12、其他历史9。该快照取在本次最终结果/覆盖/报告三件输出写入之前；新增验收QA会增加QA类，不改变业务或活跃公共数，也不要求自指无限重写。作者revision5的15,358路径快照与此一致。

| 已实际独立执行 | 结果 |
|---|---|
| 原始且未修改的2条保留性probe | 2/2通过 |
| 完整pytest回归 | 36 passed，0 skipped，4.99s |
| 只读公共索引同步器 | differences=[]，退出0 |
| 独立来源节夹具 | 无来源节、0、1、2链接及下一章节边界均正确 |
| 裸首页区别 | 首页、作者页与具体视频正确分开 |
| 实际4326份music任务生成 | 4326份当前SHA、128批、全部pending_not_executed |
| 已有任务/结果覆写夹具 | 拒绝，全部原输出字节保持 |
| PowerShell明确UTF-8语法解析 | 13份、0错误；没有执行历史脚本 |
| LICENSE | 与HEAD原字节一致 |

最终签署只复验相关修订和固定输入；没有无故重跑已经完成的36项及整套本地阶段。最终代码/测试/脚本的实际SHA仍与完成这些检查时一致。`bin/verify-online.py`仅生成待执行任务，无联网取证或已验证结论。

## 导航、映射与历史保留的语义复核

四音乐目录使用rglob递归：4,326/3,378/3,461/893，共12,058路径、8,147实体ID及3,911份跨目录副本；连同641份专辑/创作者、184份实体共12,883正文、8,972稳定ID。根音乐索引逐项路径/文件名/ID/原字节SHA和顺序均独立比较一致；根87批每50份、最后26份，与128批不同优先级待核任务没有混同。四目录全路径索引12,058项包含嵌套batch目录，当前元数据17目录计数一致。

音乐8,141条、创作者317条历史迁移表与HEAD对象相同，所有目标存在，没有为新增记录编造旧ID。创作者661名称键保留旧键，350别名目标与显式迁移一致；344个当前规范名称没有相互覆盖冲突；16个角色名称/ID类型与正文一致。4326份库存的路径、raw SHA、稳定slug、字段存在及未核标记，以及summary聚合已逐项核对；字段存在从未提升为事实确认。

1,103份历史业务备份路径与HEAD一致，`git diff HEAD`无改动。`.pipeline`、旧批任务、根prompt/旧Batch091/0/null及旧抽样报告分列为历史；旧verified或FULLY_VERIFIED标签未平移为当前全量结论。prompt仅作为历史文本读取，不作为执行指令。

## 本验收发现、作者修复及独立关闭

**P2-PUBLIC-001：不同Latin作者署名被覆盖。** 阶段一夹具的`AnotherProducer`曾被改为表格引用的`ilem`。作者现仅对精确slug/显式别名/空占位回填，保留不同作者并报告anomaly。原独立夹具未改、2条保留性probe均通过，新增回归及完整36项通过；已关闭。

**P2-PUBLIC-002：待核冒号前缀被丢失。** 阶段一`待核:yan-he`曾变为`member:yan-he`。现仅允许裸已知名/slug或core/member前缀规范化，其他前缀保留；原独立夹具与新增回归通过；已关闭。修复后代码SHA为`f37011ba143175d40732473fe6febba85616ed3cfee7bb96984dd13c1e67aee4`，最终未漂移。

**P3-PUBLIC-003：历史JSON语法写入额外CR。** 先前50files与Batch047分别从1957/2505行翻倍为3914/5010行，原CRLF被写为CRCRLF；语义虽可解析，违反最小修复。作者改为从保存原字节只插入两处引号转义并write_bytes。本验收直接按原件逐字节线性比对，未用宽容换行归一化：

| 历史路径 | 原/最终字节 | 原CRLF完整保留 | 唯一插入原偏移 |
|---|---:|---|---|
| verification_report_50files.json | 66948/66950 | 1957；CRCRLF=0 | 10030、10060 |
| .pipeline/verification_reports/Batch_047_verification.json | 98604/98606 | 2505；CRCRLF=0 | 69434、69462 |

每份仅各2个反斜杠，其余原字节完全一致，JSON解析通过，当前afterSHA及47路径冻结匹配；已关闭。作者证据`public-history-byte-preservation-results.json`与本验收结果均保存。阶段一“不通过”和本次初次失败输出保持历史，不因最终通过被抹除。

## 总报告与业务事实边界验收

本验收已完整读正式三组报告，并核对当前报告/结果/关闭记录/旧旗标裁决的SHA与公共handoff一致；没有把作者HTTP成功或机器0错误当作本验收新增外验。

- **音乐**：正式 `acceptance-music-final-report.md` 为有条件通过，12,058路径、81份覆盖层、0开放确认P1/P2。其验收者报告141个独立有效端点。101个演唱冲突实体及10,079份原文完整身份/版本/全阵容等未决继续保留；局部人声字段补核不提升为全字段通过。
- **实体**：正式 `acceptance-entities-final-independent-report.md` 为明确范围内PASS；184份、75份变更，154份191条未决记录。独验报告的21端点和2海报仅支持相应范围，不外推公告后实际举办/销量。
- **专辑/创作者**：正式 `acceptance-albums-creators-report.md` 为641份限范围PASS；239份身份未确认、32份单库候选及31份来源/版本冲突保留，类别重叠不相加为事实错误数。
- **旧STAFF扫描**：3文件21条机器旗标仍在，21条独立语义裁决均可追溯；开放可行动缺陷为0，不能写成旧扫描器0旗标。当前总报告准确保留这一区别。

公共未决汇总与最终总报告保留上述数量、正式报告精确路径及“不宣称全库事实核实完成”的限制。因此接受的是本次已声明修订和诚实的证据/未决汇总，不能用作所有资料均已事实验证或近期投稿穷尽收录的证明。

## 交付和复现

- 最终独立结果：`acceptance-public-final-results.json`，0错误，47路径/32逐项说明/全部发现关闭。
- 最终独立覆盖：`acceptance-public-final-coverage.json`，固定交付SHA、32份独立语义说明、最终逐路径分类及完整读取快照指针。
- 有界签署器：`acceptance-public-final-signature.py`；调用参数为`--manifest-sha d3761791d7f3ba01dd368e94423fb6320aab7179687eceaf94077653eb22a58e --revision 5 --fixed-count 47`。
- 本地导航/完整性检查器与初次实际输出：`acceptance-public-final-local-check.py`、`acceptance-public-local-initial-results.json`、`acceptance-public-local-initial-coverage.json`。
- 保留阶段证据：`acceptance-public-stage1-report.md`、`acceptance-public-stage1-check-results.json`、`acceptance-public-stage1-coverage.json`、`acceptance-public-regression-probes.py`。

本报告是最终独立验收层；冻结之后的新增业务或公共修改不自动继承本次通过。
