"""Pattern 01 · Sequential —— 顺序流水线

A → B → C，前一个 agent 的输出直接作为下一个 agent 的输入。
最朴素、最可预测，对应 CrewAI Process.sequential。

场景：文档处理流水线 / 客服三段式 / 数据 ETL
反场景：步骤间相互独立（用 concurrent 不要白白等串行）
"""

from __future__ import annotations

import asyncio

from agent_framework_orchestrations import SequentialBuilder

from common import LOGLINE, banner, make_client, make_specialists, print_final_output, print_run_events


async def main():
    banner("Pattern 01 · SEQUENTIAL —— screenwriter → shot_designer → critic")
    client = make_client()
    s = make_specialists(client)

    wf = SequentialBuilder(participants=[s["screenwriter"], s["shot_designer"], s["critic"]]).build()

    result = await wf.run(LOGLINE)
    print_run_events(result)
    print_final_output(result)


if __name__ == "__main__":
    asyncio.run(main())
