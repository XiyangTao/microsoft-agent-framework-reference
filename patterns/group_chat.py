"""Pattern 04 · GroupChat —— 多 agent 多轮会话

多个 agent 共享 transcript，selection_func 决定下一个谁说话。
最适合"多视角讨论 / 反复打磨"。

场景：跨部门评审 / debate / 联合编辑（writer ⇄ critic）
反场景：每轮谁说话固定（用 sequential，省 LLM 调度成本）
"""

from __future__ import annotations

import asyncio

from agent_framework_orchestrations import GroupChatBuilder

from common import LOGLINE, banner, make_client, make_specialists, print_final_output, print_run_events


async def main():
    banner("Pattern 04 · GROUP CHAT —— screenwriter ⇄ critic 互相打磨（max 4 轮）")
    client = make_client()
    s = make_specialists(client)

    # 三选一：orchestrator_agent / orchestrator / selection_func
    # 用 selection_func 纯代码轮询最便宜可控
    order = ["screenwriter", "critic"]

    def round_robin(state) -> str:
        return order[state.current_round % len(order)]

    wf = GroupChatBuilder(
        participants=[s["screenwriter"], s["critic"]],
        selection_func=round_robin,
        max_rounds=4,
    ).build()

    result = await wf.run(f"写一段开场镜头，由 critic 提建议，screenwriter 修订一次。logline：{LOGLINE}")
    print_run_events(result)
    print_final_output(result)


if __name__ == "__main__":
    asyncio.run(main())
