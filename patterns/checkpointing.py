"""Pattern 10 · Checkpointing & Hydration —— 长任务断点续跑

每个 superstep 结束自动序列化状态到 storage：
  - executor states / messages in transit / shared state / pending HITL requests
工作流可跨进程重启恢复：用 checkpoint_id 把任意历史 ckpt 当起点继续。

生产 backend：PostgresSaver / Azure Cosmos / 自定义。本 demo 用 FileCheckpointStorage。

场景：6 小时数据任务 OOM 不丢前 5 小时 / 服务滚动重启 / 跨地域容灾
反场景：任务 < 1 分钟（落盘开销大于价值）
"""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

from agent_framework import FileCheckpointStorage
from agent_framework_orchestrations import SequentialBuilder

from common import LOGLINE, banner, make_client, make_specialists, print_final_output, print_run_events


async def main():
    banner("Pattern 10 · CHECKPOINTING —— 自动每个 superstep 存档 + 跨进程恢复")

    ckpt_dir = Path(tempfile.mkdtemp(prefix="maf_ckpt_"))
    storage = FileCheckpointStorage(storage_path=ckpt_dir)
    print(f"  📁 checkpoint 存储：{ckpt_dir}")

    # Phase 1：原始 "进程" ────────────────────────────────────────────
    print("\n  ── Phase 1：跑 writer → critic，每 superstep 自动落盘 ──")
    client = make_client()
    s = make_specialists(client)
    wf1 = SequentialBuilder(
        participants=[s["screenwriter"], s["critic"]],
        checkpoint_storage=storage,
    ).build()
    workflow_name = wf1.name
    print(f"  workflow name = {workflow_name}")
    r1 = await wf1.run(LOGLINE)
    print(f"  run-1 events 数：{len(r1)}")

    cks = await storage.list_checkpoints(workflow_name=workflow_name)
    print(f"\n  📦 已保存 {len(cks)} 个 checkpoint（每个 superstep 一份）：")
    for i, c in enumerate(cks):
        msg_n = len(c.messages) if c.messages else 0
        print(
            f"    [{i}] id={c.checkpoint_id[:8]}…  iter={c.iteration_count}  "
            f"messages={msg_n}  ts={c.timestamp}"
        )

    if len(cks) < 2:
        print("  ⚠️  checkpoint 不足 2 个，跳过恢复演示")
        return

    # Phase 2：模拟"新进程"，挑一个中间 ckpt 接着跑 ──────────────────
    mid = cks[len(cks) // 2]
    print(
        f"\n  ── Phase 2：模拟新进程，从中间 checkpoint "
        f"{mid.checkpoint_id[:8]}… (iter={mid.iteration_count}) 恢复 ──"
    )
    client2 = make_client()
    s2 = make_specialists(client2)
    wf2 = SequentialBuilder(participants=[s2["screenwriter"], s2["critic"]]).build()

    r2 = await wf2.run(
        None,
        checkpoint_id=mid.checkpoint_id,
        checkpoint_storage=storage,
    )
    print(f"  恢复后 events 数：{len(r2)}")
    print_run_events(r2, max_payload=200)
    print_final_output(r2)
    print(f"\n  💾 checkpoint 文件仍在：{ckpt_dir}（生产换 Postgres/Cosmos）")


if __name__ == "__main__":
    asyncio.run(main())
