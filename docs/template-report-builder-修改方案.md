# template-report-builder SKILL.md 修改方案

> **版本**: v2.1
> **日期**: 2026-05-30
> **状态**: 已确认，可执行
> **前置**: debug_plan.md / debug_log.md / report_anatomy.md / pipeline_design.md / template-report-builder-套话识别方案.md
> **目标**: 指导 SKILL.md 的后续修改和「树木保护专章」测试用例的验证
>
> **v2.1 变更**: 合并套话识别框架。新增第 2 章"套话识别框架（通用）"，修改 Step 1.5/2/3/3.5 引用该框架，扩充任务清单。

---

## 1. 架构变更：元技能一分为二

将 `template-report-builder` 从"7步一体"重构为两个独立技能：

```
template-report-builder (元技能)
│
├── Part A: 模板构建器 (template-builder)
│   Step 1 → 1.5 → 2 → 3 → 3.5
│   产出: 报告模板.docx + placeholder_registry.json
│   用户参与度: 高（审核 Word 是用户熟悉的场景）
│   独立价值: ✅ 模板本身可手动填写，不依赖 Part B
│
└── Part B: 数据填充管线 (data-pipeline-builder)
    Step 4 → 5 → 6 → 7
    产出: 技能包（处理数据 + 填充模板）
    用户参与度: 低（Agent 自动执行为主）
    依赖: Part A 的模板和 placeholder_registry.json
```

**拆分理由**：

1. Word 模板是用户最熟悉的审核载体，比 markdown 技术文档更直觉
2. 模板中的占位符 `{{variable}}` 即 Part A/B 之间的接口契约，无需额外接口文档
3. Part A 产出有独立价值——即使不做自动化，模板也能手工填写
4. Part B 聚焦于"怎么获取数据"，不再操心"内容放在哪里"

---

## 2. 套话识别框架（通用）

**这是本次修改的核心方法论新增。**

### 2.1 核心原理：内容来源决定复用性

判断一段文字是否可以直接写入模板，**不应看"它读起来像不像套话"，而应追溯它的内容来源是什么**。

```
┌─────────────────────────────────────────────────────┐
│  内容来源光谱                                           │
│                                                     │
│  外部权威 ──────────── 半外部 ──────────── 项目内部      │
│  (可直接照抄)           (框架照抄)         (不能照抄)     │
│                                                     │
│  法律条文            工程规范方法      项目概况           │
│  行政法规            技术标准参数      实测数据           │
│  部门规章            行业惯例措辞      条件性结论          │
│  政策文件            专业术语定义      方案比选            │
│  国家/行业标准        审批常见要求      建设条件分析        │
│  地方标准                                   │
│  法定名词定义                                 │
└─────────────────────────────────────────────────────┘
```

> 此光谱是报告类型无关的。编制依据中的法规列表、术语定义、调查方法中的测量步骤——这些内容的共同点是**它们来自某个可引用的外部权威文件**，而非编制者原创。

### 2.2 五维评估法

Agent 对报告中每个段落/章节，从以下五个维度评估可复用性：

| 维度 | 核心问题 | 高复用指示信号 |
|------|---------|--------------|
| **来源引用性** | 这段文字是否引用了某个外部文件？ | 段落中出现"根据《XX》"、"应符合 XX 规范"、文件编号 |
| **跨项目不变性** | 换一个项目，这段话变不变？ | 在多份报告中几乎逐字相同 |
| **时间稳定性** | 5 年后这段话还需要改吗？ | 引用的法规未被废止，技术标准未更新 |
| **作者相关性** | 这段话的措辞取决于编制单位吗？ | 不同编制单位的报告对此段的措辞一致 |
| **数据依赖性** | 这段话包含项目特定的数字/条件吗？ | 段落中没有项目特定的数字、日期、名称、地点 |

**评估规则**：

- 五维全部高复用 → 直接写入模板
- 来源引用性+跨项目不变性都高，但数据依赖性中 → 框架写入 + 变量位点
- 仅跨项目不变性高但无书面来源 → 写入但标注"请核对"
- 数据依赖性高 → 不写入，只留占位符

### 2.3 分类标签体系

基于五维评估，在现有 `STATIC / SEMI_STATIC / DATA_DRIVEN / AI_GENERATED / USER_INPUT` 标签之上，增加第二维度的复用性标签：

