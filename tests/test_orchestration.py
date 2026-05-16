"""编排模式 5 个 pattern 的集成测试（真实调 LLM，标记为 live）。

跑法：
  pytest tests/test_orchestration.py -v -m live          # 全跑
  pytest tests/test_orchestration.py::test_sequential -v # 单跑
"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.live, pytest.mark.asyncio]


async def test_sequential(deepseek_key):
    from patterns.sequential import main

    await main()


async def test_concurrent(deepseek_key):
    from patterns.concurrent import main

    await main()


async def test_handoff(deepseek_key):
    from patterns.handoff import main

    await main()


async def test_group_chat(deepseek_key):
    from patterns.group_chat import main

    await main()


async def test_magentic(deepseek_key):
    """⚠️ 最慢的 pattern，单次 ~90-120s。"""
    from patterns.magentic import main

    await main()
