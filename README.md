# Skill Evaluation · Skill 评测与双报告生成工具

[中文说明](#中文说明) | [English](#english)

---

<a id="中文说明"></a>
## 中文说明

**Skill Evaluation** 是一套面向 AI Agent Skill 的**实证评测与双报告生成工具**。它不靠“看文档拍脑袋打分”，而是通过静态检查、冻结任务、真机对照实跑（不装 Skill 裸跑 vs 装上 Skill 跑 vs 直接跑作者自带脚本）和证据台账，判断一个 Skill 到底好不好用、在哪类场景真能帮上忙、有哪些坑和边界，并直接产出可汇报、可发给作者的规范报告。

核心流程规范写在 [SKILL.md](SKILL.md)，支持一键生成 Markdown 报告与免依赖 Word（`.docx`），方便直接导入飞书文档或玻尔文档。

### 核心能力

- **一键静态体检（`audit_skill.py`）**：检查 `SKILL.md` 头部规范、计算全部文件 SHA-256 指纹、自动揪出写死的本机绝对路径（防“在作者电脑上能跑、换台机器就崩”）。
- **三组对照实测**：把“不装 Skill 的基础 Agent”、“装上 Skill 的 Agent”和“直接跑作者脚本”拆开比，分清哪些成果是 Skill 自己干的、哪些是模型现场救火补出来的。
- **真实任务组合**：每套评测覆盖代表性真实任务、踩边界的脏数据边缘题、以及“看起来像但不该触发”的邻近题，避免只用作者示例测出虚高结论。
- **全程留证、绝不瞎编**：用证据台账（`assets/evidence-ledger.tsv`）把每条结论绑定到具体运行记录、退出码和真实产物；失败、超时和漏项原样保留。
- **双报告模板**：一份面向内部评审与迭代的**九章完整评测报告**，一份面向创作者的**六章精简反馈报告**（自动隐藏内部排名与归档路径）。
- **审核状态防造假护栏（`check_report.py`）**：AI 新写或大改的内容强制标为“机审”，绝不允许 AI 自己标成“人审”或“精修”；同时校验章节完整度与作者建议篇幅。
- **免依赖转 Word（`render_docx.py`）**：纯 Python 标准库将校验通过的 Markdown 转为 `.docx`，保留标题、表格、列表和代码块，可直接导入飞书或玻尔文档。

### 环境要求

- Python 3.10 及以上（纯标准库，**零第三方依赖**）
- 任意支持本地 Skill 目录的 AI 客户端（对话式使用），或任意终端（直接跑脚本）

### 安装方法

```bash
git clone https://github.com/jiayixi2/skill-evaluation1.0.git
cd skill-evaluation1.0
```

- **给 AI 客户端加载**：把整个目录复制到你的 AI 工具对应的 Skill 扫描目录（确保根目录包含 `SKILL.md`），新开一轮对话即可自动识别。
- **直接命令行跑脚本**：无需安装，克隆下来就能用。

### 常用命令行

在仓库根目录执行：

```bash
# 1. 对目标 Skill 做静态体检（输出 JSON 必须放在目标目录之外，避免污染源包）
python3 scripts/audit_skill.py /path/to/target-skill --output /path/to/work/static-audit.json

# 2. 校验完整评测报告（九章版）
python3 scripts/check_report.py report.md --mode full

# 3. 校验创作者反馈报告（六章版）
python3 scripts/check_report.py feedback.md --mode feedback

# 4. 经人工复核确认后，放行“人改 / 人审 / 精修”标注校验
python3 scripts/check_report.py feedback.md --mode feedback --human-reviewed

# 5. 将校验通过的 Markdown 转为 Word（.docx）以便导入飞书/玻尔文档
python3 scripts/render_docx.py report.md --output report.docx

# 6. 运行自带单元测试（7 项全链路回归）
python3 -m unittest discover -s tests -v
```

### 目录结构

```text
.
├── SKILL.md                              # 核心评测工作流与行为约束
├── assets/
│   ├── evidence-ledger.tsv               # 证据台账模板
│   ├── feedback-report-template.md       # 六章创作者反馈报告模板
│   └── full-report-template.md           # 九章完整评测报告模板
├── references/
│   ├── evaluation-method.md              # 任务设计、指标、对照与归因规范
│   └── report-specification.md           # 双报告结构、审核状态与写作规范
├── scripts/
│   ├── audit_skill.py                    # 静态审计与可移植性扫描
│   ├── check_report.py                   # 报告结构与审核标签校验器
│   └── render_docx.py                    # 纯标准库 Markdown → DOCX 转换器
└── tests/
    ├── test_scripts.py                   # 自动化单元测试
    └── trial-prompts.md                  # 实测验收 Prompt 集
```

### 使用边界说明

- 静态审计只检查结构、哈希和常见路径隐患，不能代替真机实跑来证明运行效果。
- 本仓库不自带 Agent 运行器，对照实验需在支持多组隔离运行的 Agent 环境中真实执行，绝不模拟结果。
- `render_docx.py` 不自动嵌入图片二进制，导入飞书/玻尔文档后需手动补入截图并核对排版。

---

<a id="english"></a>
## English

An evidence-based Skill for evaluating other AI Agent Skills: trigger behavior, task quality, instruction compliance, efficiency, robustness, portability, and real gain over a baseline Agent. It produces both a complete nine-section evaluation report and a concise six-section author-facing feedback report, with zero-dependency Word (`.docx`) export for Feishu or Bohrium documents.

The core instructions live in [SKILL.md](SKILL.md). Report templates currently use Chinese headings and review labels.

### Features

- **Static Skill audit (`audit_skill.py`)** — validates frontmatter, records file sizes and SHA-256 hashes, and flags possible machine-specific absolute paths.
- **Controlled three-way comparison** — separates baseline Agent, Agent + Skill, and standalone Skill-script results to distinguish Skill value from model improvisation.
- **Task-based evaluation** — covers representative tasks, dirty-data edge cases, nearby non-triggers, and optional repeated runs.
- **Evidence tracking (`evidence-ledger.tsv`)** — binds claims to concrete tasks, runs, exit codes, artifacts, failures, and timings.
- **Two report formats** — a nine-section full research report and a six-section author-facing feedback report (redacting internal scores, rankings, and archive paths).
- **Review-label safeguards (`check_report.py`)** — AI-generated content must remain labeled machine-reviewed (`机审`) unless human review is explicitly confirmed via `--human-reviewed`.
- **Zero-dependency Markdown & Word delivery (`render_docx.py`)** — converts validated Markdown reports to `.docx` using only the Python standard library.

### Requirements

- Python 3.10 or later (standard library only, no third-party packages)
- Any filesystem-Skill-compatible AI client for conversational use, or any shell for direct CLI use

### Installation

```bash
git clone https://github.com/jiayixi2/skill-evaluation1.0.git
cd skill-evaluation1.0
```

- **Conversational use**: copy the directory into your client's Skill scan root (keeping `SKILL.md` at the root) and start a new session.
- **Direct CLI use**: no installation required.

### Command-line Usage

Run from the repository root:

```bash
# Audit a target Skill (output JSON must be outside the target Skill directory)
python3 scripts/audit_skill.py /path/to/target-skill --output /path/to/work/static-audit.json

# Validate a complete nine-section report
python3 scripts/check_report.py report.md --mode full

# Validate an author-facing six-section report
python3 scripts/check_report.py feedback.md --mode feedback

# Confirm human review labels explicitly when verified by a human reviewer
python3 scripts/check_report.py feedback.md --mode feedback --human-reviewed

# Convert Markdown to Word (.docx)
python3 scripts/render_docx.py report.md --output report.docx

# Run unit tests
python3 -m unittest discover -s tests -v
```

### Quick Start Prompts

Evaluate a Skill with real inputs and controlled comparisons:

```text
Evaluate ./example-skill.
Test inputs and original prompts are in ./evaluation-input.
Compare the baseline Agent with Agent + Skill using the same model, prompts, turns, and resource limits.
Include a representative task, an edge case, and a nearby non-trigger. Run each condition twice.
Deliver a complete evaluation report, an author-facing feedback report, an evidence ledger, and Word versions of both reports.
```

Static review only (when no runner/inputs are available):

```text
Statically review ./example-skill and create a machine-reviewed report.
No test inputs or Agent runner are available. Do not infer runtime performance, trigger accuracy, or stability.
```

### Limitations

- A static audit does not prove runtime quality, safety, or task effectiveness.
- This repository does not bundle an Agent runner; real comparisons must be genuinely executed in a compatible environment.
- It does not directly call Feishu or Bohrium online-document APIs; `.docx` serves as the portable interchange format (images remain links and must be inserted after import).
- Automated checks validate structure and review labels, not factual correctness or causal attribution.

### License

Released under the [MIT License](LICENSE).
