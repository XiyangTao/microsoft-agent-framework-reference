"""统一入口：`python -m patterns <name>` 或 `python -m patterns --all`。

例：
    python -m patterns sequential
    python -m patterns --list
    python -m patterns --all
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import sys
import time

from . import ALL_PATTERNS


def _run_one(name: str) -> int:
    if name not in ALL_PATTERNS:
        print(f"[错误] 未知 pattern: {name}\n可用：{', '.join(ALL_PATTERNS)}", file=sys.stderr)
        return 2
    mod = importlib.import_module(f"patterns.{name}")
    if not hasattr(mod, "main"):
        print(f"[错误] patterns.{name} 缺少 main()", file=sys.stderr)
        return 3
    t0 = time.time()
    try:
        asyncio.run(mod.main())
    except KeyboardInterrupt:
        print(f"\n[中断] {name}", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"\n[失败] {name}: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    print(f"\n[完成] {name} 耗时 {time.time() - t0:.1f}s")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(prog="python -m patterns", description="MAF 16 pattern 统一入口")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("name", nargs="?", help="pattern 名（例：sequential）")
    g.add_argument("--all", action="store_true", help="顺序跑全部 16 个")
    g.add_argument("--list", action="store_true", help="列出全部 pattern")
    args = p.parse_args()

    if args.list:
        for n in ALL_PATTERNS:
            print(n)
        return 0
    if args.all:
        failed: list[str] = []
        for n in ALL_PATTERNS:
            print(f"\n{'=' * 78}\n  ▶ {n}\n{'=' * 78}")
            if _run_one(n) != 0:
                failed.append(n)
        if failed:
            print(f"\n[汇总] 失败 {len(failed)}/{len(ALL_PATTERNS)}: {', '.join(failed)}", file=sys.stderr)
            return 1
        print(f"\n[汇总] 全部 {len(ALL_PATTERNS)} 个 pattern 通过")
        return 0
    return _run_one(args.name)


if __name__ == "__main__":
    sys.exit(main())
