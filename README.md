# Template Report Builder

以防你也需要做一些套模板的 2B 文档。

## 它做什么

一个**元技能**——不帮你写报告，而是帮你**把报告的制作过程本身变成一个可重复运行的系统**。

给它几份已有的报告成品和编制指引，它会：
1. 分析报告结构，识别固定内容和动态变量
2. 生成一份 Word 模板（套话已预填，变量留 `{{占位符}}`）
3. 设计数据填充管线，生成可复用的技能包

下次做同类报告时，用户只需提供原始数据，Agent 按技能包自动跑完全流程。

## 技能结构

```
.agents/skills/template-report-builder/
├── SKILL.md                    ← 导航层（路由 + 决策树）
├── SKILL-PartA.md              ← 模板构建器
├── SKILL-PartB.md              ← 数据填充管线构建器
├── README.md                   ← 技能使用说明
└── verify_report_pipeline/     ← 端到端报告验证
    ├── SKILL.md
    ├── checkers/               ← 四道检查器（数据/内容/格式/视觉）
    ├── fix_engine/             ← 自动修复引擎
    ├── test_e2e.py
    └── outputs/
```

## 环境要求

- Python 3.10+
- 关键依赖：`python-docx`、`pandas`、`openpyxl`
- PDF 处理：`pdfplumber` 或 `PyMuPDF`，OCR 用 `PaddleOCR`

## 安装与运行指南

本项目推荐使用 **uv** 进行依赖管理，但也完全兼容传统的 **pip** 环境。

### 方式一：使用 uv（推荐）

`uv` 是一个极速的 Python 包管理工具，可以自动管理 Python 版本和虚拟环境。

1. **安装 uv**（如已安装可跳过）：
   - Windows (PowerShell):
     ```powershell
     powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
     ```
   - macOS / Linux:
     ```bash
     curl -LsSf https://astral.sh/uv/install.sh | sh
     ```

2. **运行项目**：
   - 自动使用 `uv` 运行脚本或测试（会自动管理环境和依赖）：
     ```bash
     uv run pytest .agents/skills/template-report-builder/verify_report_pipeline/test_e2e.py -v
     ```
   - 或者手动创建虚拟环境并安装依赖：
     ```bash
     uv venv
     # Windows 激活
     .venv\Scripts\activate
     # macOS/Linux 激活
     source .venv/bin/activate
     # 安装依赖
     uv pip install -r requirements.txt
     ```

### 方式二：使用 pip（传统方式）

如果你不想安装 `uv`，可以使用 Python 自带的 `pip`：

1. **创建并激活虚拟环境**：
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

2. **安装依赖**：
   ```bash
   pip install -r requirements.txt
   ```

3. **运行测试**：
   ```bash
   pytest .agents/skills/template-report-builder/verify_report_pipeline/test_e2e.py -v
   ```


## 目录结构

```
Template report builder/
├── .agents/skills/template-report-builder/   ← 技能文件
├── docs/                                      ← 设计文档与发布文章
├── 资料/                                       ← 参考物料（编制指引、报告成品）
└── memory/                                    ← 开发经验记录
```
