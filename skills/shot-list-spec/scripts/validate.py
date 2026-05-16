#!/usr/bin/env python3
"""分镜表合规检查脚本（被 MAF SkillsProvider 调用）

输入：一个参数，全部分镜行用 '\n' 连接的字符串
输出：JSON {total, valid, reason}
"""

from __future__ import annotations

import json
import re
import sys


def main(shot_list: str) -> dict:
    lines = [ln.strip() for ln in shot_list.splitlines() if ln.strip()]
    total = 0
    issues: list[str] = []
    durations: list[int] = []

    for i, ln in enumerate(lines, 1):
        parts = [p.strip() for p in ln.split("/")]
        if len(parts) < 5:
            issues.append(f"L{i}: 字段数 {len(parts)}，不足 5，行内容：{ln!r}")
            continue
        # 编号
        if not re.fullmatch(r"S\d{2}", parts[0]):
            issues.append(f"L{i}: 编号 {parts[0]!r} 不是 S+两位数字")
        # 时长
        try:
            d = int(parts[3])
        except ValueError:
            issues.append(f"L{i}: 时长 {parts[3]!r} 不是整数")
            continue
        if not (1 <= d <= 10):
            issues.append(f"L{i}: 单镜时长 {d}s 不在 1–10s 区间")
        durations.append(d)
        total += d

    valid = (30 <= total <= 120) and not issues
    reason = (
        f"总时长 {total}s 合规，共 {len(durations)} 个镜头"
        if valid
        else "; ".join(issues) or f"总时长 {total}s 超出 30–120s 区间"
    )
    return {"total": total, "valid": valid, "reason": reason, "shot_count": len(durations)}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"valid": False, "reason": "no input"}, ensure_ascii=False))
        sys.exit(0)
    print(json.dumps(main(sys.argv[1]), ensure_ascii=False))
