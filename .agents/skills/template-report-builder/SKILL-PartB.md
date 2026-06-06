---
name: data-pipeline-builder
description: 数据填充管线构建器 — 基于模板和占位符注册表，设计并生成能自动填充报告的数据处理技能包。元技能 template-report-builder 的第二阶段（Part B）。依赖 Part A 产出的 报告模板.docx + placeholder_registry.json + boilerplate_inventory.json。
---

> **前置依赖**: Part A（模板构建器）产出的 `报告模板.docx` + `placeholder_registry.json` + `boilerplate_inventory.json`

# 以防你也需要做一些套模板的2B文档 — Part B: 数据填充管线构建器

## 在流程中的位置

本文件是 `template-report-builder` 元技能的第二阶段 —— **数据填充管线阶段**。

```
template-report-builder (元技能)
│
├── Part A: 模板构建器 (template-builder)
│   Step 1 → 1.5 → 2 → 3 → 3.5
│   产出: 报告模板.docx + placeholder_registry.json + boilerplate_inventory.json
│   独立价值: 模板本身可手工填写
│
└── Part B (本文件): 数据填充管线构建器 (data-pipeline-builder)
    Step 4 → 5 → 6 → 7
    产出: 技能包（处理数据 + 填充模板）
    用户参与度: 低（Agent 自动执行为主）
    依赖: Part A 产出的 报告模板.docx + placeholder_registry.json + boilerplate_inventory.json
```

**上游关系**：本阶段依赖 Part A 产出的三份文件。模板中的占位符 `{{variable}}` 是 Part A 与 Part B 之间的接口契约 —— Part B 负责设计管线来填充这些占位符。`boilerplate_inventory.json` 中 `written_to_template: true` 的条目已在模板中预填完毕，Part B 不需要再处理这些内容。

## 这是什么

`template-report-builder` 元技能的 **Part B（数据填充管线构建器）**。它负责后半段工作：基于 Part A 产出的 Word 模板和占位符注册表，设计一条能自动填充所有占位符的数据处理管线，并生成可复用的技能包。

你给它 Part A 的产出（模板 + registry + inventory），它会：
1. 基于占位符类型和数据来源设计填充管线
2. 生成技能拆分方案（含 Agent 执行视图和两级方案）
3. 引导用户审核管线设计
4. 生成完整的技能包（SKILL.md + Python 脚本 + requirements.txt + README.md）
5. 执行自动化验证，产出验证报告和首次运行指引

## 适用场景

与 Part A 相同的"套模板的报告"类型，在模板已就绪后需要自动化填充的场景：
- 城市规划类专章、工程报告、合规文档等
- 已通过 Part A 生成了 `报告模板.docx` + `placeholder_registry.json` + `boilerplate_inventory.json`

## 触发条件

当用户说出以下意图时，应调用本技能：
- "帮我把这个模板做成自动填充的技能包"
- "基于这些中间产物，生成数据填充管线"
- 或在 Part A 完成后直接衔接到 Part B
- 或直接点名本技能 / `data-pipeline-builder` / `template-report-builder` Part B

---

## 执行流程

本阶段包含 **4 个步骤**（Step 4 → 5 → 6 → 7），分为两个子阶段。每一步产出独立的文档或技能包产物。

---

### 阶段二：流程设计（Pipeline Design）

#### Step 4: 设计数据填充管线

> **前置依赖**: `report_anatomy.md` + `placeholder_registry.json` + `boilerplate_inventory.json`

**目标**：设计一条能自动填充 `placeholder_registry.json` 中所有占位符的数据处理管线。与旧版不同，此步骤**只关注"怎么获取数据来填充模板"**——模板本身（`报告模板.docx`）已在 Step 3.5 产生，不需要再生成。

**4.0 前置理解**（优先执行）：
1. 读取 `placeholder_registry.json`，获取所有需要填充的占位符清单
2. 读取 `boilerplate_inventory.json`，确认 `written_to_template: true` 的条目**不需要技能处理**——这些套话已在模板中
3. 按占位符类型（simple / table_insert / ai_generate / user_input / attachment）和数据来源分组设计技能

