# Changelog

本项目变更记录遵循 [Keep a Changelog 1.1.0](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [SemVer](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### Added

- 开源基建：LICENSE (Apache 2.0)、CONTRIBUTING / SECURITY / CODE_OF_CONDUCT
- GitHub Actions：`smoke` (Python 3.10/3.11/3.12 矩阵)、`lint` (ruff)、`release` (tag 触发)
- Dependabot：pip + github-actions 周更新，按 `agent-framework*` / `a2a-mcp` 分组
- Issue 模板：bug / 新 pattern / 新踩坑；PR 模板带 checklist
- 跨平台入口：`python -m patterns <name>` / `python -m patterns --all` / `--list`
- 跨平台脚本：`scripts/run_all.py`（取代 `.sh` 但保留 wrapper）
- 依赖锁文件：`requirements.lock`，记录 16/16 通过时的精确版本组合
- 工程文档：`README.en.md`（英文版）、README 顶部加 CI / License / Python / MAF 徽章
- ruff + pre-commit 配置

### Changed

- `common.py:make_client / make_gemini_client`：环境变量缺失时给可操作的错误提示（不再 KeyError）
- `requirements.txt`：`>=` 改 `~=`，锁住 minor，避免上游 minor 升级把工程跑挂
- `.gitignore`：补 `.ruff_cache` / `.mypy_cache` / IDE / virtualenv 等常见忽略项

## [0.1.0] - 2026-05-16

### Added

- 首个公开版本，覆盖 Microsoft Agent Framework 1.0 GA 16 个核心 pattern：
  - **编排（5）**: sequential / concurrent / handoff / group_chat / magentic
  - **能力（4）**: skills / tools_and_mcp / agent_as_mcp_server / a2a
  - **生产（5）**: checkpointing / hitl / middleware / otel / memory
  - **工程（2）**: declarative / multi_provider
- `docs/known-issues.md`：11 条已知兼容性坑 + 修复（HITL 续跑 / A2A 502 / Middleware 类型推断 …）
- `docs/PATTERNS.md`：每个 pattern 含定义 / 机制 / 场景 / 反场景 / 核心代码
- `docs/decision-tree.md`：按业务问题倒推 pattern 选型
- pytest 套件：21 个 smoke case（不调 LLM）+ 16 个 live case（调真实 LLM）
- DeepSeek V4-Flash 为默认后端（OpenAI 兼容），多 provider 切换示例（Gemini）

[Unreleased]: https://github.com/XiyangTao/microsoft-agent-framework-reference/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/XiyangTao/microsoft-agent-framework-reference/releases/tag/v0.1.0
