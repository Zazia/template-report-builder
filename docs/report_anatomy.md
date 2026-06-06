# 城市树木保护专章 — 结构分析文档 (report_anatomy.md)

> 本文档由 `template-report-builder` 元技能 Step 2 产出。
> 测试用例：迎宾大道机场立交节点交通优化改造项目城市树木保护专章
> 分析日期：2026-05-28

---

## 1. 章节骨架（Chapter Skeleton）

基于报告成品目录（page_005~006）和编制指引参考提纲（第二阶段）的交叉分析：

```
第一章 总则
  ├── 1.1 项目介绍         → [SEMI_STATIC] 需填充: project_name, location, area, construction_content
  │   ├── 1.1.1 项目背景   → [SEMI_STATIC] 固定套话 + 项目名称/编制依据
  │   ├── 1.1.2 项目概况   → [SEMI_STATIC] 项目名称/内容/区位/范围 + 示意图
  │   ├── 1.1.3 项目意义   → [AI_GENERATED +SEMI_STATIC] 固定框架 + 项目特定论述
  │   └── 1.1.4 项目必要性 → [AI_GENERATED +USER_INPUT] 需论证建设对树木影响
  ├── 1.2 编制目的          → [STATIC] 完全固定套话
  ├── 1.3 编制原则          → [STATIC] 四条原则完全一致
  │   ├── 1.3.1 保护优先   → [STATIC]
  │   ├── 1.3.2 分级保护   → [STATIC]
  │   ├── 1.3.3 全程保护   → [STATIC]
  │   └── 1.3.4 合理利用   → [STATIC]
  └── 1.4 编制依据          → [SEMI_STATIC] 法规列表固定，偶需增删
      ├── 1.4.1 法律法规   → [SEMI_STATIC]
      ├── 1.4.2 指导性文件 → [SEMI_STATIC]
      ├── 1.4.3 技术标准和规范 → [SEMI_STATIC]
      └── 1.4.4 植物名录   → [SEMI_STATIC]

第二章 树木资源调查
  ├── 2.1 调查内容与方法    → [SEMI_STATIC] 方法固定，范围/对象因项目而异
  │   ├── 2.1.1 调查范围   → [SEMI_STATIC] 套话 + survey_area
  │   ├── 2.1.2 调查对象   → [SEMI_STATIC] 6类调查对象（固定列表）
  │   └── 2.1.3 调查方法   → [SEMI_STATIC] 方法固定，细节因项目微调
  ├── 2.2 资源状况分析      → [DATA_DRIVEN +AI_GENERATED]
  │   ├── 2.2.1 总体概况   → [DATA_DRIVEN +AI_GENERATED] 统计数据 + 概述文字
  │   ├── 2.2.2 古树名木   → [DATA_DRIVEN +AI_GENERATED] 逐树/逐类描述
  │   ├── 2.2.3 古树后续资源 → [DATA_DRIVEN +AI_GENERATED]
  │   ├── 2.2.4 大树        → [DATA_DRIVEN +AI_GENERATED]
  │   └── 2.2.6 其他树木    → [DATA_DRIVEN +AI_GENERATED]
  ├── 2.3 生长状况分析      → [AI_GENERATED +DATA_DRIVEN] 需根据调查数据撰写描述
  └── 2.4 立地环境状况评价  → [AI_GENERATED +DATA_DRIVEN] 需专业分析（注：非"健康和安全性评估"）

第三章 方案比选和总体保护利用概况
  ├── 3.1 方案比选          → [USER_INPUT +AI_GENERATED]
  │   ├── 3.1.1 方案一     → [USER_INPUT] 设计方提供 + 平面图
  │   ├── 3.1.2 方案二     → [USER_INPUT]
  │   └── 3.1.3 方案三     → [USER_INPUT]
  └── 3.2 总体保护利用概况  → [DATA_DRIVEN +AI_GENERATED] 叠图分析结果 + 概述

第四章 原址保护
  ├── 4.1 树木清单          → [DATA_DRIVEN] 表格：树种/树木类型/数量/拟处理方式
  └── 4.1.2 原址保护措施    → [SEMI_STATIC +AI_GENERATED] 措施套话 + 一树一策

第五章 迁移利用
  ├── 5.1 迁移树木清单      → [DATA_DRIVEN] 表格
  ├── 5.2 必要性分析        → [AI_GENERATED +DATA_DRIVEN] 逐树论证 + 叠图分析
  └── 5.3 迁移事项要求      → [SEMI_STATIC +AI_GENERATED]

第六章 砍伐
  ├── 6.1 树木清单          → [DATA_DRIVEN] 表格
  ├── 6.2 必要性分析        → [AI_GENERATED +DATA_DRIVEN] 生态+经济论证 + 叠图
  ├── 6.3 废弃物处理        → [SEMI_STATIC]
  └── 6.4 树木砍伐补植      → [AI_GENERATED +DATA_DRIVEN] (指引中未列出的额外章节)

第七章 结论与建议
  ├── 7.1 结论              → [AI_GENERATED +DATA_DRIVEN] 全文总结
  └── 7.2 建议              → [AI_GENERATED +SEMI_STATIC] 建议框架固定 + 项目特定

附件：表格                   → [DATA_DRIVEN → ATTACHMENT] 由脚本从调查数据生成（p60-p227）
附件：图件                   → [ATTACHMENT] 外部 CAD/GIS 导出（p228+）
```

