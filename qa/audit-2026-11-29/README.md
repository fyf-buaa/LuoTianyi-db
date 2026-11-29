# 本轮审查与发布入口

截止：2026-11-29（Asia/Shanghai）。[总审查报告](final-audit-report.md)是冻结的作者输入；其中保留的“待独验”文字由[公共最终独立验收](acceptance-public-final-report.md)覆盖。正式验收及事实未决均保留原口径，不表示全库事实核实完成。

## 公开证据与本地冻结的区别

[发布映射](publication/manifest.json)逐项记录原报告引用的仓库相对路径、本地冻结 SHA/尺寸、公开恢复 SHA/尺寸、gzip 路径与压缩 SHA。本地原件和已有验收冻结均未修改。以下发布处理须由单独的发布验收确认，不扩大原业务事实验收范围：

| 原报告引用 | 发布方式 | 可恢复的内容 |
|---|---|---|
| `albums-creators-albums-primary-pages.json` | [无损 gzip](publication/albums-creators-albums-primary-pages.json.gz) | 与本地冻结完全相同的原字节，67,533,554 字节 |
| `public-repository-coverage.json` | [无损 gzip](publication/public-repository-coverage.json.gz) | 与本地冻结完全相同的原字节，59,050,134 字节 |
| `music-ledger.json` | [隐私投影 gzip](publication/music-ledger.public.json.gz) | 仅删除 12,058 个 `entries/*/absolute_path` 本机位置字段；保留原有仓库相对 `path` 和全部审查内容 |
| `public-tool-check-results.json` | [隐私投影 gzip](publication/public-tool-check-results.public.json.gz) | 仅把 `checks/4/output` 中一个本机临时输出目录替换为 `<LOCAL_TEMP_OUTPUT>` |
| `public-tool-check-initial-host-encoding-result.json` | 不公开、不恢复 | 非必要的初次主机编码误报日志，含 373 条本机路径错误字符串；本地原件保留，历史 SHA 引用保留为来源记录 |

**隐私投影是公开语义副本，不能重建含本机路径的私有冻结 raw 字节。** 旧报告、旧覆盖清单和验收中的原 SHA 仍描述本地当时快照；对于上表两项隐私投影，公开文件校验必须使用映射中的 `restored_sha256`，不能把公开 SHA 不同误称为业务事实变更。被排除的初次编码日志不是事实主源，其他正式测试结果与阶段失败/关闭记录仍公开。

## 验证与恢复报告原路径

在仓库根目录执行（Python 3.10+，只用标准库）：

```powershell
python -X utf8 qa/audit-2026-11-29/publication/restore-large-evidence.py --verify-only
python -X utf8 qa/audit-2026-11-29/publication/restore-large-evidence.py
```

恢复器先校验全部压缩文件及解压后的公开字节，再按 `restore_path` 写回报告引用位置；相同文件跳过，已有不同内容则拒绝覆写，且在全部预检通过前不写入目标。带私有本地冻结的原工作区会因隐私投影不同而拒覆写，应在新克隆或用 `--output-root <临时目录>` 验收/使用公开版本。上述本地原路径由精确 `.gitignore` 忽略，避免重复公开原件。重新运行旧审计脚本前必须恢复这些输入，并按本映射解释隐私投影的 SHA 差异。

为重现其他文本文件的 raw SHA，获取 Git 内容时应禁用自动换行转换，例如 `git -c core.autocrlf=false clone <仓库URL>`。发布没有规范化已验收文本的原始换行。

- [音乐最终独立验收](acceptance-music-final-report.md)
- [实体最终独立验收](acceptance-entities-final-independent-report.md)
- [专辑/创作者独立验收](acceptance-albums-creators-report.md)

机器结构通过、HTTP 成功或字段存在均不等于事实确认。压缩与隐私处理不新增外部核实。
