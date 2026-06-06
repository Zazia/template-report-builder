#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""auto_fix.py — 自动修复引擎

根据检查器发现的问题列表，依据 fix_rules.json 中的规则自动修复最终报告 .docx。

支持自动修复的类型（直接修改 .docx 属性）:
  - 字体名称 (fix_font_name)
  - 字号 (fix_font_size)
  - 加粗属性 (fix_font_bold)
  - 段落行距 (fix_line_spacing)
  - 页面边距 (fix_margin)
  - 表格表头加粗 (fix_table_header_bold)

需人工介入或重新渲染的类型（仅报告，不修改 .docx）:
  - 占位符残留 / 条件块残留 → 需重新渲染 (re_render)
  - 必填字段为空 / 内容缺失 / 术语不一致 → 需用户提供 (ask_user / ask_user_or_default)
  - 自定义校验失败 / 段落可能截断 → 需回到上游步骤 (rerun_upstream)

用法:
  uv run python auto_fix.py --issues issues.json --rules fix_rules.json \
      --docx 报告.docx --json project_info.json --output 报告_fixed.docx
  uv run python auto_fix.py --issues issues.json --rules fix_rules.json \
      --baseline format_baseline.json --docx 报告.docx --json project_info.json \
      --output 报告_fixed.docx
  uv run python auto_fix.py --help