**4.1 参照检查**：
- 检查用户工作区是否已有类似的技能包（如 `.agents/skills/` 或 `agnets/` 目录）
- 如果已有参照，应以其为基础进行优化而非从零设计
- 已有技能可能已实现部分占位符的填充逻辑，只需补充缺失部分

**4.2 管线拆分原则**：

1. **按数据来源分组**：同一数据源的占位符由同一技能填充
2. **按职责单一原则**：每个技能只做一件事（数据提取 / 表格生成 / AI 文字生成 / 模板渲染）
3. **按数据依赖排序**：上游技能的输出是下游技能的输入
4. **在关键节点设置审核**：每个有实质内容产出的技能结束时，引导用户审核
5. **用中间数据文件连接**：技能之间通过 JSON / Excel / CSV 文件传递数据，避免硬耦合

**4.3 Agent 执行视图**（写入 `pipeline_design.md`）：

每个技能以 YAML 格式标注执行参数和占位符映射：

```yaml
skills:
  - name: process_raw_data
    entry: scripts/step_b_classify.py
    args: ["--master", "{总表路径}", "--conflict", "{冲突表路径}"]
    outputs: ["砍伐.xlsx", "迁移.xlsx", "保留.xlsx"]
    fills_placeholders: ["insert_table:迁移利用清单", "insert_table:砍伐清单"]
    depends_on: []
    review_required: true
```

`fills_placeholders` 字段必须与 `placeholder_registry.json` 中的占位符 `name` 一一对应，不可有遗漏或错配。每个占位符至少被一个技能覆盖。

**4.4 两级方案**：
- **推荐方案**：完整管线，覆盖所有占位符类型，适合复杂项目
- **精简备选方案**：仅覆盖核心 `DATA_DRIVEN` 占位符 + 模板渲染，`USER_INPUT` 和 `AI_GENERATED` 留给 Agent 在执行时即时处理。适合简单项目或快速交付场景

**产出物**（存入 `管线/` 子目录）：

产出 `pipeline_design.md`，必须包含：
- 技能清单及依赖关系（mermaid 依赖图）
- 每个技能的 YAML 执行视图（含 `fills_placeholders` 映射）
- `fills_placeholders` 与 `placeholder_registry.json` 的完整对照表（确保无遗漏）
- 与参照技能包的对照分析（如有参照）
- 中间数据文件的传递规范（含 `project_info.json` 字段演进图）
- 推荐方案 + 精简备选方案对比

#### Step 5: 用户审核流程设计 [CRITICAL]

展示技能拆分方案，请用户确认：
- 技能数量和粒度是否合理
- 数据流向是否正确
- 审核节点是否足够

审核记录追加到 `pipeline_design.md` 末尾附录（格式同 Step 3 附录模板），不产出独立文档。

**必须等待用户确认（`BlockedOnUser: true`）**。

---

### 阶段三：技能生成（Skill Generation）

#### Step 6: 生成技能包

> **前置依赖**: `pipeline_design.md`（含用户审核附录）+ `preliminary_inference.md`（用于术语一致性检查）

**6.0 上下文衰减评估（优先执行）**：

在开始生成前，先评估技能包规模是否会导致单会话上下文衰减（context rot）：

| 条件 | 风险 | 建议策略 |
|------|------|----------|
| 技能数 ≤ 3，无脚本 | 低 | 单 Agent 直接生成 |
| 技能数 4-5，含 2-3 个脚本 | 中 | 单 Agent + 分批执行 |
| 技能数 ≥ 6，含多个脚本 + workflow + README | **高** | 拆分多 Agent 并行 |

**高风险时的推荐方案 —— Coordinator + 子 Agent 模式**：

