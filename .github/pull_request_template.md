## 改动概述

<!-- 一句话说清这次 PR 干啥；新 pattern？修踩坑？文档？基建？ -->

## 类型

- [ ] 新 pattern（`patterns/<name>.py` + `ALL_PATTERNS` 登记 + smoke 测试通过）
- [ ] 已有 pattern 修复 / 增强
- [ ] 新踩坑入 `docs/known-issues.md`
- [ ] 文档 / 选型决策树更新
- [ ] 工程基建（CI / 依赖 / 模板）

## 自检 checklist

- [ ] `python -m pytest tests/test_smoke.py -v` 通过
- [ ] `ruff check .` + `ruff format --check .` 通过
- [ ] 若改了 pattern：本地能跑 `python -m patterns.<name>` 输出符合预期
- [ ] 若加新 pattern：README + docs/PATTERNS.md 表格已更新

## 备注 / 相关 issue

Fixes #