"""

import argparse
import json
import os
import re
import sys

from docx import Document
from docx.shared import Emu

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------
EMU_PER_PT = 12700
EMU_PER_MM = 36000


# ---------------------------------------------------------------------------
# 位置 / 目标解析工具
# ---------------------------------------------------------------------------
def _parse_para_index(location: str) -> int | None:
    """从位置字符串中提取段落索引。

    支持格式:
      - "paragraphs[3]"
      - "paragraphs[3].runs[2].font.name"

    Args:
        location: 位置字符串

    Returns:
        段落索引，无法解析时返回 None
    """
    m = re.search(r"paragraphs\[(\d+)\]", location)
    return int(m.group(1)) if m else None


def _parse_run_index(fix_target: str) -> int | None:
    """从修复目标字符串中提取 run 索引。

    支持格式:
      - "paragraphs[3].runs[2].font.name"

    Args:
        fix_target: 修复目标字符串

    Returns:
        run 索引，无法解析时返回 None
    """
    m = re.search(r"paragraphs\[\d+\]\.runs\[(\d+)\]", fix_target)
    return int(m.group(1)) if m else None


def _parse_table_index(location: str) -> int | None:
    """从位置字符串中提取表格索引。

    支持格式:
      - "tables[0]"
      - "tables[0].rows[0].cells[2]..."

    Args:
        location: 位置字符串

    Returns:
        表格索引，无法解析时返回 None
    """
    m = re.search(r"tables\[(\d+)\]", location)
    return int(m.group(1)) if m else None


def _parse_section_index(location: str) -> int | None:
    """从位置字符串中提取节索引。

    支持格式:
      - "sections[0]"
      - "sections[0].top_margin"

    Args:
        location: 位置字符串

    Returns:
        节索引，无法解析时返回 None
    """
    m = re.search(r"sections\[(\d+)\]", location)
    return int(m.group(1)) if m else None


def _parse_margin_attr(fix_target: str) -> str | None:
    """从修复目标字符串中提取页边距属性名。

    支持格式:
      - "sections[0].top_margin"       → "top_margin"
      - "sections[0].bottom_margin"    → "bottom_margin"
      - "sections[0].left_margin"      → "left_margin"
      - "sections[0].right_margin"     → "right_margin"

    Args:
        fix_target: 修复目标字符串

    Returns:
        属性名 ("top_margin", "bottom_margin", "left_margin", "right_margin")，
        无法解析时返回 None
    """
    m = re.search(r"sections\[\d+\]\.(\w+_margin)", fix_target)
    return m.group(1) if m else None


# ---------------------------------------------------------------------------
# JSON 加载辅助函数
# ---------------------------------------------------------------------------
def _load_json(path: str, label: str):
    """加载 JSON 文件，出错时打印错误并退出。

    Args:
        path:  文件路径
        label: 文件描述（用于错误消息）

    Returns:
        解析后的 JSON 数据（dict 或 list）
    """
    if not os.path.isfile(path):
        print(f"[ERROR] {label} 文件不存在: {path}")
        sys.exit(1)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"[ERROR] {label} 文件格式无效: {e}")
        sys.exit(1)


# ---------------------------------------------------------------------------
# 修复执行函数
# ---------------------------------------------------------------------------

def fix_font_name(doc: Document, issue: dict, baseline: dict | None) -> bool:
    """修复 run 的字体名称。

    从 issue["expected"] 读取期望字体名称，设置到匹配的 run 上。

    Args:
        doc:      python-docx Document 对象
        issue:    问题项字典
        baseline: format_baseline.json 数据（当前未使用，值直接取自 issue）

    Returns:
        修复是否成功
    """
    para_idx = _parse_para_index(issue.get("location", ""))
    if para_idx is None:
        print(f"  [WARN] 无法解析段落位置: {issue.get('location')}")
        return False
    if para_idx >= len(doc.paragraphs):
        print(f"  [WARN] 段落索引越界: {para_idx} >= {len(doc.paragraphs)}")
        return False

    para = doc.paragraphs[para_idx]
    run_idx = _parse_run_index(issue.get("fix_target", ""))
    if run_idx is not None and run_idx < len(para.runs):
        target_runs = [para.runs[run_idx]]
    else:
        target_runs = para.runs

    font_name = issue.get("expected")
    if not font_name:
        print(f"  [WARN] 缺少期望字体名称，跳过")
        return False

    count = 0
    for run in target_runs:
        if run.text.strip():
            run.font.name = str(font_name)
            count += 1
    print(f"  [INFO] 段落[{para_idx}] 字体名称 → {font_name}（修正 {count} 个 run）")
    return True


def fix_font_size(doc: Document, issue: dict, baseline: dict | None) -> bool:
    """修复 run 的字号。

    从 issue["expected"] 读取期望字号（pt），转换为 EMU 后设置到匹配的 run 上。

    Args:
        doc:      python-docx Document 对象
        issue:    问题项字典
        baseline: format_baseline.json 数据（当前未使用，值直接取自 issue）

    Returns:
        修复是否成功
    """
    para_idx = _parse_para_index(issue.get("location", ""))
    if para_idx is None:
        print(f"  [WARN] 无法解析段落位置: {issue.get('location')}")
        return False
    if para_idx >= len(doc.paragraphs):
        print(f"  [WARN] 段落索引越界: {para_idx} >= {len(doc.paragraphs)}")
        return False

    para = doc.paragraphs[para_idx]
    run_idx = _parse_run_index(issue.get("fix_target", ""))
    if run_idx is not None and run_idx < len(para.runs):
        target_runs = [para.runs[run_idx]]
    else:
        target_runs = para.runs

    size_pt = issue.get("expected")
    if size_pt is None:
        print(f"  [WARN] 缺少期望字号，跳过")
        return False

    emu = int(float(size_pt) * EMU_PER_PT)
    count = 0
    for run in target_runs:
        if run.text.strip():
            run.font.size = Emu(emu)
            count += 1
    print(f"  [INFO] 段落[{para_idx}] 字号 → {size_pt}pt（{emu} EMU，修正 {count} 个 run）")
    return True


def fix_font_bold(doc: Document, issue: dict, baseline: dict | None) -> bool:
    """修复 run 的加粗属性。

    从 issue["expected"] 读取期望加粗值（True/False），设置到匹配的 run 上。
    如果 issue 没有 expected 字段，默认设为 True。

    Args:
        doc:      python-docx Document 对象
        issue:    问题项字典
        baseline: format_baseline.json 数据（当前未使用）

    Returns:
        修复是否成功
    """
    para_idx = _parse_para_index(issue.get("location", ""))
    if para_idx is None:
        print(f"  [WARN] 无法解析段落位置: {issue.get('location')}")
        return False
    if para_idx >= len(doc.paragraphs):
        print(f"  [WARN] 段落索引越界: {para_idx} >= {len(doc.paragraphs)}")
        return False

    para = doc.paragraphs[para_idx]
    run_idx = _parse_run_index(issue.get("fix_target", ""))
    if run_idx is not None and run_idx < len(para.runs):
        target_runs = [para.runs[run_idx]]
    else:
        target_runs = para.runs

    bold_val = issue.get("expected", True)
    count = 0
    for run in target_runs:
        if run.text.strip():
            run.font.bold = bool(bold_val)
            count += 1
    print(f"  [INFO] 段落[{para_idx}] 加粗 → {bool(bold_val)}（修正 {count} 个 run）")
    return True


def fix_line_spacing(doc: Document, issue: dict, baseline: dict | None) -> bool:
    """修复段落行距。

    从 issue["expected"] 读取期望行距值，设置到目标段落。

    Args:
        doc:      python-docx Document 对象
        issue:    问题项字典
        baseline: format_baseline.json 数据（当前未使用）

    Returns:
        修复是否成功
    """
    para_idx = _parse_para_index(issue.get("location", ""))
    if para_idx is None:
        print(f"  [WARN] 无法解析段落位置: {issue.get('location')}")
        return False
    if para_idx >= len(doc.paragraphs):
        print(f"  [WARN] 段落索引越界: {para_idx} >= {len(doc.paragraphs)}")
        return False

    spacing = issue.get("expected")
    if spacing is None:
        print(f"  [WARN] 缺少期望行距值，跳过")
        return False

    para = doc.paragraphs[para_idx]
    para.paragraph_format.line_spacing = float(spacing)
    print(f"  [INFO] 段落[{para_idx}] 行距 → {spacing}")
    return True


def fix_margin(doc: Document, issue: dict, baseline: dict | None) -> bool:
    """修复页面边距。

    从 issue["expected"] 读取期望边距值（mm），转换为 EMU 后设置到对应的节边距属性。

    Args:
        doc:      python-docx Document 对象
        issue:    问题项字典
        baseline: format_baseline.json 数据（当前未使用）

    Returns:
        修复是否成功
    """
    sec_idx = _parse_section_index(issue.get("location", ""))
    if sec_idx is None:
        sec_idx = 0  # 默认使用第一个节
    if sec_idx >= len(doc.sections):
        print(f"  [WARN] 节索引越界: {sec_idx} >= {len(doc.sections)}")
        return False

    margin_attr = _parse_margin_attr(issue.get("fix_target", ""))
    if margin_attr is None:
        print(f"  [WARN] 无法解析页边距属性: {issue.get('fix_target')}")
        return False

    expected_mm = issue.get("expected")
    if expected_mm is None:
        print(f"  [WARN] 缺少期望边距值，跳过")
        return False

    emu = int(float(expected_mm) * EMU_PER_MM)
    section = doc.sections[sec_idx]
    setattr(section, margin_attr, Emu(emu))
    print(f"  [INFO] 边距 {margin_attr} → {expected_mm}mm（{emu} EMU）")
    return True


def fix_table_header_bold(doc: Document, issue: dict, baseline: dict | None) -> bool:
    """修复表格表头行的加粗属性。

    将表格首行（表头）所有非空 run 的 bold 属性设为 True。

    Args:
        doc:      python-docx Document 对象
        issue:    问题项字典
        baseline: format_baseline.json 数据（当前未使用）

    Returns:
        修复是否成功
    """
    table_idx = _parse_table_index(issue.get("location", ""))
    if table_idx is None:
        print(f"  [WARN] 无法解析表格位置: {issue.get('location')}")
        return False
    if table_idx >= len(doc.tables):
        print(f"  [WARN] 表格索引越界: {table_idx} >= {len(doc.tables)}")
        return False

    table = doc.tables[table_idx]
    if not table.rows:
        print(f"  [WARN] 表格[{table_idx}] 无行")
        return False

    header_row = table.rows[0]
    count = 0
    for cell in header_row.cells:
        for para in cell.paragraphs:
            for run in para.runs:
                if run.text.strip():
                    run.font.bold = True
                    count += 1
    print(f"  [INFO] 表格[{table_idx}] 表头已加粗（共 {count} 个 run）")
    return True


# ---------------------------------------------------------------------------
# 动作映射表
# ---------------------------------------------------------------------------
ACTION_FIX_MAP = {
    "fix_font_name": fix_font_name,
    "fix_font_size": fix_font_size,
    "fix_font_bold": fix_font_bold,
    "fix_line_spacing": fix_line_spacing,
    "fix_margin": fix_margin,
    "fix_table_header_bold": fix_table_header_bold,
}

# 这些动作不修改 .docx，仅报告
ACTIONS_SKIP = {"ask_user", "ask_user_or_default"}
ACTIONS_RERUN = {"re_render", "rerun_upstream"}


# ---------------------------------------------------------------------------
# 主修复逻辑
# ---------------------------------------------------------------------------

def auto_fix(
    issues_path: str,
    rules_path: str,
    baseline_path: str | None,
    docx_path: str,
    json_path: str,
    output_path: str,
) -> None:
    """执行自动修复流程。

    流程:
      1. 加载问题列表、修复规则、基线数据、项目数据
      2. 打开 .docx 报告
      3. 逐条查找匹配规则，按动作类型执行修复或记录
      4. 保存修复后的 .docx
      5. 输出修复报告

    Args:
        issues_path:   检查器输出的问题 JSON 文件路径
        rules_path:    fix_rules.json 路径
        baseline_path: 可选的 format_baseline.json 路径
        docx_path:     输入报告 .docx 路径
        json_path:     project_info.json 路径
        output_path:   修复后的 .docx 输出路径
    """
    # ---------- 加载数据 ----------
    print("[INFO] 加载问题列表...")
    issues = _load_json(issues_path, "问题列表")

    print("[INFO] 加载修复规则...")
    rules_data = _load_json(rules_path, "修复规则")
    rules = {r["issue_type"]: r for r in rules_data.get("auto_fix_rules", [])}

    baseline = None
    if baseline_path:
        print("[INFO] 加载格式基准...")
        baseline = _load_json(baseline_path, "格式基准")

    # 验证 project_info.json 存在（仅做存在性检查，不由修复引擎修改）
    if not os.path.isfile(json_path):
        print(f"[ERROR] project_info.json 不存在: {json_path}")
        sys.exit(1)
    print(f"[INFO] project_info.json 存在性验证通过")

    # ---------- 检查是否有任何需要 .docx 操作的修复项 ----------
    has_docx_fixes = any(
        rules.get(i.get("type", ""), {}).get("action") in ACTION_FIX_MAP
        for i in issues
    )

    # ---------- 打开文档 ----------
    if has_docx_fixes:
        if not os.path.isfile(docx_path):
            print(f"[ERROR] 报告文件不存在: {docx_path}")
            sys.exit(1)
        doc = Document(docx_path)
        print(f"[INFO] 已打开报告文档: {docx_path}")
    else:
        doc = None
        print(f"[INFO] 无需 .docx 操作，跳过文档加载")

    # ---------- 逐条处理 ----------
    stats = {
        "fixed": 0,
        "skipped": 0,
        "re_render": 0,
        "ask_user": 0,
        "errors": 0,
    }
    detail_lines = []

    for idx, issue in enumerate(issues):
        issue_type = issue.get("type", "")
        rule = rules.get(issue_type)

        if rule is None:
            msg = f"  [WARN] 问题 #{idx}: 未知类型「{issue_type}」，跳过"
            print(msg)
            detail_lines.append(msg)
            stats["skipped"] += 1
            continue

        action = rule["action"]
        loc = issue.get("location", "?")

        if action in ACTIONS_RERUN:
            stats["re_render"] += 1
            msg = f"  #{idx} [{issue_type}] {loc} → 需重新渲染/上游处理"
            detail_lines.append(msg)
            print(f"  [INFO] {msg}")

        elif action in ACTIONS_SKIP:
            stats["ask_user"] += 1
            desc = rule.get("description", "")
            msg = f"  #{idx} [{issue_type}] {loc} → 需用户介入: {desc}"
            detail_lines.append(msg)
            print(f"  [INFO] {msg}")

        elif action in ACTION_FIX_MAP:
            fix_func = ACTION_FIX_MAP[action]
            try:
                success = fix_func(doc, issue, baseline)
                if success:
                    stats["fixed"] += 1
                else:
                    stats["errors"] += 1
            except Exception as e:
                stats["errors"] += 1
                print(f"  [ERROR] #{idx} [{issue_type}] {loc} 修复异常: {e}")

        else:
            msg = f"  [WARN] #{idx}: 未知动作「{action}」，跳过"
            print(msg)
            detail_lines.append(msg)
            stats["skipped"] += 1

    # ---------- 保存修复后的文档 ----------
    output_modified = False
    if doc is not None and stats["fixed"] > 0:
        out_dir = os.path.dirname(os.path.abspath(output_path))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        doc.save(output_path)
        output_modified = True
        print(f"\n[INFO] 修复后的文档已保存至: {output_path}")
    elif has_docx_fixes and stats["fixed"] == 0:
        print(f"\n[INFO] 未产生自动修复项，文档未保存")
    elif not has_docx_fixes:
        print(f"\n[INFO] 无文档属性修复项，未生成输出 .docx")

    # ---------- 报告 ----------
    total = len(issues)
    print(f"\n{'=' * 52}")
    print(f"  自动修复报告")
    print(f"{'=' * 52}")
    print(f"  总问题数:              {total}")
    print(f"  已自动修复:             {stats['fixed']}")
    print(f"  需重新渲染:             {stats['re_render']}")
    print(f"  需用户介入:             {stats['ask_user']}")
    print(f"  未知类型 / 错误:        {stats['skipped'] + stats['errors']}")
    if output_modified:
        print(f"  输出文件:              {output_path}")
    if detail_lines:
        print(f"\n  处理明细:")
        for line in detail_lines:
            print(f"    {line}")
    print(f"{'=' * 52}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="自动修复引擎 — 根据检查器发现的问题列表，"
                    "依据修复规则自动修复最终报告 .docx。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例:\n"
            "  uv run python auto_fix.py --issues issues.json --rules fix_rules.json "
            "--docx 报告.docx --json project_info.json --output 报告_fixed.docx\n"
            "  uv run python auto_fix.py --issues issues.json --rules fix_rules.json "
            "--baseline format_baseline.json --docx 报告.docx "
            "--json project_info.json --output 报告_fixed.docx\n"
            "  uv run python auto_fix.py --help"
        ),
    )
    parser.add_argument(
        "--issues",
        required=True,
        help="检查器输出的问题 JSON 路径 (必需)",
    )
    parser.add_argument(
        "--rules",
        required=True,
        help="修复规则 fix_rules.json 路径 (必需)",
    )
    parser.add_argument(
        "--baseline",
        required=False,
        default=None,
        help="格式基准 format_baseline.json 路径 (可选，格式修复时使用)",
    )
    parser.add_argument(
        "--docx",
        required=True,
        help="输入报告 .docx 路径 (必需)",
    )
    parser.add_argument(
        "--json",
        required=True,
        dest="json_path",
        help="输入 project_info.json 路径 (必需)",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="修复后的 .docx 输出路径 (必需)",
    )
    args = parser.parse_args()

    auto_fix(
        issues_path=args.issues,
        rules_path=args.rules,
        baseline_path=args.baseline,
        docx_path=args.docx,
        json_path=args.json_path,
        output_path=args.output,
    )


if __name__ == "__main__":
    main()
