#!/usr/bin/env python3
"""End-to-end test for verify_report_pipeline.
Creates a minimal .docx + project_info.json, runs all 4 checkers + auto_fix.
"""
import json, os, sys
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, Inches, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

BASE = Path(__file__).parent
OUTPUTS = BASE / "outputs"
OUTPUTS.mkdir(exist_ok=True)

# ---- 1. Create test project_info.json ----
test_data = {
    "project_name": "Test Project",
    "design_unit": "Test Design Unit",
    "report_date": "2026-06",
    "project_location": "Test Location",
    "construction_content": "Test construction",
    "project_area": "12345",
    "survey_area": "15000",
    "survey_tool_height": "Laser < 15cm",
    "rtk_record_scope": "DBH > 20cm",
    "empty_field": None,       # <- should trigger C1
    "residual": "{{test}}",    # <- should trigger C1
    "total_tree_count": 100,
    "big_tree_count": 30,
    "other_tree_count": 70,
    "protected_count": 40,
    "relocated_count": 30,
    "felled_count": 30,
    "has_old_trees": True,
    "has_green_space": False,
    "has_continuous_forest": False,
    "tree_overview": "100 trees total: 40 Pinus, 30 Quercus, 30 others",
    "scheme_descriptions": "Protection scheme for the trees",
}

with open(OUTPUTS / "test_project_info.json", "w", encoding="utf-8") as f:
    json.dump(test_data, f, ensure_ascii=False, indent=2)

# ---- 2. Create test .docx with intentional issues ----
doc = Document()

# Set page margins
for section in doc.sections:
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.17)
    section.right_margin = Cm(3.17)

# Add a heading with wrong font (should trigger C3)
h1 = doc.add_heading("Test Heading 1", level=1)
h1_run = h1.runs[0]
h1_run.font.name = "Arial"  # Wrong font
h1_run.font.size = Pt(20)   # Wrong size (baseline says 14pt)

# Add a paragraph with placeholder residue (should trigger C1 + C2)
p1 = doc.add_paragraph("This paragraph has {{missing_field}} residue.")
p1_run = p1.runs[0]
p1_run.font.name = "Times New Roman"  # Wrong font
p1_run.font.size = Pt(8)              # Wrong size

# Add normal paragraph (should pass)
p2 = doc.add_paragraph("This is a normal paragraph with correct content.")
p2_run = p2.runs[0]
p2_run.font.name = "宋体"
p2_run.font.size = Pt(12)

# Add a conditional block that should have been processed
p3 = doc.add_paragraph("{{#if has_green_space}}")
p4 = doc.add_paragraph("This green space content should be hidden.")
p5 = doc.add_paragraph("{{/if}}")

# Add a table without bold header (should trigger C3)
table = doc.add_table(rows=3, cols=2)
table.style = "Table Grid"
# Header row - not bold (should be bold)
hdr_cell0 = table.rows[0].cells[0]
hdr_cell0.text = "Column A"
hdr_cell1 = table.rows[0].cells[1]
hdr_cell1.text = "Column B"
# Data rows
table.rows[1].cells[0].text = "Data 1"
table.rows[1].cells[1].text = "Data 2"
table.rows[2].cells[0].text = "Data 3"
table.rows[2].cells[1].text = "Data 4"

test_docx = OUTPUTS / "test_report.docx"
doc.save(str(test_docx))

print("=" * 60)
print("E2E TEST: verify_report_pipeline")
print("=" * 60)
print(f"\nCreated test inputs:")
print(f"  project_info.json: {OUTPUTS / 'test_project_info.json'}")
print(f"  test report .docx:  {test_docx}")

