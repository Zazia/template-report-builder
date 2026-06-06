#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_format.py — 格式合规检查器

将最终报告 .docx 与 format_baseline.json 进行比对，输出格式合规检查问题列表。
支持检查：标题样式（字体、字号、加粗）、正文字体/行距、页面边距、表格表头加粗。

检查项严重级别:
  - blocking: 标题样式不符（影响报告结构的核心问题）
  - warning:  正文/边距/表格格式不符（非结构性问题）

用法:
  uv run python check_format.py --docx 报告.docx --baseline format_baseline.json --output issues.json
  uv run python check_format.py --help

常量:
  EMU_PER_MM = 36000  (EMU → 毫米)
  EMU_PER_PT = 12700  (EMU → 磅)

容差:
  font_size_tolerance   = 0.5 pt
  line_spacing_tolerance = 1 pt
  margin_tolerance_mm    = 2 mm
"""

import argparse
import json
import os
import sys

from docx import Document

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------
EMU_PER_MM = 36000
EMU_PER_PT = 12700

FONT_SIZE_TOLERANCE = 0.5       # pt
LINE_SPACING_TOLERANCE = 1.0    # pt
MARGIN_TOLERANCE_MM = 2.0       # mm


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------
def _emu_to_pt(emu: int) -> float | None:
    """将 EMU 转换为磅，保留 1 位小数。"""
    if emu is None:
        return None
    return round(emu / EMU_PER_PT, 1)


def _emu_to_mm(emu: int) -> float | None:
    """将 EMU 转换为毫米，保留 1 位小数。"""
    if emu is None:
        return None
    return round(emu / EMU_PER_MM, 1)


def _make_issue(
    checker: str,
    typ: str,
    location: str,
    context: str,
    expected,
    actual,
    severity: str,
    fix_target: str,
) -> dict:
    """构造一条合规问题记录。"""
    return {
        "checker": checker,
        "type": typ,
        "location": location,
        "context": context,
        "expected": expected,
        "actual": actual,
        "severity": severity,
        "fix_target": fix_target,
    }


# ---------------------------------------------------------------------------
# 检查器函数
# ---------------------------------------------------------------------------
def check_headings(doc: Document, baseline_headings: dict) -> list:
    """检查所有标题段落的字体、字号和加粗属性。

    遍历 docx 中所有使用标题样式的段落，将每个 run 的格式属性
    与 baseline 中对应的标题样式进行比对。

    Args:
        doc: python-docx Document 对象
        baseline_headings: 基准中的 headings 字典

    Returns:
        合规问题列表（severity 均为 "blocking"）
    """
    issues: list = []

    for i, para in enumerate(doc.paragraphs):
        style_name = para.style.name if para.style else ""
        if not style_name:
            continue

        # 大小写不敏感匹配 baseline 标题样式
        matched_key = None
        for bk in baseline_headings:
            if bk.lower() == style_name.lower():
                matched_key = bk
                break
        if matched_key is None:
            continue

        expected = baseline_headings[matched_key]

        for j, run in enumerate(para.runs):
            if not run.text.strip():
                continue

            # —— 字体名称 ——
            exp_font = expected.get("font_name")
            if exp_font:
                actual_font = run.font.name or None
                if actual_font and actual_font.lower() != exp_font.lower():
                    context_text = _truncate_text(run.text, 30)
                    issues.append(_make_issue(
                        "format",
                        "字体不匹配",
                        f"paragraphs[{i}]",
                        f"标题样式 '{style_name}' 字体名称不符: 「{context_text}」",
                        exp_font,
                        actual_font,
                        "blocking",
                        f"paragraphs[{i}].runs[{j}].font.name",
                    ))

            # —— 字号 ——
            exp_size = expected.get("font_size_pt")
            if exp_size is not None:
                actual_size = _emu_to_pt(run.font.size) if run.font.size else None
                if actual_size is not None and abs(actual_size - exp_size) > FONT_SIZE_TOLERANCE:
                    context_text = _truncate_text(run.text, 20)
                    issues.append(_make_issue(
                        "format",
                        "字号不匹配",
                        f"paragraphs[{i}]",
                        f"标题样式 '{style_name}' 字号不符: 「{context_text}」",
                        exp_size,
                        actual_size,
                        "blocking",
                        f"paragraphs[{i}].runs[{j}].font.size",
                    ))

            # —— 加粗 ——
            exp_bold = expected.get("bold")
            if exp_bold is not None:
                actual_bold = bool(run.font.bold) if run.font.bold is not None else False
                if actual_bold != exp_bold:
                    context_text = _truncate_text(run.text, 20)
                    issues.append(_make_issue(
                        "format",
                        "标题加粗不匹配",
                        f"paragraphs[{i}]",
                        f"标题样式 '{style_name}' 加粗属性不符: 「{context_text}」",
                        exp_bold,
                        actual_bold,
                        "blocking",
                        f"paragraphs[{i}].runs[{j}].font.bold",
                    ))

    return issues


def check_body(doc: Document, baseline_body: dict) -> list:
    """检查正文段落的字体、字号和行距。

    遍历所有非标题段落，将每个 run 的属性与 baseline body 比对。

    Args:
        doc: python-docx Document 对象
        baseline_body: 基准中的 body 字典

    Returns:
        合规问题列表（severity 均为 "warning"）
    """
    issues: list = []
    exp_font = baseline_body.get("font_name")
    exp_size = baseline_body.get("font_size_pt")
    exp_spacing = baseline_body.get("line_spacing")

    for i, para in enumerate(doc.paragraphs):
        style_name = para.style.name if para.style else ""
        # 跳过标题段落
        if style_name.lower().startswith("heading"):
            continue
        if not para.runs:
            continue

        for j, run in enumerate(para.runs):
            if not run.text.strip():
                continue

            # —— 字体名称 ——
            if exp_font:
                actual_font = run.font.name or None
                if actual_font and actual_font.lower() != exp_font.lower():
                    context_text = _truncate_text(run.text, 30)
                    issues.append(_make_issue(
                        "format",
                        "字体不匹配",
                        f"paragraphs[{i}]",
                        f"正文字体名称不符: 「{context_text}」",
                        exp_font,
                        actual_font,
                        "warning",
                        f"paragraphs[{i}].runs[{j}].font.name",
                    ))

            # —— 字号 ——
            if exp_size is not None:
                actual_size = _emu_to_pt(run.font.size) if run.font.size else None
                if actual_size is not None and abs(actual_size - exp_size) > FONT_SIZE_TOLERANCE:
                    context_text = _truncate_text(run.text, 20)
                    issues.append(_make_issue(
                        "format",
                        "字号不匹配",
                        f"paragraphs[{i}]",
                        f"正文字号不符: 「{context_text}」",
                        exp_size,
                        actual_size,
                        "warning",
                        f"paragraphs[{i}].runs[{j}].font.size",
                    ))

        # —— 段落行距 ——
        if exp_spacing is not None:
            actual_ls = None
            pfmt = para.paragraph_format
            ls_val = pfmt.line_spacing
            if ls_val is not None:
                if isinstance(ls_val, float):
                    actual_ls = ls_val
                else:
                    actual_ls = _emu_to_pt(ls_val)

            if actual_ls is not None and abs(actual_ls - exp_spacing) > LINE_SPACING_TOLERANCE:
                issues.append(_make_issue(
                    "format",
                    "行距不匹配",
                    f"paragraphs[{i}]",
                    f"正文段落行距不符（样式: {style_name}）",
                    exp_spacing,
                    actual_ls,
                    "warning",
                    f"paragraphs[{i}].paragraph_format.line_spacing",
                ))

    return issues


def check_margins(doc: Document, baseline_page: dict) -> list:
    """检查页面边距。

    Args:
        doc: python-docx Document 对象
        baseline_page: 基准中的 page 字典

    Returns:
        合规问题列表（severity 均为 "warning"）
    """
    issues: list = []
    sec = doc.sections[0]

    margin_defs = [
        ("margin_top_mm", sec.top_margin, "上边距", "sections[0].top_margin"),
        ("margin_bottom_mm", sec.bottom_margin, "下边距", "sections[0].bottom_margin"),
        ("margin_left_mm", sec.left_margin, "左边距", "sections[0].left_margin"),
        ("margin_right_mm", sec.right_margin, "右边距", "sections[0].right_margin"),
    ]

    for key, emu_val, cn_name, fix_target in margin_defs:
        exp_mm = baseline_page.get(key)
        if exp_mm is None:
            continue
        actual_mm = _emu_to_mm(emu_val) if emu_val is not None else None
        if actual_mm is not None and abs(actual_mm - exp_mm) > MARGIN_TOLERANCE_MM:
            issues.append(_make_issue(
                "format",
                "页边距不匹配",
                "sections[0]",
                f"{cn_name} {exp_mm}mm → {actual_mm}mm",
                exp_mm,
                actual_mm,
                "warning",
                fix_target,
            ))

    return issues


def check_tables(doc: Document, baseline_tables: dict | None) -> list:
    """检查表格格式（表头加粗属性）。

    Args:
        doc: python-docx Document 对象
        baseline_tables: 基准中的 tables 字典（可能为 None）

    Returns:
        合规问题列表（severity 均为 "warning"）
    """
    issues: list = []
    if baseline_tables is None:
        return issues

    exp_header_bold = baseline_tables.get("header_bold")
    if exp_header_bold is None:
        return issues

    for ti, table in enumerate(doc.tables):
        if not table.rows:
            continue
        row = table.rows[0]
        for ci, cell in enumerate(row.cells):
            if not cell.paragraphs:
                continue
            for pi, para in enumerate(cell.paragraphs):
                for ri, run in enumerate(para.runs):
                    if not run.text.strip():
                        continue
                    actual_bold = bool(run.font.bold) if run.font.bold is not None else False
                    if actual_bold != exp_header_bold:
                        issues.append(_make_issue(
                            "format",
                            "表格表头应加粗",
                            f"tables[{ti}]",
                            f"表 {ti + 1} 表头单元格[{ci}] 加粗属性不符",
                            exp_header_bold,
                            actual_bold,
                            "warning",
                            f"tables[{ti}].rows[0].cells[{ci}].paragraphs[{pi}].runs[{ri}].font.bold",
                        ))

    return issues


def _truncate_text(text: str, max_len: int) -> str:
    """截断文本至指定长度，添加省略号。"""
    if len(text) <= max_len:
        return text
    return text[:max_len] + "..."


# ---------------------------------------------------------------------------
# 主检查逻辑
# ---------------------------------------------------------------------------
def check_format(docx_path: str, baseline_path: str) -> list:
    """比对报告 .docx 与格式基准，返回问题列表。

    Args:
        docx_path: 最终报告 .docx 文件路径
        baseline_path: format_baseline.json 文件路径

    Returns:
        合规问题字典列表。无问题时返回空列表。
    """
    if not os.path.isfile(docx_path):
        raise FileNotFoundError(f"报告文件不存在: {docx_path}")
    if not os.path.isfile(baseline_path):
        raise FileNotFoundError(f"基准文件不存在: {baseline_path}")

    with open(baseline_path, "r", encoding="utf-8") as f:
        baseline = json.load(f)

    doc = Document(docx_path)
    all_issues: list = []

    # 1. 标题检查
    headings_baseline = baseline.get("headings", {})
    all_issues.extend(check_headings(doc, headings_baseline))

    # 2. 正文检查
    body_baseline = baseline.get("body", {})
    all_issues.extend(check_body(doc, body_baseline))

    # 3. 页面边距检查
    page_baseline = baseline.get("page", {})
    all_issues.extend(check_margins(doc, page_baseline))

    # 4. 表格检查
    tables_baseline = baseline.get("tables")
    all_issues.extend(check_tables(doc, tables_baseline))

    return all_issues


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="格式合规检查器 — 比对报告 .docx 与格式基准，输出合规问题列表。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例:\n"
            "  uv run python check_format.py --docx 报告.docx "
            "--baseline format_baseline.json --output issues.json\n"
            "  uv run python check_format.py --help"
        ),
    )
    parser.add_argument(
        "--docx",
        required=True,
        help="输入报告 .docx 路径 (必需)",
    )
    parser.add_argument(
        "--baseline",
        required=True,
        help="格式基准 format_baseline.json 路径 (必需)",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="输出检查结果 JSON 路径 (必需)",
    )
    args = parser.parse_args()

    try:
        issues = check_format(args.docx, args.baseline)
    except FileNotFoundError as e:
        sys.exit(str(e))

    out_dir = os.path.dirname(os.path.abspath(args.output))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    # 始终写入 JSON（允许空数组）
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(issues, f, ensure_ascii=False, indent=2)

    # 汇总输出
    blocking = [i for i in issues if i["severity"] == "blocking"]
    warnings = [i for i in issues if i["severity"] == "warning"]

    print(f"\n[INFO] 格式检查完成，共发现 {len(issues)} 个问题")
    if blocking:
        print(f"[INFO] blocking (标题违规): {len(blocking)} 个")
    if warnings:
        print(f"[INFO] warning (格式建议): {len(warnings)} 个")
    print(f"[INFO] 检查结果已保存至: {args.output}")


if __name__ == "__main__":
    main()
