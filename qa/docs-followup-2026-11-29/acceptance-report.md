# 合并后文档接续：非作者独立验收

结论：**通过，限本轮声明的产品事实与公共文档范围**。验收者为 `docs_independent_acceptance`，未参与6份角色正文、公共文档及作者证据的修订；只写本轮 `acceptance-*` 文件。签署时间：2026-11-29T23:34:56.335729+08:00。

## 固定范围与真实读回

基线为已合并提交 `f9a5a1859f71c9d8de07efb451ede1b6824489a2`；本轮 `manifest.json` SHA-256 为 `b27e53b2936a9c9305e91c16e25d77cda591ec564f888f89c28f84541f86543b`。独立完整读取26个作者路径的原始字节并复算SHA、尺寸和原基线SHA：6份角色正文、7份公共文档/基线记录、13份作者来源与报告。六份正文逐一全文语义审阅，稳定ID、标题、原来源行、CRLF、两列表格、修改前与最终全文快照均核对。签署前再次复核26路径与清单SHA，未漂移。

`git` 实际变更及未跟踪路径与固定范围精确核对；清单自身及独立 `acceptance-*` 排除自指。白名单外变更为0，旧 `qa/audit-2026-11-29/`、历史归档、工具、测试、索引和LICENSE无改动。新文件与原文件的换行约定分开处理，没有全局换行规范化。

## 独立新取官方来源与事实裁决

验收者另行请求两个有效精确官方端点并保存响应、时间和SHA，并非把作者缓存当作独立新取。独立商店原文为 `acceptance-source-prep-1.html`，元数据见 `acceptance-source-preparation.json`；Yamaha产品页为 `acceptance-source-vocaloid-v5.html`，元数据见 `acceptance-source-vocaloid-v5.json`。

| 正文 | 独立裁决 |
|---|---|
| 洛天依 | Yamaha具体产品页明确中文女声V5、LTYV5CN、Meng/Normal、Ning/Power、Wan/Nature、山新/TID署名，以及非VOCALOID AI和VOCALOID6轨道说明；正文保留首次正式发售日冲突。 |
| 苍穹 | MEDIUM5 Cangqiong列在Standard产品组；未借目录确认历史日期、人物设定或声源。 |
| 赤羽 | MEDIUM5 Chiyu列在Standard产品组；没有据此确认AI版发售。 |
| 海伊 | AI与Standard为不同产品并有购买入口；当前记录不再只停留预售，未倒推首次发售或实际交付日。 |
| 诗岸 | Standard与Shian Clay分列，Clay属于Synthesizer V 2 AI；2026-11-07日期和试听节点仍待原公告。 |
| 星尘 | Infinity为Synthesizer V AI，另列的Minus为Standard；两个产品的代际/版本未混合。 |

海外目录有具体产品分组、购买入口、北京福托公司版权及官方社交链接；Yamaha页有具体产品规格和Yamaha运营说明。这里只接受这些实际可见断言，不把HTTP200或公司标识扩大为全字段确认。独立微博请求只得到visitor验证壳，apex两种域名返回402，B站账号API为code -799；这4次无效请求均保留失败记录，不用于发布日期结论，也未使用检索摘要代替原公告。

## 公共入口与本地验证

已逐份审阅README、todo、CLOSURE、QA导航、本轮入口、CONTRIBUTING及基线记录。旧“待独验”由明确的旧轮最终验收层解释，旧报告原字节保留；没有把旧冻结统计作为新正文的全库认证。贡献指南的dry-run及pending任务限定与现有脚本实现一致，来源、日期/版本、历史与复核要求可执行。全部本地Markdown链接通过（含本次验收输出），作者证据JSON、来源原字节和事实映射与实际内容一致。

实际运行只读索引同步器：退出0、`differences=[]`；运行 `git -c core.whitespace=cr-at-eol diff --check`：退出0。未因纯文档修订重跑旧36测试，也没有将旧测试结果冒充本轮外部事实核实。

## 保留限制与交付

当前已确认缺陷为0。本结论仅覆盖本轮26个冻结作者路径及所列产品事实，不表示6份角色全字段或全库事实核实完成。V5首次发售日、MEDIUM5历史日期、人物设定与声源等仍按正文限定；旧154份/191条未决不作机械扣减。本轮未commit、push或创建新PR。

机器结果见 [acceptance-results.json](acceptance-results.json)，可复查脚本为 [acceptance-check.py](acceptance-check.py)。
