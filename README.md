# 数学建模写作助手

本项目包含三个现有执行模块和一个最小文件驱动流水线，用于接收已经确认的数学建模草稿，继续完成代码实现、隔离执行、结果审查、正式论文图表和中文 LaTeX 论文工程。项目不负责独立完成读题、模型选择或公式建立。

## 系统边界

- 用户与外部 AI 负责：读题、任务拆解、模型选择、假设确认和公式建立。
- 代码手负责：把已确认模型实现为可复现代码；多文件流水线导出 CSV/JSON，单文件修订只向主文件内嵌完整 Python。
- 画图手负责：基于可追溯数据制作正式论文图表；多文件流水线生成图文件，单文件修订生成内嵌 TikZ/pgfplots。
- 论文手负责：把已确认的模型、结果、图表和验证证据组织为论文，并可使用 XeLaTeX 模板排版。
- 最小流水线只做确定性标准化、阶段调用、校验和错误路由，不新增建模手，也不替用户裁决互相冲突的建模事实。
- 小问建模稿预处理器是主控前的压缩整理层，只拆解、去重、归档和合并 GPT 网页版小问独立稿；它不重新设计模型，也不直接生成最终论文。
- 流水线不会自动修改失败的代码、模型、图表或论文；问题必须由对应模块或用户处理后显式续跑。

## 目录结构

```text
数学建模写作助手/
├── 代码手/                    # 计算、验证和结构化结果导出
├── 画图手/                    # 正式图表规格、模板和案例库
├── 论文手/                    # 论文写作知识、证据卡和 LaTeX 模板
├── protocols/                 # 三模块之间的最小成果包协议
├── pipeline/                  # 最小流水线、测试和端到端示例
├── preprocessor_output/       # 小问稿预处理输出；按任务运行后生成
├── project.example.yaml       # 可复制的最小人工配置示例
└── README.md
```

## 推荐使用方式

### 现有论文单文件修订

当用户提供现有 `.tex` 主文件并要求定向修改时，默认采用“单文件修订”配置：

- 最终正式论文文件固定为 `.tex`：单文件交付必须是 `main_revised.tex`；
- 论文手读取 `论文手/knowledge/single_file_revision_standard.md`；
- 只修改并交付 `main_revised.tex`；
- 使用 `ctexart` 和 XeLaTeX，不使用 `\input`、`\include`、外部图片、独立 `.bib` 或外部代码文件；
- 正式图由画图手以 TikZ/pgfplots 内嵌，附录只含完整 Python `listings` 代码；
- 不生成 PDF、PNG、CSV、JSON、独立 Python、预览图或修改报告；必要核对只在终端或内存中完成；
- 不改动用户未授权的模型、公式、结果、编号和附录。

可用以下命令对单文件交付执行静态规范检查：

```powershell
python pipeline/run_pipeline.py check-revision --tex <main_revised.tex>
```

### 文件驱动多阶段流水线

运行最小端到端示例：

```powershell
python pipeline/run_pipeline.py run `
  --input pipeline/examples/minimal/input_bundle.yaml `
  --work-dir pipeline/examples/minimal/demo_run
```

完整输入约定、分步运行、显式续跑和阶段目录见 `pipeline/README.md`。

三个模块仍可手动使用：

1. 用户或外部 AI 完成建模草稿；若是多份超长小问独立稿，先运行 `preprocess-question` 和 `merge-preprocessed` 生成主控前置中间包。
2. 按 `protocols/input_artifact_package.yaml` 或预处理后的主控默认读取集合整理输入。
3. 使用 `代码手/SKILL.md` 实现和验证计算，填写 `protocols/code_result_manifest.yaml`。
4. 使用 `画图手/SKILL.md` 读取代码结果和真实数据，填写图表规格并生成正式图表，再填写 `protocols/figure_manifest.yaml`。
5. 使用 `论文手/SKILL.md` 汇总成果，按 `protocols/paper_delivery_manifest.yaml` 交付论文文件。
6. 需要 LaTeX 时，从 `论文手/templates/latex/main.tex` 开始；所有示例路径均为相对路径。

`protocols/` 同时可作人工交接模板和流水线清单字段参考。流水线的可运行输入以 `pipeline/examples/minimal/input_bundle.yaml` 为准；关键事实始终通过 YAML/JSON/CSV 和文件路径传递，不依赖聊天上下文。

## 输出边界

- 代码手可以生成临时调试图，但调试图不能作为正式论文图。
- 单文件修订模式的正式图必须由画图手以 TikZ/pgfplots 内嵌，并保持数据来源可追溯。
- 多阶段流水线的正式图由画图手输出 PDF/PNG 并登记图表清单；流水线交付可上传 Overleaf 的 `ctexart` + XeLaTeX 工程且不包含 PDF。
- 无论是否执行 XeLaTeX 编译，最终交付的论文主文件都必须是 `.tex`；PDF 仅作为本地编译检查或预览结果，不得替代 `.tex` 交付物。
- 单文件修订任务不落盘生成辅助产物；多阶段流水线的内部计算和验证产物按其任务目录规则保存。
