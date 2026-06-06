---
name: template-report-builder-partA-lessons
description: pitfalls and lessons from Part A verification of template-report-builder refactoring — Chinese quote encoding, terminal display, template generation patterns
metadata:
  type: feedback
---

# Part A 验证踩坑记录 (2026-05-30)

## 纠正

### 1. Write 工具写入 Python 代码时中文弯引号被转为 ASCII 双引号

**Why:** Write 工具将 U+201C (`"`) 和 U+201D (`"`) 静默转换为 U+0022 (`"`)，导致 Python 字符串意外截断 → SyntaxError。排查耗时。

**How to apply:** 写含中文标点的 Python 代码时，全部用单引号 `'...'` 做字符串分隔符避免冲突。如果必须用双引号，中文引号用 `"` / `"` 转义。

### 2. Windows 终端 GBK 编码显示 UTF-8 文件乱码

**Why:** Windows 终端默认 GBK，工具产出全部 UTF-8。文件内容正确，但命令行输出不可靠。

**How to apply:** 在 Windows 下验证中文产出时，用 Read 工具或 `python -c "open().read()"` 直接读取，不依赖终端输出。不要因为终端乱码就反复重试同一条路径。

## 确认有效

### 3. 单引号字符串分隔符策略

用 `'...'` 替代 `"..."` 包裹含中文标点的 Python 字符串，在 Windows 环境下稳定可靠。已通过 500+ 行脚本验证。

### 4. placeholder_registry.json 六字段设计

`{name, type, data_source, chapters, example, prompt_hint}` 覆盖了 simple/ai_generate/table_insert/user_input/attachment 五种占位符类型的所有表达需求。

### 5. Step 1.5 ↔ Step 2 精度边界

1.5 聚焦术语/格式规范/风险识别/一级二级标题，2 接力细化三级标题+内容标签+变量清单——边界清晰，无重复劳动。此边界设计应保留到 SKILL.md 修改中。
