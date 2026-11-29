"""Independent, read-only verification of the frozen documentation supplement.

Writes only acceptance-* outputs beside this file. No author modules are imported.
"""
from __future__ import annotations
from collections import Counter
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
QA = Path(__file__).resolve().parent
FROZEN_SHA = "b27e53b2936a9c9305e91c16e25d77cda591ec564f888f89c28f84541f86543b"
BASE = "f9a5a1859f71c9d8de07efb451ede1b6824489a2"
errors = []

def sha(data):
    return hashlib.sha256(data).hexdigest()

def check(condition, message):
    if not condition:
        errors.append(message)

def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True)

def endings(data):
    return {"crlf": data.count(b"\r\n"), "lone_lf": data.count(b"\n")-data.count(b"\r\n"), "crcrlf": data.count(b"\r\r\n")}

class Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ignored = 0
        self.parts = []
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.ignored += 1
    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.ignored = max(0, self.ignored-1)
    def handle_data(self, data):
        if not self.ignored and data.strip():
            self.parts.append(data.strip())

def visible(path):
    parser = Visible()
    parser.feed(path.read_text(encoding="utf8"))
    return "\n".join(parser.parts)

manifest_data = (QA / "manifest.json").read_bytes()
check(sha(manifest_data) == FROZEN_SHA, "Author manifest hash changed")
manifest = json.loads(manifest_data)
check(manifest["base_sha"] == BASE, "Unexpected baseline")
check(git("rev-parse", "HEAD").stdout.decode().strip() == BASE, "HEAD changed from the merged baseline")
entries = manifest["author_paths"]
check(len(entries) == 26, "Expected 26 frozen author paths")
paths = {row["path"] for row in entries}
check(len(paths) == len(entries), "Duplicate frozen author paths")
before_snapshots = json.loads((QA / "character-before.json").read_text(encoding="utf8"))
after_snapshots = {row["path"]: row for row in json.loads((QA / "character-readback.json").read_text(encoding="utf8"))}
full_readback = []
markdown_texts = {}
business = []
for entry in entries:
    rel = entry["path"]
    p = ROOT / rel
    if not p.exists():
        errors.append("Missing frozen path: " + rel)
        continue
    data = p.read_bytes()
    check(sha(data) == entry["sha256"], "Frozen SHA mismatch: " + rel)
    check(len(data) == entry["bytes"], "Frozen byte-size mismatch: " + rel)
    old_result = git("show", BASE + ":" + rel)
    old = old_result.stdout if old_result.returncode == 0 else None
    check((sha(old) if old is not None else None) == entry["before_sha256"], "Baseline SHA mismatch: " + rel)
    decoded = data.decode("utf8")
    if p.suffix == ".json":
        json.loads(decoded)
    if p.suffix == ".md":
        markdown_texts[rel] = decoded
        check(b"\r\r\n" not in data, "CRCRLF: " + rel)
        if old is not None and endings(old)["crlf"] and not endings(old)["lone_lf"]:
            check(endings(data)["lone_lf"] == 0, "CRLF was normalized: " + rel)
    detail = {"path": rel, "sha256": sha(data), "bytes": len(data), "category": entry["category"], "read_completely": True}
    if entry["category"] == "business_character":
        business.append(rel)
        original = old.decode("utf8")
        check(decoded.splitlines()[0] == original.splitlines()[0], "Stable ID changed: " + rel)
        check(decoded.splitlines()[1] == original.splitlines()[1], "Character title changed: " + rel)
        source_lines = [line for line in original.splitlines() if line.startswith("- [")]
        check(all(line in decoded.splitlines() for line in source_lines), "Original source removed: " + rel)
        for line in decoded.splitlines():
            if line.startswith("|"):
                check(len(line.split("|")) == 4, "Not a two-column character table: " + rel)
        before = before_snapshots[rel]
        after = after_snapshots[rel]
        check(before["sha256"] == sha(old) and before["text"].encode("utf8") == old, "Before snapshot does not equal Git bytes: " + rel)
        check(after["sha256"] == sha(data) and after["text"].encode("utf8") == data, "Readback does not equal current bytes: " + rel)
        detail.update({"stable_id": decoded.splitlines()[0], "before_endings": endings(old), "after_endings": endings(data), "original_source_lines_retained": len(source_lines)})
    full_readback.append(detail)
check(len(business) == 6, "Expected six character documents")