---

## 2. 与 Ground Truth 的结构偏差分析

### 2.1 编制指引标准结构 vs 报告成品实际结构

| 指引要求章节 | 报告成品对应 | 差异说明 |
|---|---|---|
| 2.2.2 现有绿地 | ❌ 缺失 | 报告中未单独列出现有绿地章节 |
| 2.2.3 连片成林 | ❌ 缺失 | 报告中未单独列出连片成林章节 |
| 2.2.5 古树后续资源 → 2.2.3 | ✅ 编号错位 | 报告成品中编号为2.2.3而非2.2.5 |
| 2.4 健康和安全性评估 | → 2.4 立地环境状况评价 | **名称不同**：指引用"健康和安全性评估"，成品用"立地环境状况评价" |
| 5.4 迁移后再利用 | ❌ 缺失 | 报告未设独立小节，内容并入5.3 |
| 6.4 树木砍伐补植 | ✅ 但指引无此项 | **成品额外增加**了砍伐补植章节 |

### 2.2 章节识别率量化

- 指引标准章节总数（第二阶段三级标题）：约 **35 个**
- 报告成品正确对应的章节：约 **30 个**
- **识别率：~86%** （目标 ≥90%）

> [!WARNING]
> 识别率未达 90% 目标，主要原因：
> 1. 报告成品省略了"现有绿地"和"连片成林"（该项目可能确实没有）
> 2. 章节 2.4 名称与指引不一致
> 3. 成品增加了指引未列的章节（6.4）

### 2.3 内容分类标签准确性

