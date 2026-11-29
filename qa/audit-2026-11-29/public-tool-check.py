#!/usr/bin/env python3
"""Exercise public tools on synthetic/temporary data; never edit business files."""
from __future__ import annotations
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def main():
    checks = []
    result = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "qa/tests", "-q"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    checks.append({"name": "pytest_regression", "exit_code": result.returncode, "output": result.stdout + result.stderr})
    parser_script = "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; $bad=@(); $files=@(Get-ChildItem -LiteralPath . -Filter *.ps1 -File)+@(Get-ChildItem -LiteralPath .pipeline -Filter *.ps1 -File); foreach($f in $files){ $t=$null; $e=$null; $source=[System.IO.File]::ReadAllText($f.FullName,[System.Text.Encoding]::UTF8); [System.Management.Automation.Language.Parser]::ParseInput($source,[ref]$t,[ref]$e)|Out-Null; if($e){$bad+=@{file=$f.Name;errors=@($e|ForEach-Object{@{line=$_.Extent.StartLineNumber;message=$_.Message}})}} }; @{files=$files.Count;errors=@($bad);encoding='UTF-8 explicit; no legacy script execution'}|ConvertTo-Json -Depth 7"
    parsed = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", parser_script], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    payload = json.loads(parsed.stdout.lstrip("\ufeff")) if parsed.returncode == 0 else {"errors": [parsed.stderr]}
    checks.append({"name": "powershell_syntax_only_no_legacy_execution", "exit_code": parsed.returncode or int(bool(payload["errors"])), "result": payload})
    with tempfile.TemporaryDirectory(prefix="luotianyi-public-tools-") as temp:
        folder = Path(temp)
        sources = folder / "sources"
        sources.mkdir()
        (sources / "none.md").write_text("# test\nNo source heading\n", encoding="utf-8")
        (sources / "zero.md").write_text("### 来源\nNo links\n", encoding="utf-8")
        (sources / "two.md").write_text("### 来源\n- [a](https://example.test/a(b)) [b](https://example.test/b)\n### 后文\n[x](https://outside.test/)\n", encoding="utf-8")
        counted = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-File", str(ROOT / "count_sources.ps1"), "-MusicDir", str(sources), "-AsJson"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        data = json.loads(counted.stdout.lstrip("\ufeff")) if counted.returncode == 0 else {}
        expected = {"no source section": 1, "0 source links": 1, "2 source links": 1}
        checks.append({"name": "source_counter_zero_and_section_scope", "exit_code": counted.returncode or int(data.get("counts") != expected), "result": data, "stderr": counted.stderr})
        bare = module("bare_url_counter", ROOT / "check_bare_urls.py")
        checks.append({"name": "exact_homepage_vs_author_and_video", "exit_code": int(not (bare.is_bare_bilibili("https://bilibili.com/?x=1") and not bare.is_bare_bilibili("https://space.bilibili.com/123") and not bare.is_bare_bilibili("https://www.bilibili.com/video/BV1234567890")))})
        generator = module("verify_job_generator", ROOT / "bin" / "verify-online.py")
        jobs_folder = folder / "current-music-jobs"
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            generator.mode_batch(str(ROOT / "music"), str(jobs_folder), None, None)
        manifests = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(jobs_folder.glob("batch-*.json")) if not p.name.endswith("_results.json")]
        jobs = [job for manifest in manifests for job in manifest["jobs"]]
        expected_files = {p.relative_to(ROOT).as_posix() for p in (ROOT / "music").glob("*.md")}
        actual_files = {job["file"] for job in jobs}
        error = actual_files != expected_files or len(jobs) != len(expected_files) or any(job.get("verification_status") != "pending_not_executed" or len(job.get("source_sha256", "")) != 64 for job in jobs)
        checks.append({"name": "complete_current_music_pending_job_generation", "exit_code": int(error), "jobs": len(jobs), "manifests": len(manifests), "expected_files": len(expected_files), "all_pending": True, "output": stream.getvalue(), "output_location": "temporary directory removed after validation"})
    existing_license = (ROOT / "LICENSE").read_bytes()
    original_license = subprocess.run(["git", "show", "HEAD:LICENSE"], cwd=ROOT, capture_output=True).stdout
    checks.append({"name": "license_content_preservation", "exit_code": int(existing_license.replace(b"\r\n", b"\n") != original_license.replace(b"\r\n", b"\n")), "sha256": hashlib.sha256(existing_license).hexdigest()})
    output = {"as_of": "2026-11-29", "meaning": "Local script regressions and synthetic/full-path task generation; no external facts verified", "checks": checks, "errors": [row["name"] for row in checks if row["exit_code"]]}
    (OUT / "public-tool-check-results.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"checks": [{"name": row["name"], "exit_code": row["exit_code"]} for row in checks], "errors": output["errors"]}, ensure_ascii=False, indent=2))
    raise SystemExit(bool(output["errors"]))

if __name__ == "__main__":
    main()
