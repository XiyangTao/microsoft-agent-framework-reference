"""Pattern 07 · Tools + MCP —— 自定义 function tool + 远程 MCP server 混挂

MAF 把"工具"统一抽象成 `tools=[...]` 数组：
  - 自定义 function tool：直接传 Python 函数（自动用类型注解 + docstring 生成 schema）
  - MCP tool：MCPStreamableHTTPTool / MCPStdioTool / MCPWebsocketTool
agent 完全感知不到两类的差别。

场景：业务工具 + 外部 MCP（GitHub/数据库/浏览器）/ 数据 agent
反场景：工具数 > 30（分组到 specialist 用 handoff）

本 demo 用公开免费的 DeepWiki MCP（无需 key）。
"""

from __future__ import annotations

import asyncio

from agent_framework import MCPStreamableHTTPTool
from agent_framework_orchestrations import SequentialBuilder

from common import LOGLINE, banner, make_client, print_final_output, print_run_events


async def main():
    banner("Pattern 07 · TOOLS + MCP —— function tool + 远程 MCP 同一 agent 挂载")
    client = make_client()

    # ── 自定义 function tool 1 ─────────────────────────────────────────
    def estimate_shoot_days(total_seconds: int, complexity: str = "medium") -> dict:
        """根据分镜总时长估算拍摄天数。complexity: simple/medium/complex。"""
        rate = {"simple": 12.0, "medium": 8.0, "complex": 5.0}.get(complexity, 8.0)
        return {
            "total_seconds": total_seconds,
            "complexity": complexity,
            "seconds_per_day": rate,
            "shoot_days": round(total_seconds / rate, 1),
        }

    # ── 自定义 function tool 2 ─────────────────────────────────────────
    def budget_tier(shot_count: int, complexity: str = "medium") -> dict:
        """根据 shot 数量 + 复杂度返回预算等级和估值范围（USD）。"""
        if shot_count < 5:
            tier, low, high = "micro", 5_000, 20_000
        elif shot_count < 15:
            tier, low, high = "small", 20_000, 80_000
        elif shot_count < 30:
            tier, low, high = "medium", 80_000, 250_000
        else:
            tier, low, high = "large", 250_000, 800_000
        mult = {"simple": 1.0, "medium": 1.4, "complex": 2.0}.get(complexity, 1.4)
        return {
            "tier": tier,
            "estimate_usd_low": int(low * mult),
            "estimate_usd_high": int(high * mult),
            "complexity_multiplier": mult,
        }

    # ── MCP tool：DeepWiki，公开无需 key ───────────────────────────────
    deepwiki = MCPStreamableHTTPTool(
        name="deepwiki",
        url="https://mcp.deepwiki.com/mcp",
        description=(
            "DeepWiki: 查询公开 GitHub 仓库的结构和文档。"
            "可用工具：read_wiki_structure、read_wiki_contents、ask_question。"
        ),
        request_timeout=30,
    )

    planner = client.as_agent(
        name="production_planner",
        instructions=(
            "你是制片人。根据 logline 和分镜规模产出制作计划。流程：\n"
            "1. 调 budget_tier 工具估预算\n"
            "2. 调 estimate_shoot_days 工具估拍摄天数\n"
            "3. 可选：用 deepwiki 工具的 ask_question 向 "
            "'modelcontextprotocol/python-sdk' 仓库提一个工程问题作为风控参考\n"
            "4. 整合输出 5 段：项目概要 / 拍摄规模 / 预算 / 排期 / 风险与外部参考"
        ),
        tools=[estimate_shoot_days, budget_tier, deepwiki],
        require_per_service_call_history_persistence=True,
    )

    wf = SequentialBuilder(participants=[planner]).build()
    result = await wf.run(
        f"logline：{LOGLINE}。\n分镜规模：12 个 shot，总时长 41s，复杂度 complex。\n产出制作计划。"
    )
    print_run_events(result, max_payload=350)
    print_final_output(result)


if __name__ == "__main__":
    asyncio.run(main())
