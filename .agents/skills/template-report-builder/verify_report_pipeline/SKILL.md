---
name: verify_report_pipeline
description: 端到端报告验证技能 — 对生成的报告执行数据完整性、内容质量、格式合规和视觉审查，自动修复可修复问题，迭代至通过或标记人工介入
generated_by: template-report-builder v2.1
---

# 报告管线端到端验证器

## 概述

独立验证技能。接收最终报告产物，从四个维度（数据/内容/格式/视觉）审查质量，产出问题清单和修复方案，并自动执行可修复项。

与 template-report-builder Part B Step 7 互补：Step 7 做技能包的静态结构检查，本技能做报告产物的运行时质量验证。

## 工作目录约定

本技能应在 `template_{report_type}/` 工作目录下执行。所有输入文件路径均相对于此目录：

| 文件 | 默认路径 |
|------|---------|
| 最终报告 | `output/最终报告.docx` |
| project_info.json | `output/project_info.json` |
| 报告模板 | `模板/报告模板.docx` |
| 原始数据 Excel | `资料/` 目录下 |
| preliminary_inference.md | `分析/preliminary_inference.md` |

verify_report_pipeline 自身的脚本和 checkers 位于 `agnets/skills/template-report-builder/verify_report_pipeline/` 目录下。执行脚本时需使用绝对路径或在命令中指定正确的相对路径。

## 前置依赖

| 输入 | 必需 | 说明 |
|------|:---:|------|
| 最终报告 .docx | 是 | 验证对象 |
| project_info.json | 是 | 数据完整性检查的参照 |
| 报告模板 .docx | 是 | 格式基准提取来源 |
| format_baseline.json | 否 | 如已提取则跳过 Step 0.5 |
| validation_rules.json | 否 | 自定义数据校验规则 |
| preliminary_inference.md | 否 | 术语表（内容质量检查用） |
| 原始数据 Excel | 否 | 跨表一致性检查用 |

## 执行流程

### Step 0: 物料收集与基准提取

Agent 展示物料清单，确认路径。若无 format_baseline.json：

`uv run python checkers/format_compliance/extract_baseline.py --template "报告模板.docx" --output "format_baseline.json"`

确定视觉审查策略：Agent 有视觉能力则启用 C4，否则 C4 降级为文本审查。

### Step 1-4: 四道检查并行

Agent 一次性启动四个检查器。C1-C3 为脚本执行，C4 为 Agent 读图。

#### C1: 数据完整性

`uv run python checkers/data_integrity/check_data.py --json "project_info.json" --rules "fix_engine/validation_rules.json" --output "outputs/c1_data_issues.json"`

#### C2: 内容质量

`uv run python checkers/content_quality/check_content.py --docx "最终报告.docx" --json "project_info.json" --terms "preliminary_inference.md" --output "outputs/c2_content_issues.json"`

#### C3: 格式合规

`uv run python checkers/format_compliance/check_format.py --docx "最终报告.docx" --baseline "format_baseline.json" --output "outputs/c3_format_issues.json"`

#### C4: 视觉审查

`uv run python checkers/visual_review/render_pages.py --docx "最终报告.docx" --output "outputs/pages/"`

Agent 读取 outputs/pages/page_*.png，按抽查策略审查。产出 outputs/c4_visual_issues.md。

### Step 5: 汇总问题清单

Agent 读取 C1-C4 产出，合并去重，生成 outputs/issue_report.md：阻断项清单 + 警告项清单 + 每项修复策略。

### Step 6: 修复方案与执行

**6.1 自动修复：**

`uv run python fix_engine/auto_fix.py --issues "outputs/c3_format_issues.json" --rules "fix_engine/fix_rules.json" --baseline "format_baseline.json" --docx "最终报告.docx" --json "project_info.json" --output "最终报告_fixed.docx"`

**6.2 用户决策项：** Agent 逐项 AskUserQuestion

**6.3 上游回滚项：** 标注回滚目标和重跑命令

### Step 7: 重验证（迭代）

修复后只重跑受影响检查器子集。最多 3 轮迭代。记录每轮到 outputs/verification_log.json。

### Step 8: 交付验证报告

产出 outputs/verification_report.md：验证摘要、每轮迭代记录、最终残留问题、人工介入项。

## 输出物清单

| 文件 | 说明 |
|------|------|
| format_baseline.json | 从模板提取的格式标准 |
| outputs/c1_data_issues.json | C1 数据完整性问题 |
| outputs/c2_content_issues.json | C2 内容质量问题 |
| outputs/c3_format_issues.json | C3 格式合规问题 |
| outputs/c4_visual_issues.md | C4 视觉审查笔记 |
| outputs/pages/page_*.png | 渲染页面（临时） |
| outputs/issue_report.md | 合并去重后的问题清单 |
| outputs/fix_plan.md | 修复方案 |
| outputs/verification_log.json | 迭代记录 |
| outputs/verification_report.md | 最终交付物 |

## 快速开始

```
# Step 0.5: 提取格式基准
uv run python checkers/format_compliance/extract_baseline.py --template "模板/报告模板.docx" --output "format_baseline.json"

# Step 1-4: 并行检查（在 Agent 中执行）

# Step 6: 自动修复
uv run python fix_engine/auto_fix.py --issues "outputs/c3_format_issues.json" --rules "fix_engine/fix_rules.json" --baseline "format_baseline.json" --docx "最终报告.docx" --json "output/project_info.json" --output "最终报告_fixed.docx"
```
