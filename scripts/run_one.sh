#!/bin/bash
# 薄 wrapper：scripts/run_one.sh sequential
# Windows 用户直接：python -m patterns sequential
set -euo pipefail
cd "$(dirname "$0")/.."

if [ $# -lt 1 ]; then
  echo "用法：$0 <pattern_name>"
  python3 -m patterns --list
  exit 1
fi

exec python3 -m "patterns.$1"
