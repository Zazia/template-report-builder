---
name: checker-content-quality
description: 内容质量检查器 C2 — 检查最终报告 .docx 的占位符残留、条件块显隐、段落完整性和术语一致性
---

# 内容质量检查器 (C2)

## 概述

检查最终报告的内容质量：占位符残留、条件块、段落截断、内容缺口、术语一致性。

## 输入

| 文件 | 必需 | 说明 |
|------|:---:|------|
| 最终报告 .docx | 是 | 验证对象 |
| project_info.json | 是 | 条件块显隐判断依据 |
| preliminary_inference.md | 否 | 术语表 |

## 执行命令

`uv run python checkers/content_quality/check_content.py --docx "最终报告.docx" --json "project_info.json" --terms "preliminary_inference.md" --output "outputs/c2_content_issues.json"`

## 输出

c2_content_issues.json — 问题列表
