# 文档索引

| 文档 | 说明 |
| --- | --- |
| [PATTERNS.md](PATTERNS.md) | **16 个 pattern 详细参考**（核心文档）：定义 / 机制 / 场景 / 反场景 / 核心代码 |
| [decision-tree.md](decision-tree.md) | **选型决策树**：按业务问题倒推该用哪个 pattern |
| [known-issues.md](known-issues.md) | **11 个已知兼容性坑** + 修复方案（HITL 续跑、A2A 502、Middleware 类型推断 ...） |

## 阅读顺序建议

1. 先读项目根目录的 [README.md](../README.md) —— 5 分钟 quickstart
2. 不确定 pattern 选哪个 → [decision-tree.md](decision-tree.md)
3. 选定 pattern 后 → [PATTERNS.md](PATTERNS.md) 找对应章节看完整代码
4. 真跑遇到错误 → [known-issues.md](known-issues.md) 速查
5. 想看实际跑出来的输出 → `runs/<日期>/` 目录下的 log
