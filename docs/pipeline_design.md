> ⚠️ **已废弃**: 此文件为旧版管线设计（2026-05-28），最新版本见 `template_tree_protection/管线/pipeline_design.md`（v2, 2026-05-31）。

# 城市树木保护专章 — 技能拆分方案 (pipeline_design.md)

> 本文档由 `template-report-builder` 元技能 Step 4 产出。
> 基于 `report_anatomy.md` 的结构分析结果设计。
> 分析日期：2026-05-28

---

## 1. 拆分方案总览

### 1.1 模拟 Agent 产出的拆分方案

按照 SKILL.md Step 4 的拆分原则（职责单一、数据依赖排序、关键节点审核、中间文件连接），Agent 应产出以下拆分方案：

| # | 技能名 | 职责 | 输入 | 输出 | 内容类型覆盖 |
|---|---|---|---|---|---|
| 1 | `process_raw_data` | 处理树木调查原始数据（OCR/Excel解析） | 现场照片 + Excel清单 | 标准化Excel + 附表docx | DATA_DRIVEN |
| 2 | `extract_project_info` | 提取项目背景信息 | 可研报告文本 | `project_info.json` | SEMI_STATIC + USER_INPUT |
| 3 | `generate_tables` | 拆分生成各章节子表格 | 标准化Excel | 子表docx + tree_overview | DATA_DRIVEN |
| 4 | `generate_narratives` | 生成各章节文字概况 | tree_overview + Excel | 文字段落 → JSON | AI_GENERATED + DATA_DRIVEN |
| 5 | `generate_conclusion` | 生成结论章节 | tree_overview + 文字概况 | 结论文本 → JSON | AI_GENERATED |
| 6 | `render_report` | 总装渲染最终报告 | JSON + 所有docx子表 + 模板 | 最终报告.docx | 全部 |

---

## 2. 与参照技能包的交叉验证

### 2.1 参照技能包实际结构（从 `agnets/skills/skills/` 提取）

| # | 参照技能名 | 职责 | 脚本数 |
|---|---|---|---|
| 1 | `process_trees` | OCR编号提取 + Excel构建 + 图片校正 + 生成初始附表 | 4 |
| 2 | `extract_project_info` | 从可研报告提取项目背景 → JSON | 0（Agent纯对话） |
| 3 | `generate_tree_tables` | 从Excel拆分生成各章节子表 + 更新JSON概览 | 1 |
| 4 | `generate_text_summaries` | 从tree_overview生成各章节文字概况 → JSON | 1 |
| 5 | `generate_chapter5_conclusion` | 动态生成结论章提示词 + LLM生成 → JSON | 2 |
| 6 | `render_final_report` | 总装渲染 JSON + docx子表 → 最终报告 | 1 |

### 2.2 对照分析

| 模拟方案 | 参照实际 | 一致性 | 偏差说明 |
|---|---|---|---|
| `process_raw_data` | `process_trees` | ✅ 一致 | 名称不同但职责相同 |
| `extract_project_info` | `extract_project_info` | ✅ 完全一致 | — |
| `generate_tables` | `generate_tree_tables` | ✅ 一致 | 参照版还负责更新 tree_overview |
| `generate_narratives` | `generate_text_summaries` | ✅ 一致 | — |
| `generate_conclusion` | `generate_chapter5_conclusion` | ✅ 一致 | 参照版用 prepare_prompt.py 先生成提示词 |
| `render_report` | `render_final_report` | ✅ 一致 | — |

**技能数量**：模拟方案 6 个 = 参照实际 6 个 ✅  
**拆分合理性偏差**：0（目标 ≤±2）✅

### 2.3 参照技能包中额外存在但未被 SKILL.md 拆分逻辑覆盖的内容

| 项 | 说明 |
|---|---|
| `tree-protection` 目录 | 旧版技能包残留，未被工作流引用 |
| `拆分树木表格` 目录 | 中文命名的实验性目录，功能已被 `generate_tree_tables` 取代 |

---

## 3. 技能依赖图

