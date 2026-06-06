#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract_baseline.py — 格式基准提取器

从 Word 模板 .docx 中提取页面边距、标题样式、正文字体以及表格格式等
关键排版属性，输出为 format_baseline.json 供 check_format.py 比对使用。

常量:
    EMU_PER_MM = 36000  (EMU → 毫米)
    EMU_PER_PT = 12700  (EMU → 磅)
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

DOCX_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


# ---------------------------------------------------------------------------
# 内部辅助
# ---------------------------------------------------------------------------
def _emu_to_mm(emu: int) -> float:
    """将 EMU 转换为毫米，保留 1 位小数。"""
    if emu is None:
        return None
    return round(emu / EMU_PER_MM, 1)


def _emu_to_pt(emu: int) -> float:
    """将 EMU 转换为磅，保留 1 位小数。"""
    if emu is None:
        return None
    return round(emu / EMU_PER_PT, 1)


def _get_rfonts_name(style) -> str | None:
    """从样式的 XML <w:rFonts> 中提取直接指定的字体名称（非主题）。

    优先 w:ascii / w:hAnsi / w:eastAsia 中第一个非空值。
    若全部缺失或仅有主题字体（asciiTheme）则返回 None。
    """
    rpr = style.element.find(f"{{{DOCX_NS}}}rPr")
    if rpr is None:
        return None
    rfonts = rpr.find(f"{{{DOCX_NS}}}rFonts")
    if rfonts is None:
        return None
    for attr in ("ascii", "hAnsi", "eastAsia"):
        val = rfonts.get(f"{{{DOCX_NS}}}{attr}")
        if val:
            return val
    return None


def _get_line_spacing(style) -> float | None:
    """获取段落行距，返回磅值（精确行距）或倍数（多倍行距）。

    对于未定义行距的样式返回 None。
    """
    ls = style.paragraph_format.line_spacing
    if ls is None:
        return None
    # python-docx 中：float → 倍数；int/Emu → 固定值(EMU)
    if isinstance(ls, float):
        return ls  # 多倍行距，如 1.5
    return _emu_to_pt(ls)


def _get_table_border_style(table) -> str | None:
    """读取表格第一个单元格的边框样式（取上边框为代表）。"""
    try:
        cell_xml = table.rows[0].cells[0]._element
        tc_pr = cell_xml.find(f"{{{DOCX_NS}}}tcPr")
        if tc_pr is None:
            return None
        tc_borders = tc_pr.find(f"{{{DOCX_NS}}}tcBorders")
        if tc_borders is None:
            return None
        top = tc_borders.find(f"{{{DOCX_NS}}}top")
        if top is not None:
            return top.get(f"{{{DOCX_NS}}}val")
        return None
    except Exception:
        return None


def _get_col_width_ratio(table) -> list[float] | None:
    """计算表格各列宽度占总宽度的比例。"""
    try:
        widths = []
        row = table.rows[0]
        total = 0.0
        for cell in row.cells:
            w = cell.width
            if w and w > 0:
                widths.append(float(w))
                total += float(w)
        if total > 0 and widths:
            return [round(w / total, 4) for w in widths]
        return None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 主提取逻辑