```
Coordinator Phase 1（轻量上下文）
  ├── 读取 pipeline_design.md + placeholder_registry.json
  ├── 创建完整目录结构
  └── 为每个技能编写自包含的子 Agent prompt
        │
        ▼
  N 个子 Agent 一次性并行执行（各自独立上下文）
  每个子 Agent 只负责 1 个技能（SKILL.md + 可选 scripts + requirements.txt）
  子 Agent prompt 完全自包含：含该技能的 YAML 执行视图 + fills_placeholders + Step 6 规范摘要
        │
        ▼
Coordinator Phase 2（轻量上下文）
  ├── 检查所有子 Agent 产出文件
  ├── 生成 workflow.md + README.md
  └── 执行 Step 7 验证
```

**子 Agent prompt 编写原则**：
1. **完全自包含**：子 Agent 不读取管线设计或元技能文件，prompt 内含该技能所需的全部规格
2. **职责单一**：每个子 Agent 只写 1 个技能的 SKILL.md + 脚本，不跨技能
3. **约束内嵌**：uv 管理依赖、UTF-8 编码、`--help` 支持等约束直接写入 prompt
4. **无共享状态**：子 Agent 之间不通信，各自写入独立目录

**Coordinator 的职责**：
- Phase 1：读取管线设计等上游文件，理解全局，创建目录，编写子 Agent prompt
- Phase 2：在所有子 Agent 完成后，总装 workflow.md + README.md，执行 Step 7 验证，做跨技能一致性检查（project_info.json 字段演进、技能间数据传递契约、占位符覆盖率）

> 此模式已在树木保护专章项目中验证（6 技能，15+ 文件产出，零上下文衰减）。详见 `docs/phase3_agent_swarm_prompts.md`。

按以下策略输出技能包：

**输出路径策略**：
- **项目专用技能** → 工作区 `{项目目录}/{报告类型}/技能包/` 目录（随项目版本控制，并与具体报告类型绑定）
- **通用可复用技能** → 全局 `~/.agents/skills/` 目录（跨项目共享，独立维护）

推荐优先级：先输出到工作区 `{报告类型}/技能包/`，在 README.md 中标注哪些技能在后续项目中有复用潜力、可迁移到全局。

**目录结构**：

```
{项目目录}/{报告类型}/技能包/
├── workflows/
│   └── generate_{report_type}.md      ← 工作流编排文件
├── skills/
│   └── {report_type}/                 ← 按报告类型命名的技能组
│       ├── {skill_1}/
│       │   ├── SKILL.md               ← 技能操作指南
│       │   ├── scripts/               ← 自动化脚本
│       │   │   └── *.py
│       │   └── requirements.txt       ← Python 依赖清单（如有脚本则必须）
│       ├── {skill_2}/
│       │   ├── SKILL.md
│       │   ├── scripts/
│       │   │   └── *.py
│       │   └── requirements.txt
│       └── ...
└── README.md                          ← 技能包总览（自动生成）
```


**每个 SKILL.md 必须包含**：

1. **YAML Front Matter**（name + description），增加来源版本标注：
   ```yaml
   ---
   name: skill-name
   description: 技能简述
   generated_by: template-report-builder v2.0
   source_anatomy: report_anatomy.md v1.0
   source_template: 报告模板.docx v1.0
   ---
   ```
2. 概述：本技能在流程中的位置和作用
3. 前置依赖：需要哪些上游技能先完成
4. **fills_placeholders**：本技能负责填充的占位符列表（与 `placeholder_registry.json` 对应），示例：
   ```yaml
   fills_placeholders:
     - insert_table:树木资源信息汇总表
     - insert_table:大树资源汇总表
   ```
5. 执行步骤指引：Agent 的具体操作指令，包括：
   - 文件检查（Pre-flight Check）
   - 脚本调用命令（如果涉及自动化脚本）
   - 用户交互指引（需要向用户确认什么）
6. 输出物清单：本技能产出的文件列表
7. 审核引导：使用 `notify_user` 引导用户审核的模板话术