```
REUSABLE_DIRECT      — 五维全部高复用，可直接逐字写入模板
REUSABLE_FRAMEWORK   — 框架可复用，需在变量位点插入 {{variable}}
REUSABLE_CONDITIONAL — 存在条件逻辑，用 {{#if has_xxx}}...{{/if}} 包裹
NOT_REUSABLE         — 完全依赖项目数据，不能写入模板
```

**两套标签的对应关系**：

| 原有标签 | 复用性标签 | 说明 |
|---------|-----------|------|
| `STATIC` | `REUSABLE_DIRECT` | STATIC 只说"每次几乎一样"，新标签解释了**为什么**（外部权威来源） |
| `SEMI_STATIC` | `REUSABLE_FRAMEWORK` | SEMI_STATIC 只说"框架+变量"，新标签明确框架来自外部规范 |
| `DATA_DRIVEN` | `NOT_REUSABLE` | 数据驱动的内容天然不可复用 |
| `AI_GENERATED` | `NOT_REUSABLE` / `REUSABLE_FRAMEWORK` | 论述性文字，可能框架可复用但内容不可 |
| `USER_INPUT` | `NOT_REUSABLE` | 用户输入天然不可复用 |
| `ATTACHMENT` | — | 附件插入逻辑独立，不适用复用性判断 |

### 2.4 Agent 识别操作流程

Agent 在 Step 1.5 → Step 2 阶段按以下顺序识别套话：

```
步骤 A: 跨报告对照（需 ≥2 份参考报告）
  ├── 对每份参考报告的同一章节进行文本相似度比较
  ├── 相似度 > 80% 的段落 → 标记为"候选套话"
  ├── 相似度 50-80% 的段落 → 标记为"框架套话"
  ├── 标注差异部分 → 记录为"变量位点"
  └── 只有 1 份报告时，跳过对照，降级为"检查编制指引原文"

步骤 B: 来源追溯
  ├── 对候选套话段落，检查编制指引/规范是否有对应原文
  ├── 有原文 → REUSABLE_DIRECT，记录来源文件+章节号
  ├── 无原文但跨报告高度相似 → REUSABLE_FRAMEWORK，来源标注为"行业惯例"
  ├── 有原文但有条件触发逻辑 → REUSABLE_CONDITIONAL
  └── 都不满足 → 降级为 NOT_REUSABLE

步骤 C: 时效性检查
  ├── 检查引用文件的版本/修订日期
  ├── 标记可能过期的引用（如引用已废止标准、已修订法规）
  └── 对标记过期的引用，在 placeholder_registry.json 中记录"需核对版本"

步骤 D: 生成套话清单
  └── 输出 boilerplate_inventory.json
```

### 2.5 多源择优策略

当多份参考报告对同一套话的措辞有差异时，按以下优先级选择写入模板的版本：

1. **编制指引原文最接近的版本**（权威性优先）
2. **日期最新的报告**（时效性优先）
3. **措辞最完整的版本**（完整性优先——选最长的）
4. 在模板中用 Word 批注标注与其他版本的差异

### 2.6 跨报告类型推广

此框架设计为报告类型无关。适用于：

| 报告类型 | 套话来源示例 |
|---------|------------|
| 树木保护专章 | 《广州市城市树木保护专章编制指引》、绿化条例、行业技术规程 |
| 水土保持方案 | 《水土保持法》、《开发建设项目水土保持技术规范》 |
| 环境影响评价 | 《环境影响评价法》、《建设项目环境影响评价技术导则》 |
| 安全评估报告 | 《安全生产法》、各行业安全规程 |
| 消防专篇 | 《消防法》、《建筑设计防火规范》 |
| 可研报告 | 行业建设标准、技术经济指标规范 |

**局限性**（不可推广的情况）：
- 只有 1 个样本 → 无法跨报告对照，降级为仅检查编制指引原文
- 新兴领域无编制指引 → 无法确定什么是"标准做法"
- 企业内部报告（无公开规范） → 套话可能隐藏在未被收录的口头惯例中
- 纯法律文书 → 不适用此框架（法律文书本身就是外部权威）

### 2.7 新产出物：boilerplate_inventory.json

Step 3.5 新增产出物（与 `placeholder_registry.json` 并列），记录哪些段落被直接写入模板及其来源：

