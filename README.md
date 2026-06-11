# Template Report Builder

[English](#english) | [中文](#中文)

---

<a name="english"></a>
## English

In case you also need to build template-based 2B (To Business) documents.

### What It Does

A **meta-skill**—it doesn't write reports for you; instead, it **transforms the report-building process itself into a reusable, automated system**.

Give it a few finished reports and compilation guidelines, and it will:
1. Analyze the report structure, identifying fixed content and dynamic variables.
2. Generate a Word template (with boilerplate text pre-filled and variables left as `{{placeholders}}`).
3. Design the data-filling pipeline and generate a reusable skill package.

The next time a similar report is needed, the user only needs to provide raw data, and the Agent will automatically complete the entire workflow according to the skill package.

### Skill Structure

```
.agents/skills/template-report-builder/
├── SKILL.md                    ← Navigation layer (Routing & Decision tree)
├── SKILL-PartA.md              ← Template Builder
├── SKILL-PartB.md              ← Data-Filling Pipeline Builder
├── README.md                   ← Skill usage instructions
└── verify_report_pipeline/     ← End-to-end report validation
    ├── SKILL.md
    ├── checkers/               ← Four checkers (Data/Content/Format/Visual)
    ├── fix_engine/             ← Auto-fix engine
    ├── test_e2e.py
    └── outputs/
```

### Requirements

- Python 3.10+
- Key dependencies: `python-docx`, `pandas`, `openpyxl`
- PDF processing: `pdfplumber` or `PyMuPDF`, OCR: `PaddleOCR`

### Installation and Run Guide

#### 1. Install as an Agent Skill (for Claude Code, Cursor, etc.)

This project follows open-source agent skill standards. You can download and install this meta-skill directly to your project or global directory using the `npx skills` tool:

* **Local Project Installation** (recommended, run at project root):
  ```bash
  npx skills add Zazia/template-report-builder
  ```
* **Global System Installation** (can be invoked by AI assistants across projects under any directory):
  ```bash
  npx skills add Zazia/template-report-builder -g
  ```

After installation, the CLI tool will automatically clone and copy the skill to the `.agents/skills/template-report-builder` path in your project or global directory. The AI assistant will automatically discover and use this meta-skill when loading the workspace.

---

#### 2. Environment Setup and Python Dependencies

Since this skill runs local Python scripts for Word document manipulation, data cleaning, and verification, you need to install the corresponding Python environment.

This project recommends using **uv** for dependency management, but it is also fully compatible with traditional **pip** environments.

##### Method 1: Using uv (Recommended)

`uv` is an extremely fast Python package installer and resolver that automatically manages Python versions and virtual environments.

1. **Install uv** (skip if already installed):
   - Windows (PowerShell):
     ```powershell
     powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
     ```
   - macOS / Linux:
     ```bash
     curl -LsSf https://astral.sh/uv/install.sh | sh
     ```

2. **Run the project**:
   - Automatically run scripts or tests using `uv` (environments and dependencies are managed automatically):
     ```bash
     uv run pytest .agents/skills/template-report-builder/verify_report_pipeline/test_e2e.py -v
     ```
   - Or manually create a virtual environment and install dependencies:
     ```bash
     uv venv
     # Activate on Windows
     .venv\Scripts\activate
     # Activate on macOS/Linux
     source .venv/bin/activate
     # Install dependencies
     uv pip install -r requirements.txt
     ```

##### Method 2: Using pip (Traditional Method)

If you do not wish to install `uv`, you can use Python's built-in `pip`:

1. **Create and activate a virtual environment**:
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # macOS/Linux
   source .venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run tests**:
   ```bash
   pytest .agents/skills/template-report-builder/verify_report_pipeline/test_e2e.py -v
   ```

### Directory Structure

```
Template report builder/
├── .agents/skills/template-report-builder/   ← Skill files
├── docs/                                      ← Design docs & release articles
├── 资料/                                       ← Reference materials (guidelines, sample reports)
└── memory/                                    ← Development logs & memory
```

---

<a name="中文"></a>
## 中文

以防你也需要做一些套模板的 2B 文档。

### 它做什么

一个**元技能**——不帮你写报告，而是帮你**把报告的制作过程本身变成一个可重复运行的系统**。

给它几份已有的报告成品和编制指引，它会：
1. 分析报告结构，识别固定内容和动态变量
2. 生成一份 Word 模板（套话已预填，变量留 `{{占位符}}`）
3. 设计数据填充管线，生成可复用的技能包

下次做同类报告时，用户只需提供原始数据，Agent 按技能包自动跑完全流程。

### 技能结构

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

### 环境要求

- Python 3.10+
- 关键依赖：`python-docx`、`pandas`、`openpyxl`
- PDF 处理：`pdfplumber` 或 `PyMuPDF`，OCR 用 `PaddleOCR`

### 安装与运行指南

#### 1. 作为 Agent 技能安装 (针对 Claude Code / Cursor 等)

本项目符合开源代理技能标准，你可以直接通过 `npx skills` 工具将该元技能下载并安装到你自己的项目或全局目录中：

* **本地项目安装**（推荐，在当前项目根目录下执行）：
  ```bash
  npx skills add Zazia/template-report-builder
  ```
* **系统全局安装**（在任何目录下都可以被 AI 助手跨项目调用）：
  ```bash
  npx skills add Zazia/template-report-builder -g
  ```

安装完成后，命令行工具会自动将该技能克隆并复制到项目或全局的 `.agents/skills/template-report-builder` 路径下，AI 助手在加载工作区时即可自动发现和运用该元技能。

---

#### 2. 运行环境与 Python 依赖安装

因为本技能在运行过程中需要运行本地 Python 脚本来进行 Word 文档修改、数据清洗与校验等操作，因此你需要安装相应的 Python 运行环境。

本项目推荐使用 **uv** 进行依赖管理，但也完全兼容传统的 **pip** 环境。

##### 方式一：使用 uv（推荐）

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

##### 方式二：使用 pip（传统方式）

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


### 目录结构

```
Template report builder/
├── .agents/skills/template-report-builder/   ← 技能文件
├── docs/                                      ← 设计文档与发布文章
├── 资料/                                       ← 参考物料（编制指引、报告成品）
└── memory/                                    ← 开发经验记录
```
