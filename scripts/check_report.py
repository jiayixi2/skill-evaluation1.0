#!/usr/bin/env python3
"""Validate required sections and review labels in a Skill evaluation report."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

STATUS = r"(?:机审|人改|人审|精修)"
HUMAN_STATUS_RE = re.compile(r"（(?:人改|人审|精修)）")
PLACEHOLDER_RE = re.compile(r"XXX|\bTBD\b|待填写|<填写", re.I)

COMMON_PATTERNS = {
    "基本信息": r"^## 基本信息\s*$",
    "核心结论": rf"^## 核心结论（{STATUS}）\s*$",
    "第一部分": r"^# 第一部分｜调研与实测\s*$",
    "一、行业概况": rf"^## 一、行业概况（{STATUS}）\s*$",
    "1.1 用户需求": rf"^### 1\.1 用户到底需要什么？（{STATUS}）\s*$",
    "1.2 行业方案": rf"^### 1\.2 行业内有哪些好的解决方案？（{STATUS}）\s*$",
    "二、测试任务": rf"^## 二、测试任务（{STATUS}）\s*$",
    "2.1 任务选择": rf"^### 2\.1 为什么选择这个任务？（{STATUS}）\s*$",
    "2.2 实际任务": rf"^### 2\.2 实际测试任务是什么？（{STATUS}）\s*$",
    "2.3 覆盖范围": rf"^### 2\.3 本次测试覆盖了什么？（{STATUS}）\s*$",
    "三、对比实测": rf"^## 三、对比实测（{STATUS}）\s*$",
    "3.1 方法": rf"^### 3\.1 怎么测的？（{STATUS}）\s*$",
    "3.2 结果": rf"^### 3\.2 实际跑出来的结果怎么样？（{STATUS}）\s*$",
    "3.3 产物": rf"^### 3\.3 实际做出来的东西长什么样？（{STATUS}）\s*$",
    "第二部分": r"^# 第二部分｜分析与评价\s*$",
    "四、亮点拆解": rf"^## 四、亮点拆解（{STATUS}）\s*$",
    "五、不足拆解": rf"^## 五、不足拆解（{STATUS}）\s*$",
    "六、作者反馈": rf"^## 六、给作者的反馈与建议（{STATUS}）\s*$",
}
FULL_PATTERNS = {
    "第三部分": r"^# 第三部分｜生产与迭代\s*$",
    "七、产品月赛出题": rf"^## 七、产品月赛出题（{STATUS}）\s*$",
    "7.1 问题": rf"^### 7\.1 还有什么问题值得解决？（{STATUS}）\s*$",
    "7.2 赛题": rf"^### 7\.2 形成一道好的赛题（{STATUS}）\s*$",
    "八、生产与实测": rf"^## 八、见贤思齐：生产＋实测（{STATUS}）\s*$",
    "8.1 学习": rf"^### 8\.1 有哪些东西值得我们学习？（{STATUS}）\s*$",
    "8.2 生产": rf"^### 8\.2 实际做出了什么？（{STATUS}）\s*$",
    "8.3 实测": rf"^### 8\.3 做完之后，效果到底怎么样？（{STATUS}）\s*$",
    "九、用户反馈": rf"^## 九、真实用户反馈与迭代（{STATUS}）\s*$",
    "原始研究资产": rf"^## 附录｜原始研究资产（{STATUS}）\s*$",
}
FEEDBACK_PATTERNS = {
    "测试材料与成果附件": rf"^## 附件｜测试材料与实际成果（{STATUS}）\s*$",
}
BASIC_FIELDS = ["评测方向", "作品名称", "作品作者", "作品编号", "作品版本", "作品链接", "评测日期", "最近更新"]


def check(text: str, mode: str, human_reviewed: bool) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    patterns = dict(COMMON_PATTERNS)
    patterns.update(FULL_PATTERNS if mode == "full" else FEEDBACK_PATTERNS)
    for label, pattern in patterns.items():
        if not re.search(pattern, text, re.M):
            errors.append(f"Missing or incorrectly labelled section: {label}")

    for number, name in ((4, "亮点"), (5, "不足")):
        if not re.search(rf"^### {number}\.\d+\s+.+（{STATUS}）\s*$", text, re.M):
            errors.append(f"Add at least one labelled subsection under {number}、{name}拆解")

    fields = BASIC_FIELDS + (["报告版本"] if mode == "full" else [])
    for field in fields:
        if not re.search(rf"^\|\s*{re.escape(field)}\s*\|\s*[^|\s][^|]*\|\s*$", text, re.M):
            errors.append(f"Missing non-empty basic-information field: {field}")

    for match in PLACEHOLDER_RE.finditer(text):
        line = text.count("\n", 0, match.start()) + 1
        errors.append(f"Unresolved placeholder {match.group(0)!r} at line {line}; use 未提供/未执行/未统计 when applicable")

    if HUMAN_STATUS_RE.search(text) and not human_reviewed:
        errors.append("Human review labels require explicit confirmation with --human-reviewed")

    section_six = re.search(rf"^## 六、给作者的反馈与建议（{STATUS}）\s*$", text, re.M)
    if section_six and re.search(r"^### 6\.\d+", text[section_six.end():], re.M):
        errors.append("Section 六 should use three parts without numbered subsections")

    if mode == "full" and re.search(r"^## 附件｜测试材料与实际成果", text, re.M):
        warnings.append("Full report uses 附录｜原始研究资产; the feedback-only attachment was also found")
    if mode == "feedback" and re.search(r"^# 第三部分｜生产与迭代", text, re.M):
        warnings.append("Feedback report should normally omit internal production and iteration chapters")

    if section_six:
        remainder = text[section_six.end():]
        next_heading = re.search(r"^##?\s+", remainder, re.M)
        body = remainder[:next_heading.start()] if next_heading else remainder
        compact = re.sub(r"[\s#*`|_\-]", "", body)
        if not 300 <= len(compact) <= 500:
            warnings.append(f"Author feedback is {len(compact)} non-whitespace characters; template guideline is 300–500")

    if "未执行" in text or "未提供" in text or "未统计" in text:
        warnings.append("Report contains declared gaps; verify each is accurate and reflected in the conclusion scope")
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--mode", choices=("full", "feedback"), required=True)
    parser.add_argument(
        "--human-reviewed",
        action="store_true",
        help="Confirm that 人改/人审/精修 labels reflect actual human review",
    )
    args = parser.parse_args()
    path = args.report.expanduser().resolve()
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"ERROR: cannot read UTF-8 report: {exc}", file=sys.stderr)
        return 2

    errors, warnings = check(text, args.mode, args.human_reviewed)
    for item in errors:
        print(f"ERROR: {item}")
    for item in warnings:
        print(f"WARNING: {item}")
    print(f"Report check: {'fail' if errors else 'pass'} ({len(errors)} errors, {len(warnings)} warnings)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
