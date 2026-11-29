"""Live parser tests use temporary files, never historical snapshot assertions."""

def test_inventory_output_exists(load_tool, tmp_path):
    scanner = load_tool("inventory.py")
    path = tmp_path / "music" / "test.md"
    path.parent.mkdir()
    path.write_text("# music:test\n## Test\n### 基本信息\n| 曲名 | Test |\n", encoding="utf-8")
    result = scanner.scan_file(path)
    assert result["file"].replace("\\", "/") == "music/test.md"
    assert len(result["sha256"]) == 64

def test_inventory_has_all_files(load_tool, tmp_path):
    scanner = load_tool("inventory.py")
    for n in ["a", "b"]:
        (tmp_path / f"{n}.md").write_text(f"# music:{n}\n### 基本信息\n| 曲名 | {n} |\n", encoding="utf-8")
    rows = [scanner.scan_file(path) for path in sorted(tmp_path.glob("*.md"))]
    assert scanner.build_summary(rows)["total_files"] == 2
    assert scanner.build_summary(rows)["missing_singer"] == 2

def test_inventory_entry_structure(load_tool):
    scanner = load_tool("inventory.py")
    text = "### 基本信息\n| 字段 | 值 |\n|------|----|\n| 演唱 | 待核实 |\n### 来源\n- [a](https://a.test) [b](https://b.test)\n### 后文\nhttps://outside.test\n"
    assert scanner.parse_table_fields(text) == {"演唱": "待核实"}
    assert scanner.find_source_urls(text) == ["https://a.test", "https://b.test"]
    assert scanner.parse_table_fields("### 基本信息\n| 曲名 | A \\| B |\n")["曲名"] == "A \\| B"
    assert scanner.has_bare_bilibili_url(["https://bilibili.com/?x=1"])
    assert not scanner.has_bare_bilibili_url(["https://space.bilibili.com/123", "https://www.bilibili.com/video/BV1234567890"])


def test_verification_jobs_use_current_blank_not_stale_inventory(load_tool):
    generator = load_tool("verify-online.py")
    fields = {"曲名": "Current", "演唱": "", "视频ID": "待核实"}
    entry = {"singer_field": "wrong-old-singer", "videoid": "BV1234567890"}
    claims = {r["field"]: r["value"] for r in generator.generate_claims(fields, entry)}
    assert claims["演唱"] == ""
    assert generator.generate_verify_job("test", fields, entry)["bv_number"] is None
    assert generator.generate_verify_job("test", fields, entry)["verification_status"] == "pending_not_executed"


def test_job_writer_refuses_existing_result(load_tool, tmp_path):
    import pytest
    generator = load_tool("verify-online.py")
    path = tmp_path / "result.json"
    path.write_text('{"retained":true}', encoding="utf-8")
    with pytest.raises(FileExistsError):
        generator.write_json(path, {"new": True})
    assert path.read_text(encoding="utf-8") == '{"retained":true}'


def test_current_job_includes_new_file_without_inventory(load_tool, tmp_path):
    generator = load_tool("verify-online.py")
    path = tmp_path / "new.md"
    path.write_text("# music:new\n### 基本信息\n| 曲名 | Newly added |\n", encoding="utf-8")
    resolved = generator.resolve_inventory_entry(str(path), [])
    assert resolved[1]["has_title"] is True
    assert resolved[2] == "new"


def test_recursive_music_directories_are_in_current_index(load_tool):
    sync = load_tool("sync-public-indexes.py")
    outputs = sync.build_outputs()
    all_rows = outputs["qa/current-all-music-index.json"]
    assert any(row["path"].startswith("music_review/batch_") for row in all_rows)
    assert any(row["path"].startswith("suspicious_music/Batch_") for row in all_rows)
    assert len(all_rows) == sum(len(list((sync.ROOT / name).rglob("*.md"))) for name in sync.MUSIC_DIRS)
