# 当前审查检查点

检查截止：2026-11-29 基线已完成公开验收；2026-12-04 接续联网核实与索引同步进度见 `qa/audit-2026-12-04/README.md` 与 `qa/audit-2026-12-04/progress-ledger.json`。这是一份当前状态入口；旧流水线检查点原文保存在 `qa/history/pre-public-review-2026-11-29/CLOSURE_CHECKPOINT.md`。

## 当前状态

**已完成 2026-11-29 分组逐文件作者审查与公开验收基线；2026-12-04 阶段按批联网核实并经独立核验后合入 `master`（当前已合入 `C1`、`MC-1`、`E1-A`、`A1`、`Batch_001`、`E2-A`、`Batch_002`、`C2`、`E1-B`、`MC-2`、`C3`、`Batch_003`、`Batch_004`、`E2-B`、`A2`、`E2-C` 共 16 批），公共索引已同步，pytest 36/36 通过。尚未宣称全库事实核实完成。**

| 范围 | 作者覆盖 | 独立验收 |
|---|---:|---|
| 专辑/创作者 | 641份（297+344）；2026-12-04 已合入 `C1`（33份）、`C2`（40份，5份未决）、`C3`（40份，8份未决）与 `A1`（30份）、`A2`（39份，29份未决） | 2026-11-29 限范围独立验收通过；`C1`/`C2`/`C3`/`A1`/`A2` 经 `verifier-meta` 复核通过；其余未确认/单库候选/来源冲突仍保留待核 |
| 四个音乐目录 | 12,058份；8,147个实体ID；2026-12-04 已合入 `MC-1`（50实体/80文件）、`MC-2`（64实体/96文件，完成全部114项Set-M0）、`Batch_001`~`Batch_004`（196实体/378文件） | 2026-11-29 最终有条件通过；`MC-1`/`MC-2`/`Batch_001`~`Batch_004` 经 `verifier-music` 复核通过；其余宽范围未决条目仍保留待核 |
| 角色/事件等11目录 | 184份；2026-12-04 已合入 `E1-A`/`E1-B`（44份，完成`entities-core`范围）与 `E2-A`/`E2-B`/`E2-C`（110份，完成`entities-events`范围） | 2026-11-29 正式独验限范围PASS；`E1-A`/`E1-B`/`E2-A`/`E2-B`/`E2-C` 经 `verifier-meta` 复核通过；其余未决边界记录仍保留 |
| 公共文档、脚本、索引、历史分类 | 32份活跃公共文件逐一审查完成 | 待另一代理独立验收 |

184份实体当前状态为103部分核实、20交叉核实、2官方公告、4原始商店、53无法核实、2确认冲突；154份包含191条未决记录。强证据也只覆盖各台账列明事实。实体接续作者报告为 `qa/audit-2026-11-29/entities-finish-report.md`。

## 当前有效入口

- 公共索引一致性：`python -X utf8 bin/sync-public-indexes.py`。默认只读；`--write` 仅重建公共导航/字段存在清单。
- 工具回归：`python -X utf8 -m pytest qa/tests -q`。
- 专辑/创作者限范围独立验收：`qa/audit-2026-11-29/acceptance-albums-creators-report.md`。
- 音乐与实体阶段自检必须与最后一层接续清单配合；旧快照SHA失配先辨认版本，不能直接当业务回归。
- 逐路径覆盖、作者与独立验收分栏将在 `qa/audit-2026-11-29/public-repository-coverage.json` 汇总。

`bin/verify-online.py` 是任务生成器，实际联网取证由另一个执行者完成；生成的 `pending_not_executed` 任务不是验证结果。仓库不存在旧检查点提到的 `scripts/execute-verification.py`，不再将其作为恢复命令。

## 历史范围

`todo.md` 的2026年6月96批进度、`qa/final-report.md`、`qa/known_issues.json`、`.pipeline/` 及 `qa/verify-batches*/` 均为历史快照或测试产物。来源限制、统计与旧“verified”标签不能平移到当前文件。完整分类见 `qa/README.md`；现有历史业务备份保留原文，不作为活跃条目重复计数。

公共独验阶段发现两项P2，作者已修复并运行未改动的独立夹具2/2通过、完整测试36项通过；复验结论仍待独立验收者。证据：`qa/audit-2026-11-29/public-p2-repair-results.json`。

实体最终独验：184份0缺陷，21新主源端点及2海报，154份191条未决保留。详见`qa/audit-2026-11-29/acceptance-entities-final-independent-report.md`。音乐正式独验见`qa/audit-2026-11-29/acceptance-music-final-report.md`，结论为有条件通过；公共与总报告仍待独立复验。