```mermaid
graph TD
    subgraph "阶段一: 数据处理"
        A["process_raw_data<br/>处理树木调查原始数据"]
        B["extract_project_info<br/>提取项目背景信息"]
    end

    subgraph "阶段二: 内容生成"
        C["generate_tables<br/>拆分生成章节子表"]
        D["generate_narratives<br/>生成文字概况"]
        E["generate_conclusion<br/>生成结论章节"]
    end

    subgraph "阶段三: 总装"
        F["render_report<br/>渲染最终报告"]
    end

    A -->|"标准化Excel + 附表docx"| C
    B -->|"project_info.json (基础)"| C
    C -->|"tree_overview + 子表docx"| D
    C -->|"tree_overview"| E
    D -->|"文字概况 → JSON"| E
    D -->|"文字概况 → JSON"| F
    E -->|"结论文本 → JSON"| F
    A -->|"附表docx"| F
    C -->|"子表docx"| F

    A -.->|"【审核】附表内容"| U((用户))
    B -.->|"【审核】提取结果"| U
    C -.->|"【审核】子表格式"| U
    D -.->|"【审核】文字段落+迁移方案"| U
    E -.->|"【审核】结论全文"| U
```

---

## 4. 数据传递规范

### 4.1 中间数据文件

| 文件 | 生成技能 | 消费技能 | 格式 |
|---|---|---|---|
| `project_info.json` | extract_project_info → generate_tables → generate_narratives → generate_conclusion | 全部下游 | JSON (UTF-8) |
| `原址保护树木清单合集.xlsx` | process_raw_data | generate_tables, generate_narratives | Excel |
| `迁移树木清单合集.xlsx` | process_raw_data | generate_tables, generate_narratives | Excel |
| `砍伐树木清单合集.xlsx` | process_raw_data | generate_tables | Excel |
| `tables/*.docx` | process_raw_data, generate_tables | render_report | Word docx |

### 4.2 project_info.json 字段演进

```
extract_project_info 写入:
  ├── project_name, project_short_name
  ├── client_name, project_location
  ├── project_content, project_significance
  ├── investigation_scope, contract_no
  └── report_date_cn, report_date_num

generate_tables 追加:
  ├── has_ancient, has_ancient_reserve, has_big_tree, has_other_tree
  ├── has_retained, has_relocated, has_felled
  └── tree_overview: {ancient/reserve/big/other → total/retained/relocated/felled/ids}

generate_narratives 追加:
  ├── chapter2_summary_general, chapter2_summary_ancient
  ├── chapter2_summary_big_tree, chapter2_summary_other_tree
  ├── paragraph_retain_list, paragraph_relocate_list
  └── paragraph_relocate_destination

generate_conclusion 追加:
  └── chapter5_conclusion
```

---

## 5. 发现的问题

### [BUG-4.1] SKILL.md 典型拆分模式表只有 5 个技能，遗漏了"结论生成"

- **SKILL.md 原文**（第133行附近）：典型拆分 5 个技能
- **参照实际**：6 个技能（结论生成是独立技能，因为需要 LLM 介入）
- **影响**：Agent 可能合并 narratives 和 conclusion，导致单个技能过于复杂
- **建议修复**：典型拆分模式增加第 6 个技能 `generate_summaries`

### [GAP-4.1] SKILL.md 未指引 Agent 参考工作区已有技能包

- **现状**：Step 4 拆分原则是通用的，没有提示 Agent 检查工作区是否已有可参照的技能包
- **影响**：Agent 可能从零设计拆分方案，而忽略用户已有的成熟方案
- **建议修复**：在 Step 4 开头增加"参照检查"子步骤

### [GAP-4.2] `project_info.json` 字段设计时机

- **现状**：JSON 字段在 Step 6（生成技能包）时才确定
- **实际情况**：参照技能包中，JSON 字段的演进路径是在 Step 4 就需要明确的
- **建议修复**：Step 4 应要求产出 JSON 字段演进图

### [ENHANCE-4.1] 技能拆分应标注脚本数量

- 参照技能包中每个技能包含 0~4 个脚本不等
- SKILL.md 的拆分方案表应增加"预计脚本数"列，帮助评估开发量

---

*分析完成：2026-05-28*
