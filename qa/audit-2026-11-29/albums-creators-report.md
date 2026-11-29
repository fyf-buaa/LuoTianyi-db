# Albums / Creators 审查交付（2026-11-29）

## 范围与口径

逐文件读取、结构检查及正文修订共641份：albums 297、creators 344。641份均已实际写回并读回，实体首行ID不变，没有删除或合并文件，没有创建提交。**结构覆盖不等于事实全部验证**：402份建立部分外部证据，239份身份仍未确认；整条记录全部事实独立验证通过数为0。

## 实际成果

- 219份专辑建立名称、演唱阵容及版本上下文匹配，补具体VocaDB条目和登记曲目表；其中能取得商店资料的记录另列商店当前数字版曲目，避免把伴奏/特典/下载包文件数当唯一正式曲目数。
- 151份创作者有原投稿UID与作品上下文交叉资料（其中ilem另按原作单独核实）；32份仅有数据库别名与本库作品题名关联。它们均标为部分核实，不能称完整履历通过。
- 78份专辑、161份创作者身份尚未确认。专辑保留导入标题，以及明确标“旧导入资料、未核实”的年份/曲数/打包体积线索；正式类型、日期、曲目数撤下为待核实。创作者保留导入署名，撤下无证据的角色、由昵称推测风格/性格/圈内地位的描述。全部原文完整备份在 `albums-creators-original-text.json`，未将证据不足直接定性为事实错误。
- 共217份取得独立的原投稿/发行商店/数字平台资料。41份专辑的精确日期有数据库与另一独立平台一致的证据；55份曲目数有两处独立列示一致的证据。这只是相应字段通过，并非整条记录通过。

## 代表性纠正

- `creators/ilem.md`：B站UID218646改3379951，别名“伊莱姆”改“一列姆”；移除《权御天下》误署名，保留原投稿可证的《普通DISCO》《达拉崩吧》。证据是两首作品的原投稿及VocaDB Ar/34704。
- `albums/moments.md`：2022年改为可交叉证实的2020年；数据库登记2020-07-12仍与已确认年份分开，具体月日待独立核实；补8曲表。
- `albums/shan-yao.md`：原2023年改为数据库与Apple Music共同列示的2025-09-24，12曲；标题统一为《闪耀》。
- `albums/color-flow.md`、`the-stage-1.md`、`the-stage-2.md`、`xing.md`、`dance-dance-dance.md`、`sing-sing-sing.md`等原有年份/演唱阵容与具体目录不符，已按来源登记分列；只有单一资料源的日期仍保留来源限定。
- 原297份专辑的B站首页引用和344份创作者中无效首页引用均已移除。未知条目没有被伪造为“已核验”。

## 证据和待决

- `albums-creators-ledger.json`：641行逐文件记录，含原/新字段、标题、正文摘要、文件哈希、证据URL/支持事项、访问日期、身份与事实分级、剩余字段。
- `albums-creators-original-text.json`：全部641份修改前原文，便于独立复核和恢复。
- `albums-creators-*-source-search.json`：原始API检索响应；人工消歧补充保存在独立 `expanded_candidates` / `identity_query_expansion` 中，没有将原检索响应伪装为命中。
- `albums-creators-*-details.json`、`albums-creators-albums-primary-pages.json`、`albums-creators-apple-cn-pages.json`：具体数据库详情、原发行店铺/平台页面快照；Dizzylab抽取结果在 `albums-creators-albums-primary-extracted.json`。
- `albums-creators-creator-identity-analysis.json`：别名、既有作品题名交集、原投稿UID与视频标题/简介等身份交叉依据；音乐组缓存只读复用。
- `albums-creators-source-conflicts.json`：31份有日期口径、版本/轨数、异常年份、候选冲突或A/B面问题的记录，不能强行统一。
- `albums-creators-unresolved.json`：尚未完成的事实字段。包括239份身份不明、实体/数字版日期差异、伴奏与特典轨数、重复条目合并、创作者完整履历与最新活动。

独立验收尤其应关注：英文同名专辑、整张与A/B面、重制/豪华版、VocaDB艺人重复ID、注销账号仅凭UID关联的局限。151个UID交叉分类只证明当前证据链中的账号/作品对应程度，不能扩张为原作者独作或履历完全正确。

## 自检

在仓库根目录执行：

```powershell
python qa/audit-2026-11-29/albums-creators-verify.py
```

结果：passed=True，checked_files=641，errors=0，warnings=0。检查逐文件ledger精确覆盖、写回哈希、修改前哈希、实体ID不变、必需结构、重复字段/章节、残留首页伪引用、替换乱码、未核实名字的角色断言、无来源精确日期、未来发行日期误写、3021年异常日期未进入正式字段。该自检不替代另一代理的独立事实验收。