**Workflow 文件必须包含**：
1. YAML Front Matter（description）
2. 完整的步骤编排，标注每步调用哪个技能
3. 每步的【审核】节点说明
4. 各步骤之间的数据传递说明
5. 回滚/重试指引：当某步骤失败时，哪些前置步骤需要重新执行

**自动化脚本生成原则**：
- `DATA_DRIVEN` 内容：编写 Python 脚本从数据源提取并生成
- `AI_GENERATED` 内容：生成 prompt 模板，由 Agent 在运行时调用 LLM
- 脚本使用 `project_info.json` 作为统一的数据中间体
- 所有脚本需支持命令行参数（`--help`），避免硬编码路径
- 含脚本的技能目录必须包含 `requirements.txt`

**自动生成 README.md**（存入技能包根目录），包含：
1. 技能包概述：用于什么报告类型、解决什么问题
2. 快速开始命令：端到端的调用命令示例
3. 目录结构树
4. 每个技能的职责摘要和依赖关系
5. 运行环境要求（Python 版本、关键依赖）

#### Step 7: 验证与交付

生成完成后，执行以下自动检查并产出 `verification_report.md`（存入 `验证/` 子目录）：

**7.1 检查清单**：

| # | 检查项 | 方法 | 通过条件 |
|---|--------|------|----------|
| 1 | 所有 SKILL.md 含必备内容 | 遍历检查 Front Matter / 概述 / 前置依赖 / fills_placeholders / 执行步骤 / 输出物清单 / 审核引导 | 7/7 项齐全 |
| 2 | Workflow 引用的技能名与目录名一致 | 比对 Workflow 中的技能引用与实际 `skills/` 子目录名 | 100% 匹配 |
| 3 | Python 脚本语法检查通过 | `uv run python -m py_compile scripts/*.py` | 无语法错误 |
| 4 | `placeholder_registry.json` 中的每个占位符都有对应的数据来源技能 | 遍历 placeholder_registry，检查每个 name 是否在至少一个技能的 fills_placeholders 中出现 | 100% 覆盖 |
| 5 | `boilerplate_inventory.json` 中 `written_to_template: true` 的条目在 `报告模板.docx` 中已实际写入 | 打开模板文件，抽查 REUSABLE_DIRECT / REUSABLE_FRAMEWORK 条目 | 抽查无遗漏 |
| 6 | `project_info.json` 字段与所有消费技能的引用一致 | Grep 所有 SKILL.md 和脚本中的 `project_info.json` 字段引用，与 `project_info.json` 实际字段对比 | 无幽灵字段 |
| 7 | 所有脚本支持 `--help` 参数 | 逐一执行 `uv run python scripts/{script}.py --help` | 全部输出帮助信息 |

**7.2 验证报告格式**（写入 `验证/verification_report.md`）：

```markdown
# verification_report.md

> 技能包: {{report_type}}
> 验证日期: YYYY-MM-DD
> 验证状态: ✅ 全部通过 / ⚠️ N 项待修复

## 检查结果

| # | 检查项 | 结果 | 备注 |
|---|--------|------|------|
| 1 | SKILL.md 格式规范 | ✅ | N/N 技能通过 |
| 2 | Workflow 技能名一致性 | — | — |
| ... | ... | ... | ... |

## 待修复项

| 编号 | 问题 | 影响范围 | 修复建议 |
|------|------|----------|----------|
| V-1 | ... | ... | ... |
```

**7.3 首次运行指引**（写入 `验证/verification_report.md` 末尾或独立展示给用户）：

端到端命令序列：
1. 准备数据文件（总表.xlsx、冲突表.xlsx 等），放入工作目录
2. 告诉 Agent: "执行 {report_type} 工作流"（或逐步调用：先 collect 数据 → 确认中间产物 → 逐技能推进）
3. 在每个 `[CRITICAL]` 审核节点检查中间产出
4. 最终产出：带完整内容的报告.docx

预期耗时：

