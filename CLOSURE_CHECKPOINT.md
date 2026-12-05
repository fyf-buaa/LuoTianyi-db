# 当前审查检查点

检查截止：2026-11-29（Asia/Shanghai）。这是一份当前状态入口；旧流水线检查点原文保存在 `qa/history/pre-public-review-2026-11-29/CLOSURE_CHECKPOINT.md`。

## 当前状态

**上一轮分组审查、限范围独立验收及 PR #1 合并已完成；尚未宣称全库事实核实完成。** 下表为该轮冻结基线。合并后修订以 [接续修订入口](qa/docs-followup-2026-11-29/README.md) 的新覆盖层为准，不修改旧报告的时点、SHA或统计来适配新正文。

| 范围 | 作者覆盖 | 独立验收 |
|---|---:|---|
| 专辑/创作者 | 641份（297+344） | 已通过声明范围内的独立验收；239份身份未确认、32份单库候选、31份来源冲突仍保留 |
| 四个音乐目录 | 12,058份；8,147个实体ID | 最终有条件通过（明确事实覆盖限制），0开放确认P1/P2；101冲突实体及10079份更宽事实范围未决保留 |
| 角色/事件等11目录 | 184份；接续局部修复75份 | 正式独验限范围PASS；154份191条未决保留 |
| 公共文档、脚本、索引、历史分类 | 32份活跃公共文件逐一审查完成 | 最终独验限范围通过；固定47路径，P1/P2及P3历史字节保留问题均已关闭 |

184份实体当前状态为103部分核实、20交叉核实、2官方公告、4原始商店、53无法核实、2确认冲突；154份包含191条未决记录。强证据也只覆盖各台账列明事实。实体接续作者报告为 `qa/audit-2026-11-29/entities-finish-report.md`。

## 当前有效入口

- 公共索引一致性：`python -X utf8 bin/sync-public-indexes.py`。默认只读；`--write` 仅重建公共导航/字段存在清单。
- 工具回归：`python -X utf8 -m pytest qa/tests -q`。
- 专辑/创作者限范围独立验收：`qa/audit-2026-11-29/acceptance-albums-creators-report.md`。
- 音乐与实体阶段自检必须与最后一层接续清单配合；旧快照SHA失配先辨认版本，不能直接当业务回归。
- 上一轮逐路径覆盖、作者与独立验收分栏见 `qa/audit-2026-11-29/public-repository-coverage.json`；新克隆需按 [证据发布入口](qa/audit-2026-11-29/README.md) 从 gzip 恢复，不以私有本地原件的 SHA 校验隐私投影。

`bin/verify-online.py` 是任务生成器，实际联网取证由另一个执行者完成；生成的 `pending_not_executed` 任务不是验证结果。仓库不存在旧检查点提到的 `scripts/execute-verification.py`，不再将其作为恢复命令。

## 历史范围

`todo.md` 的2026年6月96批进度、`qa/final-report.md`、`qa/known_issues.json`、`.pipeline/` 及 `qa/verify-batches*/` 均为历史快照或测试产物。来源限制、统计与旧“verified”标签不能平移到当前文件。完整分类见 `qa/README.md`；现有历史业务备份保留原文，不作为活跃条目重复计数。

公共独验阶段发现的两项P2及一项P3已由不同代理复验关闭。正式结论和范围见 `qa/audit-2026-11-29/acceptance-public-final-report.md`；`public-p2-repair-results.json` 保留的是此前作者修复结果，不能单独替代最终独验。

上一轮实体最终独验：184份0缺陷，21新主源端点及2海报，154份191条未决保留。详见`qa/audit-2026-11-29/acceptance-entities-final-independent-report.md`。音乐正式独验见`qa/audit-2026-11-29/acceptance-music-final-report.md`，结论为有条件通过；公共最终独验只覆盖其声明范围。新一轮补核不自动继承上述签署。