```json
{
  "version": "1.0",
  "source_reports": [
    {"file": "完整报告1.pdf", "date": "2022-XX"},
    {"file": "完整报告2.pdf", "date": "2024-07"}
  ],
  "boilerplate_entries": [
    {
      "chapter": "1.3 保护原则",
      "label": "REUSABLE_DIRECT",
      "source_type": "regulation",
      "source_ref": "编制指引 §X.X",
      "consistency": 1.0,
      "written_to_template": true
    },
    {
      "chapter": "1.4.2 指导性文件",
      "label": "REUSABLE_DIRECT",
      "source_type": "policy",
      "source_ref": "各级政策文件",
      "consistency": 0.85,
      "variants": [
        {"report": "完整报告1", "has": "古树名木保护条例(2025)"},
        {"report": "完整报告2", "has_not": "古树名木保护条例(2025)"}
      ],
      "resolution": "使用最新版本，标注需核对法规版本",
      "written_to_template": true
    },
    {
      "chapter": "2.1.3 调查方法",
      "label": "REUSABLE_FRAMEWORK",
      "source_type": "industry_practice",
      "consistency": 0.85,
      "variable_slots": ["测量工具型号", "RTK精度位数"],
      "written_to_template": true
    }
  ],
  "coverage_stats": {
    "total_chapters": 35,
    "reusable_direct": 8,
    "reusable_framework": 12,
    "reusable_conditional": 5,
    "not_reusable": 10,
    "estimated_template_prefill": "约40%的正文内容可直接写入模板"
  }
}
```

---

## 3. 各步骤修改规格

### Step 1（物料收集）— 已修改，补充模板示例

**现状**: SKILL.md L41-59 已落地主动索取+追问+CMap 警告。

**待补充**: `material_checklist.md` 缺少格式模板。在 SKILL.md Step 1 末尾增加示例：

```markdown
# material_checklist.md 模板

> 项目: {{project_name}}
> 收集日期: YYYY-MM-DD

## 已收集物料

| 编号 | 文件名 | 类型 | 格式 | 简要描述 | 路径 |
|------|--------|------|------|----------|------|
| M-1  | XX专章.pdf | 报告成品 | PDF/253页 | 含附件图件 | 资料/... |
| M-2  | 编制指引.pdf | 编制指引 | PDF/30页 | CMap缺失需OCR | 资料/... |

## 缺失项及影响

| 缺失物料 | 影响 | 替代方案 |
|----------|------|----------|
| 空白模板 | 无法提取占位符，需从成品逆向 | Step 3.5 自动生成 |

## 用户补充备注

- （用户口头说明的额外信息，原文记录）
```

---

### Step 1.5（阅读理解与初步推断）— 已修改，需补调试验证

**现状**: SKILL.md L66-98 已落地，但从未在测试用例中实际产出 `preliminary_inference.md`。

**待修改**: 明确与 Step 2 的精度边界：

| | Step 1.5 初判 | Step 2 精析 |
|--|--|--|
| **标题深度** | 一级/二级标题（7章+子章） | 三级标题+内容标签 |
| **内容分类** | 不做 | 每个章节标注复合标签 |
| **变量** | 不做 | 全量变量清单+计算规则 |
| **侧重点** | 术语定义、格式规范、风险识别 | 数据流、依赖关系、附件结构 |

保留当前的开放性问题设计（"有没有不成文规定？"）——大量行业隐性知识未被文本化，只能通过开放性提问激发。可辅以引导性提示帮用户打开思路，但不替代开放性问题。

**新增 1.5.4 跨报告套话对照**（当用户提供 ≥2 份报告成品时执行）:

在现有 1.5.1~1.5.3 之后增加：

```markdown
**1.5.4 跨报告套话对照**:

对报告中的关键章节，选取 2-3 份报告成品进行逐段文本对比：
- 逐句标注一致性（完全一致 / 大意一致 / 完全不同）
- 一致性 > 80% 的段落 → 记录为"候选套话"，追溯其来源规范性文件
- 一致性 50-80% 的段落 → 记录为"框架套话"，标注差异部分（即变量位点）
- 一致性 < 50% 的段落 → 标记为项目特定，不纳入套话

产出追加到 preliminary_inference.md：
- **6. 候选套话清单**: 按章节列出高一致性段落，标注来源 + 跨报告对比摘要
- **7. 变量位点**: 高一致性段落中的差异部分（如某报告多了一条法规、工具型号不同）

> 此产出将直接指导 Step 3.5 的模板生成——Step 3.5 不再对所有 STATIC 内容
> 只标记占位符，而是优先将候选套话写入模板，只在变量位点才插入 {{variable}}。
```

