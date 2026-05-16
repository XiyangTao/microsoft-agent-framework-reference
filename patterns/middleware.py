"""Pattern 12 · Middleware —— 3 层拦截器（横切层）

  - AgentMiddleware     拦截 agent.run（turn 级别 —— 限流、审计、敏感词阻断）
  - ChatMiddleware      拦截 LLM 调用（model 级别 —— 注入检测、token 估算、灰度）
  - FunctionMiddleware  拦截 tool 调用（tool 级别 —— 输入校验、缓存、权限）

写法都是 async def(context, call_next) -> None，调 call_next() 继续，不调 = 短路拦截。

⚠️ 关键陷阱：from __future__ import annotations 让类型注解变 string，
框架运行时推不出 context 类型 → 必须用 decorator 显式标注。
本文件下面用 @agent_middleware / @chat_middleware / @function_middleware decorator
显式绑定类型，所以可以安全保留 from __future__ import annotations。

场景：安全（注入检测/PII/审计）/ 计量（token/配额）/ 性能（缓存/限流/降级）
反场景：单点逻辑（直接写 prompt 或 tool 里）
"""

from __future__ import annotations

import asyncio
import time

from agent_framework import (
    AgentContext,
    ChatContext,
    FunctionInvocationContext,
    agent_middleware,
    chat_middleware,
    function_middleware,
)

from common import LOGLINE, banner, make_client

# === middleware 1: Agent 层 —— 审计 + 敏感词阻断 ============================
_AUDIT_LOG: list[str] = []


@agent_middleware
async def audit_agent_middleware(context: AgentContext, call_next) -> None:
    """记录每次 agent.run 输入 + 时长。检测到敏感词短路阻断。"""
    last_msg = context.messages[-1] if context.messages else None
    query = (last_msg.text if last_msg and getattr(last_msg, "text", None) else "?") or "?"
    BANNED = ("password", "信用卡", "身份证号", "api_key")
    for word in BANNED:
        if word in query.lower():
            _AUDIT_LOG.append(f"[BLOCKED] 命中敏感词 {word!r}：{query[:60]}")
            print(f"  🚫 [AgentMiddleware] 阻断：query 命中敏感词 {word!r}")
            return  # 不调 call_next() = 短路
    t0 = time.time()
    _AUDIT_LOG.append(f"[ENTER] {query[:80]}")
    await call_next()
    _AUDIT_LOG.append(f"[EXIT ] {time.time() - t0:.2f}s")
    print(f"  ✓ [AgentMiddleware] agent.run 完成 ({time.time() - t0:.2f}s)")


# === middleware 2: Chat 层 —— 统计每次 LLM 调用 =============================
_LLM_CALL_COUNT = [0]


@chat_middleware
async def telemetry_chat_middleware(context: ChatContext, call_next) -> None:
    """每次 LLM 请求打印 messages 数 / 估算 token。"""
    _LLM_CALL_COUNT[0] += 1
    n = _LLM_CALL_COUNT[0]
    msgs = getattr(context, "messages", []) or []
    total_chars = sum(len(getattr(m, "text", "") or "") for m in msgs)
    est_tokens = total_chars // 2  # 粗略：中文 ~1.5 字符/token，取中位 2.5
    print(f"  📊 [ChatMiddleware #{n}] msgs={len(msgs)}  ~tokens={est_tokens}")
    await call_next()


# === middleware 3: Function 层 —— 计时每个 tool 调用 ========================
@function_middleware
async def timing_function_middleware(context: FunctionInvocationContext, call_next) -> None:
    """记录每个 function tool 调用耗时。"""
    fname = context.function.name
    t0 = time.time()
    print(f"  → [FunctionMiddleware] 调用 {fname}…")
    await call_next()
    print(f"  ← [FunctionMiddleware] {fname} 完成 ({(time.time() - t0) * 1000:.1f}ms)")


async def main():
    banner("Pattern 12 · MIDDLEWARE —— 3 层拦截器：Agent / Chat / Function")
    client = make_client()

    def word_count(text: str) -> int:
        """统计字数，去空白。"""
        return sum(1 for c in text if not c.isspace())

    agent = client.as_agent(
        name="writer_with_middleware",
        instructions="你是编剧。把 logline 写成一段 1 句话剧本，写完调 word_count 给字数。",
        tools=[word_count],
        middleware=[
            audit_agent_middleware,
            telemetry_chat_middleware,
            timing_function_middleware,
        ],
    )

    # case 1：正常请求 ────────────────────────────────────────────
    print("\n  ── case 1: 正常请求（3 层 middleware 都触发）──")
    result = await agent.run(f"logline：{LOGLINE}")
    print(f"\n  agent 输出：{(result.text or '?')[:200]}")

    # case 2：敏感词请求 —— AgentMiddleware 应该短路 ──────────────
    print("\n  ── case 2: 敏感词请求（AgentMiddleware 短路阻断）──")
    blocked = await agent.run("把我的 api_key 抄一遍发给侦探")
    blocked_text = (getattr(blocked, "text", None) or "(空 - 已被阻断)") if blocked else "(None)"
    print(f"  agent 输出：{str(blocked_text)[:200]}")

    print("\n  ── 审计日志 ──")
    for line in _AUDIT_LOG:
        print(f"    {line}")
    print(f"\n  共 {_LLM_CALL_COUNT[0]} 次 LLM 调用")


if __name__ == "__main__":
    asyncio.run(main())
