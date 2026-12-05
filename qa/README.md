# QA文件与历史材料目录

审查截止：2026-11-29（Asia/Shanghai）。本目录同时保存当前审查证据和旧流程快照；两者不能混作当前全量验收。

## 当前使用

合并后的补核见 [接续修订入口](docs-followup-2026-11-29/README.md)。`audit-2026-11-29/` 保留上一轮冻结输入及独验层，新增业务修订使用接续清单，不回写旧报告。

| 路径 | 适用范围 |
|---|---|
| `tests/` | 本地脚本行为回归；合成/临时夹具，不验证业务事实 |
| `inventory.json`、`summary.json` | 当前 `music/*.md` 的本地字段存在和来源结构；不认证字段正确性 |
| `current-all-music-index.json` | 四音乐目录逐路径、稳定ID及当前字节SHA，保留跨目录副本 |
| `current-index-metadata.json` | 当前目录数量、生成器、索引范围 |
| `audit-2026-11-29/*-ledger.json` | 对应分组的作者逐文件审查记录；先看该组最终报告/接续覆盖层 |
| `audit-2026-11-29/acceptance-*` | 相应独立验收的声明范围；新旧阶段按报告日期与覆盖层区分 |
| `audit-2026-11-29/public-*` | 公共文件审查、全仓分类覆盖与公共工具检查 |

缓存中的HTTP200、空页或可访问视频不是事实成立的证明；ZIP/GZ原始响应、截图与原文快照按各组来源清单定位，不纳入业务条目数。

## 保留的历史快照

- `final-report.md`：2026-06-07流水线报告；旧4764规模和隔离数只描述当时状态。
- `known_issues.json`：2026-06-07断点与抽样问题，不能当当前未决队列。
- `critical-files.txt`：旧质量评分名单，非当前全量事实风险清单。
- `verify-batches/`：旧146批任务及阶段结果；其中状态不表示当前对应正文已获核实。
- `verify-batches-test/`、`verify-batches-test-full/`、`verify-batches-test2/`：任务生成器测试产物，非已执行网络验证。
- `backups/`981份、`backups_singerfix/`122份：共1103份历史Markdown备份，保留原文，不按活跃业务文件审查或重写。
- `history/pre-public-review-2026-11-29/`：本轮替换公共入口/索引前的原字节；`syntax-originals/`另存两份JSON语法损坏的原件。此备份中的损坏JSON是原始证据，非当前可解析交付文件。

根目录 `creator-bio-batch.json`、`verification_report_50files.json`、`prompt.txt`、`verify_batch091.ps1` 也是历史材料；`prompt.txt` 是旧项目说明，既不是当前调度指令，也不是AGENTS规则。根文件 `0`（UTF-16输出片段）及空文件 `null` 为遗留输出，保留但不作业务数据读取。

`.pipeline/` 下所有旧批处理、批清单、审计结果均为2026年6月历史材料，见 `.pipeline/README.md`。2026年11月新生成的根 `batch_assignments.json` 与旧批号无一一对应关系；旧脚本有固定D盘路径、模糊匹配和过度确认风险，不能对当前业务资料直接重跑。

## 复现边界

`bin/sync-public-indexes.py` 默认检查公共清单是否与当前文件相同；加 `--write` 更新导航索引，不改业务正文。`bin/inventory.py` 可通过 `--music-dir`、`--output-dir` 对其他目标输出本地指标；所有“present/has”均只表示已记录，不表示核实。

任何修复后先检查对应作者的当前SHA覆盖层，再由不同代理独立验收。不要修改旧报告的统计来使其看似适配当前资料；需要新结果时另写明确范围的新报告。
