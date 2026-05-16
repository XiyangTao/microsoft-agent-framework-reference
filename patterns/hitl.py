"""Pattern 11 · Human-in-the-loop —— 敏感操作前人工 gate

两层抽象：
  (a) Agent 层 —— SkillsProvider(require_script_approval=True) / @tool(approval_mode="always_require")
  (b) Workflow 层 —— executor 内 ctx.request_info()，调 workflow.run(responses={...}) 续跑

本 demo 演示 (a)：让 shot_designer 调 validate.py 前自动暂停等审批。

⭐ 关键修复（曾踩坑）：
OpenAIChatCompletionClient 是 stateless chat-completions 协议，
**必须**显式加 InMemoryHistoryProvider(load_messages=True) 才能在 approval 续跑时
把完整历史带回去。否则续跑请求只有 [system, tool]，撞 OpenAI Chat Completions
spec 硬约束（DeepSeek 报 "tool must follow tool_calls"，Gemini 报
"function_response.name cannot be empty"）。

场景：金融审批 / prod 部署 gate / 合规审查 / 高风险操作
反场景：低风险高频操作（频繁 gate 用户会发疯）
"""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path

from agent_framework import (
    FileSkillsSource,
    InMemoryHistoryProvider,
    SkillsProvider,
)

from common import LOGLINE, banner, make_client

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def python_subprocess_runner(skill, script, args=None):
    """validate.py 执行器。"""
    script_path = getattr(script, "full_path", None) or (Path(skill.path) / script.name)
    cmd = ["python3", str(script_path)]
    if args:
        if isinstance(args, dict):
            cmd.extend(str(v) for v in args.values())
        elif isinstance(args, list):
            cmd.extend(str(a) for a in args)
        else:
            cmd.append(str(args))
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    return result.stdout.strip() if result.returncode == 0 else json.dumps({"error": result.stderr.strip()})


async def main():
    banner("Pattern 11 · HITL —— Skills script_approval + InMemoryHistoryProvider 修复")
    client = make_client()

    skill_dir = PROJECT_ROOT / "skills"
    file_source = FileSkillsSource(skill_paths=skill_dir, script_runner=python_subprocess_runner)
    skills_provider = SkillsProvider(
        source=file_source,
        require_script_approval=True,  # ← HITL 开关
    )

    agent = client.as_agent(
        name="shot_designer_hitl",
        instructions=(
            "你是分镜师。严格按 shot-list-spec skill 流程：\n"
            "1. load_skill → 读规范\n"
            "2. 写一份合规分镜表（总时长 30-120s）\n"
            "3. 必须调 run_skill_script('validate') 自检，验证通过才交付"
        ),
        # ⭐ 核心修复：让 session 在 stateless chat-completions 协议下持久化完整历史
        context_providers=[
            skills_provider,
            InMemoryHistoryProvider("hitl-history", load_messages=True),
        ],
    )

    session = agent.create_session()
    response = await agent.run(
        f"给这个 logline 出合规分镜表：{LOGLINE}",
        session=session,
    )

    # HITL 主循环：逐个 approval 单独发回（不是 list 一次性）
    # 来源：官方 sample script_approval.py
    turn = 1
    while getattr(response, "user_input_requests", None):
        pending = response.user_input_requests
        print(f"\n  🛑 [回合 {turn}] workflow 暂停，检测到 {len(pending)} 个待审批请求")
        for req in pending:
            req_type = getattr(req, "type", "?")
            if req_type != "function_approval_request":
                continue
            fc = getattr(req, "function_call", None)
            print(f"     · 工具: {getattr(fc, 'name', '?')}")
            print(f"     · 参数: {str(getattr(fc, 'arguments', '?'))[:240]}")
            approved = True
            print(f"     {'✅ 人工审批：批准' if approved else '🚫 人工审批：拒绝'}")
            approval_response = req.to_function_approval_response(approved=approved)
            # 关键：单个 approval 单独 run，session 自动续历史
            response = await agent.run(approval_response, session=session)
        turn += 1

    print("\n  ── HITL 流程结束 · 最终输出 ──")
    final_text = response.text if hasattr(response, "text") else str(response)
    print(final_text[:1500].replace("\n", "\n  "))


if __name__ == "__main__":
    asyncio.run(main())
