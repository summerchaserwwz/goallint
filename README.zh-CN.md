# GoalLint

简体中文 · [English](./README.md)

GoalLint 把软件任务编译成简洁、可验证、可直接交给 OpenAI Codex 的持久目标。它同时提供零运行时依赖的 Python CLI 和原生 Codex Skill。

它重点解决四个真实问题：

- 目标太模糊，Agent 很容易过早宣布完成；
- 验证命令靠猜，和仓库实际情况不一致；
- 目标超过协议的 4000 字符上限；
- token budget 只写在正文里，并没有真正传给 Goal 运行时。

GoalLint 是确定性的：相同的合同和项目事实，会得到相同的目标、评分与诊断。

## 快速开始

需要 Python 3.9 或更高版本，可直接从 GitHub 安装：

```bash
python3 -m pip install "git+https://github.com/summerchaserwwz/goallint.git"
```

在项目目录中启动交互式生成器：

```bash
goallint new
```

也可以一次写完整：

```bash
goallint new \
  --outcome "为 check 命令增加稳定的 JSON 输出。" \
  --include "src/goallint/" \
  --include "tests/" \
  --exclude "GoalLint 以外的公开接口" \
  --rule "保持零运行时依赖。" \
  --evidence '`python -m unittest discover -s tests -v` 退出码为 0。' \
  --evidence '`python -m goallint build examples/release.goal.json --format objective` 退出码为 0。' \
  --evidence "README.zh-CN.md 说明 JSON 字段。" \
  --halt "必须引入不兼容输出变更。"
```

命令会把可复制的 `/goal ...` 输出到 stdout，并把评分、字符数输出到 stderr。

## 安装 Codex Skill

```bash
goallint skill install
```

新建一个 Codex 任务，让 Codex 发现刚安装的 Skill，然后输入：

```text
使用 $goallint 为“迁移认证缓存且不改变公开接口”生成一个 goal。
```

如果希望直接创建并启动 Goal，要明确说明：

```text
使用 $goallint 创建并启动这个 goal，token budget 设为 60000。
```

Skill 会先完成结构检查，再把预算通过 Codex 独立的 `token_budget` 字段提交。

## 为什么预算必须独立

Codex 分开保存 objective 和 token budget。在正文里写“使用 60K tokens”并不会配置运行时预算。

```bash
goallint new --outcome "..." --budget 60000 --format json
```

JSON 输出会保留两个独立值：

```json
{
  "objective": "目标结果：……",
  "token_budget": 60000,
  "characters": 620,
  "audit": { "passed": true, "score": 90 }
}
```

普通 `/goal` 文本无法携带独立预算字段，因此 GoalLint 会给出提示。需要真正启动带预算的 Goal 时，请使用 Codex Skill。

## 命令

| 命令 | 用途 |
|---|---|
| `goallint new` | 交互式或参数式生成并检查目标 |
| `goallint build goal.json` | 编译版本化的目标合同 |
| `goallint check goal.md` | 检查已有目标；不合格时返回非零退出码 |
| `goallint inspect .` | 查看识别出的项目类型、规则文件和验证命令 |
| `goallint skill install` | 安装内置 Skill 到 `$CODEX_HOME/skills` |
| `goallint skill path` | 输出内置 Skill 路径 |

所有命令都支持 `--help`，面向工具链的操作支持 JSON 输出。

## 版本化合同

重要目标可以保存为可审查的 JSON：

```json
{
  "version": 1,
  "language": "zh",
  "outcome": "替换旧缓存适配器，同时保持调用方行为不变。",
  "working_set": {
    "include": ["src/cache/", "tests/cache/"],
    "exclude": ["数据库 schema", "HTTP 路由"]
  },
  "kickoff": ["读取 AGENTS.md，并列出当前缓存调用点。"],
  "rules": ["不新增运行时依赖。"],
  "evidence": [
    "`python -m unittest tests.cache -v` 退出码为 0。",
    "现有缓存调用点全部使用新适配器。",
    "docs/cache.md 说明最终行为。"
  ],
  "halt_conditions": [
    "调用方需要的行为与现有合同冲突。"
  ],
  "token_budget": 60000
}
```

编译：

```bash
goallint build examples/release.goal.json --format objective
```

GoalLint 不会静默截断需求。它会先尝试紧凑排版；如果仍然超限，就直接失败并报告每个部分的字符数。

## 项目感知

`goallint inspect` 只读取文件名和 manifest，不执行项目命令。当前可识别 Python、Node.js、Go、Rust、Swift、Maven 和 Gradle 项目，也会报告仓库根目录中的 `AGENTS.md` 与 `CLAUDE.md`。

工具只建议能从仓库中找到依据的命令。希望完全手工控制时，使用 `--no-project-defaults`。

## 评分规则

评分是透明且克制的：

| 维度 | 分值 |
|---|---:|
| 可观察的结果 | 20 |
| 有边界的工作范围 | 15 |
| 执行规则 | 10 |
| 具体完成证据 | 35 |
| 可检测的停止条件 | 15 |
| 字符上限合规 | 5 |

宽泛措辞会扣分。诊断码保持稳定，例如 `GL102` 表示结果不够具体，`GL105` 表示证据不足，`GL002` 表示字符超限。

通过评分只说明目标在结构上容易审计，不代表实现方案本身一定正确。

## Codex 兼容性

GoalLint 已使用 Codex CLI 0.135.0 验证，默认限制为 3900 字符，在 Codex 当前 4000 字符的 objective 上限下留出余量。新版 Codex TUI 可以把过长的粘贴内容保存成附件文件，但有界目标在 TUI 和 goal tool 之间更容易迁移。

相关行为以 OpenAI 公开源码为准：
[goal tool schema](https://github.com/openai/codex/blob/main/codex-rs/ext/goal/src/spec.rs)、
[continuation audit](https://github.com/openai/codex/blob/main/codex-rs/prompts/templates/goals/continuation.md) 和
[objective file handling](https://github.com/openai/codex/blob/main/codex-rs/tui/src/goal_files.rs)。

## 本地开发

```bash
git clone https://github.com/summerchaserwwz/goallint.git
cd goallint
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m goallint inspect . --json
```

核心包没有运行时依赖。提交改动前请查看 [CONTRIBUTING.md](./CONTRIBUTING.md)。

## License

MIT
