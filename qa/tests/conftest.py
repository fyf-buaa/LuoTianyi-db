"""Shared fixtures for the QA test suite."""

from pathlib import Path

import pytest
import importlib.util


@pytest.fixture
def sample_clean_file() -> str:
    """Return synthetic structurally clean content, independent of changing business data."""
    return "# music:test\n## Test\n\n### 基本信息\n| 字段 | 值 |\n|---|---|\n| 曲名 | Test |\n| 演唱 | core:luo-tian-yi |\n\n### 来源\n- [primary](https://example.test/work)\n"


@pytest.fixture
def sample_dirty_file() -> str:
    """Return synthetic missing-field/homepage-source content."""
    return "# music:dirty\n## Dirty\n\n### 基本信息\n| 字段 | 值 |\n|---|---|\n| 演唱 |  |\n| 视频ID |  |\n| 作词 | 暂无资料 |\n\n### 来源\n- [bilibili](https://www.bilibili.com/)\n"


@pytest.fixture
def music_dir() -> Path:
    """Return the path to the music/ directory."""
    return Path(__file__).parent.parent.parent / "music"


@pytest.fixture
def qa_dir() -> Path:
    """Return the path to the qa/ directory."""
    return Path(__file__).parent.parent


@pytest.fixture
def load_tool():
    def load(name):
        path = Path(__file__).resolve().parents[2] / "bin" / name
        spec = importlib.util.spec_from_file_location(name.replace("-", "_").replace(".py", ""), path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    return load
