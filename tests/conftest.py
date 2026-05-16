"""pytest 共享 fixtures + 跳过策略。

- key 缺失自动 skip（CI 安全）
- LLM-heavy 测试用 `@pytest.mark.live` 标记，CI 可单独控制
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from dotenv import load_dotenv

# 把 PROJECT_ROOT 加进 sys.path，让 tests/ 能 import common
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "live: 需要真实 LLM 调用（消耗 token，跑得慢，平均 30s/case）",
    )


@pytest.fixture(scope="session")
def project_root() -> Path:
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def deepseek_key() -> str:
    key = os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        pytest.skip("DEEPSEEK_API_KEY 未设置")
    return key


@pytest.fixture(scope="session")
def gemini_key() -> str:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        pytest.skip("GEMINI_API_KEY 未设置（仅 multi_provider 需要）")
    return key
