"""Regression checks for localized, evidence-neutral format cleanup."""

def test_placeholder_stripped(load_tool):
    clean = load_tool("clean.py")
    assert clean.strip_placeholders("| 作词 | 暂无资料 |") == "| 作词 |  |"
    assert clean.strip_placeholders("正文暂无资料") == "正文暂无资料"

def test_heading_normalized(load_tool):
    clean = load_tool("clean.py")
    assert clean.fix_heading("### 描述\n正文含 ### 描述") == "### 歌曲背景\n正文含 ### 描述"

def test_bare_url_detection_only(load_tool):
    clean = load_tool("clean.py")
    text = "### 来源\n- [home](https://www.bilibili.com/)\n"
    assert clean.detect_bare_urls(text) == ["https://www.bilibili.com/"]
    assert clean.apply_all(text)[0] == text

def test_empty_singer_not_invented(load_tool):
    clean = load_tool("clean.py")
    result = clean.normalize_table_rows("### 基本信息\n| 演唱 |  |\n")
    assert "| 演唱 |  |" in result
    assert "待补充" not in result

def test_missing_rows_preserve_sections(load_tool):
    clean = load_tool("clean.py")
    text = "### 基本信息\n| 字段 | 值 |\n|---|---|\n| 曲名 | A \\| B |\n\n### 其他\n| 曲名 | 保留 |\n"
    result = clean.normalize_table_rows(text)
    assert result.count("| 字段 | 值 |") == 1
    assert "| 曲名 | A \\| B |" in result
    assert result.endswith("### 其他\n| 曲名 | 保留 |\n")
    assert clean.normalize_table_rows(result) == result


def test_markdown_hard_break_preserved(load_tool):
    clean = load_tool("clean.py")
    assert clean.strip_trailing_whitespace("first  \nsecond\t\n") == "first  \nsecond\n"
