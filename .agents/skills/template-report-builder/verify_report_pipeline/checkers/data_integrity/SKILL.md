---
name: checker-data-integrity
description: 数据完整性检查器 C1 — 检查 project_info.json 的字段非空、类型正确和自定义校验规则
---

# 数据完整性检查器 (C1)

## 概述

读取 project_info.json 和可选的 validation_rules.json，递归检查所有字段。

## 输入

| 文件 | 必需 | 说明 |
|------|:---:|------|
| project_info.json | 是 | 管线累积数据 |
| validation_rules.json | 否 | 自定义校验规则 |

## 执行命令

`uv run python checkers/data_integrity/check_data.py --json "project_info.json" --rules "validation_rules.json" --output "outputs/c1_data_issues.json"`

## 输出

c1_data_issues.json — 问题列表
