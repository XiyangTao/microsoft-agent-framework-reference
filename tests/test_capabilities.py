"""能力扩展 4 个 pattern 的集成测试（Skills / Tools+MCP / Agent as MCP / A2A）。"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.live, pytest.mark.asyncio]


async def test_skills(deepseek_key):
    from patterns.skills import main

    await main()


async def test_tools_and_mcp(deepseek_key):
    """需要 deepwiki.com 网络访问。"""
    from patterns.tools_and_mcp import main

    await main()


async def test_agent_as_mcp_server(deepseek_key):
    from patterns.agent_as_mcp_server import main

    await main()


async def test_a2a(deepseek_key):
    """启动 uvicorn server 在 localhost:9999，跨 HTTP 调用。"""
    from patterns.a2a import main

    await main()
