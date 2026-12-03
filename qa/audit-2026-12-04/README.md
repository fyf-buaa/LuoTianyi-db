# 2026-12-04 联网核实与索引同步总览

本目录记录 `2026-12-04` 阶段在 `2026-11-29` 公开验收基线之上开展的分批联网核实、独立复核与 `master` 合入进度。

## 原则与范围

- 仅在获取可复验的非首页 HTTP 200 一手/权威来源后更新业务词条，并保留历史 `原导入线索`、平台日期口径区分与 `待核:` 边界。
- 每个合入批次均须先通过独立只读核验员（`verifier-meta` / `verifier-music`）检查，再由 `integrator` 合入 `master` 并运行：
  - `python -X utf8 bin/sync-public-indexes.py --write` & `python -X utf8 bin/sync-public-indexes.py`（`"differences": []`，退出码 `0`）
  - `python -X utf8 -m pytest qa/tests -q`（36/36 通过）
  - `python -X utf8 check_bare_urls.py`
- 仍未逐项核实的长尾条目与开放冲突继续诚实保留为未决状态，不因单批完成而宣称全库事实核实完毕。

## 已合入批次

| 批次 | 工作者 | 业务文件数 | 更新/核实 | 保留未决 | 来源日志数 | 来源提交 SHA | Master 合入 SHA | 说明 |
|---|---|---:|---:|---:|---:|---|---|---|
| `C1` | `creators-worker` | 33 | 33 | 0 | 124 | `773825465e6a21e886bc00527d7b4deeeb4aa1a6` | `eb523b480980bd59a826907405f846eb7092becd` | 33 份 `creators/*.md` 双源交叉核实（21 自传稿、10 合作 STAFF 署名、2 已注销账号） |

详见 [`progress-ledger.json`](progress-ledger.json)。
