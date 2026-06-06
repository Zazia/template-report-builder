---
name: checker-format-compliance
description: 格式合规检查器 C3 — 对照 format_baseline.json 检查最终报告 .docx 的字体、字号、行距、页边距和表格格式
---

# 格式合规检查器 (C3)

## 概述

对照 format_baseline.json 检查排版格式。需先运行 extract_baseline.py 提取基准。

## 前置: 提取格式基准

`uv run python checkers/format_compliance/extract_baseline.py --template "报告模板.docx" --output "format_baseline.json"`

## 执行命令

`uv run python checkers/format_compliance/check_format.py --docx "最终报告.docx" --baseline "format_baseline.json" --output "outputs/c3_format_issues.json"`

## 输出

c3_format_issues.json — 问题列表，fix_target 标注 python-docx 属性路径