---

### Step 2（结构分析）— 增加执行摘要和指引

**待修改**（改 SKILL.md Step 2 产出要求）：

1. **文档开头增加前置依赖声明**:
   ```
   > 前置依赖: preliminary_inference.md (Step 1.5 产出)
   ```

2. **文档开头增加执行摘要**（30行以内）:
   ```markdown
   ## 执行摘要
   - 识别章节数: 30/35 (86%)
   - 动态变量: 15个全局 + 8个局部
   - 内容类型分布: STATIC 20% / DATA_DRIVEN 30% / AI_GENERATED 25% / ...
   - 偏差: 缺失2个条件章节, 新增1个扩展章节
   - 外部依赖: CAD图纸(3处)、GIS数据(1处)、第三方报告(1处)
   ```

3. **文档末尾增加"对后续步骤的指引"**: 基于分析结果，标注 Step 3.5 生成模板和 Step 4 设计管线时应特别关注的要点。

4. **增加套话来源标注（2.4.1）**: 在 Step 2 的内容分类标签部分增加：

   ```markdown
   **2.4.1 套话来源标注**:

   对标记为 STATIC / SEMI_STATIC 的内容，增加第二维度标签（参见第 2 章套话识别框架）：
   - REUSABLE_DIRECT: 源自某法规/标准/指引的具体条款 → 模板直接写入全文
   - REUSABLE_FRAMEWORK: 行业通用框架但无单一书面来源 → 模板写入框架+变量位点
   - REUSABLE_CONDITIONAL: 存在条件触发逻辑 → 模板用 {{#if has_xxx}} 包裹
   - NOT_REUSABLE: 不应尝试复用

   标注格式: 在原有标签后添加来源
   - `STATIC` → `STATIC [REUSABLE_DIRECT, 来源: XX法规第Y条]`
   - `SEMI_STATIC` → `SEMI_STATIC [REUSABLE_FRAMEWORK, 来源: 行业通用做法]`

   仅有行业惯例（无书面来源）的段落，在模板中写入时需标注"请核对是否适用"。
   ```

---

### Step 3（用户审核）— 审核记录合并到 report_anatomy.md 附录

**修改要点**: 不再产出独立的 `review_record.md`，改为 Agent 在对话中结构化记录，追加到 `report_anatomy.md` 末尾。

**Agent 审核对话流程**（写入 SKILL.md Step 3）:

```
(a) 展示执行摘要，请用户通读
(b) 展示套话识别结果（若有 ≥2 份参考报告）：
    ✅ 可直接写入模板的段落 (REUSABLE_DIRECT): N 项
    ⚠️ 框架可写入的段落 (REUSABLE_FRAMEWORK): N 项
    🔀 条件入的段落 (REUSABLE_CONDITIONAL): N 项
    ❌ 不写入的段落 (NOT_REUSABLE): N 项
    → 预计约 X% 正文可直接填入模板
    → 询问："有没有本应是套话但标记为动态的？有没有需要调整的？"
(c) 逐大类确认（不是逐章节）：
    → 章节骨架是否准确？
    → 内容分类标签+复用性标签是否合理？
    → 变量清单是否完整？
    → 附件表格结构是否正确？
(d) 收集开放性补充
(e) 整理为结构化记录，追加到 report_anatomy.md 末尾
(f) 展示记录给用户做最终确认
```

**`report_anatomy.md` 附录格式**:

```markdown
---

## 附录：用户审核记录

> 审核日期: 2026-XX-XX
> 审核状态: ✅ 已确认 / ⚠️ 部分待补充

### 章节骨架审核

| 章节 | 状态 | 用户反馈 |
|------|------|----------|
| 第1章 总则 | ✅ 已确认 | — |
| 第2章 树木资源调查 | ⚠️ 待补充 | 2.2.2本项目不适用，确认省略 |

### 待补充事项跟踪

| 编号 | 待补充内容 | 责任步骤 | 状态 |
|------|-----------|----------|------|
| P-1 | 补充 design_unit 变量 | Step 3.5 前处理 | 🔲 未处理 |
```

