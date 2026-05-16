"""Pattern 08 · Agent as MCP Server —— 把 agent 反向暴露为 MCP 工具

Pattern 07 是 agent → MCP，Pattern 08 反过来：
你的 MAF agent 通过 as_mcp_server() 变成 MCP server，
任何 MCP 客户端（Claude Code / Cursor / Codex CLI / Gemini CLI）都能把它当工具调用。

生产 transport：stdio / streamable_http / websocket（跨进程）
本 demo 用 mcp 库的 in-memory transport，单进程双向连接演示。

场景：把内部 agent 服务化卖出去 / 给 ChatGPT 桌面版做 plugin
反场景：只本进程内用（直接函数调用即可）
"""

from __future__ import annotations

import asyncio

from common import banner, make_client


async def main():
    banner("Pattern 08 · AGENT AS MCP SERVER —— critic 反向暴露成 MCP 工具")
    from mcp.shared.memory import create_connected_server_and_client_session

    client = make_client()
    critic = client.as_agent(
        name="critic",
        instructions=(
            "你是首席创意总监。读到的任何分镜/剧本，输出 3 条最锋利的修订建议，"
            "每条 ≤30 字。不要客套，不要复述原文。"
        ),
    )

    # 一行：把 agent 反向包成 MCP server
    server = critic.as_mcp_server(
        server_name="critic-mcp",
        version="1.0.0",
        instructions="给分镜/剧本提锋利的修订建议",
    )
    print(f"  ✓ MCP server 创建：name={server.name}")

    # in-memory transport（生产用 stdio / streamable_http 跨进程）
    async with create_connected_server_and_client_session(server) as session:
        tools_resp = await session.list_tools()
        print(f"\n  ── server 暴露的工具：{len(tools_resp.tools)} 个 ──")
        for t in tools_resp.tools:
            print(f"    🔧 {t.name}")
            if t.description:
                print(f"       描述：{t.description[:100]}")
            schema = getattr(t, "inputSchema", None) or {}
            props = list(schema.get("properties", {}).keys())[:5]
            if props:
                print(f"       参数：{props}")

        if tools_resp.tools:
            tool_name = tools_resp.tools[0].name
            test_input = (
                "评审下面这段分镜：S01 大远景固定 4s 雨夜街角 / "
                "S02 中景跟 3s 侦探推门 / S03 特写推 4s 师父抬眼"
            )
            print(f"\n  ── client 调用 server 的 {tool_name} 工具 ──")
            # as_mcp_server 默认把 agent 包成 `task: str` 参数
            result = await session.call_tool(tool_name, arguments={"task": test_input})
            print(f"  收到返回：is_error={result.isError}")
            for c in result.content:
                if hasattr(c, "text"):
                    print("\n  内容：")
                    print("    " + c.text[:800].replace("\n", "\n    "))


if __name__ == "__main__":
    asyncio.run(main())