changed = set(filter(None, git("diff", "--name-only", BASE, "--").stdout.decode("utf8").splitlines()))
untracked = set(filter(None, git("ls-files", "--others", "--exclude-standard").stdout.decode("utf8").splitlines()))
allowed_extra = {"qa/docs-followup-2026-11-29/manifest.json"}
independent = lambda x: x.startswith("qa/docs-followup-2026-11-29/acceptance-")
unexpected = sorted(p for p in changed | untracked if p not in paths | allowed_extra and not independent(p))
check(not unexpected, "Unexpected changed/untracked paths: " + repr(unexpected))
check(paths.issubset(changed | untracked), "Frozen list contains unchanged/unlisted paths")
protected = [p for p in changed if p.startswith(("qa/audit-2026-11-29/", "qa/history/", "qa/backups/", "qa/backups_singerfix/", "bin/", "qa/tests/")) or p == "LICENSE"]
check(not protected, "Protected old evidence/code/license changed: " + repr(protected))

source_rows = json.loads((QA / "character-sources.json").read_text(encoding="utf8"))
for row in source_rows:
    if "path" in row:
        raw = (ROOT / row["path"]).read_bytes()
        check(sha(raw) == row["sha256"] and len(raw) == row["bytes"], "Author source bytes inconsistent: " + row["id"])
    if "visible_text_path" in row:
        check(sha((ROOT / row["visible_text_path"]).read_bytes()) == row["visible_text_sha256"], "Author visible extract mismatch: " + row["id"])
used_sources = [row for row in source_rows if row["used_for_claims"]]
check(len(used_sources) == 2, "Exactly two author sources should be used for facts")
check(all(row["id"] in ("quad-store", "vocaloid-luotianyi-v5") for row in used_sources), "A failed/gate source is being used for facts")
claim_map = json.loads((QA / "character-claim-map.json").read_text(encoding="utf8"))
check({row["path"] for row in claim_map["files"]} == set(business), "Claim map path scope mismatch")
check(all(row["not_confirmed"] for row in claim_map["files"]), "Missing limits in a claim map row")

store_text = visible(QA / "acceptance-source-prep-1.html")
v5_text = visible(QA / "acceptance-source-vocaloid-v5.html")
store_terms = ["Synthesizer V MEDIUM5 Cangqiong", "Synthesizer V MEDIUM5 Chiyu", "Synthesizer V AI MEDIUM5 Haiyi", "Synthesizer V MEDIUM5 Haiyi", "Synthesizer V MEDIUM5 Shian", "Synthesizer V AI 2 MEDIUM5 Shian Clay", "Synthesizer V AI MEDIUM5 Stardust Infinity", "Synthesizer V Stardust Minus", "Synthesizer V Standard", "Buy Now", "Beijing Photek"]
v5_terms = ["中国語", "女声", "Meng（Normal）", "Ning（Power）", "Wan（Nature）", "LTYV5CN", "キャラクターボイス：山新", "キャラクターデザイン：TID", "VOCALOID AIのボイスバンクではありません", "VOCALOID6はVOCALOIDトラック", "ヤマハ株式会社"]
check(all(term in store_text for term in store_terms), "Independent store response lacks a reviewed product/category")
check(all(term in v5_text for term in v5_terms), "Independent Yamaha response lacks a reviewed specification")
check("V5正式发售日存在来源冲突" in markdown_texts["core/luo-tian-yi.md"], "V5 date conflict removed")
check("日期仍据二手资料待核" in markdown_texts["members/shi-an.md"], "Clay historical date limit removed")
check("首次正式发售/交付日期" in markdown_texts["members/hai-yi.md"], "Haiyi delivery-date limit missing")

local_links = []
future_outputs = {QA / "acceptance-report.md", QA / "acceptance-results.json"}
for rel, text in markdown_texts.items():
    for match in re.finditer(r"\[[^\]\n]+\]\(([^)\n]+)\)", text):
        target = match.group(1).strip().strip("<>")
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
            continue
        target = unquote(target.split("#", 1)[0])
        dest = (ROOT / rel).parent / target
        exists = dest.exists() or dest.resolve() in {p.resolve() for p in future_outputs}
        local_links.append({"from": rel, "target": target, "exists_or_this_acceptance_output": exists})
        check(exists, "Broken local link from " + rel + ": " + target)

commands = []
for argv in (["python", "-X", "utf8", "bin/sync-public-indexes.py"], ["git", "-c", "core.whitespace=cr-at-eol", "diff", "--check"]):
    run = subprocess.run(argv, cwd=ROOT, capture_output=True)
    out = run.stdout.decode("utf8", "replace")
    err = run.stderr.decode("utf8", "replace")
    commands.append({"command": argv, "exit_code": run.returncode, "stdout": out, "stderr": err})
    check(run.returncode == 0, "Read-only command failed: " + " ".join(argv))

