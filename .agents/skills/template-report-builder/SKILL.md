---
name: template-report-builder
description: 以防你也需要做一些套模板的2B文档 — 分析报告模板、拆解生产流程、生成可复用的自动化技能包。
---

# 以防你也需要做一些套模板的2B文档

## 这是什么

一个**元技能**（Meta-Skill）。它不直接帮你写报告，而是帮你**把任何套模板的报告变成一条可重复执行的流水线**。

工作分为两个阶段，由两个独立的子技能执行：

```
template-report-builder (本文件 — 导航 + 路由)
│
├── Part A: 模板构建器 (template-builder)
│   从报告成品 + 编制指引 → 分析结构 → 识别套话 → 生成带占位符的 Word 模板
│   产出: 报告模板.docx + placeholder_registry.json + boilerplate_inventory.json
│   可独立使用：用户拿到模板后可手工填写，不依赖 Part B
│
└── Part B: 数据填充管线构建器 (data-pipeline-builder)
    依赖 Part A 的三份产出 → 设计填充管线 → 生成可复用的技能包
    产出: 技能包（SKILL.md + scripts + README.md + workflow）
    不能独立运行：必须有 Part A 的产物
```

## 适用场景

城市规划类专章、工程报告、合规文档等任何需要反复套模板制作的报告类型。

## 触发条件

当用户说出以下意图时，应加载本文件：
- "帮我把这个报告做成模板"
- "这类文档以后还要反复做，帮我做成技能"
- "分析一下这个报告的结构"
- 或直接点名本技能 / `template-report-builder`

## Agent 执行指引

本文件是导航层，不包含执行细节。Agent 在加载本文件后，按以下决策树选择下一步：

```
用户意图是什么？
├── "分析报告结构，生成模板" → 加载并执行 SKILL-PartA.md（template-builder）
├── "基于已有模板做自动填充技能包" → 检查 Part A 产物是否存在
│   ├── 存在 → 加载并执行 SKILL-PartB.md（data-pipeline-builder）
│   └── 不存在 → 告知用户需先完成 Part A
├── "验证报告质量" / "检查最终报告" → 检查是否有最终报告产物
│   ├── 存在 → 加载并执行 verify_report_pipeline/SKILL.md
│   └── 不存在 → 告知用户需先用技能包生成报告
├── "做一整套"（端到端）→ 先执行 PartA → 用户确认后衔接 PartB → 首次生成报告后执行 verify
└── 不清楚 → 向用户展示三个阶段，询问意图
```

### 子技能文件

| 文件 | 技能名 | 职责 |
|------|--------|------|
| [SKILL-PartA.md](SKILL-PartA.md) | `template-builder` | 模板构建阶段：Step 1 → 1.5 → 2 → 3 → 3.5 |
| [SKILL-PartB.md](SKILL-PartB.md) | `data-pipeline-builder` | 管线设计+技能生成阶段：Step 4 → 5 → 6 → 7 |
| [verify_report_pipeline/SKILL.md](verify_report_pipeline/SKILL.md) | `verify_report_pipeline` | 端到端报告验证：数据完整性 + 内容质量 + 格式合规 + 视觉审查 |

### 接口契约

Part A 与 Part B 之间通过三份文件衔接，**字段格式不可随意变更**：

| 文件 | 生产者 | 消费者 | 内容 |
|------|--------|--------|------|
| `报告模板.docx` | Part A | Part B / 用户 | 套话已预填、变量留 `{{}}` 占位符的 Word 模板 |
| `placeholder_registry.json` | Part A | Part B | 所有占位符的注册表（name / type / data_source / chapters / example / prompt_hint） |
| `boilerplate_inventory.json` | Part A | Part B | 套话写入清单，`written_to_template: true` 的条目 Part B 无需处理 |

## 目录约定

所有的分析、模板、管线、技能包和验证输出，都必须统一放置在**以当前正在研究的报告类型命名**的父目录下（例如：`{项目目录}/{报告类型}/`），以防止多个报告类型在同一工作区冲突：

```
{项目目录}/
└── {报告类型}/                         ← 根据正在研究的报告类型命名（如 "城市树木保护专章"）
    ├── 分析/
    │   ├── material_checklist.md      ← Step 1 产出
    │   ├── preliminary_inference.md   ← Step 1.5 产出
    │   └── report_anatomy.md          ← Step 2 + Step 3 审核附录
    ├── 模板/
    │   ├── 报告模板.docx              ← Step 3.5 产出（Part A 核心交付物）
    │   ├── placeholder_registry.json  ← Step 3.5 产出（接口契约）
    │   └── boilerplate_inventory.json ← Step 3.5 产出（接口契约）
    ├── 管线/
    │   └── pipeline_design.md         ← Step 4 + Step 5 审核附录
    ├── 技能包/                        ← Step 6 产出
    │   ├── workflows/
    │   ├── skills/
    │   └── README.md
    └── 验证/
        ├── verification_report.md     ← Step 7 静态检查产出
        └── outputs/                   ← verify_report_pipeline 运行时产出
            ├── c1_data_issues.json
            ├── c2_content_issues.json
            ├── c3_format_issues.json
            ├── c4_visual_issues.md
            ├── issue_report.md
            ├── verification_log.json
            └── verification_report.md ← 端到端验证最终交付物
```


## 文档读取与中文处理规范

本技能及生成的子技能涉及大量文档和数据文件的读取。在执行任务或编写脚本读取文档时，必须严格遵守以下规范：

- **验证中文显示**：读取文本时需验证中文是否正常显示，出现乱码应立即切换编码或使用备用提取方式，不要反复尝试同一条失败路径。
- **纯文本文件读取**：读取 TXT/CSV/JSON 等纯文本文件时，默认尝试使用 `utf-8` 读取；如遇乱码或 `UnicodeDecodeError`，依次尝试 `gb18030`、`gbk` 或 `utf-8-sig`。
- **Office 文件读取**：读取 Excel、Word 文件，使用 `python-docx` / `pandas` / `openpyxl` 处理。
- **PDF 文件读取**：读取 PDF 优先使用 `pdfplumber` 或 `PyMuPDF (fitz)` 读取，若提取失败，自动转入 OCR 流程。OCR 优先通过 `PaddleOCR` 处理。

