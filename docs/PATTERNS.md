# 16 个 Pattern · 详细参考

按类别组织。每个 pattern 给：**一句话定义 / 机制 / 典型场景 / 反场景 / 核心代码 / 期望输出**。

源文件：`patterns/<name>.py`，对应 `python3 -m patterns.<name>` 跑。

---

## §一 编排模式（5 个）

### 1. `sequential` · 顺序流水线

A → B → C，前一个 agent 的输出直接是下一个 agent 的输入。最朴素的编排。

- **场景**：文档处理流水线（OCR → 翻译 → 校对）/ 客服三段式 / 数据 ETL
- **反场景**：步骤独立（用 concurrent）/ 需要分支
- **API**：`SequentialBuilder(participants=[a, b, c]).build()`

```python
wf = SequentialBuilder(participants=[s["screenwriter"], s["shot_designer"], s["critic"]]).build()
result = await wf.run(LOGLINE)
```

---

### 2. `concurrent` · 并行 fan-out + 自动聚合

N 个 agent 同时接同一份输入，框架自动加 aggregator 汇总。

- **场景**：多视角分析 / 翻译质量 ensemble / 推荐多召回
- **反场景**：后一个依赖前一个（用 sequential）
- **API**：`ConcurrentBuilder(participants=[...]).build()`

```python
wf = ConcurrentBuilder(participants=[a, b, c]).build()
# 3 个 agent 同 superstep 启动，aggregator 自动出现在 superstep 2
```

---

### 3. `handoff` · 显式交棒

triage agent 看任务后调 handoff 工具把控制权 + 历史一并移交给 specialist。每条 handoff 边对应一个工具。

- **场景**：客服分流 / 多语言路由 / 销售线索分发
- **反场景**：路由规则简单（直接 if/else 省钱）
- **API**：`HandoffBuilder().with_start_agent().add_handoff()`

```python
wf = (HandoffBuilder(participants=[triage, *specialists])
      .with_start_agent(triage)
      .add_handoff(triage, specialists)
      .build())
```

---

### 4. `group_chat` · 多 agent 多轮会话

多 agent 共享 transcript，`selection_func` 决定下一个谁说话。max_rounds 防失控。

- **场景**：跨部门评审 / debate / writer ⇄ critic 联合编辑
- **反场景**：每轮谁说话固定（用 sequential）
- **API**：`GroupChatBuilder(selection_func=, max_rounds=N).build()`

```python
order = ["screenwriter", "critic"]
def round_robin(state): return order[state.current_round % len(order)]

wf = GroupChatBuilder(participants=[w, c], selection_func=round_robin, max_rounds=4).build()
```

---

### 5. `magentic` ⭐ · manager 动态规划（MAF 独家）

Microsoft Research 的 Magentic-One 方案。manager agent 维护任务台账 + 进度台账，边跑边决定下一个谁干，有 stall 检测、可选 plan review。

- **场景**：开放性研究 / 复杂故障诊断 / 跨领域综合
- **反场景**：流程明确（直接 sequential/handoff）/ 严格 SLA（成本难控）
- **API**：`MagenticBuilder(manager_agent=, max_round_count=, max_stall_count=).build()`

```python
wf = MagenticBuilder(
    participants=[writer, designer, researcher, critic],
    manager_agent=manager,
    max_round_count=8,      # ⚠️ 必设，成本上限
    max_stall_count=2,      # ⚠️ 必设，卡住几次终止
).build()
```

---

## §二 能力扩展（4 个）

### 6. `skills` · Anthropic 开放标准 SKILL.md

把"领域知识/工作流/脚本"打包成 SKILL.md 目录。agent 按需 4 阶段加载：
**advertise → load → read → run**。32 个产品已采纳（Claude/Codex/Cursor/MAF/...）。

- **场景**：公司规范库 / 行业 SOP / 跨框架复用
- **反场景**：知识量小（直接塞 instructions）
- **API**：`SkillsProvider(source=FileSkillsSource(skill_paths=...))` → context_providers

```python
provider = SkillsProvider(
    source=FileSkillsSource(skill_paths=skill_dir, script_runner=my_runner),
)
agent = client.as_agent(..., context_providers=[provider])
```

资源目录结构（本工程 `skills/shot-list-spec/`）：

```
shot-list-spec/
├── SKILL.md              # YAML frontmatter + 规范文本
├── references/example.md # 参考样例
└── scripts/validate.py   # 可执行脚本
```

---

### 7. `tools_and_mcp` · 自定义工具 + 远程 MCP server 混挂

MAF 把"工具"统一抽象成 `tools=[...]`：自定义 Python 函数和 MCP server 混在一起，agent 感知不到差别。

