# 安全策略

## 支持的版本

本项目是参考实现，永远只维护 `main` 分支的最新提交。如果你 fork 后跑在生产，请自行评估并固定版本。

| 版本 | 是否接收安全修复 |
| --- | --- |
| `main` (latest) | ✅ |
| 其它 | ❌ |

## 如何上报漏洞

**请不要在公开 issue 中描述漏洞细节。**

请使用以下私密渠道（按推荐顺序）：

1. **GitHub Security Advisory（首选）**：
   - 仓库页 → **Security** 选项卡 → **Report a vulnerability** 按钮
   - 直链：<https://github.com/XiyangTao/microsoft-agent-framework-reference/security/advisories/new>
   - 这是 GitHub 原生的端到端加密私密通道，不需要任何额外账号。

2. **邮件兜底**：若你不便使用 GitHub Advisory（例如账户受限），可邮件至 maintainer
   公开 profile 上的邮箱（<https://github.com/XiyangTao>）。请在主题前缀加 `[security]`。

请包含：
- 漏洞类型 / 影响面
- 复现步骤（最小化）
- 受影响的 commit hash
- 可选：修复方案建议

我们会在 **5 个工作日内** 给出初步响应。

## 范围

由于本工程主要是 **教学性 demo + 调外部 LLM 的样例代码**，常见的安全相关关注点：

- **API key 泄漏**：所有 key 走 `.env`，不要硬编码进代码。`.env` 已在 `.gitignore` 中。
- **prompt injection**：本工程的 sample 默认接受任意输入。生产用请加 input sanitization（参考 `patterns/middleware.py` 的敏感词阻断模式）。
- **MCP / A2A 远程调用**：默认配置是 localhost 闭环，生产配 endpoint 时请加 mTLS 或 token。
- **HITL approval bypass**：见 `docs/known-issues.md` 第 5 条，approval 流程绕过 = 严重 bug。

**不在范围**：
- 用户自己 fork 后修改导致的安全问题
- 上游 `agent-framework` / `a2a-sdk` / `mcp` 等依赖本身的漏洞（请上报到对应仓库）
