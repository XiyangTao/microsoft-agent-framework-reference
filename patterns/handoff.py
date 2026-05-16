"""Pattern 03 · Handoff —— 显式交棒

一个 triage agent 看任务后决定 handoff 给哪个 specialist，
控制权 + 历史一并移交。每个 handoff 在 LLM 那边表现为一个 tool。

场景：客服分流 / 多语言路由 / 销售线索分发
反场景：路由规则简单（直接 if/else，省钱）
"""

from __future__ import annotations

import asyncio

from agent_framework_orchestrations import HandoffBuilder

from common import LOGLINE, banner, make_client, make_specialists, print_final_output, print_run_events


async def main():
    banner("Pattern 03 · HANDOFF —— triage 路由到 specialist")
    client = make_client()
    s = make_specialists(client)

    triage = client.as_agent(
        name="triage",
        description="任务分流：判断该用哪个专家然后 handoff。",
        instructions=(
            "你是项目调度。读到用户请求后，判断需要哪个专家：\n"
            "- 写剧本/对白 → screenwriter\n"
            "- 拆分镜头/景别 → shot_designer\n"
            "- 视觉参考/光色 → visual_researcher\n"
            "调用对应的 handoff 工具，不要自己回答内容。"
        ),
        require_per_service_call_history_persistence=True,
    )

    wf = (
        HandoffBuilder(participants=[triage, s["screenwriter"], s["shot_designer"], s["visual_researcher"]])
        .with_start_agent(triage)
        .add_handoff(triage, [s["screenwriter"], s["shot_designer"], s["visual_researcher"]])
        .build()
    )

    result = await wf.run(f"给这个 logline 出一份分镜表：{LOGLINE}")
    print_run_events(result)
    print_final_output(result)


if __name__ == "__main__":
    asyncio.run(main())
