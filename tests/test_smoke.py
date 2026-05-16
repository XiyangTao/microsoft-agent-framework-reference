"""冒烟测试：不调用真实 LLM，只验证导入 / 工程结构 / API 是否健康。

跑法：`pytest tests/test_smoke.py -v`
"""

from __future__ import annotations

import importlib
import os
from pathlib import Path

import pytest

from patterns import ALL_PATTERNS


def test_all_patterns_listed():
    """patterns/__init__.py 里登记的 16 个 pattern 都对应到真实文件。"""
    assert len(ALL_PATTERNS) == 16
    patterns_dir = Path(__file__).resolve().parent.parent / "patterns"
    for name in ALL_PATTERNS:
        assert (patterns_dir / f"{name}.py").exists(), f"missing patterns/{name}.py"


@pytest.mark.parametrize(
    "name",
    [
        p
        for p in
        # 跑得快、依赖少的 pattern 全部 import 一遍
        [
            "sequential",
            "concurrent",
            "handoff",
            "group_chat",
            "magentic",
            "skills",
            "tools_and_mcp",
            "agent_as_mcp_server",
            "a2a",
            "checkpointing",
            "hitl",
            "middleware",
            "otel",
            "memory",
            "declarative",
            "multi_provider",
        ]
    ],
)
def test_pattern_importable(name):
    """每个 pattern 模块都能正常 import（暴露 main coroutine）。"""
    mod = importlib.import_module(f"patterns.{name}")
    assert hasattr(mod, "main"), f"patterns.{name} 缺少 main()"


def test_skill_resources_present():
    """Skills pattern 需要的资源目录都在。"""
    root = Path(__file__).resolve().parent.parent
    assert (root / "skills" / "shot-list-spec" / "SKILL.md").exists()
    assert (root / "skills" / "shot-list-spec" / "references" / "example.md").exists()
    assert (root / "skills" / "shot-list-spec" / "scripts" / "validate.py").exists()


def test_declarative_workflow_present():
    """Declarative pattern 需要的 YAML 文件在。"""
    root = Path(__file__).resolve().parent.parent
    assert (root / "declarative" / "critic_workflow.yaml").exists()


def test_validate_script_self_check():
    """skills 里的 validate.py 自身能跑（不依赖 LLM）。"""
    import json
    import subprocess

    root = Path(__file__).resolve().parent.parent
    script = root / "skills" / "shot-list-spec" / "scripts" / "validate.py"
    shot_list = (
        "S01 / 大远景 / 固定 / 5 / 雨夜街角 / 雨声\n"
        "S02 / 中景 / 跟 / 6 / 侦探推门 / 门铃\n"
        "S03 / 特写 / 推 / 4 / 师父抬眼 / —\n"
    )
    result = subprocess.run(
        ["python3", str(script), shot_list],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    data = json.loads(result.stdout)
    # 总时长 15s 不在 [30, 120]，应该 invalid
    assert data["valid"] is False
    assert data["total"] == 15


def test_env_loaded(project_root):
    """.env 至少应该有 DEEPSEEK_API_KEY。"""
    if not (project_root / ".env").exists():
        pytest.skip(".env 文件不存在（首次 setup 时正常）")
    # 不强制要有 key（CI 没 key 也能跑 smoke），但有的话验证格式
    key = os.environ.get("DEEPSEEK_API_KEY")
    if key:
        assert key.startswith("sk-"), f"DEEPSEEK_API_KEY 不像合法格式：{key[:6]}…"
