"""工程化 2 个 pattern 的集成测试。"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.live, pytest.mark.asyncio]


async def test_declarative(deepseek_key):
    from patterns.declarative import main

    await main()


async def test_multi_provider(deepseek_key, gemini_key):
    """需要 DEEPSEEK_API_KEY + GEMINI_API_KEY 双 key。"""
    from patterns.multi_provider import main

    await main()
