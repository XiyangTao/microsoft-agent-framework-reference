# Microsoft Agent Framework · 16-Pattern Reference

[![Smoke](https://github.com/XiyangTao/microsoft-agent-framework-reference/actions/workflows/smoke.yml/badge.svg)](https://github.com/XiyangTao/microsoft-agent-framework-reference/actions/workflows/smoke.yml)
[![Lint](https://github.com/XiyangTao/microsoft-agent-framework-reference/actions/workflows/lint.yml/badge.svg)](https://github.com/XiyangTao/microsoft-agent-framework-reference/actions/workflows/lint.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)](pyproject.toml)
[![MAF](https://img.shields.io/badge/agent--framework-1.4.0-success)](requirements.lock)

[简体中文](README.md) · English

A runnable, diagnostically-commented, test-backed reference for **all core capabilities** of **Microsoft Agent Framework 1.0 GA** (released 2026-04-03). Default backend: **DeepSeek V4-Flash** (OpenAI-compatible, cheap).

> Audience: newcomers asking "what can MAF do?" / existing users asking "what landmines should I expect?" / teams comparing agent frameworks.

## TL;DR

```bash
# 1) Install dependencies (use requirements.lock for exact reproducibility)
pip install -r requirements.txt

# 2) Configure keys
cp .env.example .env
# Edit .env: set DEEPSEEK_API_KEY (required), GEMINI_API_KEY (optional)

# 3) Run a single pattern
python3 -m patterns sequential          # unified entrypoint
python3 -m patterns --list              # list all patterns

# 4) Run all 16 (~5 minutes, archived under runs/<timestamp>/)
python3 scripts/run_all.py

# 5) Run tests
python3 -m pytest tests/test_smoke.py -v      # no LLM, runs on CI
python3 -m pytest -v -m live                  # real LLM
```

## The 16 Patterns

| # | Pattern | Category | One-liner |
| --- | --- | --- | --- |
| 1 | [sequential](patterns/sequential.py) | Orchestration | A → B → C pipeline |
| 2 | [concurrent](patterns/concurrent.py) | Orchestration | Fan-out + auto aggregator |
| 3 | [handoff](patterns/handoff.py) | Orchestration | Triage agent hands off to specialist |
| 4 | [group_chat](patterns/group_chat.py) | Orchestration | Multi-agent multi-round shared transcript |
| 5 | [magentic](patterns/magentic.py) ⭐ | Orchestration | Manager-driven dynamic planning (MAF-exclusive) |
| 6 | [skills](patterns/skills.py) | Capability | Anthropic SKILL.md standard |
| 7 | [tools_and_mcp](patterns/tools_and_mcp.py) | Capability | Custom tools + remote MCP server |
| 8 | [agent_as_mcp_server](patterns/agent_as_mcp_server.py) | Capability | Expose an agent as an MCP tool |
| 9 | [a2a](patterns/a2a.py) | Capability | A2A protocol for cross-framework interop |
| 10 | [checkpointing](patterns/checkpointing.py) | Production | Resume long tasks from checkpoint |
| 11 | [hitl](patterns/hitl.py) ⭐ | Production | Human-in-the-loop approval (with core fix) |
| 12 | [middleware](patterns/middleware.py) | Production | 3-layer interceptors (Agent / Chat / Function) |
| 13 | [otel](patterns/otel.py) | Production | OpenTelemetry GenAI semantic conventions |
| 14 | [memory](patterns/memory.py) | Production | Cross-session preference persistence |
| 15 | [declarative](patterns/declarative.py) | Engineering | YAML-driven workflow |
| 16 | [multi_provider](patterns/multi_provider.py) | Engineering | DeepSeek + Gemini in the same workflow |

Full reference + decision tree + complete code → [docs/PATTERNS.md](docs/PATTERNS.md)

## Compatibility Pitfalls (pre-fixed in this repo)

11 framework / SDK landmines this repo has already worked around — see [docs/known-issues.md](docs/known-issues.md):

| # | Pitfall | Fix |
| --- | --- | --- |
| 1 | DeepSeek 404 (defaults to Responses API) | Use `OpenAIChatCompletionClient`, not `OpenAIChatClient` |
| 2 | HandoffBuilder `require_per_service_call_history_persistence` | Set on every participating agent |
| 3 | GroupChatBuilder needs an orchestrator | Pass `selection_func` (round-robin is cheapest) |
| 4 | Magentic runaway cost | Mandatory `max_round_count` + `max_stall_count` |
| 5 | ⭐ **HITL approval resume bug** | **Must add `InMemoryHistoryProvider(load_messages=True)`** |
| 6 | Middleware type inference fails | Use `@*_middleware` decorators |
| 7 | MemoryFileStore `owner_state_key` | `session.state["xxx"] = "xxx"` |
| 8 | A2A + macOS system proxy = 502 | httpx `trust_env=False` |
| 9 | a2a-sdk 1.0 API rename | Use route factory + `supported_interfaces` |
| 10 | Skills script_runner API | `script.full_path`, not `script.path` |
| 11 | `patterns/concurrent.py` shadows stdlib | Run with `python -m patterns.xxx` |

## How to use this repo

### A. As reference docs

Need pattern X → open `patterns/X.py` — comments explain everything inline.

### B. As copy-paste templates

Copy `patterns/<your-pattern>.py` + `common.py` into your project, swap `instructions` and business logic.

### C. As a debugging cheatsheet

Got an error → check the 11 entries in [known-issues.md](docs/known-issues.md).

### D. As a framework evaluation tool

Comparing MAF vs OpenAI Agents SDK vs LangGraph vs Claude Agent SDK? Run the 16 patterns side by side.

## Industry comparison (as of 2026.05)

| Framework | Vendor | Best for |
| --- | --- | --- |
| **Microsoft Agent Framework 1.0** | Microsoft | .NET / Azure / SK migrants, multi-cloud anti-lock-in |
| OpenAI Agents SDK | OpenAI | Heavy OpenAI / Python users wanting minimal API |
| LangGraph | LangChain | Production stateful systems, time-travel debugging |
| Claude Agent SDK | Anthropic | Heavy Claude users + deep MCP integration |
| CrewAI | CrewAI | Fastest prototyping, role-based mental model |

See the comparison section at the end of [docs/PATTERNS.md](docs/PATTERNS.md).

## Model Backend

Default: **DeepSeek V4-Flash** (OpenAI-compatible endpoint).

- Cheap (~1/10 of OpenAI; ~$0.5 for one full 16-pattern run)
- Strong Chinese
- But: **stateless chat-completions protocol** — requires `InMemoryHistoryProvider` for HITL resume

To switch backends, edit `common.py:make_client()`:

```python
# Switch to Gemini
return OpenAIChatCompletionClient(
    api_key=os.environ["GEMINI_API_KEY"],
    base_url="https://generativelanguage.googleapis.com/v1beta/openai",
    model="gemini-2.5-flash",
)
```

## Test Artifacts

Each `python3 scripts/run_all.py` produces `runs/<timestamp>/`:

```
runs/2026-05-16_143028/
├── SUMMARY.txt                 # one line per pattern: status, elapsed, summary
├── sequential.log
├── concurrent.log
├── ...                         # 16 complete logs
```

## License

[Apache 2.0](LICENSE).
This reference project is **not** an official Microsoft product, only built from public docs + official samples. "Microsoft" and "Agent Framework" are trademarks of their respective owners.

## Contributing

- Full workflow → [CONTRIBUTING.md](CONTRIBUTING.md)
- New pitfall → [open a known-issue issue](https://github.com/XiyangTao/microsoft-agent-framework-reference/issues/new?template=known-issue.yml)
- New pattern → [open a pattern proposal](https://github.com/XiyangTao/microsoft-agent-framework-reference/issues/new?template=new-pattern.yml)
- Security report → see [SECURITY.md](SECURITY.md) (please do **not** open a public issue)
- Community conduct → [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
