from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "scripts" / "audit_skill.py"
CHECK = ROOT / "scripts" / "check_report.py"
DOCX = ROOT / "scripts" / "render_docx.py"
VALID_SKILL = """---
name: sample
description: 这是一个用于验证正常触发、边缘输入、非触发行为和报告证据完整性的测试 Skill 描述。
---
# Sample
Use only supplied inputs and report missing information honestly.
"""


class ScriptTests(unittest.TestCase):
    def run_cli(self, *args: object) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, *map(str, args)], text=True, capture_output=True, check=False,
        )

    def test_audit_valid_skill(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "sample"
            root.mkdir()
            (root / "SKILL.md").write_text(VALID_SKILL, encoding="utf-8")
            (root / "result.txt").write_text("portable fixture\n", encoding="utf-8")
            output = Path(temp) / "audit.json"
            result = self.run_cli(AUDIT, root, "--output", output)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            data = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(data["status"], "pass")
            self.assertEqual(data["summary"]["files"], 2)
            self.assertEqual(len(data["files"][0]["sha256"]), 64)

    def test_audit_rejects_bad_frontmatter_and_warns_about_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "bad"
            root.mkdir()
            machine_path = "/" + "Users/alice/project/SKILL.md"
            (root / "SKILL.md").write_text(
                "---\nname: Bad Name\nextra: no\n---\n" + machine_path,
                encoding="utf-8",
            )
            output = Path(temp) / "audit.json"
            result = self.run_cli(AUDIT, root, "--output", output)
            self.assertEqual(result.returncode, 1)
            data = json.loads(output.read_text(encoding="utf-8"))
            codes = {issue["code"] for issue in data["issues"]}
            self.assertIn("frontmatter-key", codes)
            self.assertIn("frontmatter-required", codes)
            self.assertIn("invalid-name", codes)
            self.assertIn("macos-user-path", codes)

    def report_from_template(self, name: str, directory: str) -> Path:
        text = (ROOT / "assets" / name).read_text(encoding="utf-8").replace("XXX", "未提供")
        path = Path(directory) / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_full_and_feedback_templates_pass_after_filling(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            for name, mode in (("full-report-template.md", "full"), ("feedback-report-template.md", "feedback")):
                with self.subTest(mode=mode):
                    report = self.report_from_template(name, temp)
                    result = self.run_cli(CHECK, report, "--mode", mode)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn("Report check: pass", result.stdout)

    def test_docx_render_preserves_headings_tables_and_lists(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "report.md"
            output = Path(temp) / "report.docx"
            source.write_text(
                "# 测试报告\n\n## 核心结论（机审）\n\n内容**加粗**。\n\n"
                "| 项目 | 结果 |\n| --- | --- |\n| 任务 | 通过 |\n\n- 第一项\n",
                encoding="utf-8",
            )
            result = self.run_cli(DOCX, source, "--output", output)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(output.is_file())
            with zipfile.ZipFile(output) as archive:
                self.assertIsNone(archive.testzip())
                document = archive.read("word/document.xml").decode("utf-8")
                styles = archive.read("word/styles.xml").decode("utf-8")
            self.assertIn("测试报告", document)
            self.assertIn("<w:tbl>", document)
            self.assertIn("• 第一项", document)
            self.assertIn("TableGrid", styles)

    def test_docx_render_rejects_empty_input(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "empty.md"
            source.write_text("", encoding="utf-8")
            result = self.run_cli(DOCX, source, "--output", Path(temp) / "empty.docx")
            self.assertEqual(result.returncode, 2)
            self.assertIn("report is empty", result.stderr)

    def test_human_label_requires_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            report = self.report_from_template("feedback-report-template.md", temp)
            text = report.read_text(encoding="utf-8").replace("核心结论（机审）", "核心结论（精修）")
            report.write_text(text, encoding="utf-8")
            rejected = self.run_cli(CHECK, report, "--mode", "feedback")
            self.assertEqual(rejected.returncode, 1)
            accepted = self.run_cli(CHECK, report, "--mode", "feedback", "--human-reviewed")
            self.assertEqual(accepted.returncode, 0, accepted.stdout + accepted.stderr)

    def test_missing_required_section_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            report = self.report_from_template("feedback-report-template.md", temp)
            text = report.read_text(encoding="utf-8")
            text = text.replace("### 2.3 本次测试覆盖了什么？（机审）", "### 2.3 覆盖范围")
            report.write_text(text, encoding="utf-8")
            result = self.run_cli(CHECK, report, "--mode", "feedback")
            self.assertEqual(result.returncode, 1)
            self.assertIn("2.3 覆盖范围", result.stdout)


if __name__ == "__main__":
    unittest.main()
