# template-report-builder 多 Agent 调度方案

> **版本**: v2.0（重写）
> **日期**: 2026-05-30
> **前置**: [template-report-builder-修改方案.md](./template-report-builder-修改方案.md)（v2.1）
> **目标**: 用 Coordinator + 聚焦子 Agent 模式完成修改方案中的 20 项任务，避免单 Agent 上下文过长导致 context rot
>
> **核心原则**: 每个子 Agent 只拿到**完成其任务所需的最小上下文**，不读无关文件

---

## 1. 架构

### 1.1 角色分工

```
Coordinator（长驻 Agent）
├── 持有: 本文档（任务清单 + 调度状态）
├── 职责: 读取状态 → 判断下一批可执行任务 → 派发 → 验收 → 更新状态
├── 不做: 任何具体的分析、编码、文档编写
└── 上下文: 只含本文档 + 各任务的完成状态文件

子 Agent（一次性，用完即弃）
├── 持有: Coordinator 传入的聚焦 Prompt（含任务描述 + 输入文件路径 + 产出要求）
├── 职责: 完成单一任务，产出文件，退出
├── 不做: 读取与本任务无关的文件
└── 上下文: 控制在任务所需的最小范围内
```

### 1.2 通信机制

Agent 之间**不直接通信**。所有协调通过文件系统：

```
子 Agent 完成任务 → 将产出写入约定路径 → Coordinator 检查文件存在性 → 派发下游任务
```

### 1.3 状态跟踪

Coordinator 维护一个状态文件 `template_tree_protection/调试/dispatch_state.json`：

```json
{
  "baseline_commit": "",
  "tasks": {
    "T-1": {"status": "done", "completed_at": "2026-05-30T15:00"},
    "T-2": {"status": "pending"},
    "B-1": {"status": "running"}
  }
}
```

状态值：`pending` → `running` → `done` / `failed`

---

## 2. 任务分组与调度顺序

### 2.1 依赖 DAG 简图

```
Group 1 (无前置，立即启动):
  T-1, B-1                          ← 可并行

Group 2 (依赖 Group 1):
  T-2 ← T-1
  B-2 ← B-1
  SK-1 (SKILL.md 前半段修改)        ← 无前置，可与 T-2/B-2 并行

Group 3 (依赖 Group 2):
  T-3 ← T-2
  SK-2 (SKILL.md 后半段修改)        ← 依赖 T-3 (Step 3.5 验证)

Group 4 (收尾):
  SK-3 (§2 框架 + Part A/B 拆分)    ← 依赖 SK-1 + SK-2
  B-3 ← T-3
  T-4 ← T-3 (需用户参与)
```

### 2.2 完整任务表

每一行就是一个子 Agent 的任务。**"喂入上下文"列是核心**——决定了子 Agent 看到什么。

#### Group 1: 基础产出（无前置）

| ID | 任务 | 喂入上下文 | 产出文件 | 预计耗时 |
|----|------|-----------|----------|----------|
| T-1 | 产出 `preliminary_inference.md` v2（含 §6 候选套话清单 + §7 变量位点） | 修改方案 §3 Step 1.5 规格（~30行）+ 报告成品 PDF×2 + 编制指引 PDF | `template_tree_protection/分析/preliminary_inference.md` | 30-60min |
| B-1 | 编写 `compare_reports.py`（跨报告逐章相似度对比） | 修改方案 §2.4 操作流程（~25行）+ 报告成品 PDF 路径 | `template_tree_protection/scripts/compare_reports.py` | 30-45min |

> T-1 和 B-1 无任何依赖，可同时启动。

#### Group 2: 分析深化 + SKILL.md 前半段

| ID | 任务 | 喂入上下文 | 产出文件 | 前置 |
|----|------|-----------|----------|------|
| T-2 | 增强 `report_anatomy.md`：补执行摘要 + 后续指引 + 2.4.1 套话来源标注 | 修改方案 §3 Step 2 规格（~40行）+ T-1 产出 + 现有 report_anatomy.md | `template_tree_protection/分析/report_anatomy.md` v2 | T-1 |
| B-2 | 将 compare_reports.py 集成到模板生成流程 | 修改方案 §2.7 boilerplate_inventory 格式 + B-1 产出 + generate_template.py | 增强版 generate_template.py | B-1 |
| SK-1 | **SKILL.md 前半段修改**: T-5(Step 1) + T-6(Step 1.5) + T-7(Step 2) + T-8(Step 3) + T-11(Step 5) | 当前 SKILL.md L1-L242 + 修改方案 §3 对应 Step 规格 + T-1 产出（精度边界验证） | SKILL.md 已更新（Steps 1-3, 5） | T-1 |

> SK-1 不碰 Step 3.5/4/6/7，留给 SK-2。SK-1 和 T-2/B-2 无文件冲突，可并行。
> SK-1 包含 T-11（Step 5 合并到附录）因为改动量极小（~5行），不值得单独启一个 Agent。