| 阶段 | 操作 | 预计耗时 |
|------|------|----------|
| 数据清洗 | 脚本自动 | < 1 分钟 |
| 表格生成 | 脚本自动 | < 1 分钟 |
| AI 文字生成 | Agent 调用 LLM | 5-10 分钟（取决于章节数量） |
| 模板渲染 | 脚本自动 | < 1 分钟 |
| 用户审核 | 人工 | 10-30 分钟 |

常见问题：

| 问题 | 可能原因 | 解决方法 |
|------|----------|----------|
| 脚本报 ModuleNotFoundError | 缺少依赖 | 在对应技能目录执行 `uv pip install -r requirements.txt` |
| 占位符未被替换 | 变量名不匹配 | 检查 project_info.json 字段名是否与模板占位符一致 |
| 条件块未正确显隐 | has_xxx 变量未设置或拼写错误 | 检查 project_info.json 中布尔字段是否与 `{{#if has_xxx}}` 匹配 |
| Word 模板渲染后格式错乱 | python-docx 样式继承问题 | 检查源模板样式定义，参考编写规范中的脚本规范 |

**7.4 告知用户**：
使用 `notify_user` 告知用户：
- 技能包已生成完毕，验证报告见 `验证/verification_report.md`
- 下次制作同类报告时，只需告诉 Agent "执行 {report_type} 工作流"即可
- 首次运行前请先阅读验证报告中的首次运行指引
- 建议用一个实际项目试运行一次，根据结果微调
- **首次生成报告后**，建议使用 `verify_report_pipeline` 技能对报告产物做端到端质量验证（数据完整性 + 内容质量 + 格式合规 + 视觉审查），以发现运行时问题

---

## 编写规范（生成的技能包须遵守）

### SKILL.md 编写规范
- 使用简体中文撰写所有说明文字
- 脚本调用命令使用 PowerShell 语法（Windows 环境）
- 每个需要用户确认的步骤必须标注 `[CRITICAL]` 并说明 `BlockedOnUser: true`
- 用 `> [!IMPORTANT]` 标注关键注意事项

### 数据中间体规范
- 统一使用 `project_info.json` 作为跨技能数据传递载体
- JSON 字段命名使用 `snake_case`
- 布尔标记用于控制模板章节显隐（如 `has_xxx`）
- 缺失数据使用 `{{缺失_xxx}}` 占位符标记

### 脚本编写规范
- Python 3.10+
- 文件编码 UTF-8
- 使用 `argparse` 处理命令行参数
- 输出目录不存在时自动创建
- 错误处理清晰，避免静默失败

### 脚本数据/文档读取规范
- **验证中文显示**：读取文本时需验证中文是否正常显示，出现乱码应立即切换编码或使用备用提取方式，不要反复尝试同一条失败路径。
- **纯文本文件读取**：读取 TXT/CSV/JSON 等纯文本文件时，默认尝试使用 `utf-8` 读取，如遇乱码或 `UnicodeDecodeError`，依次尝试 `gb18030`、`gbk` 或 `utf-8-sig`。
- **Office文件读取**：读取 Excel、Word 文件时，使用 `python-docx` / `pandas` / `openpyxl` 处理。
- **PDF文件读取**：读取 pdf 优先使用 `pdfplumber` 或 `PyMuPDF (fitz)` 读取，若提取失败，自动转入 OCR 流程。OCR 优先通过 `PaddleOCR` 处理。

## 故障排查

| 问题 | 解决方案 |
|---|---|
| 报告模板过于复杂无法一次分析完 | 建议用户先提供核心章节，后续迭代补充 |
| 数据源格式不统一 | 在 `collect_raw_data` 技能中加入数据标准化步骤 |
| 生成的技能在实际执行时报错 | 建议用户提供一份真实项目数据试运行，根据错误反馈调整 |
| 用户只有成品报告没有模板 | 本技能支持从成品报告逆向分析，提取结构后生成模板（需返回 Part A） |