**闭环规则**:
- Step 3.5 开始前：Agent 先消化待补充项（能处理的直接处理，需用户输入的追问）
- Step 6 之前：不允许存在任何 🔲 状态

---

### Step 3.5（新增）— 生成带占位符的 Word 模板

**这是本次修改的核心新增步骤。**

**前置**: `report_anatomy.md`（含用户审核附录 + 复用性标签）+ `preliminary_inference.md`（含候选套话清单）

**核心理念变更**:

```
旧逻辑: 所有 STATIC / SEMI_STATIC 内容 → 标记占位符 {{variable}}
新逻辑: 套话优先写入 → 变量位点插入占位符 → 真正的动态内容才留空白
```

**Agent 操作——按以下顺序生成模板**:

**第 1 遍: 写入套话（REUSABLE_DIRECT）**

遍历 `report_anatomy.md` 中所有标记 `REUSABLE_DIRECT` 的段落:
- 从参考报告中提取对应全文（优先选择与编制指引原文最接近、日期最新、措辞最完整的版本）
- 直接写入 Word 模板对应位置，无需标记占位符
- 若多份报告间存在差异（如某条法规增减），在模板中用 Word 批注标注差异，提醒用户核对

**第 2 遍: 写入框架 + 变量（REUSABLE_FRAMEWORK）**

遍历所有标记 `REUSABLE_FRAMEWORK` 的段落:
- 写入固定框架文字
- 在 `preliminary_inference.md` 记录的变量位点处插入 `{{variable}}` 占位符
- 若来源仅为"行业惯例"（无书面依据），在模板中标注"请核对是否适用于本项目"

**第 3 遍: 写入条件块（REUSABLE_CONDITIONAL）**

遍历所有标记 `REUSABLE_CONDITIONAL` 的段落:
- 用 `{{#if has_xxx}}...{{/if}}` 包裹整个条件块
- 在条件块内写入框架文字 + 变量位点
- 条件块在模板中用黄色高亮标记，正式生成时去除高亮

**第 4 遍: 处理动态内容（NOT_REUSABLE）**

| 内容标签 | 模板处理方式 |
|---------|-------------|
| `DATA_DRIVEN` | 预留表格结构 + `{{insert_table:名称}}` 锚点 |
| `AI_GENERATED` | `{{ai:章节名:提示词摘要}}` 特殊占位符 |
| `USER_INPUT` | `{{user:字段名}}` 提示用户手动输入 |
| `ATTACHMENT` | `{{insert_attachment:名称}}` 锚点 |

**多源择优策略**（当多份参考报告对同一套话措辞有差异时）:
1. 编制指引原文最接近的版本（权威性优先）
2. 日期最新的报告（时效性优先）
3. 措辞最完整的版本（完整性优先）
4. 在模板中用 Word 批注标注与其他版本的差异

**格式规范**:
- 使用 `python-docx` 生成
- 如果用户提供了报告成品，从中提取样式（字号/字体/页眉页脚）应用到模板
- 占位符统一用 `{{}}` 标记，与现有 `render_final_report` 的约定一致
- 条件块在模板中用黄色高亮+批注标记（`{{#if has_xxx}}` 和 `{{/if}}`），正式生成时去除高亮

**产出物**:
- **`报告模板.docx`** — 带占位符的 Word 模板文件（套话已预填）
- **`placeholder_registry.json`** — 占位符注册表（仅含第2遍和第4遍产生的占位符）
- **`boilerplate_inventory.json`** — 套话写入清单（格式见第 2.7 节），记录哪些段落被直接写入及其来源、一致性、版本差异

**`placeholder_registry.json` 格式**（同原方案，保持不变）:
```json
{
  "version": "1.0",
  "source": "report_anatomy.md v1.0",
  "placeholders": [
    {
      "name": "project_name",
      "type": "simple",
      "data_source": "project_info.json",
      "chapters": ["全文"],
      "example": "迎宾大道机场立交节点交通优化改造项目"
    },
    {
      "name": "insert_table:迁移利用清单",
      "type": "table_insert",
      "data_source": "拆分树木表格技能产出",
      "chapters": ["5.1"],
      "example": null
    },
    {
      "name": "ai:结论:基于tree_overview",
      "type": "ai_generate",
      "data_source": "tree_overview + 文字概况",
      "chapters": ["7.1"],
      "prompt_hint": "基于tree_overview数据生成结论性段落"
    }
  ]
}
```

