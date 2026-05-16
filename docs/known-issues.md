# 已知兼容性坑 · 踩坑速查

所有这些坑都已经在本工程的代码里**绕过**或**修复**过了，列出来方便理解 / 排查类似问题。

## 1. OpenAIChatClient vs OpenAIChatCompletionClient

**症状**：DeepSeek 返回 404 / "Not Found"。

**根因**：`agent_framework.openai.OpenAIChatClient` 默认走 `/v1/responses`（OpenAI Responses API），DeepSeek 只支持 `/v1/chat/completions`。

**修复**：用 `OpenAIChatCompletionClient`（chat-completions 协议）。

```python
# ❌ 错误：默认走 Responses API
from agent_framework.openai import OpenAIChatClient
client = OpenAIChatClient(api_key=..., base_url="https://api.deepseek.com/v1", ...)

# ✅ 正确
from agent_framework.openai import OpenAIChatCompletionClient
client = OpenAIChatCompletionClient(api_key=..., base_url="https://api.deepseek.com/v1", ...)
```

适用：DeepSeek、Gemini OpenAI 兼容端点、其它非 OpenAI 提供商。

---

## 2. HandoffBuilder 强制要求

**症状**：`ValueError: require_per_service_call_history_persistence=True must be set`

**修复**：所有作为 HandoffBuilder 参与者的 agent 都要设这个参数。

```python
agent = client.as_agent(
    name="...",
    instructions="...",
    require_per_service_call_history_persistence=True,   # ← HandoffBuilder 硬要求
)
```

其它 Builder 不强制，但加上也无害——我们的 `common.make_specialists()` 默认全部带上。

---

## 3. GroupChatBuilder 必须有 selector

**症状**：`ValueError: No orchestrator has been configured`

**修复**：传 `selection_func`（最便宜）或 `orchestrator_agent`（让 LLM 决定）。

```python
# 最便宜：纯代码轮询
order = ["writer", "critic"]
def round_robin(state) -> str:
    return order[state.current_round % len(order)]

wf = GroupChatBuilder(participants=[w, c], selection_func=round_robin, max_rounds=4).build()
```

---

## 4. Magentic 必须设上限

**症状**：成本失控（manager 反复迭代）。

**修复**：必设 `max_round_count` + `max_stall_count`。

```python
wf = MagenticBuilder(
    participants=[...],
    manager_agent=manager,
    max_round_count=8,
    max_stall_count=2,
).build()
```

---

## 5. ⭐ HITL approval 续跑 bug（核心修复）

**症状**：`agent.run(approval_response, session=session)` 续跑撞 400：
- DeepSeek："tool message must follow tool_calls"
- Gemini："function_response.name cannot be empty"

**根因**：`OpenAIChatCompletionClient` 是 **stateless chat-completions 协议**，MAF session 默认**不替你管 message 历史**。续跑请求只发 `[system, tool]` 不带前置 assistant tool_calls，撞 OpenAI Chat Completions spec 硬约束。

**修复**：显式加 `InMemoryHistoryProvider(load_messages=True)` 作为 context provider。

```python
from agent_framework import InMemoryHistoryProvider

agent = client.as_agent(
    name="...",
    instructions="...",
    context_providers=[
        skills_provider,
        InMemoryHistoryProvider("hitl-history", load_messages=True),  # ⭐
    ],
)
```

**+** for 循环里**逐个** approval 单独发，不要 list 一次性发：

```python
while response.user_input_requests:
    for req in response.user_input_requests:
        approval = req.to_function_approval_response(approved=True)
        response = await agent.run(approval, session=session)   # 单个发！
```

两者**缺一不可**。Stateful 协议（FoundryChatClient / OpenAI Responses API）不需要这个 fix。

