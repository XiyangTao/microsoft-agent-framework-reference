"""Pattern 15 · Declarative YAML —— 用 YAML 配置 workflow

把 workflow 从 Python 代码搬到 YAML 文件：
  - 配置走 code review，业务规则不需要改代码
  - YAML 跨 Python/.NET 通用
  - 编辑器有 schema 提示，新人 onboarding 快
  - WorkflowFactory.register_tool / agents= 注入运行时实例

场景：业务规则常变 / 多环境配置（dev/staging/prod）/ 低代码平台后端
反场景：流程稳定且复杂（YAML 表达力有限）
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from common import banner, make_client, summarize_payload

PROJECT_ROOT = Path(__file__).resolve().parent.parent


async def main():
    banner("Pattern 15 · DECLARATIVE YAML —— WorkflowFactory.create_workflow_from_yaml_path")
    from agent_framework_declarative import WorkflowFactory

    yaml_path = PROJECT_ROOT / "declarative" / "critic_workflow.yaml"
    print(f"  📄 YAML 配置：{yaml_path.relative_to(PROJECT_ROOT)}")

    client = make_client()
    critic = client.as_agent(
        name="critic-declarative",
        instructions="给读到的分镜表给 3 条最锋利的修订建议，每条 ≤ 30 字。",
    )

    # YAML 里 agent.name='Critic' 会 lookup 这个字典
    factory = WorkflowFactory(agents={"Critic": critic})
    workflow = factory.create_workflow_from_yaml_path(yaml_path)
    print(f"  ✓ workflow 从 YAML 加载完成：{type(workflow).__name__}")

    prompt = (
        "评审分镜：S01 大远景 雨夜街角 4s / S02 中景 推门 3s / S03 特写 师父抬眼 4s / S04 大特写 侦探瞳孔 2s"
    )
    print(f"\n  user → {prompt}")
    print("\n  ── workflow 输出（流式）──")
    output_text = ""
    async for event in workflow.run(prompt, stream=True):
        if event.type == "output" and isinstance(event.data, str):
            output_text += event.data
            print(event.data, end="", flush=True)
    if not output_text:
        result = await workflow.run(prompt)
        print(summarize_payload(result.get_outputs())[:800])
    print()


if __name__ == "__main__":
    asyncio.run(main())
