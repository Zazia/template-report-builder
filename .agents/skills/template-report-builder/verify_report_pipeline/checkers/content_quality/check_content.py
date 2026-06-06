#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_content.py — 内容质量检查器 C2

检查最终报告 .docx 的内容质量，包括占位符残留、条件块残留、段落截断、
内容缺失和术语一致性。

问题项字段:
  - checker:   固定为 "content"
  - type:      问题类型
  - location:  段落索引或文件路径
  - expected:  期望值或描述
  - actual:    实际值
  - severity:  严重级别 ("blocking" / "warning")
  - fix_target: 修复目标

用法:
  uv run python check_content.py --docx 报告.docx --json project_info.json --output issues.json
  uv run python check_content.py --docx 报告.docx --json project_info.json --terms 初步推断.md --output issues.json
  uv run python check_content.py --help
"""

import argparse
import json
import os
import re
import sys

from docx import Document

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------
CHECKER_NAME = "content"

# 匹配 {{任意内容}} 形态的占位符
RE_PLACEHOLDER = re.compile(r"\{\{(.+?)\}\}")
# 匹配 Handlebars 条件标记 {{#if var}} 和 {{/if}}
RE_CONDITIONAL = re.compile(r"\{\{#if\s+\w+\}\}|\{\{/if\}\}")

# 内容缺失标记（精确匹配，大小写不敏感）
GAP_TEXTS = {"待补充", "暂无"}
GAP_TEXTS_LOWER = {"tbd", "n/a"}


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------
def _para_text(para) -> str:
    """提取段落的所有 run 文本并拼接。

    Args:
        para: python-docx Paragraph 对象

    Returns:
        段落完整文本
    """
    return "".join(run.text for run in para.runs)


def _make_issue(
    typ: str,
    location: str,
    expected,
    actual,
    severity: str,
    fix_target: str,
) -> dict:
    """构造一条内容质量问题记录。"""
    return {
        "checker": CHECKER_NAME,
        "type": typ,
        "location": location,
        "expected": expected,
        "actual": actual,
        "severity": severity,
        "fix_target": fix_target,
    }


def _collect_para_texts(doc: Document) -> list:
    """收集文档中所有段落的 (索引, 文本) 元组。

    Args:
        doc: python-docx Document 对象

    Returns:
        (段落索引, 文本内容) 元组列表
    """
    return [(i, _para_text(p)) for i, p in enumerate(doc.paragraphs)]


# ---------------------------------------------------------------------------
# 检查器函数
# ---------------------------------------------------------------------------
def check_placeholders(para_texts: list) -> list:
    """检查占位符残留（排除 Handlebars 条件标记）。

    Args:
        para_texts: (索引, 文本) 元组列表

    Returns:
        问题列表（severity 均为 "blocking"）
    """
    issues: list = []
    for idx, text in para_texts:
        for match in RE_PLACEHOLDER.finditer(text):
            full_match = match.group(0)
            # 跳过条件标记 {{#if var}} 和 {{/if}}
            if RE_CONDITIONAL.fullmatch(full_match):
                continue
            issues.append(_make_issue(
                "占位符残留",
                f"paragraphs[{idx}]",
                "无占位符的文本",
                full_match,
                "blocking",
                f"paragraphs[{idx}]",
            ))
    return issues


def check_conditionals(para_texts: list) -> list:
    """检查未被渲染引擎处理的 Handlebars 条件块。

    Args:
        para_texts: (索引, 文本) 元组列表

    Returns:
        问题列表（severity 均为 "blocking"）
    """
    issues: list = []
    for idx, text in para_texts:
        for match in RE_CONDITIONAL.finditer(text):
            issues.append(_make_issue(
                "条件块残留",
                f"paragraphs[{idx}]",
                "无 Handlebars 条件标记的文本",
                match.group(0),
                "blocking",
                f"paragraphs[{idx}]",
            ))
    return issues


def check_truncation(para_texts: list) -> list:
    """检查段落是否可能被截断。

    匹配以 '...', '…', '等等', '等。' 结尾的段落。

    Args:
        para_texts: (索引, 文本) 元组列表

    Returns:
        问题列表（severity 均为 "warning"）
    """
    issues: list = []
    for idx, text in para_texts:
        stripped = text.rstrip()
        if not stripped:
            continue
        if (stripped.endswith("...")
                or stripped.endswith("…")
                or stripped.endswith("等等")   # 等等
                or stripped.endswith("等。")):  # 等。
            # 截断后 20 个字符作为上下文
            context = stripped[-20:] if len(stripped) > 20 else stripped
            issues.append(_make_issue(
                "段落可能截断",
                f"paragraphs[{idx}]",
                "段落完整结束",
                context,
                "warning",
                f"paragraphs[{idx}]",
            ))
    return issues


def check_content_gaps(para_texts: list) -> list:
    """检查内容缺失段落（仅含 '待补充'、'暂无'、'TBD'、'N/A' 等标记）。

    Args:
        para_texts: (索引, 文本) 元组列表

    Returns:
        问题列表（severity 均为 "blocking"）
    """
    issues: list = []
    for idx, text in para_texts:
        stripped = text.strip()
        if not stripped:
            continue
        # 去除尾部标点再比对
        clean = stripped.rstrip("。.!！,，;；:：、　")
        if clean in GAP_TEXTS or clean.lower() in GAP_TEXTS_LOWER:
            issues.append(_make_issue(
                "内容缺失",
                f"paragraphs[{idx}]",
                "有实际内容的段落",
                stripped,
                "blocking",
                f"paragraphs[{idx}]",
            ))
    return issues


# ---------------------------------------------------------------------------
# 术语解析与检查
# ---------------------------------------------------------------------------
def _parse_terms(terms_path: str) -> list:
    """从初步推断文档中解析术语定义列表。

    查找包含 '关键术语' 或 '术语表' 的章节，在该章节内解析 Markdown 表格，
    提取第一列作为术语。

    Args:
        terms_path: preliminary_inference.md 文件路径

    Returns:
        标准术语字符串列表（有序去重）
    """
    if not os.path.isfile(terms_path):
        return []

    with open(terms_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # 定位术语章节起始
    term_start = None
    for i, line in enumerate(lines):
        if re.match(r"^#{2,3}\s+.*(?:关键术语|术语表)", line):
            term_start = i
            break

    if term_start is None:
        return []

    # 定位下一个二级章节作为结束边界
    term_end = len(lines)
    for i in range(term_start + 1, len(lines)):
        if re.match(r"^##\s+(?!#)", lines[i]):
            if "关键术语" not in lines[i] and "术语表" not in lines[i]:
                term_end = i
                break

    relevant = lines[term_start:term_end]

    # 解析 Markdown 表格
    terms: list = []
    for line in relevant:
        s = line.strip()
        if not s.startswith("|") or not s.endswith("|"):
            continue
        # 跳过表格分隔行（|---|---|）
        if re.match(r"^\|[\s\-:]+\|$", s):
            continue

        cells = [c.strip() for c in s.split("|")]
        if len(cells) < 3:
            continue

        term = cells[1]
        # 跳过表头行
        if not term or term in ("术语", "", "-") or "术语" in term:
            continue
        term = term.replace("**", "").strip()
        if term and len(term) >= 2:
            terms.append(term)

    # 有序去重
    seen: set = set()
    result: list = []
    for t in terms:
        if t not in seen:
            seen.add(t)
            result.append(t)
    return result


def check_terminology(para_texts: list, terms_path: str) -> list:
    """检查术语一致性。

    将文档中术语的使用情况与标准术语表进行比对，发现以下问题：
    - 标准术语在文档中完全未出现
    - 长术语（>=3 字）被简化为前 2 字但未使用完整形式

    Args:
        para_texts: (索引, 文本) 元组列表
        terms_path: preliminary_inference.md 文件路径

    Returns:
        问题列表（severity 均为 "warning"）
    """
    if not os.path.isfile(terms_path):
        return []

    terms = _parse_terms(terms_path)
    if not terms:
        return []

    # 拼接全文用于词频统计
    full_text = "\n".join(text for _, text in para_texts)

    issues: list = []
    for term in terms:
        full_count = full_text.count(term)

        if full_count == 0:
            # 术语完全未出现
            if len(term) >= 3:
                prefix = term[:2]
                prefix_count = full_text.count(prefix)
                if prefix_count > 0:
                    issues.append(_make_issue(
                        "术语不一致",
                        "全文",
                        f"使用完整术语「{term}」",
                        f"文档中使用简化形式「{prefix}」{prefix_count} 次，"
                        f"但完整术语「{term}」未出现",
                        "warning",
                        "全文",
                    ))
                else:
                    issues.append(_make_issue(
                        "术语不一致",
                        "全文",
                        f"术语「{term}」应在文档中出现",
                        f"术语「{term}」完全未在文档中出现",
                        "warning",
                        "全文",
                    ))
            else:
                issues.append(_make_issue(
                    "术语不一致",
                    "全文",
                    f"术语「{term}」应在文档中出现",
                    f"术语「{term}」完全未在文档中出现",
                    "warning",
                    "全文",
                ))
        elif len(term) >= 3:
            # 检查简化形式是否过度使用
            prefix = term[:2]
            prefix_count = full_text.count(prefix)
            # 估算简化形式单独出现的次数
            prefix_alone = prefix_count - full_count
            if prefix_alone > full_count:
                issues.append(_make_issue(
                    "术语不一致",
                    "全文",
                    f"使用完整术语「{term}」",
                    f"术语「{term}」完整出现 {full_count} 次，"
                    f"但简化形式「{prefix}」额外出现 {prefix_alone} 次",
                    "warning",
                    "全文",
                ))

    return issues


# ---------------------------------------------------------------------------
# 主检查逻辑
# ---------------------------------------------------------------------------
def check_content(
    docx_path: str,
    json_path: str,
    terms_path: str | None = None,
) -> list:
    """对报告 .docx 执行全部内容质量检查。

    Args:
        docx_path:  最终报告 .docx 文件路径
        json_path:  project_info.json 文件路径（验证存在性）
        terms_path: 可选 preliminary_inference.md 文件路径

    Returns:
        问题字典列表。无问题时返回空列表。

    Raises:
        FileNotFoundError: 任一必需文件不存在时抛出
    """
    if not os.path.isfile(docx_path):
        raise FileNotFoundError(f"报告文件不存在: {docx_path}")
    if not os.path.isfile(json_path):
        raise FileNotFoundError(f"项目数据文件不存在: {json_path}")



    doc = Document(docx_path)
    para_texts = _collect_para_texts(doc)

    all_issues: list = []

    # 1. 占位符残留
    all_issues.extend(check_placeholders(para_texts))

    # 2. 条件块残留
    all_issues.extend(check_conditionals(para_texts))

    # 3. 段落截断
    all_issues.extend(check_truncation(para_texts))

    # 4. 内容缺失
    all_issues.extend(check_content_gaps(para_texts))

    # 5. 术语一致性（可选）
    if terms_path is not None:
        all_issues.extend(check_terminology(para_texts, terms_path))

    return all_issues


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="内容质量检查器 C2 — 检查最终报告 .docx 的内容质量，"
                    "包括占位符残留、条件块残留、段落截断、内容缺失和术语一致性。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例:\n"
            "  uv run python check_content.py --docx 报告.docx "
            "--json project_info.json --output issues.json\n"
            "  uv run python check_content.py --docx 报告.docx "
            "--json project_info.json "
            "--terms 初步推断.md --output issues.json\n"
            "  uv run python check_content.py --help"
        ),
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
        "--terms",
        required=False,
        default=None,
        help="可选 preliminary_inference.md 路径，用于术语检查",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="输出检查结果 JSON 路径 (必需)",
    )
    args = parser.parse_args()

    try:
        issues = check_content(args.docx, args.json_path, args.terms)
    except FileNotFoundError as e:
        sys.exit(str(e))
    except json.JSONDecodeError as e:
        sys.exit(f"project_info.json 格式无效: {e}")

    out_dir = os.path.dirname(os.path.abspath(args.output))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    # 始终写入 JSON（允许空数组）
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(issues, f, ensure_ascii=False, indent=2)

    # 汇总输出
    blocking = [i for i in issues if i["severity"] == "blocking"]
    warnings = [i for i in issues if i["severity"] == "warning"]

    print(f"\n[INFO] 内容质量检查完成，共发现 {len(issues)} 个问题")
    if blocking:
        print(f"[INFO] blocking: {len(blocking)} 个")
    if warnings:
        print(f"[INFO] warning: {len(warnings)} 个")
    print(f"[INFO] 检查结果已保存至: {args.output}")


if __name__ == "__main__":
    main()