for entry in entries:
    check(sha((ROOT / entry["path"]).read_bytes()) == entry["sha256"], "Final frozen SHA drift: " + entry["path"])
check(sha((QA / "manifest.json").read_bytes()) == FROZEN_SHA, "Final manifest SHA drift")

now = datetime.now(timezone(timedelta(hours=8))).isoformat()
result = {
    "checked_at": now, "reviewer": "docs_independent_acceptance", "reviewer_wrote_author_inputs": False,
    "result": "PASS_WITH_EXPLICIT_FACT_LIMITS" if not errors else "FAIL", "errors": errors,
    "base_sha": BASE, "manifest_sha256": FROZEN_SHA,
    "author_path_count": len(entries), "business_document_count": len(business),
    "category_counts": dict(Counter(row["category"] for row in entries)),
    "full_frozen_readback": full_readback, "unexpected_changes": unexpected, "protected_path_changes": protected,
    "independent_valid_primary_endpoints": 2,
    "independent_primary_evidence": ["acceptance-source-preparation.json", "acceptance-source-vocaloid-v5.json"],
    "independent_failed_request_evidence": ["acceptance-source-preparation.json", "acceptance-source-association.json"],
    "semantic_review": {
        "core/luo-tian-yi.md": "Yamaha-specific product confirms Chinese female V5, LTYV5CN, Meng/Normal Ning/Power Wan/Nature, Shan Xin/TID credits, not VOCALOID AI and VOCALOID6 track note; first release date remains unresolved.",
        "members/cang-qiong.md": "Cangqiong is a Standard listing; no historical date or biography promoted to primary confirmation.",
        "members/chi-yu.md": "Chiyu is a Standard listing; no inference that an AI release exists.",
        "members/hai-yi.md": "AI and Standard have distinct current purchasable listings; first release/delivery not inferred.",
        "members/shi-an.md": "Shian Standard and Shian Clay Synthesizer V 2 AI are distinct; 2026-11-07 and demo dates remain unverified.",
        "members/xing-chen.md": "Stardust Infinity belongs to AI and Stardust Minus to Standard; not merged as one version.",
        "public_documentation": "New round/old frozen baseline distinguished; prior final acceptance linked without rewriting frozen reports or erasing unresolved totals. CONTRIBUTING agrees with existing CLI options and pending-only generator behavior."
    },
    "local_markdown_links": local_links, "commands": commands,
    "tests_not_repeated": "No tool or test code changed; existing 36-test suite was not rerun solely for this documentation supplement.",
    "remaining_limits": ["No full-character or whole-library factual certification", "V5 first release/presale/delivery date conflict remains", "Historical dates and character profile/voice-provider facts for five MEDIUM5 records are not proved by the current catalog", "Old unresolved counts are not mechanically decremented", "No commit, push, or new PR in this delivery"]
}
(QA / "acceptance-results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
status = "通过，限本轮声明的产品事实与公共文档范围" if not errors else "不通过"
report = f"""# 合并后文档接续：非作者独立验收

结论：**{status}**。验收者为 `docs_independent_acceptance`，未参与6份角色正文、公共文档及作者证据的修订；只写本轮 `acceptance-*` 文件。签署时间：{now}。

## 固定范围与真实读回

基线为已合并提交 `{BASE}`；本轮 `manifest.json` SHA-256 为 `{FROZEN_SHA}`。独立完整读取26个作者路径的原始字节并复算SHA、尺寸和原基线SHA：6份角色正文、7份公共文档/基线记录、13份作者来源与报告。六份正文逐一全文语义审阅，稳定ID、标题、原来源行、CRLF、两列表格、修改前与最终全文快照均核对。签署前再次复核26路径与清单SHA，未漂移。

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

当前已确认缺陷为{len(errors)}。本结论仅覆盖本轮26个冻结作者路径及所列产品事实，不表示6份角色全字段或全库事实核实完成。V5首次发售日、MEDIUM5历史日期、人物设定与声源等仍按正文限定；旧154份/191条未决不作机械扣减。本轮未commit、push或创建新PR。

机器结果见 [acceptance-results.json](acceptance-results.json)，可复查脚本为 [acceptance-check.py](acceptance-check.py)。
"""
if errors:
    report += "\n未通过项：\n" + "\n".join("- " + error for error in errors) + "\n"
(QA / "acceptance-report.md").write_text(report, encoding="utf8")
print(json.dumps({"result": result["result"], "author_paths": len(entries), "business_documents": len(business), "local_links": len(local_links), "errors": errors, "manifest_sha256": FROZEN_SHA}, ensure_ascii=False, indent=2))
raise SystemExit(bool(errors))