来源：MAF 官方文档 ["Chat History Storage Patterns"](https://devblogs.microsoft.com/agent-framework/chat-history-storage-patterns-in-microsoft-agent-framework/)。

---

## 6. Middleware 类型推断失败

**症状**：`MiddlewareException: Cannot determine middleware type`

**根因**：`from __future__ import annotations` 让类型注解变 string，框架运行时推不出 `AgentContext` / `ChatContext` / `FunctionInvocationContext`。

**修复**：用 decorator 显式标注类型。

```python
from agent_framework import agent_middleware, chat_middleware, function_middleware

@agent_middleware                                 # ⭐ 必须 decorator
async def audit_mw(context: AgentContext, call_next) -> None:
    ...
```

---

## 7. MemoryFileStore.owner_state_key 必须设

**症状**：`RuntimeError: MemoryFileStore requires session.state['user-001'] to be set`

**修复**：跑 agent 前给 session.state 设值。

```python
session = agent.create_session()
session.state["user-001"] = "user-001"      # ⭐ MemoryFileStore 强制
await agent.run("...", session=session)
```

`user-001` 是 `MemoryFileStore(owner_state_key="user-001")` 里指定的 key，告诉框架"这是谁的 memory"。

---

## 8. A2A + macOS 系统 proxy = 502 Bad Gateway

**症状**：A2A client 调本机 server 返回 502。

**根因**：macOS 系统级 PAC / proxy 配置让 httpx 把 `127.0.0.1` 请求也送到 proxy。

**修复**：所有 httpx client 显式 `trust_env=False`。

```python
http = httpx.AsyncClient(timeout=60.0, trust_env=False)   # ⭐
resolver = A2ACardResolver(httpx_client=http, base_url=base_url)

# A2AAgent 也要传
remote = A2AAgent(name=..., url=..., http_client=http)
```

---

## 9. a2a-sdk 1.0 重大 API 变化

**症状**：`from a2a.server.apps import A2AStarletteApplication` ImportError。

**根因**：a2a-sdk 1.0 删了 wrapper class，改用 route factory。

**修复**：

```python
# v1.0：用 route factory
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from starlette.applications import Starlette

routes = []
routes.extend(create_agent_card_routes(agent_card))
routes.extend(create_jsonrpc_routes(handler, rpc_url="/api/v1/jsonrpc/"))
asgi_app = Starlette(routes=routes)
```

附带变化：
- `AgentCard.url` 移到 `AgentInterface.url`，用 `supported_interfaces=[...]`
- `DefaultRequestHandler` 现在要传 `agent_card=` 参数

---

## 10. Skills script_runner 真实 API

**症状**：`AttributeError: 'FileSkillScript' object has no attribute 'path'`

**根因**：误判 `script.path` 属性名。

**修复**：

```python
def python_subprocess_runner(skill, script, args=None):
    # 真实属性：
    #   skill.path           skill 根目录
    #   script.full_path     脚本绝对路径
    #   script.name          脚本名
    script_path = getattr(script, "full_path", None) or (Path(skill.path) / script.name)
    ...
```

---

## 11. patterns/concurrent.py 跟标准库冲突

**症状**：`ImportError: cannot import name 'iscoroutine' from partially initialized module 'asyncio'` 循环导入。

**根因**：直接 `python3 patterns/sequential.py` 时 Python 把 `patterns/` 加进 sys.path[0]，asyncio 想 `import concurrent.futures` 时找到了 `patterns/concurrent.py`。

**修复**：用 `python3 -m patterns.sequential` 运行。这样 sys.path[0]=cwd（PROJECT_ROOT），不污染 patterns/。

```bash
# ❌ 错误
python3 patterns/sequential.py

# ✅ 正确
python3 -m patterns.sequential
```

---

## 12. tools_and_mcp 退出时 cancel scope RuntimeError（无害）

**症状**：`python3 -m patterns.tools_and_mcp` 跑完产出完整制作计划、`exit code 0`，但 stderr 末尾出现一段 traceback：

```
an error occurred during closing of asynchronous generator <async_generator object streamable_http_client …>
RuntimeError: Attempted to exit cancel scope in a different task than it was entered in
+ BaseExceptionGroup: unhandled errors in a TaskGroup
```

**根因**：`mcp.client.streamable_http` 1.27 + anyio 4.x + Python 3.12 的关闭顺序兼容性问题，发生在 MCP HTTP client teardown 阶段，**功能完全正常**。同类异常在多个上游 issue 已被讨论（mcp-python 的 `streamable_http` task group cancel scope race）。

**修复**：无需做任何事。

- ✅ 退出码 0，pattern 正确执行完毕
- ✅ `scripts/run_all.py` 仍然把它标为 OK
- 等 mcp / anyio 升级到 race 修复版本后这条 noise 会自然消失

如果不想看到 traceback：
```python
# 在 patterns/tools_and_mcp.py 末尾，可选地用 contextlib.suppress 包裹 client 退出
# 但这会掩盖将来真实的 teardown 问题，**不建议**默认开启。
```

参考：upstream `modelcontextprotocol/python-sdk` 与 `agronholm/anyio` 各有相关 issue。

