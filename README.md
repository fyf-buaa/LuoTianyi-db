# 洛天依知识库 / Luo Tianyi Knowledge Base

> 华风夏韵，洛水天依

本项目是围绕中文虚拟歌手洛天依及相关虚拟歌手生态整理的 Markdown 知识库，可作为 RAG 检索资料。内容包括角色、作品、专辑、创作者、演出、活动、周边及同人文化。条目中仍有明确标记的未核实资料；收录、格式合规和外部事实确认是不同状态。

## 当前规模与目录

以下是 2026-11-29 的本地路径统计，不是作品数量、发行范围或事实核实率。四个音乐目录保留原有副本，不能直接相加后称为独立歌曲数。

| 目录 | Markdown 文件数 | 用途 |
|---|---:|---|
| `music/` | 4,326 | 原主音乐目录及新增投稿记录 |
| `music_non_luotianyi/` | 3,378 | 原非洛天依分类；逐条分类仍以证据与待核说明为准 |
| `music_review/` | 3,461 | 复核目录；另有15份历史JSON结果 |
| `suspicious_music/` | 893 | 历史隔离资料；不表示作品被证伪 |
| `albums/` | 297 | 相关虚拟歌手生态专辑/EP，非全部为洛天依个人专辑 |
| `creators/` | 344 | 创作者及投稿账号资料 |
| `core/`、`members/` | 1、15 | 核心角色与相关歌手 |
| `timeline/`、`events/`、`performances/` | 33、17、26 | 年表、事件与演出 |
| `relationships/`、`lore/`、`fandom/` | 10、10、1 | 关系、设定与粉丝文化 |
| `fanworks/`、`media/`、`merchandise/` | 30、19、22 | 同人资料、平台账号与商品 |

业务正文共 **12,883 份**。音乐四目录共 **12,058 份、8,147 个不同实体ID**，包含 **3,911 份重复副本**；不同ID也不必然代表不同曲作/版本。当前机器清单见 [`qa/current-index-metadata.json`](qa/current-index-metadata.json)，逐路径音乐索引见 [`qa/current-all-music-index.json`](qa/current-all-music-index.json)。

## 数据格式与索引

每条业务记录使用稳定实体ID，例如：

```markdown
# music:example
## 示例作品

### 基本信息
| 字段 | 值 |
|------|----|
| 曲名 | 示例作品 |
| 演唱 | 待核实 |

### 歌曲背景
保留来源、版本和未核实范围。

### 来源
- [来源类别：具体页面](https://example.com/work)
```

其他类别通常使用“### 描述”；事实字段可能留空或明确标注待核，不以补满字段冒充核实。原文中的“VocaDB登记”“投稿日期”“平台上架”分别保留各自口径。

- `music_file_index.json` 与 `batch_assignments.json`：仅当前 `music/*.md` 的路径任务索引。批次为每50份一批，任务分配不代表完成在线验证；旧批号与报告须配合历史清单使用。
- `creator-name-map.json`、`creator-slug-map.json`、`member-name-map.json`：从当前文档读取的名称/稳定ID导航，不独立证明真实身份或歌曲署名。
- `music-id-migration.json`、`creator-id-migration.json`：历史ID兼容映射；不为新增记录编造旧ID。
- `creator-bio-batch.json`：保留的历史简介待处理队列，`old_bio` 不作为当前简介。

## 审查状态与证据边界

2026-11-29 审查已有逐文件作者覆盖记录，但大量事实仍待核实。公开状态从 [`todo.md`](todo.md) 与 [`CLOSURE_CHECKPOINT.md`](CLOSURE_CHECKPOINT.md) 进入；分组证据见 [`qa/audit-2026-11-29/`](qa/audit-2026-11-29/)，2026-12-04~05 阶段 **102 批**接续联网核实与独立复核台账见 [`qa/audit-2026-12-04/README.md`](qa/audit-2026-12-04/README.md)。

上一轮冻结快照中，专辑/创作者641份已完成限范围独立验收；其中239份身份未获外部确认、32份为单库候选、31份存在日期/轨数/版本冲突，不能称为641份事实全部验证通过。音乐12058份最终独验为有条件通过（明确事实覆盖限制），开放确认P1/P2为0，仍保留101个演唱冲突实体和10079份完整身份/版本/全阵容等未决；实体184份已限范围PASS，154份191条未决保留。详见[音乐最终验收](qa/audit-2026-11-29/acceptance-music-final-report.md)、[实体最终验收](qa/audit-2026-11-29/acceptance-entities-final-independent-report.md)与[公共最终验收](qa/audit-2026-11-29/acceptance-public-final-report.md)。公共工具和总报告已获声明范围内的独立验收；旧作者报告中的“待独验”是签署前状态，由最终验收层覆盖。阶段脚本、自检0错误或API可访问均不等于事实核验完成。

上一轮修订已通过 [PR #1](https://github.com/fyf-buaa/LuoTianyi-db/pull/1) 合入母仓库。合并后的角色资料补核和贡献说明见[接续修订入口](qa/docs-followup-2026-11-29/README.md)。该轮单独记录实际修改与验收范围；上面的冻结统计不自动成为新改动的验收结论。

引用首页、搜索页、数据库登记或视频可访问，不自动支持条目全部断言。视频投稿时间不自动等于歌曲最早发行日，上传者不自动等于词曲作者，主源显示的部分歌手不自动代表完整阵容。关键事实请追溯具体原始来源及条目内的核验边界。

## 本地工具与复现

```powershell
python -X utf8 -m pytest qa/tests -q
python -X utf8 bin/sync-public-indexes.py
python -X utf8 check_bare_urls.py
.\count_sources.ps1
```

`sync-public-indexes.py` 默认只检查差异；业务文件冻结后用 `--write` 同步公共索引。`inventory.py` 只统计本地字段和来源链接，`clean.py`、`correct-refs.py` 提供局部格式/已知ID修正，应先在目标副本上用 `--dry-run` 审阅。`verify-online.py` **只生成待执行的核验任务，不发起网络请求、不产出已验证结论**；输出须使用新目录，避免覆盖历史结果。

历史归档及工具适用范围见 [`qa/README.md`](qa/README.md)；`.pipeline/`、旧抽样报告和旧批处理脚本不构成当前全量验收。

## 贡献与许可

欢迎通过 Issue 报告具体错误或通过 Pull Request 提交带精确来源的局部修正。具体来源、日期/版本、保留历史与本地检查约定见[贡献指南](CONTRIBUTING.md)。请保留实体ID、原始线索、证据边界与历史报告，不把来源冲突强制合并。

仓库现有许可为 MIT License，原文见 [`LICENSE`](LICENSE)。本轮未更改授权文本或版权署名。