**用户审核**: 用户打开 Word 审核结构和预填的套话内容。Agent 展示 `boilerplate_inventory.json` 的摘要，告知用户哪些是自动写入的、哪些是框架、哪些留了空白。Agent 根据反馈修改后产出确认版本。

---

### Step 4（设计技能拆分方案）— 聚焦数据填充管线

**修改要点**:

- **目标变更**: 从"生成完整技能包"变为"生成能填充模板的数据管线"
- **前置依赖**: `report_anatomy.md` + `placeholder_registry.json` + `boilerplate_inventory.json`
- 拆分方案的输入变为 `placeholder_registry.json` 的占位符清单——每个占位符对应一条数据获取路径，技能就按数据来源分组
- `boilerplate_inventory.json` 中标记为 `written_to_template: true` 的条目**不需要技能来处理**——这些内容已在模板中，技能只需填充剩余的占位符

**保留的增强项**:

1. **Agent 执行视图**: `pipeline_design.md` 增加 YAML 格式的结构化指令块:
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
   每个技能标注 `fills_placeholders`，与 `placeholder_registry.json` 形成映射。

2. **参照检查**: 检查工作区已有技能包，优化而非从零设计。

3. **两级方案**: 推荐方案 + 精简备选方案（项目简单时用）。

---

### Step 5（用户审核流程设计）— 合并到 pipeline_design.md

同 Step 3 方案：审核记录追加到 `pipeline_design.md` 末尾附录，不产出独立文档。

---

### Step 6（生成技能包）— 增强

修改要点:

1. **前置依赖增加 `preliminary_inference.md`**: 用于术语一致性检查
2. **标注来源版本**: 生成的 SKILL.md 在 YAML 头中增加:
   ```yaml
   generated_by: template-report-builder v2.0
   source_anatomy: report_anatomy.md v1.0
   source_template: 报告模板.docx v1.0
   ```
3. **自动生成 `README.md`**: 包含技能包概述、快速开始命令、目录结构、依赖项
4. **输出路径策略**: 项目专用 → 工作区 `agnets/`；通用复用 → 全局 `~/.agents/skills/`
5. **依赖管理**: 含脚本的技能目录必须包含 `requirements.txt`
6. **`render_report` 简化**: 核心逻辑变为"读 JSON + 读模板 → 替换占位符 → 插入子表 → 输出"

---

### Step 7（验证与交付）— 增强

修改要点:

1. **新增 `verification_report.md`** 检查清单:
   - ☐ 所有 SKILL.md 含 6 项必备内容
   - ☐ Workflow 引用的技能名与目录名一致
   - ☐ Python 脚本语法检查通过
   - ☐ `placeholder_registry.json` 中的每个占位符都有对应的数据来源技能
   - ☐ `boilerplate_inventory.json` 中 `written_to_template: true` 的条目在 `报告模板.docx` 中已实际写入
   - ☐ `project_info.json` 字段与所有消费技能的引用一致
   - ☐ 所有脚本支持 `--help` 参数

2. **首次运行指引**: 端到端命令序列、预期耗时、常见报错

---

## 4. 工作目录规范

元技能是通用的，但每次使用时针对的是**某一类具体报告**。为保持目录清晰，所有该类报告相关的产出都应集中在一个统一的工作目录下。

### 4.1 目录命名与位置

Agent 在 Step 1 收集物料时，应在用户工作区下创建（或确认已存在）以报告类型命名的工作目录：

```
{用户工作区}/
└── template_{报告类型}/          ← 根目录，按报告类型命名
```

命名规则：`template_` 前缀 + 报告类型简称（英文下划线或中文均可）。例如：
- `template_tree_protection/` — 树木保护专章
- `template_water_soil/` — 水土保持方案
- `template_env_impact/` — 环境影响评价

### 4.2 内部结构

