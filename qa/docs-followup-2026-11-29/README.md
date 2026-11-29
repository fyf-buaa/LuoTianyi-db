# 合并后文档接续修订

日期：2026-11-29（Asia/Shanghai）。本轮从已合并的 [PR #1](https://github.com/fyf-buaa/LuoTianyi-db/pull/1) 接续，母仓库基线为 `f9a5a1859f71c9d8de07efb451ede1b6824489a2`，本地分支为 `codex/docs-followup-2026-11-29`。合并读回见 [基线记录](baseline.json)。本目录单独记录新修订，上一轮冻结输入、历史报告与签署不回写。

## 实际正文补核

| 正文 | 新增或修正的一手支持 | 仍未关闭的范围 |
|---|---|---|
| [洛天依](../../core/luo-tian-yi.md) | Yamaha VOCALOID 官方商店的 V5 中文女声、LTYV5CN、Meng/Ning/Wan 三种声色、非 VOCALOID AI 及产品页署名 | V5 首次正式发售日期冲突；未将现行列售当成历史首发公告 |
| [苍穹](../../members/cang-qiong.md) | 平行四界官方目录的 MEDIUM5 Cangqiong Standard 产品名称和类型 | 历史发布日期、角色设定和声源仍未由该目录证实 |
| [赤羽](../../members/chi-yu.md) | 平行四界官方目录的 MEDIUM5 Chiyu Standard 产品名称和类型 | 历史发布日期、设定、声源及未获证的 AI 版发售 |
| [海伊](../../members/hai-yi.md) | 官方目录中 AI 与 Standard 分列且有购买入口，当前状态不再仅记为 AI 预售 | 首次正式发售/交付日期、预售日期及角色/声源资料 |
| [诗岸](../../members/shi-an.md) | Shian Standard 与 Shian Clay 分列；Clay 的 Synthesizer V 2 AI 产品存在和类型 | 2026-11-07 日期、试听曲节点、声源等仍待原公告 |
| [星尘](../../members/xing-chen.md) | Stardust Infinity 为 Synthesizer V AI，另列的 Stardust Minus 为 Standard，二者不混作同一产品 | 历史发售日期、声源和 VOCALOID 开发合作细节 |

以上是六份正文中选定产品字段的主源补核。它不把角色完整资料升级为全字段通过，也不将上一轮154份/191条实体未决机械减去六份。所有稳定实体 ID 保留，旧来源及历史口径继续可追溯。

## 公共文档完善

- 首页、`todo.md`、`CLOSURE_CHECKPOINT.md` 与 QA 导航改为指向上一轮已签署的公共最终验收，明确旧报告“待独验”属于签署前状态；旧审计报告自身保持原字节。
- 新增 [贡献指南](../../CONTRIBUTING.md)，补充日期/版本、具体来源、重复副本、历史证据、工具使用和独立复核约定。`verify-online.py` 仍明确仅生成 pending 任务，不联网。
- 没有改变业务总量、索引生成器、工具代码、测试或许可；索引是否需同步由本轮只读检查结果判定。

## 证据与验收

- [作者事实映射与改动说明](character-report.md)、[逐文件改动](character-change-log.json)、[新取来源元数据](character-sources.json)。原始响应与本目录同存；失败的微博访问只作取证失败记录，不支持发布日期结论。
- [本轮作者冻结清单](manifest.json)列出本轮作者路径、原基线与当前 SHA；独立验收输出使用单独的 `acceptance-*` 文件名，不纳入自指冻结。
- [非作者独立验收报告](acceptance-report.md)与[机器结果](acceptance-results.json)给出实际覆盖、主源核对、路径白名单、本地链接及工具边界检查。作者自检不替代该层结论。

旧轮验收仍见 [审计与发布入口](../audit-2026-11-29/README.md)。旧 SHA 只适用于旧冻结内容，新正文使用本轮覆盖层。当前修改尚未提交或推送，也没有创建新 PR；本轮记录不代表已经发布到母仓库。