| 章节 | debug_plan 预期标签 | 实际分析标签 | 是否一致 |
|---|---|---|---|
| 1.1 项目介绍 | `SEMI_STATIC` | `SEMI_STATIC` | ✅ |
| 1.2 编制目的 | `STATIC` | `STATIC` | ✅ |
| 1.3 编制原则 | `STATIC` | `STATIC` | ✅ |
| 1.4 编制依据 | `SEMI_STATIC` | `SEMI_STATIC` | ✅ |
| 2.1 调查内容与方法 | `SEMI_STATIC` | `SEMI_STATIC` | ✅ |
| 2.2 资源状况分析 | `DATA_DRIVEN` | `DATA_DRIVEN +AI_GENERATED` | ⚠️ 需复合标签 |
| 2.3 生长状况分析 | `AI_GENERATED` | `AI_GENERATED +DATA_DRIVEN` | ⚠️ 需复合标签 |
| 2.4 健康/立地评价 | `AI_GENERATED` | `AI_GENERATED +DATA_DRIVEN` | ⚠️ 需复合标签 |
| 3 方案比选 | `AI_GENERATED +USER_INPUT` | `USER_INPUT +AI_GENERATED` | ✅ 顺序微调 |
| 4 原址保护 | `DATA_DRIVEN +SEMI_STATIC` | `DATA_DRIVEN +SEMI_STATIC +AI_GENERATED` | ⚠️ 需三重标签 |
| 5 迁移利用 | `DATA_DRIVEN +AI_GENERATED` | `DATA_DRIVEN +AI_GENERATED` | ✅ |
| 6 砍伐 | `DATA_DRIVEN +AI_GENERATED` | `DATA_DRIVEN +AI_GENERATED` | ✅ |
| 7 结论与建议 | `AI_GENERATED` | `AI_GENERATED +DATA_DRIVEN` | ⚠️ 需复合标签 |
| 附件表格 | `DATA_DRIVEN → ATTACHMENT` | `DATA_DRIVEN → ATTACHMENT` | ✅ |
| 附件图件 | `ATTACHMENT` | `ATTACHMENT` | ✅ |

- 完全一致：**9/15 = 60%**
- 含复合标签一致：**15/15 = 100%**（如果支持复合标签）
- **标签准确率（单标签）：60%** / **标签准确率（复合标签）：100%**

> [!IMPORTANT]
> 这证实了 debug_plan 3.2 [GAP]：**必须支持复合标签**，否则标签准确率只有 60%，远低于 80% 目标。

---

## 3. 数据流图（Data Flow Map）

```mermaid
graph TD
    subgraph 外部输入
        A1[可研报告/立项文件]
        A2[树木调查Excel清单]
        A3[现场照片]
        A4[CAD/GIS图纸]
        A5[设计方案]
    end

    subgraph "Step 1: 数据提取"
        B1[提取项目基本信息]
        B2[解析树木调查数据]
        B3[提取照片中树木编号]
    end

    subgraph "Step 2: 数据处理"
        C1[生成 project_info.json]
        C2[分类统计: 古树/大树/其他]
        C3[叠图分析: 原址/迁移/砍伐]
    end

    subgraph "Step 3: 内容生成"
        D1[STATIC 章节: 模板直出]
        D2[SEMI_STATIC: 模板+变量替换]
        D3[DATA_DRIVEN: 脚本生成表格]
        D4[AI_GENERATED: LLM生成论述]
    end

    subgraph "Step 4: 总装"
        E1[Word模板渲染]
        E2[插入附表docx]
        E3[插入附图]
        F[最终报告.docx]
    end

    A1 --> B1 --> C1
    A2 --> B2 --> C2
    A3 --> B3 --> C2
    A5 --> C3
    A4 --> E3

    C1 --> D1 & D2
    C2 --> D3 & D4
    C3 --> D4

    D1 & D2 & D4 --> E1
    D3 --> E2
    E1 & E2 & E3 --> F
```

---

## 4. 变量清单（Variable Registry）

### 4.1 全局变量（跨章节引用）

| 变量名 | 出现章节 | 数据类型 | 来源 | 示例值 |
|---|---|---|---|---|
| `project_name` | 全文 | string | 可研报告 | "迎宾大道机场立交节点交通优化改造项目" |
| `construction_unit` | 1.1 | string | 可研报告 | "广州空港管理委员会" |
| `design_unit` | 封面 | string | 用户输入 | "广州市城市规划勘测设计研究院有限公司" |
| `project_location` | 1.1.2 | string | 可研报告 | "广州市白云区机场南侧迎宾大道" |
| `project_area` | 1.1.2, 2.1.1 | float (m²) | 可研报告 | 22952 |
| `survey_area` | 2.1.1 | float (m²) | 调查报告 | 27088 |
| `total_tree_count` | 2.2.1, 7.1 | integer | Excel统计 | 248 |
| `big_tree_count` | 2.2.1, 7.1 | integer | Excel统计 | 167 |
| `other_tree_count` | 2.2.1, 7.1 | integer | Excel统计 | 81 |