#### Group 3: 模板生成 + SKILL.md 后半段

| ID | 任务 | 喂入上下文 | 产出文件 | 前置 |
|----|------|-----------|----------|------|
| T-3 | 生成 Word 模板原型（套话优先写入策略，4 遍生成） | 修改方案 §3 Step 3.5 规格（~90行）+ T-2 产出 + T-1 候选套话清单 + 报告成品 PDF | `报告模板_v1.docx` + `placeholder_registry.json` + `boilerplate_inventory.json` | T-2 |
| SK-2 | **SKILL.md 后半段修改**: T-9(Step 3.5 新增) + T-10(Step 4) + T-12(Step 6) + T-13(Step 7) | SK-1 产出的 SKILL.md + 修改方案 §2(套话框架) + §3 对应 Step 规格 + T-3 产出（验证 Step 3.5 可行性） | SKILL.md 已更新（全部 Step） | SK-1 + T-3 |

> SK-2 等 T-3 完成再启动——因为 T-9（Step 3.5 写入 SKILL.md）需要 T-3 的验证结果来确认写法。

#### Group 4: 收尾

| ID | 任务 | 喂入上下文 | 产出文件 | 前置 |
|----|------|-----------|----------|------|
| SK-3 | 新增 §2 套话识别框架 + Part A/B 拆分（T-14） | SK-2 产出的 SKILL.md + 修改方案 §2 全文（~170行） | SKILL-PartA.md + SKILL-PartB.md | SK-2 |
| B-3 | 用 3 份报告验证套话预填覆盖率 | compare_reports.py + 报告模板 + 报告成品 PDF×3 | 覆盖率报告 | T-3 |
| T-4 | 用户审核 Word 模板 | T-3 产出 + boilerplate_inventory.json 摘要 | 确认版模板 | T-3, 需用户 |
| T-M1 | 清理孤儿目录 | agnets/skills/ 目录列表 | 目录已清理 | 无 |
| T-M2 | 补全参照技能包前置依赖声明 | 各 SKILL.md 文件 | SKILL.md 已更新 | 无 |

> T-M1/T-M2 是独立维护任务，可在任意时机插入。

---

## 3. SKILL.md 修改策略

### 3.1 为什么分 3 个 Agent 而非 1 个或 6 个

| 方案 | 问题 |
|------|------|
| 1 个 Agent 做全部 T-5~T-14 | 需要读 SKILL.md(336行) + 修改方案全文(714行) + 验证产出 ≈ 1100+ 行输入，加上修改过程中的多轮编辑，后期 context rot 风险高 |
| 6 个 Agent 各做 1 个 Zone | 协调开销（Delta 文件、合并协议、冲突处理）超过修改本身的工作量 |
| **3 个 Agent 分阶段** | 每个 Agent 读 ~300-400 行输入，做 3-4 项相关修改，上下文可控 |

### 3.2 三阶段划分逻辑

```
SK-1: Steps 1, 1.5, 2, 3, 5（分析阶段 + 审核阶段的 Step）
      ← 这些 Step 之间逻辑紧密，修改规格共享"精度边界"概念
      ← 改动集中在 SKILL.md L39-L242
      ← 不需要等 T-3 验证

SK-2: Steps 3.5(新增), 4, 6, 7（模板生成 + 管线 + 技能包阶段）
      ← 需要 T-3 验证 Step 3.5 的可行性后才能写入 SKILL.md
      ← 改动集中在 SKILL.md L195 之后 + 新增内容
      ← 基于 SK-1 已修改的 SKILL.md 继续修改

SK-3: §2 套话框架(新增章节) + Part A/B 拆分
      ← 新增章节需要看到完整的 Step 修改结果，确保术语一致
      ← 拆分操作需要看到完整文件
      ← 最后执行，一次完成
```

### 3.3 每个 SK-Agent 的上下文控制

| Agent | 读取文件 | 预计输入量 | 修改任务 |
|-------|---------|-----------|---------|
| SK-1 | SKILL.md L1-L242 + 修改方案 §3 Step 1/1.5/2/3/5 规格 + preliminary_inference.md §1-5 | ~350行 | T-5, T-6, T-7, T-8, T-11 |
| SK-2 | SKILL.md 全文(SK-1 已修改版) + 修改方案 §2.7 + §3 Step 3.5/4/6/7 规格 + T-3 产出摘要 | ~400行 | T-9, T-10, T-12, T-13 |
| SK-3 | SKILL.md 全文(SK-2 已修改版) + 修改方案 §1(拆分理由) + §2(套话框架全文) | ~400行 | 新增 §2 + T-14 |

---

## 4. Coordinator 操作手册

### 4.1 启动前检查

```powershell
# 1. 确认基线 commit
git -C "g:\0-Antigravity-Projects\0-Devolopment\树木保护专章" rev-parse HEAD

# 2. 确认 SKILL.md 存在且可读
python -c "print(len(open('agnets/skills/template-report-builder/SKILL.md', encoding='utf-8').readlines()))"

# 3. 确认报告成品 PDF 可访问
# （列出 资料/ 和 template_tree_protection/资料/ 下的 PDF）
```