# ---- Helper to run and print results ----
def run_checker(name, cmd):
    """Run a checker and return (success, issues_list)."""
    import subprocess
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(BASE))
    print(f"\n{'='*40}")
    print(f"  {name}")
    print(f"{'='*40}")
    print(f"STDOUT:\n{result.stdout[-500:] if len(result.stdout) > 500 else result.stdout}")
    if result.stderr:
        print(f"STDERR:\n{result.stderr[-300:] if len(result.stderr) > 300 else result.stderr}")
    print(f"EXIT CODE: {result.returncode}")

    issues = []
    output_file = None
    for arg_idx, arg in enumerate(cmd):
        if arg == "--output" and arg_idx + 1 < len(cmd):
            output_file = cmd[arg_idx + 1]
            break
    if output_file and os.path.exists(output_file) and os.path.isfile(output_file) and not output_file.endswith(".docx"):
        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()
            if content.strip():
                try:
                    issues = json.loads(content)
                except json.JSONDecodeError:
                    issues = content[:500]
    return result.returncode == 0, issues

# ---- 3. Run all checkers ----
print("\n\n### PHASE 1: Run All Checkers ###")

py = sys.executable

# C1: Data Integrity
ok1, c1_issues = run_checker("C1: Data Integrity", [
    py, str(BASE / "checkers/data_integrity/check_data.py"),
    "--json", str(OUTPUTS / "test_project_info.json"),
    "--rules", str(BASE / "fix_engine/validation_rules.json"),
    "--output", str(OUTPUTS / "c1_data_issues.json"),
])

# C2: Content Quality
ok2, c2_issues = run_checker("C2: Content Quality", [
    py, str(BASE / "checkers/content_quality/check_content.py"),
    "--docx", str(test_docx),
    "--json", str(OUTPUTS / "test_project_info.json"),
    "--output", str(OUTPUTS / "c2_content_issues.json"),
])

# C3: Format Compliance (needs baseline)
ok3, c3_issues = run_checker("C3: Format Compliance", [
    py, str(BASE / "checkers/format_compliance/check_format.py"),
    "--docx", str(test_docx),
    "--baseline", str(OUTPUTS / "format_baseline.json"),
    "--output", str(OUTPUTS / "c3_format_issues.json"),
])

# C4: Visual Review (render pages)
ok4, _ = run_checker("C4: Visual Review (render)", [
    py, str(BASE / "checkers/visual_review/render_pages.py"),
    "--docx", str(test_docx),
    "--output", str(OUTPUTS / "pages/"),
])

# ---- Summary ----
print("\n\n### SUMMARY ###")
all_issues = []
for label, issues in [("C1", c1_issues), ("C2", c2_issues), ("C3", c3_issues)]:
    if isinstance(issues, list):
        print(f"\n{label}: {len(issues)} issue(s)")
        for iss in issues:
            if isinstance(iss, dict):
                print(f"  [{iss.get('severity', '?')}] {iss.get('type', '?')}: {iss.get('location', '?')}")
                all_issues.append(iss)
            else:
                print(f"  {str(iss)[:100]}")

print(f"\nTotal issues found: {len(all_issues)}")

# ---- 4. Run auto_fix ----
if all_issues:
    print("\n\n### PHASE 2: Auto-Fix ###")
    # Write combined issues
    combined = OUTPUTS / "c3_format_issues.json"
    # Already exists from C3, but for C1+C2 also
    # auto_fix can accept them individually; let's test with C3 first
    run_checker("Auto-Fix (C3 format issues)", [
        py, str(BASE / "fix_engine/auto_fix.py"),
        "--issues", str(OUTPUTS / "c3_format_issues.json"),
        "--rules", str(BASE / "fix_engine/fix_rules.json"),
        "--baseline", str(OUTPUTS / "format_baseline.json"),
        "--docx", str(test_docx),
        "--json", str(OUTPUTS / "test_project_info.json"),
        "--output", str(OUTPUTS / "test_report_fixed.docx"),
    ])

print("\n\n" + "=" * 60)
print("E2E TEST COMPLETE")
print(f"All outputs in: {OUTPUTS}")
print("=" * 60)


def test_e2e():
    """Dummy test to satisfy pytest collection when run via pytest."""
    pass

