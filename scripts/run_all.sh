#!/bin/bash
# 薄 wrapper，转发到跨平台的 Python 版。
# Windows 用户直接：python scripts\run_all.py
set -euo pipefail
cd "$(dirname "$0")/.."
exec python3 scripts/run_all.py "$@"
