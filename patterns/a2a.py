"""Pattern 09 · A2A Protocol —— 跨框架 agent 互操作（Linux Foundation 标准）

Google 提交的 Agent2Agent 协议 v1.2，150+ 组织生产用，是 2026 互操作事实标准。
MAF 用 A2AExecutor 暴露 server-side，用 A2AAgent 包远程 endpoint 为 MAF agent。

本 demo 单进程同时跑 server + client 闭环（生产是跨进程/跨云）。

注意 a2a-sdk 1.0 重要变化：
- A2AStarletteApplication 已删除 → 用 route factory 拼 Starlette
- AgentCard.url 移到 AgentInterface 里
- DefaultRequestHandler 必须传 agent_card

注意 macOS 系统代理坑：httpx 默认 trust_env=True，会把 127.0.0.1 也送 proxy → 502。
所有 httpx client 都要 trust_env=False。
"""

from __future__ import annotations

import asyncio
import contextlib

from common import banner, make_client


async def main():
    banner("Pattern 09 · A2A —— critic 暴露为 A2A server，client 跨 HTTP 调用")
    import httpx
    import uvicorn
    from a2a.client import A2ACardResolver
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
    from a2a.server.tasks import InMemoryTaskStore
    from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
    from agent_framework_a2a import A2AAgent, A2AExecutor
    from starlette.applications import Starlette

    host, port = "127.0.0.1", 9999
    base_url = f"http://{host}:{port}"
    rpc_path = "/api/v1/jsonrpc/"

    # 1) Server side ──────────────────────────────────────────────────
    client = make_client()
    critic = client.as_agent(
        name="critic-a2a",
        instructions="给读到的分镜/剧本给 3 条尖锐修订建议，每条 ≤ 30 字。",
    )

    agent_card = AgentCard(
        name="Critic Agent",
        description="评审分镜/剧本，给锋利的修订建议",
        supported_interfaces=[
            AgentInterface(protocol_binding="JSONRPC", url=f"{base_url}{rpc_path}"),
        ],
        version="1.0.0",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=False),
        skills=[
            AgentSkill(
                id="critique",
                name="Critique",
                description="对分镜/剧本提修订建议",
                tags=["film", "critique"],
                examples=["评审这段分镜..."],
                input_modes=["text/plain"],
                output_modes=["text/plain"],
            )
        ],
    )

    request_handler = DefaultRequestHandler(
        agent_executor=A2AExecutor(critic),
        task_store=InMemoryTaskStore(),
        agent_card=agent_card,
    )

    routes = []
    routes.extend(create_agent_card_routes(agent_card))
    routes.extend(create_jsonrpc_routes(request_handler, rpc_url=rpc_path))
    asgi_app = Starlette(routes=routes)

    cfg = uvicorn.Config(asgi_app, host=host, port=port, log_level="error", lifespan="off")
    server = uvicorn.Server(cfg)
    server_task = asyncio.create_task(server.serve())

    for _ in range(50):
        if server.started:
            break
        await asyncio.sleep(0.1)
    print(f"  ✓ A2A server 监听 {base_url}")

    try:
        # 2) Client：发现 AgentCard ────────────────────────────────────
        # trust_env=False 绕开 macOS 系统 proxy（否则 127.0.0.1 也被送到 proxy 返回 502）
        async with httpx.AsyncClient(timeout=60.0, trust_env=False) as http:
            resolver = A2ACardResolver(httpx_client=http, base_url=base_url)
            discovered = await resolver.get_agent_card()
            print("\n  📇 客户端发现 AgentCard：")
            print(f"     name        = {discovered.name}")
            print(f"     description = {discovered.description}")
            print(f"     version     = {discovered.version}")
            print(f"     skills      = {[s.id for s in (discovered.skills or [])]}")

        # 3) A2AAgent 跨 HTTP 调用 ─────────────────────────────────────
        a2a_http = httpx.AsyncClient(timeout=60.0, trust_env=False)
        remote = A2AAgent(
            name=discovered.name,
            agent_card=discovered,
            url=base_url,
            http_client=a2a_http,
        )
        try:
            r = await remote.run(
                "评审这段分镜：S01 大远景 / 雨夜街角 / 4s ｜ "
                "S02 中景 / 侦探推门 / 3s ｜ "
                "S03 特写 / 师父抬眼 / 4s"
            )
            text = r.text if hasattr(r, "text") else str(r)
            print("\n  ── A2A 跨 HTTP 返回内容 ──")
            print("    " + (text or "?")[:800].replace("\n", "\n    "))
        finally:
            await a2a_http.aclose()
    finally:
        server.should_exit = True
        with contextlib.suppress(asyncio.CancelledError):
            await asyncio.wait_for(server_task, timeout=5)


if __name__ == "__main__":
    asyncio.run(main())
