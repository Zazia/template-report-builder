#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""render_pages.py — 将 .docx 渲染为页面图像（Agent 视觉审查用）

提供三种渲染策略，自动按优先级尝试：
  1. LibreOffice headless → PNG（每页一图，最理想）
  2. Word COM (win32com)  → PDF（含完整页面视觉布局，Windows only）
  3. Text fallback        → .txt（python-docx 纯文本提取，保底）

策略 1 成功时输出多张 PNG；策略 2 成功时输出单张 PDF；
策略 3 成功时输出单个 .txt。调用方可通过输出文件后缀判断实际结果。

用法:
  uv run python render_pages.py --docx report.docx --output out/
  uv run python render_pages.py --help
"""

import argparse
import os
import shutil
import subprocess
import sys

# ---------------------------------------------------------------------------
# LibreOffice 候选路径
# ---------------------------------------------------------------------------
LIBREOFFICE_CANDIDATES = [
    "libreoffice",
    "soffice",
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
]

# ---------------------------------------------------------------------------
# PDF 转 PNG 候选工具（如果 Word COM 生成了 PDF）
# ---------------------------------------------------------------------------
PDF_PNG_CANDIDATES = [
    "pdftoppm",
    "magick",  # ImageMagick
]

LIBREOFFICE_TIMEOUT = 120  # seconds


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------
def _find_libreoffice() -> str | None:
    """搜索系统中可用的 LibreOffice 可执行文件路径。

    Returns:
        可执行文件完整路径，若未找到返回 None。
    """
    for candidate in LIBREOFFICE_CANDIDATES:
        if os.path.isfile(candidate):
            return candidate
        resolved = shutil.which(candidate)
        if resolved:
            return resolved
    return None


def _find_on_path(names: list[str]) -> str | None:
    """在 PATH 中搜索任一可执行文件。

    Args:
        names: 候选命令名列表

    Returns:
        找到的第一个完整路径，均未找到返回 None。
    """
    for name in names:
        resolved = shutil.which(name)
        if resolved:
            return resolved
    return None


def _count_pngs(directory: str) -> int:
    """统计目录中 PNG 文件数量。"""
    count = 0
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.is_file() and entry.name.lower().endswith(".png"):
                count += 1
    return count


def _ensure_dir(path: str) -> None:
    """确保目录存在，如不存在则创建。"""
    if path and not os.path.isdir(path):
        os.makedirs(path, exist_ok=True)


# ---------------------------------------------------------------------------
# 渲染策略
# ---------------------------------------------------------------------------
def strategy_libreoffice(docx_path: str, output_dir: str) -> bool:
    """策略 1：LibreOffice headless 将 .docx 转为 PNG。

    Args:
        docx_path: 输入 .docx 文件路径
        output_dir: 输出目录

    Returns:
        是否成功生成至少一张 PNG。
    """
    lo_path = _find_libreoffice()
    if lo_path is None:
        print("[WARN] LibreOffice 未找到，跳过策略 1")
        return False

    print(f"[INFO] 策略 1：使用 LibreOffice headless 渲染 PNG ({lo_path})")

    try:
        result = subprocess.run(
            [lo_path, "--headless", "--convert-to", "png",
             "--outdir", output_dir, docx_path],
            capture_output=True,
            text=True,
            timeout=LIBREOFFICE_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        print(f"[WARN] LibreOffice 超时（{LIBREOFFICE_TIMEOUT}s），跳过策略 1")
        return False
    except FileNotFoundError:
        print("[WARN] LibreOffice 可执行文件无效，跳过策略 1")
        return False
    except OSError as e:
        print(f"[WARN] LibreOffice 执行失败: {e}")
        return False

    if result.returncode != 0:
        stderr = result.stderr.strip()
        if stderr:
            print(f"[WARN] LibreOffice 返回非零退出码 {result.returncode}: {stderr}")
        else:
            print(f"[WARN] LibreOffice 返回非零退出码 {result.returncode}")
        return False

    png_count = _count_pngs(output_dir)
    if png_count == 0:
        print("[WARN] LibreOffice 执行成功但未生成 PNG 文件")
        return False

    print(f"[INFO] LibreOffice 渲染成功，共生成 {png_count} 张 PNG")
    return True


def strategy_word_com(docx_path: str, output_dir: str) -> bool:
    """策略 2：通过 Word COM 对象将 .docx 导出为 PDF。

    注：Word COM 不直接支持导出 PNG，因此先输出 PDF。
    若系统中存在 pdftoppm 或 ImageMagick，会尝试进一步将 PDF 转为 PNG。

    Args:
        docx_path: 输入 .docx 文件路径
        output_dir: 输出目录

    Returns:
        是否成功生成 PDF（及可能的 PNG）。
    """
    print("[INFO] 策略 2：尝试 Word COM 导出 PDF")

    try:
        import win32com.client  # noqa: E402
    except ImportError:
        print("[WARN] win32com.client 不可用，跳过策略 2")
        return False

    word = None
    doc = None
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        word.DisplayAlerts = False

        pdf_path = os.path.join(output_dir, "report_visual.pdf")
        doc = word.Documents.Open(docx_path)
        doc.SaveAs(pdf_path, FileFormat=17)  # 17 = wdFormatPDF
        doc.Close()
        word.Quit()
        word = None
        doc = None

        if not os.path.isfile(pdf_path):
            print("[WARN] Word COM 导出 PDF 失败：文件未生成")
            return False

        print(f"[INFO] Word COM 导出 PDF 成功: {pdf_path}")

        # 尝试将 PDF 转为 PNG（如果有 pdftoppm 或 ImageMagick）
        pdf_to_png_tool = _find_on_path(PDF_PNG_CANDIDATES)
        if pdf_to_png_tool:
            tool_name = os.path.basename(pdf_to_png_tool)
            print(f"[INFO] 检测到 {tool_name}，尝试将 PDF 转换为 PNG")

            if tool_name.startswith("pdftoppm"):
                subprocess.run(
                    [pdf_to_png_tool, "-png", "-r", "150", pdf_path,
                     os.path.join(output_dir, "page")],
                    capture_output=True, timeout=120,
                )
            elif tool_name.startswith("magick") or tool_name == "magick.exe":
                subprocess.run(
                    [pdf_to_png_tool, "-density", "150", pdf_path,
                     os.path.join(output_dir, "page-%d.png")],
                    capture_output=True, timeout=120,
                )

            png_count = _count_pngs(output_dir)
            if png_count > 0:
                print(f"[INFO] PDF → PNG 转换成功，共生成 {png_count} 张 PNG")
        else:
            print("[INFO] 未检测到 PDF→PNG 转换工具，保留 PDF 输出")

        return True

    except Exception as e:
        print(f"[WARN] Word COM 失败: {e}")
        return False
    finally:
        if doc is not None:
            try:
                doc.Close()
            except Exception:
                pass
        if word is not None:
            try:
                word.Quit()
            except Exception:
                pass


def strategy_text_fallback(docx_path: str, output_dir: str) -> bool:
    """策略 3：使用 python-docx 提取段落文本，保存为 .txt。

    保底方案，至少保证内容可读。

    Args:
        docx_path: 输入 .docx 文件路径
        output_dir: 输出目录

    Returns:
        是否成功生成 .txt 文件。
    """
    print("[INFO] 策略 3：使用 python-docx 提取文本（保底）")

    try:
        from docx import Document
    except ImportError:
        print("[ERROR] python-docx 未安装，无法提取文本")
        return False

    try:
        doc = Document(docx_path)
    except Exception as e:
        print(f"[ERROR] python-docx 读取失败: {e}")
        return False

    lines: list[str] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            lines.append(text)

    # 提取表格文本
    for ti, table in enumerate(doc.tables, start=1):
        lines.append("")
        lines.append(f"--- 表格 {ti} ---")
        for row in table.rows:
            cells_text = [cell.text.strip() for cell in row.cells]
            lines.append(" | ".join(cells_text))
        lines.append("")

    text_path = os.path.join(output_dir, "report_text.txt")
    with open(text_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"[INFO] 文本提取成功，共 {len(lines)} 行，已保存至: {text_path}")
    return True


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="将 .docx 渲染为页面图像（Agent 视觉审查用）。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例:\n"
            "  uv run python render_pages.py --docx report.docx --output out/\n"
            "  uv run python render_pages.py --help\n"
            "\n"
            "渲染策略优先级:\n"
            "  1. LibreOffice headless (PNG, 每页一图)\n"
            "  2. Word COM + PDF (Windows, 含页面布局)\n"
            "  3. python-docx 文本提取 (.txt, 保底)\n"
            "\n"
            "LibreOffice 搜索路径:\n"
            "  libreoffice, soffice,\n"
            "  C:\\Program Files\\LibreOffice\\program\\soffice.exe\n"
            "  C:\\Program Files (x86)\\LibreOffice\\program\\soffice.exe"
        ),
    )
    parser.add_argument(
        "--docx",
        required=True,
        help="输入报告 .docx 路径 (必需)",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="输出目录路径 (必需，不存在会自动创建)",
    )
    args = parser.parse_args()

    # 校验输入文件
    docx_path = os.path.abspath(args.docx)
    if not os.path.isfile(docx_path):
        print(f"[ERROR] 文件不存在: {docx_path}")
        sys.exit(1)

    output_dir = os.path.abspath(args.output)
    _ensure_dir(output_dir)

    print(f"[INFO] 输入文件: {docx_path}")
    print(f"[INFO] 输出目录: {output_dir}")
    print()

    # 按优先级尝试策略
    if strategy_libreoffice(docx_path, output_dir):
        print("\n[INFO] 渲染完成（策略 1: LibreOffice PNG）")
        return

    if strategy_word_com(docx_path, output_dir):
        print("\n[INFO] 渲染完成（策略 2: Word COM PDF）")
        return

    if strategy_text_fallback(docx_path, output_dir):
        print("\n[INFO] 渲染完成（策略 3: 文本提取）")
        return

    print("\n[ERROR] 所有渲染策略均失败")
    sys.exit(1)


if __name__ == "__main__":
    main()
