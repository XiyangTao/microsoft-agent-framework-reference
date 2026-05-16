"""Pattern 02 · Concurrent —— 并行 fan-out

N 个 agent 同时接同一份输入，框架自动加 aggregator 汇总。
适合"独立子任务"场景：跑多视角分析、ensemble、并发召回。

场景：多视角分析 / 翻译质量 ensemble / 推荐多召回
反场景：后一个依赖前一个（用 sequential）
"""

from __future__ import annotations

import asyncio

from agent_framework_orchestrations import ConcurrentBuilder

from common import LOGLINE, banner, make_client, make_specialists, print_final_output, print_run_events


async def main():
    banner("Pattern 02 · CONCURRENT —— screenwriter ‖ shot_designer ‖ visual_researcher")
    client = make_client()
    s = make_specialists(client)

    wf = ConcurrentBuilder(
        participants=[s["screenwriter"], s["shot_designer"], s["visual_researcher"]]
    ).build()

    result = await wf.run(LOGLINE)
    print_run_events(result)
    print_final_output(result)


if __name__ == "__main__":
    asyncio.run(main())
