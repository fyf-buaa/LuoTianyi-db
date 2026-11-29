# 公共文件独立验收阶段检查点（2026-11-29）

结论：**不通过、待作者修复**。这是阶段交付，不是最终公共文件或最终总报告验收完成声明。验收者 `public_independent_acceptance` 未参与公共作者修订。

## 已实际完成

- 阅读公共作者32份活跃文件的逐项审查说明、44路径冻结清单、覆盖/未决的结构及总报告当前全文。
- 完整阅读5个bin脚本、根2个指标脚本、README/todo/CLOSURE、qa与pipeline入口、2份相关测试，以及公共审计脚本。其余索引/映射和历史材料的深层独验保留待续。
- 独立运行 `python -X utf8 -m pytest qa/tests -q`：33 passed，0 skipped，8.84s；未抄录作者测试结果作为本次结果。
- 独立运行只读同步器：退出1，4份差异为 `music_file_index.json`、`batch_assignments.json`、`qa/inventory.json`、`qa/current-all-music-index.json`。此时音乐第三冻结尚待公共局部刷新；必须在最终交付前复验为无差异。
- 读取固定44交付路径的实际字节并记录当前SHA/清单匹配情况；详见阶段coverage。JSON逐项解析；完整仓库新快照仍待最终验收。

## 两项阻断缺陷及精确复现

**P2-PUBLIC-001 — 不同拉丁作者署名会被覆盖。** `bin/correct-refs.py` 的 `fill_creator_name` 第254–257行把任何slug样拉丁名字均视为可替换项。夹具表格 `P主=creator:ilem`、团队行 `AnotherProducer - retained conflicting credit`，实际把 `AnotherProducer` 改成 `ilem`。这删除了原有冲突线索。最小修法：仅替换与当前slug或明确历史别名精确相同的名字/显式空占位；不同作者保留并可提示异常。须补回归。

**P2-PUBLIC-002 — 冒号待核前缀会丢失。** `_normalize_singer_tokens` 第297–299行先去除任意冒号前缀后映射。输入 `待核:yan-he`，实际得到 `member:yan-he`。最小修法：只对裸已知名字/slug及明确允许的 `core:`/`member:` 前缀作规范化，其他前缀保留。须补回归。

只读、可重跑的独立夹具：`acceptance-public-regression-probes.py`。阶段实际输出及被审代码SHA在 `acceptance-public-stage1-check-results.json`；两条均失败，已通知root派公共作者最小修复。

## 待续范围与最终验收边界

作者修复后只需复验这两项与对应回归、更新后的冻结/索引和剩余审查；已完成的33项测试与完整代码阅读无需无故重复。还需核对索引/映射全量语义、2份历史JSON的最小语法变更、LICENSE/1103份业务历史备份保留、全仓互斥分类快照，以及音乐/实体正式独立结论在总报告中的精确引用。

总报告目前仍声明77份二次冻结与音乐第三冻结/交叉独验待定，这是阶段稿；不得在上游正式结论前改写为通过。旧扫描器对来源限定的旗标需由业务独验语义裁决，本公共验收不把其结果伪称0。

本验收只检查公共工具、导航/统计、分类、证据汇总与声明边界，不重新执行音乐、实体或专辑业务全文事实外验，不改业务正文或授权，无commit。后续新增验收QA文件会增加当前QA路径数，统计必须注明固定快照与排除自指规则。
