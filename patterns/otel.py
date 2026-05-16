"""Pattern 13 · OpenTelemetry —— 生产可观测性

MAF 内置 OTel instrumentation，遵循 GenAI Semantic Conventions。
agent/chat/tool 调用自动产生 span，一行启用：

  configure_otel_providers(enable_console_exporters=True)

生产换 exporter：OTLP → Jaeger / Datadog / Honeycomb / Application Insights / Aspire

场景：多 agent 系统调试 / 成本归因 / SLA 监控 / 跨服务 trace
反场景：demo 本地脚本（JSON 输出爆）
"""

from __future__ import annotations

import asyncio

from agent_framework_orchestrations import SequentialBuilder

from common import LOGLINE, banner, make_client, make_specialists


async def main():
    banner("Pattern 13 · OPENTELEMETRY —— GenAI Semantic Conventions + console exporter")
    from agent_framework.observability import configure_otel_providers

    # 一行启用 OTel：console exporter 把 span 直接打到 stdout
    configure_otel_providers(
        enable_console_exporters=True,
        enable_sensitive_data=False,  # 生产 False，防 PII 泄漏
    )
    print("  ✓ OTel console exporter 已启用（span 会自动打到 stdout）")

    client = make_client()
    s = make_specialists(client)
    wf = SequentialBuilder(
        participants=[s["screenwriter"], s["critic"]],
    ).build()

    print("\n  ── 跑 writer → critic，OTel 自动捕获每一步 span ──")
    result = await wf.run(LOGLINE)
    print(f"\n  ✓ workflow 完成，events 数：{len(result)}")
    print("  ── 上方 console exporter 输出的就是 OTel span ──")
    print("  - gen_ai.operation.name=chat        ：每次 LLM 调用一个 span")
    print("  - gen_ai.operation.name=invoke_agent：每次 agent 调用一个 span")
    print("  - workflow.* / executor.*           ：workflow / executor 级别 span")


if __name__ == "__main__":
    asyncio.run(main())
