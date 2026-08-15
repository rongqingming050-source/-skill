# 数学建模写作助手

一个面向数学建模竞赛的文件驱动工作空间：把已经确认的建模草稿、数据、代码和验证证据，组织成可复现的计算结果、可追溯的论文图表和中文 LaTeX 论文工程。

本项目强调“证据先行、阶段可追溯、失败可定位”。它不会替用户重新读题、臆造模型或补写未经确认的结果。

## 核心功能

| 模块 | 主要功能 | 典型产物 |
| --- | --- | --- |
| **代码手** | 将已确认的模型转成可复现程序，导出可供独立复算的结果和验证证据 | CSV/JSON 结果、验证契约、结果清单 |
| **画图手** | 根据真实结果选择图表类型、统一样式并生成论文级图表 | PDF/PNG 图、图表规格、数据来源与哈希记录 |
| **论文手** | 将模型、公式、结果、图表和验证证据组织成中文数学建模论文 | `main_revised.tex` 或多文件 `ctexart` 工程 |
| **文件驱动流水线** | 串联标准化、独立数学复核、动态论文生成、真实编译和 PDF 页面检查 | 阶段状态、结构化问题单、`final_output/` |

## 工作方式

```text
已确认的建模草稿/成果包
          │
          ▼
   代码手：实现与验证
          │
          ▼
   画图手：图表与数据追溯
          │
          ▼
   论文手：论文组织与 LaTeX 排版
          │
          ▼
  可复现结果 / 正式图表 / 论文工程
```

模块之间通过 `protocols/` 中的 YAML 清单交接，不依赖聊天上下文。流水线每个阶段都会记录输入、输出、状态和错误；阶段失败时停止并生成问题单，由对应模块修复后显式续跑。

## 目录结构

```text
数学建模写作助手/
├── 代码手/                    # 代码实现、计算验证和结果导出
├── 画图手/                    # 图表规则、模板、样式和案例库
├── 论文手/                    # 论文写作知识、参考论文和 LaTeX 模板
├── protocols/                 # 模块之间的成果包与阶段状态协议
├── pipeline/                  # 最小文件驱动流水线、测试和示例输入
├── project.example.yaml       # 最小人工配置示例
└── README.md
```

流水线运行目录（例如 `pipeline/examples/minimal/demo_run/`）属于可再生成的中间产物，已加入忽略规则，不作为项目源码提交。

## 快速开始

### 环境准备

- Python 3.10 或更高版本；
- 安装最小流水线依赖：

```powershell
python -m pip install -r pipeline/requirements.txt
```

- 最终版式验收需要 `latexmk + XeLaTeX` 或 XeLaTeX；Tectonic 只作为后备编译器。找不到可用引擎时流水线会明确阻断，不再用静态检查代替真实编译。

### 运行最小示例

在项目根目录执行：

```powershell
python pipeline/run_pipeline.py run --input pipeline/examples/minimal/input_bundle.yaml --work-dir pipeline/examples/minimal/demo_run
```

运行成功后，正式多文件论文工程位于：

```text
pipeline/examples/minimal/demo_run/final_output/
```

其中主文件固定为 `main.tex`。PDF 只用于本地编译检查或预览，正式交付仍以 `.tex` 文件为准。

结果中的数学状态来自 `verification_spec.yaml` 对正式 CSV/JSON 的独立复算，不采信主程序在 `validation.json` 中自报的通过状态。章节顺序由输入中的结构化 `paper.section_plan` 控制；证据不充分的强结论会被阻断，不会为了生成完整论文而自动降调或补写。

### 修订已有单文件论文

当已有一份 `.tex` 主文件，只需要修改指定章节、公式、图表或排版时，使用单文件修订模式：

```powershell
python pipeline/run_pipeline.py check-revision --tex <main_revised.tex>
```

该命令只做静态规则检查，会核对文档类、章节编号、摘要排版、环境闭合、禁用命令、附录边界和图表浮动边界等规则；未另外执行真实编译时不能据此声称最终版式已经验收。完整规范见 [`论文手/knowledge/single_file_revision_standard.md`](论文手/knowledge/single_file_revision_standard.md)。

如需在不污染单文件交付目录的前提下执行临时真实编译和 PDF 客观检查，增加 `--compile`；检查结束后临时 PDF 和逐页图会被删除，状态仍保留 `visual_review_required` 供人工终审。

## 设计边界

本项目负责“把已确认成果写好、算清楚、画出来、交付成论文”，不负责以下工作：

- 独立读题并替用户确定建模目标；
- 自行选择或重构数学模型、算法和公式；
- 编造数据、参数、实验结果、图表结论或验证证据；
- 自动修改失败的代码、模型、图表或论文；
- 用 PDF 代替正式的 `.tex` 论文主文件。

发现输入缺失或事实冲突时，系统会停止在相应阶段，记录缺失字段或冲突问题，而不是用猜测补全。

## 进一步阅读

- `pipeline/README.md`：流水线分步运行、续跑和阶段产物说明；
- `代码手/SKILL.md`：代码实现与结果验证规范；
- `画图手/SKILL.md`：图表选择、生成和追溯规范；
- `论文手/SKILL.md`：论文组织、单文件修订和交付规范；
- `protocols/`：模块交接所需的输入、结果、图表和交付清单模板。

当前仓库尚未声明具体开源许可证；如需公开分发，请先补充许可证文件。
