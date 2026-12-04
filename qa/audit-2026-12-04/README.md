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
| `MC-1` | `music-conflicts` | 80（50 实体） | 50 实体 / 80 文件 | 0 | 104 | `8bf224ae4421d1a0f08a89fe0ad2f9df12115118` | `2df568687adb55a8f5058822bd2356dec3e9e46c` | 50 项 Set-M0 实体（13 降级 + 37 歌手冲突）跨 4 个音乐目录同步更新 |
| `E1-A` | `entities-core` | 23 | 16 | 7（边界保留） | 31 | `46ada5302a8e14f25e2f03d658818089b757627f` | `63ad2fb9c1bb2997f722ed8fa8ff92ca22e0a4a1` | 1 `core` + 7 `members` + 15 `media`；7 份保留未核身份/登录墙/JS 壳边界 |
| `A1` | `albums-worker` | 30 | 30 | 0（边界保留） | 47 | `161fc4a5245fdeb3b9dd3736700880550e5b556c` | `b769e7c32894162ae4289cdb97149328f097bb5d` | 30 份 `albums/*.md` 来源/版本冲突核实（含 VocaDB/B 站/Apple Music 等） |
| `Batch_001` | `music-batch-1` | 96（50 实体） | 13 实体 | 37 实体 | 108 | `0fc0027a3d6a428c72f9773e8268bdc0f2126606` | `09f1bff7ca021aa5eeac6648f45946760df55ba3` | 50 项非 M0 实体 / 96 份同步副本（2 双源、5 刷新、5 B站单源、1 VocaDB 单源、37 未决保留） |
| `E2-A` | `entities-events` | 35（更新 28） | 28 | 7（边界保留） | 43 | `060ba4a852f8878475a42e62e0f0fa3bc968de97` | `f13cdc901f091ffff284483cba80cb0026c426db` | 17 `events` + 18 `performances`（含 2026 华硕天选/OPPO 等一手源，7 份边界保留） |
| `Batch_002` | `music-batch-2` | 87（48 实体） | 21 实体 | 27 实体 | 44 | `d2767ca10190242b853956cd009adf6cc7337bfe` | `0e4c75c0cd7b948f8e622547e59fb56e19ff7a4e` | 48 项非 M0 实体（跳过 2 项 M0；15 新核实、6 已升级保留、27 未决保留，跨 87 份副本） |
| `C2` | `creators-worker` | 40（修改 39） | 35（含 1 复核） | 5（边界保留） | 116 | `645fdd48d5dbbfe34b3f5d0efd04b965694a9654` | `eaaf577733b8b37e551b63380ae9210f6ed03715` | 40 份 `creators/*.md`（23 双源、7 B 站账号+投稿、3 VocaDB+名片、1 单源 STAFF、1 C1 已核、5 边界未决） |
| `E1-B` | `entities-core` | 21 | 21（边界核验） | 0（边界保留） | 12 | `71d7a64be23c5d5a4cb9d165ebe92f4b93a87669` | `11e17c92facff197606678f2a856e08403285921` | 10 `lore` + 10 `relationships` + 1 `fandom`；保留 2012 设定集原书与官方/二创边界 |
| `MC-2` | `music-conflicts` | 96（64 实体） | 64 实体 / 96 文件 | 0 | 135 | `5eb259f79b44239097b8804e56f2204824c444c4` | `bc244d64e63147ddacfc350baf5e4136319a42fe` | 64 项 Set-M0 歌手冲突实体（完成全部 114 项 Set-M0）跨 4 个音乐目录同步更新 |
| `C3` | `creators-worker` | 40 | 32 | 8（边界保留） | 102 | `5b4bc3fd2d1b2e3d4a7829257992df3e7d4d2995` | `abc78f942f0ffacf7875881db771f5f8a14a0177` | 40 份 `creators/*.md`（15 双源、11 B 站账号+投稿、3 STAFF、2 名片、1 已注销双源、8 边界未决） |
| `Batch_003` | `music-batch-1` | 102（50 实体） | 23 实体 | 27 实体 | 90 | `e5615ed1d7ecc7f20c9c9e791c1a4798ef2c535a` | `e0779ff226830057f90a16b4c72ab2b871feaea5` | 50 项非 M0 实体 / 102 份同步副本（4 双源、12 刷新、7 B 站单源、27 未决保留） |
| `Batch_004` | `music-batch-2` | 93（48 实体） | 18 实体 | 30 实体 | 35 | `5f0b9996fb4c3755cefde03567c58bb90f3d7e44` | `fdaa10c070f0f738c9dccc41b0103b4d7bddd6fb` | 48 项非 M0 实体（跳过 2 项 M0；13 新核实、5 已升级保留、30 未决保留，跨 93 份副本） |
| `E2-B` | `entities-events` | 47（更新 23） | 23 | 24（边界保留） | 33 | `62a453ab56cc897c7a3c67c1a9f7c3369c4f06b1` | `2a9f1b29eba10a15e8eb215301e724cd48b41ea1` | 25 `timeline` + 22 `merchandise`（Good Smile/Hpoi/B站/央媒等一手源，24 份边界保留） |
| `A2` | `albums-worker` | 39（修改 37） | 10 | 29（边界保留） | 21 | `8e2227816dd61a569eb910c19f11f2b6a46b7c86` | `b307082d10bfdaaee8423bb32fcd624081db6a1b` | 39 份未确认 `albums/*.md`（升级 10 份经 VocaDB/Bangumi/B站/萌百核实，保留 29 份未确认边界） |
| `E2-C` | `entities-events` | 28（更新 5） | 5 | 23（边界保留） | 16 | `c65ee262a18af496cdda8990f8a8b1c900316b9a` | `71566ca81938eb0d6214b45c49d6b82493233fa8` | 28 份 `fanworks/*.md`（完成 `entities-events` 范围；5 份 VocaDB 专辑升级，23 份保留本地盘/已核边界） |
| `C4` | `creators-worker` | 40 | 34 | 6（边界保留） | 103 | `959f72f98568ac7dc066331c7e3225c4b651a882` | `d7204e881a1967752a42044d95d6e7719f2d54d9` | 40 份 `creators/*.md`（15 双源、12 B 站账号+投稿、4 名片、2 STAFF、1 已注销双源、6 边界未决） |
| `Batch_006` | `music-batch-2` | 102（48 实体） | 24 实体 | 24 实体 | 39 | `f271cefe7b7a9c9b6ef895962d9770989292c4e1` | `945e1d551c6d37fe058b1a4d0731ba294c8e2e62` | 48 项非 M0 实体（跳过 2 项 M0；16 新核实、8 已升级保留、24 未决保留，跨 102 份副本） |
| `Batch_005` | `music-batch-1` | 106（48 实体） | 27 实体 | 21 实体 | 89 | `816e41ea2ed1f988c05fd4946ce12c932268834d` | `62f22c96ff7706267430ebdb3ad3019a6e15e0b4` | 48 项非 M0 实体（跳过 2 项 M0；6 双源、17 刷新、4 B 站单源、21 未决保留，跨 106 份副本） |
| `C5` | `creators-worker` | 41 | 30 | 11（边界保留） | 106 | `581d6eae9aaf6365e72492e113ac60172ab9db5e` | `0d3be7c64347888db7f4a502db974f04259da5da` | 41 份 `creators/*.md`（完成全部 194 项创作者未确认待办；20 双源、6 B 站账号+投稿、4 名片、11 边界未决） |
| `A3` | `albums-worker-2` | 39 | 19 | 20（边界保留） | 29 | `28dbc31b83c9c160acc0b9f29340c121627d7945` | `1197515906596940000d73c6e6e072b3defc78b3` | 39 份未确认 `albums/*.md`（完成全部 108 项专辑开放待办；19 份升级、20 份保留未确认边界） |
| `Batch_007` | `music-r2-1` | 100（50 实体） | 33 实体 | 17 实体 | 54 | `c3fc8fc0b905ddee4a640048e0cbd0ed0f926a16` | `3e068b8f1a5982e1f61557974ec02db9e5d8dfc7` | 50 项非 M0 实体 / 100 份同步副本（5 双源、15 刷新、13 B 站单源、17 未决保留） |
| `Batch_010` | `music-r2-4` | 116（47 实体） | 27 实体 | 20 实体 | 119 | `0d83351c5f43b8379ed780e6e0b2aba0ba18b312` | `68886973595e8756f8a9a44df2e8029331043d1a` | 47 项非 M0 实体（跳过 3 项 M0；22 双源、3 B 站单源、2 VocaDB 单源、20 未决保留，跨 116 份副本） |
| `Batch_009` | `music-r2-3` | 114（50 实体） | 27 实体 | 23 实体 | 42 | `4a309ee684345a81804d026c7293b77784ed6bd7` | `8d4128133777fced3bd2b8085d257e9059110d7c` | 50 项非 M0 实体 / 114 份同步副本（6 双源、10 刷新、11 B 站单源、23 未决保留） |
| `Batch_008` | `music-r2-2` | 118（50 实体） | 30 实体 | 20 实体 | 51 | `885b9e57339663fcf1002729f2f21153747167f1` | `6515b3d4ff266d305fbfe1ed2c7f1c64fa84973a` | 50 项非 M0 实体 / 118 份同步副本（8 双源、13 刷新、8 B 站单源、1 VocaDB 单源、20 未决保留） |
| `Batch_013` | `music-r2-3` | 76（48 实体） | 27 实体 | 21 实体 | 42 | `ddaca9d836566a2f2e076c79f7d4a98478c21d9a` | `32f1ba0a62eafa23dee88cd5c121812df072d352` | 48 项非 M0 实体（跳过 2 项 M0；9 双源、6 刷新、11 B 站单源、1 VocaDB 单源、21 未决保留，跨 76 份副本） |
| `Batch_011` | `music-r2-1` | 110（47 实体） | 26 实体 | 21 实体 | 44 | `1a3d12197a15449c32d6a81e020e0969a4550d10` | `eb448766a002da4e1c413c039d0b5a4b16f75477` | 47 项非 M0 实体（跳过 3 项 M0；7 双源、11 刷新、7 B 站单源、1 VocaDB 单源、21 未决保留，跨 110 份副本） |
| `Batch_012` | `music-r2-4` | 86（48 实体） | 28 实体 | 20 实体 | 113 | `f8b5b368fce162bb93d51aa88fcfff3f7c704490` | `5cfbbaea7465a238171ceee90e926eb2aa411b6c` | 48 项非 M0 实体（跳过 2 项 M0；22 双源、6 B 站单源、20 未决保留，跨 86 份副本） |
| `Batch_014` | `music-r2-2` | 90（50 实体） | 20 实体 | 30 实体 | 34 | `ccd46540ef57e2e31df6c28cf2a487289da04164` | `df2ca1c6e36d205bbb2528d1c78b052940d7c962` | 50 项非 M0 实体 / 90 份同步副本（4 双源、10 刷新、6 B 站单源、30 未决保留） |

详见 [`progress-ledger.json`](progress-ledger.json)。
