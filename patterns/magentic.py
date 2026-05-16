"""Pattern 05 · Magentic —— manager 动态规划（MAF 独家，Microsoft Research）

一个 manager agent 边跑边规划：维护任务台账 + 进度台账，每步看进度决定下一个谁干，
有 stall 检测、可选 plan review。最强、最贵、最难预测成本。

场景：开放性研究 / 复杂故障诊断 / 跨领域综合任务
反场景：流程明确可枚举（直接 sequential/handoff）；严格 SLA（成本难控）
"""

from __future__ import annotations

import asyncio

from agent_framework_orchestrations import MagenticBuilder

from common import LOGLINE, banner, make_client, make_specialists, print_final_output, print_run_events


async def main():
    banner("Pattern 05 · MAGENTIC —— manager 动态规划，自动整合")
    client = make_client()
    s = make_specialists(client)

    manager = client.as_agent(
        name="magentic_manager",
        instructions=("你是项目经理。会被框架自动调用做规划/分配/检查进度，按系统提示的格式输出 JSON 决策。"),
        require_per_service_call_history_persistence=True,
    )

    wf = MagenticBuilder(
        participants=[
            s["screenwriter"],
            s["shot_designer"],
            s["visual_researcher"],
            s["critic"],
        ],
        manager_agent=manager,
        max_round_count=8,  # 必设：成本上限
        max_stall_count=2,  # 必设：卡住几次终止
    ).build()

    result = await wf.run(f"做一份完整预制作包：剧本 + 分镜 + 视觉 + 评审建议。logline：{LOGLINE}")
    print_run_events(result)
    print_final_output(result)


if __name__ == "__main__":
    asyncio.run(main())
