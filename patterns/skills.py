"""Pattern 06 · Skills —— Anthropic 开放标准 SKILL.md（32 个产品采纳）

把领域知识/工作流/脚本打包成 SKILL.md 目录，agent 按需 4 阶段加载：
  ① advertise   skill 名/描述注入 system prompt（~100 token/skill）
  ② load        调 load_skill 拿 SKILL.md 全文
  ③ read        调 read_skill_resource 按需取附件
  ④ run         调 run_skill_script 跑脚本（可加 approval gate）

场景：公司规范库 / 行业知识包 / 跨框架复用（Claude/Codex/Cursor 都吃）
反场景：知识量小（直接塞 instructions）/ 高频变动（skill 缓存不适合）
"""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path

from agent_framework import FileSkillsSource, SkillsProvider
from agent_framework_orchestrations import SequentialBuilder

from common import LOGLINE, banner, make_client, summarize_payload

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def python_subprocess_runner(skill, script, args=None):
    """SkillsProvider 的 script_runner 协议：(Skill, SkillScript, args) -> str

    真实属性来自 _skills.py:2413:
      - skill.path        ：skill 根目录
      - script.full_path  ：脚本绝对路径
      - script.name       ：脚本名
    生产必须沙箱化，这里只是 demo。
    """
    script_path = getattr(script, "full_path", None) or (Path(skill.path) / script.name)
    cmd = ["python3", str(script_path)]
    if args:
        if isinstance(args, dict):
            cmd.extend(str(v) for v in args.values())
        elif isinstance(args, list):
            cmd.extend(str(a) for a in args)
        else:
            cmd.append(str(args))
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    if result.returncode != 0:
        return json.dumps({"error": result.stderr.strip() or "script failed"})
    return result.stdout.strip()


async def main():
    banner("Pattern 06 · SKILLS —— SkillsProvider + SKILL.md")
    client = make_client()

    skill_dir = PROJECT_ROOT / "skills"
    file_source = FileSkillsSource(skill_paths=skill_dir, script_runner=python_subprocess_runner)
    skills_provider = SkillsProvider(source=file_source)

    # 通过 context_providers 挂载（不是 tools！）
    shot_designer = client.as_agent(
        name="shot_designer_with_spec",
        instructions=(
            "你是分镜师。严格按已加载的『分镜表规范』skill 输出，流程：\n"
            "1. load_skill('shot-list-spec')\n"
            "2. read_skill_resource('example') 看格式样例\n"
            "3. 写完后必须调 run_skill_script('validate') 自检\n"
            "4. 如果 validate 返回 valid=false，改一次再交付"
        ),
        context_providers=[skills_provider],
        require_per_service_call_history_persistence=True,
    )

    wf = SequentialBuilder(participants=[shot_designer]).build()
    result = await wf.run(
        f"给这个 logline 出一份合规分镜表，总时长 30-120s：{LOGLINE}",
        include_status_events=True,
    )

    print("\n  ── 最终输出 ──")
    for out in result.get_outputs():
        text = summarize_payload(out).replace(" ⏎ ", "\n     ")
        print(f"  {text}")


if __name__ == "__main__":
    asyncio.run(main())
