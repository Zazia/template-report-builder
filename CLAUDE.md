# Template Report Builder — 元技能项目

将"套模板的 2B 文档"制作过程转化为可重复运行的自动化系统。

## 项目定位

`template-report-builder` 是一个**元技能**（Meta-Skill）。它不直接写报告，而是分析报告结构、生成模板、设计数据填充管线、产出可复用的技能包。

适用场景：城市规划专章、工程报告、合规文档等任何结构高度固定、需要反复制作的报告类型。

## 技术栈

- **环境与依赖管理**：`uv` (Python 3.10+)，禁止 pip/conda/poetry
- **文档处理**：`python-docx`, `pandas`, `openpyxl`
- **PDF 与 OCR**：`pdfplumber`, `PyMuPDF (fitz)`, `PaddleOCR`
- **模板引擎**：基于 python-docx 的双大括号 `{{variable}}` 占位符渲染系统

## 目录结构

```
.agents/skills/template-report-builder/   ← 技能主体
│   ├── SKILL.md                           ← 导航层（路由 + 决策树）
│   ├── SKILL-PartA.md                     ← 模板构建器
│   ├── SKILL-PartB.md                     ← 数据填充管线构建器
│   └── verify_report_pipeline/            ← 端到端报告验证
docs/                                      ← 设计文档、调试记录、发布文章
资料/                                       ← 参考物料（编制指引 PDF、报告成品、页级截图）
memory/                                    ← 开发踩坑经验（跨会话复用）
```

### 技能运行时产出目录

运行技能后会在当前项目下生成以下目录（不在本仓库内，属于用户项目），统一放置在**以研究的报告类型命名**的父目录下（例如 `城市树木保护专章/`）：

- `{报告类型}/分析/` — material_checklist.md, preliminary_inference.md, report_anatomy.md
- `{报告类型}/模板/` — 报告模板.docx, placeholder_registry.json, boilerplate_inventory.json
- `{报告类型}/管线/` — pipeline_design.md
- `{报告类型}/技能包/` — 生成的业务技能包和 workflows
- `{报告类型}/验证/` — 验证报告和 runtime outputs

## 开发约定

- 技能文件使用 Markdown + YAML frontmatter（name + description）
- Python 脚本置于技能子目录的 `scripts/` 或对应的 checker 目录下
- 验证/测试产出置于 `outputs/` 下，不提交大型二进制产物
- 遵循"文档驱动开发"：先改文档（SKILL.md），再改代码
- Part A ↔ Part B 通过三份接口契约衔接，字段格式不可随意变更

## 常用命令

- 依赖安装：`uv pip install python-docx pandas openpyxl pdfplumber PyMuPDF`
- 运行脚本：`uv run <script_name>.py`
- 运行端到端测试：`uv run pytest .agents/skills/template-report-builder/verify_report_pipeline/test_e2e.py -v`
