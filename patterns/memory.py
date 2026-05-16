"""Pattern 14 · Memory —— 跨 session 持久化偏好/事实

MemoryContextProvider 设计跟 Claude Code memory 几乎一样：
  - MEMORY.md 索引 + topics/ 主题目录 + transcripts/ 原始对话
  - extraction_prompt 自动从对话抽取 durable facts/preferences
  - consolidation_prompt 定期合并去重

生产 store 可换 Mem0 / Redis / Neo4j / Foundry Agent Service。

注意：MemoryFileStore.owner_state_key 必须在 session.state 里有值，
否则报 RuntimeError: requires session.state['xxx'] to be set。

场景：个人助理记偏好 / CRM 记客户历史 / 编程助理记项目约定
反场景：一次性任务 / 隐私敏感
"""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

from agent_framework import MemoryContextProvider, MemoryFileStore

from common import LOGLINE, banner, make_client


async def main():
    banner("Pattern 14 · MEMORY —— 跨 session 偏好持久化（MemoryFileStore + 自动抽取）")
    mem_dir = Path(tempfile.mkdtemp(prefix="maf_mem_"))
    print(f"  📁 memory 存储：{mem_dir}")

    def make_memory_provider():
        """每次创建新 provider 实例，共享同一个 base_path。"""
        store = MemoryFileStore(
            base_path=mem_dir,
            owner_state_key="user-001",  # 必填：标识"谁的 memory"
        )
        return MemoryContextProvider(
            store=store,
            recent_turns=0,
        )

    client = make_client()

    # Round 1：让 agent 记住用户偏好 ──────────────────────────────────
    print("\n  ── Round 1：告诉 agent 一些 durable preference ──")
    agent1 = client.as_agent(
        name="writer_round1",
        instructions="你是编剧。听用户偏好后简短回复你记住了，不要写剧本。",
        context_providers=[make_memory_provider()],
    )
    session1 = agent1.create_session()
    session1.state["user-001"] = "user-001"  # MemoryFileStore 要求
    r1 = await agent1.run(
        "记住我的偏好：我偏爱 film noir 风格，绝不要温馨结局，对白必须冷峻。",
        session=session1,
    )
    print(f"  agent: {(r1.text or '?')[:120]}")

    print("\n  ── memory 目录内容 ──")
    for p in sorted(mem_dir.rglob("*")):
        if p.is_file():
            size = p.stat().st_size
            print(f"    📄 {p.relative_to(mem_dir)}  ({size} bytes)")

    # Round 2：新 agent 实例 + 同一 memory store ──────────────────────
    print("\n  ── Round 2：新 agent + 同一 memory store，问它写剧本 ──")
    agent2 = client.as_agent(
        name="writer_round2",
        instructions="你是编剧。给 logline 写一段开场，<150 字。",
        context_providers=[make_memory_provider()],
    )
    session2 = agent2.create_session()
    session2.state["user-001"] = "user-001"  # 同 owner，取 Round 1 偏好
    r2 = await agent2.run(
        f"给这个 logline 写一段开场，logline：{LOGLINE}",
        session=session2,
    )
    print(f"\n  agent: {(r2.text or '?')[:600]}")
    print(f"\n  💾 memory 文件仍在：{mem_dir}")


if __name__ == "__main__":
    asyncio.run(main())
