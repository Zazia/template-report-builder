#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_data.py — 数据完整性检查器 C1

递归检查 project_info.json 的数据完整性，检测必填字段为空、占位符残留，
并可选执行 validation_rules.json 中的自定义校验规则。

问题项字段:
  - checker:  固定为 "data"
  - type:     问题类型 ("必填字段为空" / "占位符残留" / "自定义校验失败")
  - location: 字段路径 (JSON Pointer 风格)
  - expected: 期望值或描述
  - actual:   实际值
  - severity: 严重级别 ("blocking" / "warning")
  - fix_target: 修复目标字段路径

用法:
  uv run python check_data.py --json project_info.json --output issues.json
  uv run python check_data.py --json project_info.json --rules validation_rules.json --output issues.json
  uv run python check_data.py --help
"""

import argparse
import json
import os
import re
import sys

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------
CHECKER_NAME = "data"

# 占位符正则：匹配 {{任意内容}} 形态的残留占位符
PLACEHOLDER_RE = re.compile(r"\{\{[^}]*\}\}")


# ---------------------------------------------------------------------------
# 问题构造
# ---------------------------------------------------------------------------
def _make_issue(
    typ: str,
    location: str,
    expected,
    actual,
    severity: str,
    fix_target: str,
) -> dict:
    """构造一条数据完整性问题记录。"""
    return {
        "checker": CHECKER_NAME,
        "type": typ,
        "location": location,
        "expected": expected,
        "actual": actual,
        "severity": severity,
        "fix_target": fix_target,
    }


# ---------------------------------------------------------------------------
# 递归检查器
# ---------------------------------------------------------------------------
def _check_value(
    value,
    path: str,
    issues: list,
) -> None:
    """递归检查单个值的数据完整性。

    对 None / 空字符串 / 以 {{缺失_ 开头的字符串 → 必填字段为空。
    对含 {{...}} 的字符串 → 占位符残留。

    Args:
        value:  待检查的值
        path:   当前字段路径 (JSON Pointer)
        issues: 结果问题列表 (原地追加)
    """
    # --- 空值检查 ---
    if value is None:
        issues.append(_make_issue(
            "必填字段为空", path,
            "非 null", None,
            "blocking", path,
        ))
        return

    if isinstance(value, str):
        # 空字符串
        if value == "":
            issues.append(_make_issue(
                "必填字段为空", path,
                "非空字符串", "",
                "blocking", path,
            ))
            return

        # {{缺失_ 前缀 → 模板填充遗漏
        if value.startswith("{{缺失_"):
            issues.append(_make_issue(
                "必填字段为空", path,
                "已填充的文本", value,
                "blocking", path,
            ))
            return

        # --- 占位符残留 (任何 {{...}}) ---
        if PLACEHOLDER_RE.search(value):
            issues.append(_make_issue(
                "占位符残留", path,
                "无占位符的文本", value,
                "blocking", path,
            ))
        return

    # --- 容器递归 ---
    if isinstance(value, dict):
        if not value:
            issues.append(_make_issue(
                "必填字段为空", path,
                "非空对象", {},
                "warning", path,
            ))
            return
        for key, sub_val in value.items():
            child_path = f"{path}/{key}"
            _check_value(sub_val, child_path, issues)
        return

    if isinstance(value, list):
        if not value:
            issues.append(_make_issue(
                "必填字段为空", path,
                "非空数组", [],
                "warning", path,
            ))
            return
        for idx, item in enumerate(value):
            child_path = f"{path}[{idx}]"
            _check_value(item, child_path, issues)
        return

    # 其他标量 (int, float, bool) 无需递归检查
    # 可正常通过


def _extract_referenced_fields(expr: str, data_keys: set) -> list:
    """从自定义校验表达式中提取引用的数据字段名。

    Args:
        expr:      校验表达式字符串
        data_keys: 项目数据的顶层键集合

    Returns:
        按 expr 中出现顺序排列的字段名列表（仅限 data_keys 中存在的）。
    """
    tokens = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", expr)
    seen: set = set()
    result: list = []
    for tok in tokens:
        if tok in data_keys and tok not in seen:
            seen.add(tok)
            result.append(tok)
    return result


# ---------------------------------------------------------------------------
# 主检查逻辑
# ---------------------------------------------------------------------------
def check_data(json_path: str, rules_path: str | None = None) -> list:
    """检查 project_info.json 的数据完整性问题。

    Args:
        json_path:  project_info.json 文件路径
        rules_path: 可选 validation_rules.json 文件路径

    Returns:
        问题字典列表。无问题时返回空列表。

    Raises:
        FileNotFoundError: json_path 不存在时由调用方处理
    """
    if not os.path.isfile(json_path):
        raise FileNotFoundError(f"项目数据文件不存在: {json_path}")

    with open(json_path, "r", encoding="utf-8") as f:
        project_data = json.load(f)

    all_issues: list = []

    # ---------- 1. 递归完整性检查 ----------
    _check_value(project_data, "$", all_issues)

    # ---------- 2. 可选自定义校验规则 ----------
    if rules_path is not None:
        if not os.path.isfile(rules_path):
            raise FileNotFoundError(f"校验规则文件不存在: {rules_path}")

        with open(rules_path, "r", encoding="utf-8") as f:
            rules_data = json.load(f)

        rules = rules_data.get("rules", [])

        # 构造 eval namespace：取顶层数值/布尔字段
        namespace = {
            key: val
            for key, val in project_data.items()
            if isinstance(val, (int, float, bool))
        }

        for idx, rule in enumerate(rules):
            expr = rule.get("expr", "")
            severity = rule.get("severity", "blocking")
            if not expr.strip():
                continue  # 跳过空表达式

            rule_path = f"$rules[{idx}]"

            # 提取表达式引用的数据字段，用于 fix_target
            ref_fields = _extract_referenced_fields(expr, set(project_data.keys()))
            fix_target = ", ".join(f"/{f}" for f in ref_fields) if ref_fields else rule_path

            try:
                # 在受限 namespace 中求值
                result = eval(expr, {"__builtins__": {}}, namespace)
                if not result:
                    all_issues.append(_make_issue(
                        "自定义校验失败",
                        rule_path,
                        f"表达式求值为 True: {expr}",
                        f"求值为 False: {expr}",
                        severity,
                        fix_target,
                    ))
            except Exception as e:
                all_issues.append(_make_issue(
                    "自定义校验失败",
                    rule_path,
                    f"表达式可正常求值: {expr}",
                    f"表达式求值异常: {e}",
                    severity,
                    fix_target,
                ))

    return all_issues


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="数据完整性检查器 C1 — 检查 project_info.json 的必填字段、"
                    "占位符残留及自定义校验规则。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例:\n"
            "  uv run python check_data.py --json project_info.json --output issues.json\n"
            "  uv run python check_data.py --json project_info.json "
            "--rules validation_rules.json --output issues.json\n"
            "  uv run python check_data.py --help"
        ),
    )
    parser.add_argument(
        "--json",
        required=True,
        dest="json_path",
        help="输入 project_info.json 路径 (必需)",
    )
    parser.add_argument(
        "--rules",
        required=False,
        default=None,
        dest="rules_path",
        help="可选 validation_rules.json 路径",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="输出检查结果 JSON 路径 (必需)",
    )
    args = parser.parse_args()

    try:
        issues = check_data(args.json_path, args.rules_path)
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

    print(f"\n[INFO] 数据完整性检查完成，共发现 {len(issues)} 个问题")
    if blocking:
        print(f"[INFO] blocking: {len(blocking)} 个")
    if warnings:
        print(f"[INFO] warning: {len(warnings)} 个")
    print(f"[INFO] 检查结果已保存至: {args.output}")


if __name__ == "__main__":
    main()