# ---------------------------------------------------------------------------
def extract_baseline(template_path: str) -> dict:
    """从 .docx 模板提取格式基准，返回可序列化为 JSON 的字典。"""
    if not os.path.isfile(template_path):
        raise FileNotFoundError(f"模板文件不存在: {template_path}")

    doc = Document(template_path)
    result: dict = {}

    # ---------- 源文件名 ----------
    result["source"] = os.path.basename(template_path)

    # ---------- 页面边距 ----------
    sec = doc.sections[0]
    page = {
        "margin_top_mm": _emu_to_mm(sec.top_margin),
        "margin_bottom_mm": _emu_to_mm(sec.bottom_margin),
        "margin_left_mm": _emu_to_mm(sec.left_margin),
        "margin_right_mm": _emu_to_mm(sec.right_margin),
    }
    result["page"] = page
    print(f"[INFO] 页面边距: top={page['margin_top_mm']}mm, "
          f"bottom={page['margin_bottom_mm']}mm, "
          f"left={page['margin_left_mm']}mm, "
          f"right={page['margin_right_mm']}mm")

    # ---------- 标题样式 ----------
    heading_names = [s for s in (s.name for s in doc.styles)
                     if s.startswith("Heading") and not s.endswith("Char")]
    headings = {}
    for hn in sorted(heading_names):
        style = doc.styles[hn]
        font_name = style.font.name or _get_rfonts_name(style)
        font_size_pt = _emu_to_pt(style.font.size)
        bold = bool(style.font.bold) if style.font.bold is not None else False
        headings[hn] = {
            "font_name": font_name,
            "font_size_pt": font_size_pt,
            "bold": bold,
        }
        print(f"[INFO] 标题样式 {hn}: font={font_name}, "
              f"size={font_size_pt}pt, bold={bold}")

    result["headings"] = headings

    # ---------- 正文样式 ----------
    normal_style = doc.styles["Normal"]
    body_font_name = normal_style.font.name or _get_rfonts_name(normal_style)
    body_font_size_pt = _emu_to_pt(normal_style.font.size)
    body_line_spacing = _get_line_spacing(normal_style)
    body = {
        "font_name": body_font_name,
        "font_size_pt": body_font_size_pt,
        "line_spacing": body_line_spacing,
    }
    result["body"] = body
    print(f"[INFO] 正文样式 Normal: font={body_font_name}, "
          f"size={body_font_size_pt}pt, line_spacing={body_line_spacing}")

    # ---------- 表格格式（首表） ----------
    if doc.tables:
        t = doc.tables[0]
        # 首行（表头）字体
        header_cell = t.rows[0].cells[0]
        if header_cell.paragraphs and header_cell.paragraphs[0].runs:
            hr = header_cell.paragraphs[0].runs[0]
            header_font = hr.font.name or None
            header_size_pt = _emu_to_pt(hr.font.size)
            header_bold = bool(hr.font.bold) if hr.font.bold is not None else False
        else:
            header_font, header_size_pt, header_bold = None, None, False

        # 第二行（正文）字体
        if len(t.rows) > 1:
            body_cell = t.rows[1].cells[0]
            if body_cell.paragraphs and body_cell.paragraphs[0].runs:
                br = body_cell.paragraphs[0].runs[0]
                body_font_tbl = br.font.name or None
                body_size_pt_tbl = _emu_to_pt(br.font.size)
            else:
                body_font_tbl, body_size_pt_tbl = None, None
        else:
            body_font_tbl, body_size_pt_tbl = None, None

        # 对齐方式（首段）
        first_para = t.rows[0].cells[0].paragraphs[0]
        alignment = first_para.alignment.name.lower() if first_para.alignment else "center"

        border_style = _get_table_border_style(t)
        col_width_ratio = _get_col_width_ratio(t)

        tables_info = {
            "header_font": header_font,
            "header_size_pt": header_size_pt,
            "header_bold": header_bold,
            "body_font": body_font_tbl,
            "body_size_pt": body_size_pt_tbl,
            "alignment": alignment,
            "border_style": border_style,
            "col_width_ratio": col_width_ratio,
        }
        print(f"[INFO] 表格格式: 表头 font={header_font}, "
              f"size={header_size_pt}pt, bold={header_bold}")
        print(f"[INFO] 表格格式: 表体 font={body_font_tbl}, "
              f"size={body_size_pt_tbl}pt")
    else:
        tables_info = None
        print("[INFO] 模板中未检测到表格")

    result["tables"] = tables_info

    return result


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="从 Word 模板 .docx 提取格式基准，输出 format_baseline.json。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例:\n"
            "  uv run python extract_baseline.py --template 报告模板.docx --output format_baseline.json"
        ),
    )
    parser.add_argument(
        "--template",
        required=True,
        help="输入 Word 模板 .docx 路径 (必需)",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="输出 format_baseline.json 路径 (必需)",
    )
    args = parser.parse_args()

    try:
        baseline = extract_baseline(args.template)
    except FileNotFoundError as e:
        sys.exit(str(e))

    out_dir = os.path.dirname(os.path.abspath(args.output))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(baseline, f, ensure_ascii=False, indent=2)

    print(f"\n[INFO] 格式基准已保存至: {args.output}")


if __name__ == "__main__":
    main()
