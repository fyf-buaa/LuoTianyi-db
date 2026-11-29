# 历史批次材料（2026-06）

本目录保留旧96批流水线的PowerShell脚本、批文件和验证报告，是历史归档，不是2026-11-29的活跃执行入口。

旧脚本含固定D盘路径、宽松题名/上传者相似匹配、自动复制隔离文件和静态验证日期；网络可访问、上传者匹配或无问题字符串均不足以确认歌曲身份、完整演唱阵容、最早发行日及词曲职务。`generate_report_055.ps1`直接构造历史报告，不执行独立联网核验。不要在当前正文上直接重跑这些脚本。

根目录新`batch_assignments.json`按当前`music/*.md`重新分配，其批号不对应本目录历史报告。旧清单原文保存在`qa/history/pre-public-review-2026-11-29/batch_assignments.json`，应与本目录结果配对。

历史JSON原结论保持原貌；本轮只对`Batch_047_verification.json`一处未转义引号作语法修复，原始字节与变更摘要见`qa/audit-2026-11-29/public-history-syntax-fixes.json`。历史结果不作为本轮新增事实证据。
