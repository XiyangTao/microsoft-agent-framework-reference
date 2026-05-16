#!/usr/bin/env python3
"""跨平台版的 run_all：串行跑 16 个 pattern，结果归档到 runs/<时间戳>/。

Linux/macOS/Windows 通用。
用法：python3 scripts/run_all.py
"""

from __future__ import annotations

import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from patterns import ALL_PATTERNS  # noqa: E402

# 状态判定
RE_INTERNAL_FAIL = re.compile(r"^!! \[", re.MULTILINE)
RE_TRACEBACK = re.compile(r"Error|Traceback")
SKIP_LINE_PREFIXES = ("<frozen", "ExperimentalWarning")


def tail_meaningful(text: str, n: int = 3) -> str:
    """取最后几行非空、非噪声行，返回最后一条作为 detail。"""
    lines = [
        ln
        for ln in text.splitlines()
        if ln.strip() and not any(ln.lstrip().startswith(p) for p in SKIP_LINE_PREFIXES)
    ]
    if not lines:
        return ""
    return lines[-n:][0][:140]


def main() -> int:
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    log_dir = ROOT / "runs" / stamp
    log_dir.mkdir(parents=True, exist_ok=True)
    summary = log_dir / "SUMMARY.txt"
    print(f"归档目录：{log_dir.relative_to(ROOT)}\n")

    lines: list[str] = []
    failed: list[str] = []
    for name in ALL_PATTERNS:
        log_path = log_dir / f"{name}.log"
        t0 = time.time()
        result = subprocess.run(
            [sys.executable, "-m", f"patterns.{name}"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        log_path.write_text((result.stdout or "") + (result.stderr or ""), encoding="utf-8")
        text = log_path.read_text(encoding="utf-8", errors="replace")

        if result.returncode != 0:
            status = "[失败]"
            detail = ""
            for ln in text.splitlines():
                if RE_TRACEBACK.search(ln):
                    detail = ln[:140]
                    break
            failed.append(name)
        elif RE_INTERNAL_FAIL.search(text):
            status = "[⚠ 内部异常]"
            m = RE_INTERNAL_FAIL.search(text)
            detail = text[m.start() : m.start() + 140].splitlines()[0] if m else ""
        else:
            status = "[OK]"
            detail = tail_meaningful(text)

        elapsed = int(time.time() - t0)
        line = f"[{name:<22}] {status:<14} {elapsed:>4}s  {detail}"
        print(line)
        lines.append(line)

    summary.write_text(
        "\n".join(lines) + f"\n\n归档目录：{log_dir.relative_to(ROOT)}\n",
        encoding="utf-8",
    )
    if failed:
        print(f"\n[汇总] 失败 {len(failed)}/{len(ALL_PATTERNS)}: {', '.join(failed)}")
        return 1
    print(f"\n[汇总] 全部 {len(ALL_PATTERNS)} 通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
