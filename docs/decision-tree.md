# 选型决策树 · 按业务问题倒推 pattern

```
你的核心问题是什么？
│
├─ 多个 agent 怎么协作？        → §一 编排模式
│   ├─ 步骤固定明确             → sequential
│   ├─ 步骤独立可并行           → concurrent
│   ├─ 一开始要分流             → handoff
│   ├─ 多视角讨论               → group_chat
│   └─ 开放性、不知道步骤       → magentic ⭐
│
├─ agent 需要扩展能力？         → §二 能力扩展
│   ├─ 标准化复用知识包         → skills
│   ├─ 接业务函数 + 外部服务    → tools_and_mcp
│   ├─ 把 agent 卖给别的系统    → agent_as_mcp_server
│   └─ 跨框架协同               → a2a
│
├─ 要上生产？                   → §三 生产工程
│   ├─ 任务时间长               → checkpointing
│   ├─ 有敏感操作               → hitl
│   ├─ 横切逻辑（计量/限流/审计）→ middleware
│   ├─ 调试 + 监控              → otel
│   └─ 跨 session 记住用户      → memory
│
└─ 工程化部署？                 → §四 工程化
    ├─ 业务流程要版本化/低代码  → declarative
    └─ 多模型混搭/反 lock-in    → multi_provider
```

## 90% 真实项目的最小生产闭环

```
sequential（或 handoff/magentic）
   + tools_and_mcp（业务工具 + 外部服务）
   + middleware（计量/审计/敏感词）
   + otel（可观测）
   + checkpointing（任务恢复）
   + hitl（敏感操作 gate）
```

剩下 5 个按业务需要逐个加：
- **concurrent / group_chat**：有具体多视角/并发需求
- **skills**：知识包需要跨场景复用
- **a2a / agent_as_mcp_server**：跨框架/跨团队 agent 互通
- **memory**：跨 session 记住用户
- **declarative**：低代码/配置驱动
- **multi_provider**：成本优化或反 vendor-lock

## 反模式（不要乱用）

| Pattern | 别用的场景 |
| --- | --- |
| sequential | 步骤其实独立（白白等串行） |
| concurrent | 后一个依赖前一个（用 sequential） |
| handoff | 路由规则简单（直接 if/else 省钱） |
| group_chat | 每轮谁说话固定（用 sequential） |
| **magentic** | **流程明确可枚举（直接编排，避免成本失控）** |
| skills | 知识量小（直接塞 instructions） |
| tools_and_mcp | 工具数 > 30（分组到 specialist 用 handoff） |
| agent_as_mcp_server | 只本进程内用（直接函数调用） |
| a2a | 本地单进程内（HTTP 多余开销） |
| checkpointing | 任务 < 1 分钟（落盘开销大于价值） |
| hitl | 低风险高频操作（频繁 gate 用户会疯） |
| middleware | 单点逻辑（直接写在 prompt 或 tool 里） |
| otel | demo / 本地脚本（JSON 输出爆） |
| memory | 一次性任务 / 隐私敏感 |
| declarative | 流程稳定且复杂（YAML 表达力有限） |
| multi_provider | 单一 provider 已够用（多家维护成本高） |