### 4.2 调度循环

```
LOOP:
  1. 读取 dispatch_state.json
  2. 找出所有 status=pending 且前置任务均为 done 的任务
  3. 对每个可执行任务：
     a. 构造聚焦 Prompt（见 §5 模板）
     b. 派发子 Agent
  4. 等待子 Agent 完成
  5. 验收：
     - 检查产出文件是否存在
     - 检查文件编码（UTF-8, 中文可读）
     - 对 SKILL.md 修改：检查章节标题连续性
  6. 更新 dispatch_state.json
  7. 若所有任务 done → 退出
     若有 failed → 报告失败原因，等待人工决策
```

### 4.3 验收检查

| 产出类型 | 验收方式 |
|---------|---------|
| Markdown 文档 | 文件存在 + UTF-8 可读 + 中文不乱码 |
| Python 脚本 | `python -m py_compile <file>` 通过 |
| SKILL.md 修改 | `Select-String -Pattern '^####? Step' SKILL.md` 标题连续 |
| Word 模板 | `python -c "from docx import Document; Document('<file>')"` 可打开 |
| JSON 文件 | `python -c "import json; json.load(open('<file>', encoding='utf-8'))"` 可解析 |

---

## 5. 子 Agent Prompt 手册

所有 Prompt 已整理到独立文件：**[agent-prompts.md](./agent-prompts.md)**

该文件包含：
- **11 个子 Agent 的完整 Prompt**（T-1, B-1, T-2, B-2, SK-1, T-3, SK-2, SK-3, B-3, T-M1, T-M2）
- **Coordinator 自身的 Prompt**
- **通用约束段**（每个子 Agent Prompt 末尾自动附加）
- **路径约定**（`$ROOT` 映射）

Coordinator 派发任务时，从 agent-prompts.md 中复制对应 Prompt + 通用约束段即可。

---

## 6. 踩坑记录联动

来自 [template-report-builder-partA-lessons.md](../memory/template-report-builder-partA-lessons.md) 的经验，**写入每个子 Agent 的 Prompt 约束段**：

| 踩坑 | Prompt 中的对应约束 |
|------|--------------------|
| Write 工具中文弯引号转 ASCII | "所有 Python 代码用单引号 `'...'` 做字符串分隔符" |
| Windows 终端 GBK 乱码 | "验证中文产出用 Read 工具，不用 `cat`/`type`" |
| placeholder_registry.json 六字段设计 | "沿用 {name, type, data_source, chapters, example, prompt_hint} 格式" |

---

## 7. 风险与缓解

| 风险 | 缓解 |
|------|------|
| SK-2 基于 SK-1 已修改的 SKILL.md，若 SK-1 改坏了会连锁 | Coordinator 在 SK-1 完成后做标题连续性检查，失败则不启动 SK-2 |
| 子 Agent 读了过多无关内容，上下文膨胀 | Prompt 中明确标注"只读 §X 部分"，Coordinator 可预先摘录相关段落喂入 |
| 多个子 Agent 同时修改同一文件 | 当前设计中不存在——SK-1/2/3 串行执行，轨道 2/3 不碰 SKILL.md |
| 子 Agent 失败 | 每个任务设计为幂等——重新派发同一 Prompt 即可重试，不影响其他任务 |
| Coordinator 自身上下文膨胀 | Coordinator 只读状态文件 + 验收结果，不读子 Agent 的完整产出 |

---

## 8. 预计时间线

```
Group 1:  0.0h ── 1.0h    T-1 + B-1 并行
Group 2:  1.0h ── 2.5h    T-2 + B-2 + SK-1 并行
Group 3:  2.5h ── 4.0h    T-3 → SK-2 (T-3 完成后 SK-2 启动)
Group 4:  4.0h ── 5.0h    SK-3 + B-3 并行 + T-4(异步,需用户)

总计: 4-5 小时（不含用户审核等待时间）
最大并行度: 3 Agent (Group 2)
SKILL.md 修改: 3 Agent 串行，总计 ~2h
```

---

## 9. 最终验证清单

所有任务完成后，Coordinator 执行：

- ☐ SKILL.md 中所有 Step 标题连续（Step 1 → 1.5 → 2 → 3 → 3.5 → 4 → 5 → 6 → 7）
- ☐ 新增 §2 套话识别框架完整（2.1~2.7 共 7 小节）
- ☐ Part A / Part B 拆分后各自独立可读
- ☐ 所有 `{{variable}}` 示例与 placeholder_registry.json 一致
- ☐ 无残留 "待修改"、"TODO" 标记
- ☐ `compare_reports.py` 语法检查通过
- ☐ `boilerplate_inventory.json` 格式合法
- ☐ `报告模板.docx` 可正常打开
- ☐ 套话预填覆盖率 ≥ 30%