- **场景**：业务工具 + 外部 MCP（GitHub/数据库/浏览器）
- **反场景**：工具数 > 30（分组到 specialist 用 handoff）
- **API**：`tools=[fn1, fn2, MCPStreamableHTTPTool(...)]`

```python
def my_tool(x: int) -> dict:   # docstring 自动变 description
    """计算..."""
    return {...}

deepwiki = MCPStreamableHTTPTool(
    name="deepwiki",
    url="https://mcp.deepwiki.com/mcp",  # 公开 MCP server，无需 key
)

agent = client.as_agent(..., tools=[my_tool, deepwiki])
```

---

### 8. `agent_as_mcp_server` · 把 agent 反向暴露为 MCP 工具

`agent.as_mcp_server()` 把你的 agent 变成 MCP server，任何 MCP 客户端（Claude Code / Cursor / Codex / Gemini CLI）都能调它。

- **场景**：把内部 agent 卖给外部团队 / 给 ChatGPT 桌面版做 plugin
- **反场景**：只本进程内用（直接函数调用即可）
- **API**：`agent.as_mcp_server(server_name=, version=)` → MCP Server 对象

```python
server = critic.as_mcp_server(server_name="critic-mcp", version="1.0.0")

# 生产用 stdio / streamable_http 跨进程；本 demo 用 in-memory
from mcp.shared.memory import create_connected_server_and_client_session
async with create_connected_server_and_client_session(server) as session:
    result = await session.call_tool("critic", arguments={"task": "..."})
```

---

### 9. `a2a` · 跨框架 agent 互操作（Linux Foundation 标准）

Google 提交的 Agent2Agent 协议 v1.2，150+ 组织生产用，2026 互操作事实标准。MAF 用 `A2AExecutor` 暴露 server，用 `A2AAgent(url=)` 包客户端。

- **场景**：跨团队/跨框架 agent 互通 / 给 partner 暴露 agent 服务
- **反场景**：本地单进程（HTTP 多余开销）
- **API**：a2a-sdk 1.0 用 route factory 拼 Starlette

```python
# Server：A2AExecutor + Starlette routes
request_handler = DefaultRequestHandler(
    agent_executor=A2AExecutor(critic),
    task_store=InMemoryTaskStore(),
    agent_card=agent_card,
)
routes = create_agent_card_routes(agent_card) + create_jsonrpc_routes(request_handler, rpc_url=...)
asgi_app = Starlette(routes=routes)

# Client：A2AAgent
remote = A2AAgent(name=..., url=base_url, http_client=httpx.AsyncClient(trust_env=False))
r = await remote.run("...")
```