### 4.2 章节局部变量

| 变量名 | 出现章节 | 数据类型 | 来源 | 示例值 |
|---|---|---|---|---|
| `has_ancient_trees` | 2.2.2, 7.1 | boolean | Excel | false |
| `has_ancient_successors` | 2.2.3 | boolean | Excel | false |
| `protected_tree_count` | 4.1, 7.1 | integer | 叠图分析 | 56 |
| `protected_big_count` | 4.1 | integer | 叠图分析 | 31 |
| `protected_other_count` | 4.1 | integer | 叠图分析 | 25 |
| `relocated_tree_count` | 5.1, 7.1 | integer | 叠图分析 | 104 |
| `relocated_big_count` | 5.1 | integer | 叠图分析 | 74 |
| `relocated_other_count` | 5.1 | integer | 叠图分析 | 30 |
| `felled_tree_count` | 6.1, 7.1 | integer | 叠图分析 | 88 |
| `felled_big_count` | 6.1 | integer | 叠图分析 | 62 |
| `felled_other_count` | 6.1 | integer | 叠图分析 | 26 |
| `scheme_count` | 3.1 | integer | 设计方 | 3 |
| `construction_content` | 1.1.2 | string | 可研报告 | "立交改造..." |

### 4.3 变量计算规则

```
total_tree_count = big_tree_count + other_tree_count
total_tree_count = protected_tree_count + relocated_tree_count + felled_tree_count
protected_tree_count = protected_big_count + protected_other_count
relocated_tree_count = relocated_big_count + relocated_other_count
felled_tree_count = felled_big_count + felled_other_count
```

---

## 5. 附件表格结构解析

基于编制指引附件1（guidance_pages/page_17~24）和报告成品附件，识别出以下标准表格：

| 表格编号 | 名称 | 列结构 | 数据来源 |
|---|---|---|---|
| 表1 | 树木资源信息汇总表（大树以上） | 序号/编号/树种/胸径/树高/冠幅/位置/长势/存在问题/立地环境/保护建议/照片 | Excel调查清单 |
| 表2 | 树木资源信息汇总表（其他树木） | 序号/树种/胸径范围/数量/位置 | Excel调查清单 |
| 表3 | 连片成林汇总表 | 序号/位置/面积/树木数量/主要树种/保护建议 | 调查报告 |
| 表4 | 古树名木调查及保护措施表 | 编号/树种/树龄/胸径/位置/长势/保护措施 | 调查报告+一树一策 |
| 表5 | 古树后续资源调查及保护措施表 | 同表4 | 调查报告+一树一策 |
| 表6 | 原址保护树木清单及保护措施表 | 编号/树种/树木类型/胸径/位置/保护措施 | 叠图分析 |
| 表7 | 迁移利用树木清单及迁移原因表 | 编号/树种/树木类型/胸径/位置/迁移原因 | 叠图分析 |
| 表8 | 砍伐树木清单及砍伐原因表 | 编号/树种/树木类型/胸径/位置/砍伐原因 | 叠图分析 |

---

## 6. 外部依赖（Agent 无法自动处理）

| 依赖项 | 类型 | 对应章节 | 处理方式 |
|---|---|---|---|
| CAD 平面图 | 图件 | 1.1.2, 3.1, 附件图件 | 设计方提供，人工插入 |
| GIS 数据 / 叠图分析 | 分析结果 | 3.2, 4~6 | 设计方提供分类结果 |
| 设计方案平面图 | 图件 | 3.1 | 设计方提供多方案 |
| 树木现场照片 | 图片 | 附件表格 | 现场调查采集 |
| 树龄鉴定报告 | 报告 | 附件其他 | 专业机构出具 |

---

*分析完成：2026-05-28*
*数据来源：编制指引 UTF-8 文本 + 报告成品关键页面截图*