```
template_tree_protection/           ← 工作根目录
│
├── 资料/                           ← 用户提供的原始物料（Step 1 收集）
│   ├── 报告成品.pdf
│   ├── 编制指引.pdf
│   ├── 数据样本.xlsx
│   └── 预处理/                    ← PDF转图片等衍生物
│       └── guidance_pages/*.png
│
├── 分析/                           ← Part A 过程文档（Step 1~3）
│   ├── material_checklist.md       ← Step 1 产出
│   ├── preliminary_inference.md    ← Step 1.5 产出
│   └── report_anatomy.md          ← Step 2+3 产出（含用户审核附录）
│
├── 模板/                           ← Part A 核心交付物（Step 3.5）
│   ├── 报告模板.docx               ← ★ 带占位符的 Word 模板（套话已预填）
│   ├── placeholder_registry.json   ← 占位符注册表
│   └── boilerplate_inventory.json  ← 套话写入清单（来源+一致性+差异记录）
│
├── 管线/                           ← Part B 设计文档（Step 4~5）
│   └── pipeline_design.md          ← 技能拆分方案（含审核附录+Agent执行视图）
│
├── 技能包/                         ← Part B 生成的技能和工作流（Step 6）
│   ├── workflows/
│   │   └── generate_{报告类型}.md
│   ├── skills/
│   │   │   ├── SKILL.md
│   │   │   ├── scripts/*.py
│   │   │   └── requirements.txt
│   │   └── .../
│   └── README.md
│
├── 调试/                           ← 开发过程中的调试记录
│   ├── debug_plan.md               ← 调试计划
│   └── debug_log.md                ← 调试日志
│
└── 验证/                           ← Step 7 产出
    └── verification_report.md
```

### 4.3 SKILL.md 中的写法

Step 1 的操作指引中增加：

```
Agent 在开始工作前，应先确认或创建工作目录：
1. 询问用户报告类型简称（如"tree_protection"）
2. 在用户工作区下创建 template_{报告类型}/ 目录
3. 后续所有步骤的产出物均存放到此目录下对应的子目录中
4. 用户提供的原始物料移动或复制到 资料/ 子目录
```

### 4.4 与现有项目目录的关系

当前「树木保护专章」项目的文件分散在多个位置：

| 现有位置 | 迁入位置 | 说明 |
|---------|---------|------|
| `docs_report_template/report_anatomy.md` | `template_tree_protection/分析/` | 结构分析文档 |
| `docs_report_template/pipeline_design.md` | `template_tree_protection/管线/` | 技能拆分方案 |
| `docs_report_template/debug_plan.md` | `template_tree_protection/调试/` | 调试计划 |
| `docs_report_template/debug_log.md` | `template_tree_protection/调试/` | 调试日志 |
| `资料/` | `template_tree_protection/资料/` | 原始物料 |
| `agnets/skills/` 中相关技能 | `template_tree_protection/技能包/skills/` | Part B 产出 |
| `agnets/workflows/` | `template_tree_protection/技能包/workflows/` | Part B 产出 |

> 现有目录结构可在验证完成后逐步迁移，不急于一步到位。

---

## 5. 待解决的遗留问题

来自 debug_log.md，本方案已覆盖或计划覆盖：

| 编号 | 问题 | 纳入位置 | 状态 |
|------|------|---------|------|
| BUG-6.1 | 技能包输出路径冲突 | Step 6 路径策略 | ✅ 已纳入 |
| BUG-6.2 | 子技能缺少前置依赖声明 | Step 6 YAML 头 | ✅ 已纳入 |
| GAP-6.1 | 缺少回滚/重试指引 | Step 6 Workflow 规范 | 🔲 待 Part B 设计时补充 |
| GAP-6.2 | Python 脚本依赖管理缺失 | Step 6 requirements.txt | ✅ 已纳入 |
| GAP-6.3 | 孤儿目录未清理 | 独立维护任务 | 🔲 不阻塞本方案 |

---

## 6. 任务清单

### Phase 1: Part A 验证（优先）

以「树木保护专章」为测试用例，跑通 Part A 全流程。

