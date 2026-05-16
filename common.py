"""共享基础设施：所有 pattern 文件共用的 client 工厂 / specialist agents / trace 打印器。"""

from __future__ import annotations

import os
from pathlib import Path

from agent_framework.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# 环境变量加载
# ---------------------------------------------------------------------------
# 工程根目录的 .env（在本文件父目录），用户复制 .env.example 后填值
PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")


# ---------------------------------------------------------------------------
# Client 工厂
# ---------------------------------------------------------------------------
class MissingAPIKey(RuntimeError):
    """环境变量缺失时抛出，给出可操作的提示。"""


def _require_env(name: str, hint: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise MissingAPIKey(
            f"环境变量 {name} 未设置。\n"
            f"  1) 复制根目录的 .env.example 为 .env\n"
            f"  2) 填入 {hint}\n"
            f"  3) 重新运行（dotenv 会自动加载根目录 .env）"
        )
    return value


def make_client(model: str = "deepseek-chat") -> OpenAIChatCompletionClient:
    """主 client。

    关键：用 `OpenAIChatCompletionClient`（chat-completions 协议），
    不是 `OpenAIChatClient`（默认走 /v1/responses，DeepSeek 不支持）。
    """
    return OpenAIChatCompletionClient(
        api_key=_require_env("DEEPSEEK_API_KEY", "DeepSeek 平台申请的 sk-xxx key"),
        base_url="https://api.deepseek.com/v1",
        model=model,
    )


def make_gemini_client() -> OpenAIChatCompletionClient:
    """Gemini OpenAI 兼容端点客户端。给 multi_provider pattern 用。"""
    return OpenAIChatCompletionClient(
        api_key=_require_env("GEMINI_API_KEY", "Google AI Studio 拿的 Gemini key"),
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        model="gemini-2.5-flash",
    )


# ---------------------------------------------------------------------------
# 共享 specialist agents（电影预制作场景）
# ---------------------------------------------------------------------------
def make_specialists(client: OpenAIChatCompletionClient):
    """4 个共享 specialist。设 require_per_service_call_history_persistence=True
    是 HandoffBuilder 的硬约束，对其他 builder 兼容。"""
    common = dict(require_per_service_call_history_persistence=True)
    return {
        "screenwriter": client.as_agent(
            name="screenwriter",
            description="电影编剧。把 logline 写成场景剧本片段。",
            instructions=(
                "你是好莱坞编剧。把输入的 logline 写成 1 个开场镜头剧本片段："
                "场景 heading + 动作 + 1 句对白。中文，<120 字，节奏紧凑。"
            ),
            **common,
        ),
        "shot_designer": client.as_agent(
            name="shot_designer",
            description="分镜师。把剧本场景拆成分镜表。",
            instructions=(
                "你是分镜师。读到剧本后输出 5 条分镜，格式："
                "S01 / 景别 / 机位 / 时长(s) / 视觉重点。中文，紧凑。"
            ),
            **common,
        ),
        "visual_researcher": client.as_agent(
            name="visual_researcher",
            description="视觉参考。给出焦段、色调、参考影片。",
            instructions=(
                "你是 DP。输出 5 条视觉要点：焦段 / 光比色调 / 调色 / "
                "参考影片 / 美术关键词。每条一行，<25 字。"
            ),
            **common,
        ),
        "critic": client.as_agent(
            name="critic",
            description="创意总监。读完所有产出，给 3 条修订建议。",
            instructions=(
                "你是创意总监。给读到的素材 3 条最锋利的修订建议，每条 ≤30 字。不要客套，不要复述原文。"
            ),
            **common,
        ),
    }


LOGLINE = "雨夜，一个赛博朋克侦探在霓虹街角的当铺里见到了死去 10 年的师父。"


# ---------------------------------------------------------------------------
# 打印工具
# ---------------------------------------------------------------------------
def banner(title: str) -> None:
    bar = "═" * 78
    print(f"\n{bar}\n  {title}\n{bar}")


def short(s: str, n: int = 220) -> str:
    s = str(s).replace("\n", " ⏎ ")
    return s if len(s) <= n else s[:n] + "…"


def summarize_payload(data) -> str:
    """把 MAF event data 字段（Message/AgentResponse/list）摘要成单行。"""
    if data is None:
        return "(empty)"
    if isinstance(data, str):
        return data.replace("\n", " ⏎ ")
    if isinstance(data, list):
        return " | ".join(summarize_payload(x) for x in data)
    if hasattr(data, "agent_response"):
        return summarize_payload(data.agent_response)
    if hasattr(data, "text") and data.text:
        return data.text.replace("\n", " ⏎ ")
    if hasattr(data, "messages") and data.messages:
        last = data.messages[-1]
        if hasattr(last, "text") and last.text:
            return last.text.replace("\n", " ⏎ ")
    return str(data).replace("\n", " ⏎ ")[:400]


def print_run_events(result, *, max_payload: int = 220) -> None:
    """打印 workflow 的执行事件流。MAF 把每一步都记下来。"""
    for ev in result:
        t = ev.type
        if t == "executor_invoked":
            print(f"  → invoke    {ev.executor_id}")
        elif t == "executor_completed":
            payload = summarize_payload(ev.data)
            print(f"  ← done      {ev.executor_id}: {payload[:max_payload]}")
        elif t == "superstep_started":
            print(f"  ── superstep #{getattr(ev, 'iteration', '?')}")


def print_final_output(result) -> None:
    outputs = result.get_outputs()
    print("\n  ── 最终输出 ──")
    for i, out in enumerate(outputs):
        print(f"  [{i}] {summarize_payload(out)[:500]}")