⚠️ macOS 必须 `trust_env=False`，详见 [known-issues §8](known-issues.md#8-a2a--macos-系统-proxy--502-bad-gateway)。

---

## §三 生产工程（5 个）

### 10. `checkpointing` · 长任务断点续跑

每个 superstep 自动序列化状态到 storage。跨进程重启可恢复。

- **场景**：6 小时任务 OOM 不丢前 5 小时 / 服务滚动重启 / 跨地域容灾
- **反场景**：任务 < 1 分钟（落盘开销大于价值）
- **API**：`FileCheckpointStorage(path)` → `wf.run(checkpoint_id=, checkpoint_storage=)`

```python
storage = FileCheckpointStorage(storage_path=ckpt_dir)
wf = SequentialBuilder(participants=[...], checkpoint_storage=storage).build()
await wf.run(LOGLINE)
# 跑完后任意一个 ckpt 都能恢复：
cks = await storage.list_checkpoints(workflow_name=wf.name)
r = await wf.run(None, checkpoint_id=cks[-1].checkpoint_id, checkpoint_storage=storage)
```

生产 backend 换 PostgresSaver / Azure Cosmos / 自定义。

---

### 11. `hitl` ⭐ · 人在回路审批（坑最多的 pattern）

**两层抽象**：
- Agent 层：`SkillsProvider(require_script_approval=True)` / `@tool(approval_mode="always_require")`
- Workflow 层：`ctx.request_info()` + `workflow.run(responses={...})`

**核心修复**（详见 [known-issues §5](known-issues.md#5--hitl-approval-续跑-bug核心修复)）：

```python
# ⭐ 必须加 InMemoryHistoryProvider（stateless chat-completions 协议下持久化历史）
context_providers=[
    skills_provider,
    InMemoryHistoryProvider("hitl-history", load_messages=True),
],

# ⭐ HITL 循环里逐个 approval 单独 run（不是 list 一次性）
while response.user_input_requests:
    for req in response.user_input_requests:
        approval = req.to_function_approval_response(approved=True)
        response = await agent.run(approval, session=session)
```

- **场景**：金融审批 / prod 部署 gate / 合规审查
- **反场景**：低频高风险用，别高频低风险用

---

### 12. `middleware` · 3 层拦截器

| 层 | 用途 | 装饰器 |
| --- | --- | --- |
| AgentMiddleware | 限流 / 审计 / 敏感词阻断（turn 级别） | `@agent_middleware` |
| ChatMiddleware | 注入检测 / token 估算 / 灰度（model 级别） | `@chat_middleware` |
| FunctionMiddleware | 输入校验 / 缓存 / 权限（tool 级别） | `@function_middleware` |

- **场景**：安全 / 计量 / 性能 / 合规
- **反场景**：单点逻辑（直接写 prompt 或 tool 里）
- **⚠️ 必须用 decorator**（`from __future__ import annotations` 让运行时无法推断类型）

```python
@agent_middleware
async def audit_mw(context: AgentContext, call_next) -> None:
    if "敏感词" in context.messages[-1].text:
        return                              # 不调 call_next() = 短路
    await call_next()

agent = client.as_agent(..., middleware=[audit_mw, chat_mw, fn_mw])
```

---

### 13. `otel` · OpenTelemetry 可观测性

MAF 内置 OTel，遵循 GenAI Semantic Conventions。一行启用：

```python
from agent_framework.observability import configure_otel_providers
configure_otel_providers(enable_console_exporters=True, enable_sensitive_data=False)
```

生产换 exporter → Jaeger / Datadog / Honeycomb / Application Insights / Aspire。

- **场景**：多 agent 调试 / 成本归因 / SLA 监控 / 跨服务 trace
- **反场景**：本地脚本（JSON 输出爆）

---

### 14. `memory` · 跨 session 持久化记忆

`MemoryContextProvider` 设计跟 Claude Code memory 一样：MEMORY.md + topics/ + transcripts/。extraction_prompt 自动从对话抽 durable facts。

- **场景**：个人助理记偏好 / CRM 记客户历史 / 编程助理记项目约定
- **反场景**：一次性任务 / 隐私敏感
- **API**：`MemoryContextProvider(store=MemoryFileStore(...))`

```python
store = MemoryFileStore(base_path=mem_dir, owner_state_key="user-001")
provider = MemoryContextProvider(store=store)

agent = client.as_agent(..., context_providers=[provider])
session = agent.create_session()
session.state["user-001"] = "user-001"    # ⚠️ 必填，否则 RuntimeError
```

生产 backend 换 Mem0 / Redis / Neo4j / Foundry。

---

## §四 工程化（2 个）

### 15. `declarative` · YAML 配置驱动

把 workflow 拓扑搬到 YAML：业务规则版本化 / code review / 跨 Python/.NET / 低代码后端。

- **场景**：业务规则常变 / 多环境配置 / 低代码平台
- **反场景**：流程稳定且复杂（YAML 表达力有限）
- **API**：`WorkflowFactory(agents=..., tools=...).create_workflow_from_yaml_path(...)`

```yaml
kind: Workflow
trigger:
  kind: OnConversationStart
  id: critic_review
  actions:
    - kind: InvokeAzureAgent
      agent: { name: Critic }      # lookup factory.agents 字典
      input: { messages: =Workflow.Inputs.input }
      output: { response: Local.review }
    - kind: SendActivity
      activity: { text: =Local.review }
```

```python
factory = WorkflowFactory(agents={"Critic": critic_agent})
workflow = factory.create_workflow_from_yaml_path("critic_workflow.yaml")
async for event in workflow.run(prompt, stream=True):
    if event.type == "output": ...
```

---

### 16. `multi_provider` · 多 LLM provider 混编

MAF 第一方支持 Foundry / Azure OpenAI / OpenAI / Claude / Bedrock / Gemini / Ollama。同一 builder 内各 agent 可绑不同 client，无胶水代码。

- **场景**：成本优化（小模型 + 大模型组合）/ 能力组合 / 反 vendor-lock / ensemble
- **反场景**：单一 provider 已够用
- **API**：每个 agent 用不同 client 工厂

```python
ds_client = OpenAIChatCompletionClient(api_key=..., base_url="https://api.deepseek.com/v1", ...)
gemini_client = OpenAIChatCompletionClient(api_key=..., base_url="...gemini openai-compat...", ...)

writer = ds_client.as_agent(...)
critic = gemini_client.as_agent(...)
wf = SequentialBuilder(participants=[writer, critic]).build()    # 平权混编
```