| ID | 任务 | 前置 | 产出 | 优先级 |
|----|------|------|------|--------|
| T-1 | **补 Step 1.5 调试**: 用测试用例产出 `preliminary_inference.md`（含 1.5.4 跨报告套话对照），验证与 Step 2 的边界是否清晰 | 无 | `preliminary_inference.md` | P0 |
| T-2 | **Step 2 增强**: 为现有 `report_anatomy.md` 补写执行摘要、后续指引、套话来源标注（2.4.1） | T-1 | `report_anatomy.md` v2 | P1 |
| T-3 | **Step 3.5 原型**: 基于 `report_anatomy.md` + 候选套话清单，按"套话优先写入"策略生成 Word 模板原型 + `placeholder_registry.json` + `boilerplate_inventory.json` | T-2 | `报告模板_v1.docx` + 两个 JSON | P0 |
| T-4 | **用户审核模板**: 用户审核 Word 模板，反馈修正 | T-3 | `报告模板_v2.docx`（确认版） | 需用户 |

### Phase 2: SKILL.md 修改

将本方案中的修改规格落地到 SKILL.md。

| ID | 任务 | 前置 | 产出 | 优先级 |
|----|------|------|------|--------|
| T-5 | **修改 Step 1**: 补 `material_checklist.md` 模板示例 | 无 | SKILL.md 更新 | P2 |
| T-6 | **修改 Step 1.5**: 补精度边界说明 + 新增 1.5.4 跨报告套话对照子步骤 | T-1 验证通过 | SKILL.md 更新 | P1 |
| T-7 | **修改 Step 2**: 增加执行摘要和指引的产出要求 + 2.4.1 套话来源标注 | 无 | SKILL.md 更新 | P1 |
| T-8 | **修改 Step 3**: 改为审核记录合并到附录的方案 + 套话写入清单展示 | 无 | SKILL.md 更新 | P1 |
| T-9 | **新增 Step 3.5**: 写入"套话优先写入"策略（4 遍生成）+ 多源择优 + 完整指引 | T-3 验证通过 | SKILL.md 更新 | P0 |
| T-10 | **修改 Step 4**: 聚焦数据填充管线 + Agent 执行视图 | T-9 | SKILL.md 更新 | P1 |
| T-11 | **修改 Step 5**: 合并到 pipeline_design.md 附录 | 无 | SKILL.md 更新 | P2 |
| T-12 | **修改 Step 6**: 路径策略 + 版本标注 + README + requirements.txt | 无 | SKILL.md 更新 | P1 |
| T-13 | **修改 Step 7**: 检查清单 + 首次运行指引 | 无 | SKILL.md 更新 | P1 |
| T-14 | **架构拆分**: 将 SKILL.md 拆为 Part A / Part B 两个独立技能文件 | T-5~T-13 | 两个 SKILL.md | P1 |

### Phase 2.5: 套话识别框架落地（v2.1 新增）

| ID | 任务 | 前置 | 产出 | 优先级 |
|----|------|------|------|--------|
| B-1 | **实现跨报告文本对比脚本**: 编写 `scripts/compare_reports.py`，对 2-3 份报告逐章计算相似度，输出候选套话清单 | 无 | `compare_reports.py` | P0 |
| B-2 | **实现 boilerplate_inventory 生成**: Step 3.5 生成模板时自动输出 `boilerplate_inventory.json` | B-1 | 集成到模板生成脚本 | P0 |
| B-3 | **验证套话预填效果**: 用 3 份树木保护专章跑通识别→写入→审核，统计预填覆盖率 | T-3 | 覆盖率数据 + 问题清单 | P0 |

### Phase 3: Part B 设计与集成

| ID | 任务 | 前置 | 产出 | 优先级 |
|----|------|------|------|--------|
| T-15 | **Part B pipeline_design.md**: 基于 `placeholder_registry.json` + `boilerplate_inventory.json` 设计数据填充管线 | T-4 | `pipeline_design.md` v2 | P1 |
| T-16 | **Workflow 回滚策略**: 补充 GAP-6.1 | T-15 | Workflow 更新 | P2 |
| T-17 | **端到端验证**: 用「树木保护专章」数据跑通 Part B，验证模板填充效果 | T-15 | 验证报告 | P0 |

### 独立维护任务

| ID | 任务 | 优先级 |
|----|------|--------|
| T-M1 | 清理 `agnets/skills/` 下的孤儿目录（tree-protection、拆分树木表格） | P2 |
| T-M2 | 补全现有参照技能包的"前置依赖"声明（当前仅 1/6 达标） | P2 |
