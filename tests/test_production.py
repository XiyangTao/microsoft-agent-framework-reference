"""生产工程 5 个 pattern 的集成测试。"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.live, pytest.mark.asyncio]


async def test_checkpointing(deepseek_key):
    from patterns.checkpointing import main

    await main()


async def test_hitl(deepseek_key):
    """⭐ 关键：InMemoryHistoryProvider(load_messages=True) 修复续跑。"""
    from patterns.hitl import main

    await main()


async def test_middleware(deepseek_key):
    from patterns.middleware import main

    await main()


async def test_otel(deepseek_key):
    """⚠️ console exporter 会把 OTel JSON 打到 stdout，pytest 输出会很长。"""
    from patterns.otel import main

    await main()


async def test_memory(deepseek_key):
    from patterns.memory import main

    await main()
