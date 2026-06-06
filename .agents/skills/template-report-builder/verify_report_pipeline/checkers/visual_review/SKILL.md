---
name: checker-visual-review
description: 视觉审查器 C4 — 将 .docx 渲染为 PNG 后由 Agent 抽查页面排版效果
---

# 视觉审查器 (C4)

## 概述

渲染报告为逐页图片，Agent 抽查审查排版效果。必查：封面、目录、首表格页。抽查：20% 剩余页面（最少 3 页）。

## Step 1: 渲染页面

`uv run python checkers/visual_review/render_pages.py --docx "最终报告.docx" --output "outputs/pages/"`

## Step 2: Agent 审查

Agent 读取 outputs/pages/page_*.png，按审查维度逐页记录到 outputs/c4_visual_issues.md。

审查维度：封面（标题居中、元素位置）、目录（页码对齐、标题完整）、表格（列对齐、溢出、断表）、正文（缩进、间距、页眉页脚、页码）、条件块（显隐正确）。

## Step 3: 视觉退避

Agent 无视觉能力时降级为文本审查 + 人工抽查提示。
