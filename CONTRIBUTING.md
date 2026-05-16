# 贡献指南

欢迎贡献。这个工程的定位是 **MAF 实战参考**——所以最值钱的两类 PR：

1. **新 pattern**：MAF 有但本仓库还没覆盖的能力
2. **新踩坑**：跑某种组合时遇到框架坑、有可复现的修复

## 本地开发

```bash
git clone https://github.com/XiyangTao/microsoft-agent-framework-reference.git
cd microsoft-agent-framework-reference

python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 日常开发：宽松版本
pip install -r requirements.txt

# 想精确复现 README 里的结果：用锁文件
# pip install -r requirements.lock

cp .env.example .env
# 编辑 .env 填 DEEPSEEK_API_KEY，可选 GEMINI_API_KEY
```

### 装 pre-commit（强烈推荐）

```bash
pip install pre-commit
pre-commit install
```

每次 `git commit` 会自动跑 ruff fix / format / 末尾空白清理 / yaml 校验。

### 跑测试

```bash
# smoke：不调 LLM，秒级跑完，CI 也跑这一组
python -m pytest tests/test_smoke.py -v

# live：调真实 LLM，约 5 分钟
python -m pytest -v -m live

# 单个 pattern 真跑一遍
python -m patterns sequential
```

## 提交流程

1. fork → 起特性分支 `feat/<short-name>` 或 `fix/<short-name>`
2. 改动 + 本地 smoke 通过 + ruff 干净
3. 开 PR，套用模板里的 checklist

提交信息建议 [Conventional Commits](https://www.conventionalcommits.org/) 风格：

```
feat(patterns): 加 streaming_summarizer pattern
fix(hitl): 修复 deepseek 续跑 422
docs(known-issues): 新增第 12 条 - declarative YAML 路径解析
chore(ci): bump actions/setup-python v5 → v6
```

## 加新 Pattern

1. 在 `patterns/<name>.py` 新建文件，参考已有 pattern 的结构：
   - 顶部 docstring：**一句话定义 / 场景 / 反场景 / 核心坑**
   - 暴露 `async def main()` 协程
   - 只用 `common.py` 里共享的 `make_client()` / `make_specialists()`
2. 在 `patterns/__init__.py:ALL_PATTERNS` 加入新名字（按类别就近插入）
3. 在 `docs/PATTERNS.md` 加完整条目（机制 / API / 核心代码块）
4. 在 `README.md` 表格加一行
5. 跑 smoke 测试，确保 import 不挂

## 加新踩坑

在 `docs/known-issues.md` 末尾新增一节，使用现有的格式：

```markdown
## N. <标题>

**症状**：

**根因**：

**修复**：
```python
...
```
```

可选：附上参考资料链接（官方 issue、changelog、blog）。

## 行为规范

参与本项目即视为接受 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

## 安全

发现安全相关问题不要直接开 issue，请按 [SECURITY.md](SECURITY.md) 流程上报。
