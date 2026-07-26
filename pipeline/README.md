# 最小可运行流水线

该目录把现有代码手、画图手和论文手串成文件驱动的最小闭环。主控只整理用户已确认的建模草稿，不读题建模、不替换算法、不补造公式。它也不会自动修复代码或论文；阶段失败后会写日志和结构化问题单并停止，修复须由对应模块或用户完成，再显式续跑。

## 快速运行

若输入是 GPT 网页版生成的多份超长“小问独立论文稿”，先逐问预处理，再合并给主控读取：

```powershell
# 每次只处理一个小问；已成功文件不会重写
python pipeline/run_pipeline.py preprocess-question `
  --source <第一问_最终建模与推荐图表画图建议.md> `
  --question-id q1 `
  --output-root preprocessor_output

# 单文件失败时只重试该文件
python pipeline/run_pipeline.py preprocess-question `
  --source <第一问_最终建模与推荐图表画图建议.md> `
  --question-id q1 `
  --output-root preprocessor_output `
  --retry-file model_core.yaml

# 跨小问合并；只读取 preprocessor_output/questions/q*/ 下的预处理结果
python pipeline/run_pipeline.py merge-preprocessed --output-root preprocessor_output
```

主控默认只读取 `preprocessor_output/merged/` 下全部文件，以及各小问的 `model_core.yaml`、`algorithm.yaml`、`result_requirements.yaml`。`derivation_archive.md`、`figure_table_plan.yaml`、`source_trace.yaml` 等详细文件只在代码、绘图或论文阶段确有需要时按需读取。

在项目根目录执行：

```powershell
python pipeline/run_pipeline.py run `
  --input pipeline/examples/minimal/input_bundle.yaml `
  --work-dir pipeline/examples/minimal/demo_run
```

成功后，将 `pipeline/examples/minimal/demo_run/final_output/` 整个目录上传 Overleaf，并选择 XeLaTeX。最终论文主文件固定为 `main.tex`（扩展名必须是 `.tex`）；PDF 只用于本地编译检查或预览，不作为正式交付物。

常用分步命令：

```powershell
# 只做增量标准化；已通过文件不会重写
python pipeline/run_pipeline.py normalize --input <input_bundle.yaml> --work-dir <task_dir>

# 仅重试一个失败的标准化文件
python pipeline/run_pipeline.py normalize --input <input_bundle.yaml> --work-dir <task_dir> --retry-file model_spec.yaml

# 运行输入检查门
python pipeline/run_pipeline.py check-input --work-dir <task_dir>

# 对应模块修复后，从被路由节点续跑
python pipeline/run_pipeline.py resume --work-dir <task_dir> --from-stage execution
```

## 现有论文的单文件修订

用户已经提供 `.tex` 主文件，并要求只修改指定章节、图表或排版时，采用单文件修订模式，不启动多文件流水线。该模式默认：

- 主文件命名为 `main_revised.tex`；
- 正式论文交付物固定为 `.tex` 文件；
- 使用 `ctexart` 并兼容 XeLaTeX；
- 图形使用 TikZ 或 pgfplots 内嵌；
- 参考文献使用 `thebibliography`；
- 附录只放内嵌 `listings` 的完整 Python 程序；
- 不生成 PDF、外部图片、数据文件或独立代码文件。

可运行只读静态检查：

```powershell
python pipeline/run_pipeline.py check-revision --tex <main_revised.tex>
```

该命令只向终端输出错误和警告，不修改论文，也不生成检查报告。检查内容包括单文件依赖、章节编号、摘要排版、附录边界、禁用命令、环境与花括号配对，以及可能造成大面积空白的强制分页写法。完整规则见 `论文手/knowledge/single_file_revision_standard.md`。

## 输入约定

可运行输入的完整示例位于 `examples/minimal/input_bundle.yaml`。原题、附件和 GPT 草稿保留为独立文件，YAML 只记录已确认的逐问映射、假设、符号、LaTeX 公式、参数、约束、算法入口、结果、图表和论文要求及其 `source_refs`。缺少目标、公式、约束、算法、单位、数据文件、逐问输出或来源时，输入门停止。

代码手的可执行实现由 `algorithms[].executable.source_dir` 指向。主控只复制这份已确认实现，不生成或改写求解代码。商业依赖默认拒绝；若确实使用，必须同时登记并提供可运行的开源替代方案。

## 阶段产物

每个阶段都在 `<task_dir>/stage_status/<stage>.yaml` 记录输入、输出、状态和错误。主要目录如下：

```text
<task_dir>/
├── preprocessor_output/       # 主控前置小问稿压缩包；按任务需要生成
├── normalized_package/       # 核心文件先生成并逐个验证，随后才生成派生文件
├── inputs/                   # 复制给代码阶段的附件
├── code_stage/               # src/tests/results/diagnostics 及环境、代码、审查清单
├── .runtime/                 # 每任务虚拟环境、执行状态和尝试次数
├── figure_stage/             # 正式 PDF/PNG、绘图脚本和 figure_manifest.yaml
├── paper_stage/overleaf/     # 检查前的多文件 ctexart 工程
├── issues/                   # 每次回退的结构化 YAML 问题单
├── stage_status/             # 全阶段状态
└── final_output/             # 可上传 Overleaf 的正式工程；论文主文件固定为 .tex，不含编译 PDF
```

代码失败时虚拟环境会保留并供同一任务下一次执行复用；整个流水线成功后默认删除虚拟环境，但保留安装日志、标准输出、错误输出、退出码和执行状态。若希望保留，给 `run` 或 `resume` 加 `--keep-venv`。

## 多文件流水线的当前能力边界

- 标准化是确定性字段映射，不接入 LLM，也不重新建模。
- 小问稿预处理器也是确定性结构抽取：保留源文模型、参数、公式、约束和结果文本；缺失或冲突只记录到 `missing_items` 或 `conflict_report.yaml`，不自行补全。
- 逐问预处理输出 `question_core.yaml`、`model_core.yaml`、`assumptions.yaml`、`symbols.yaml`、`algorithm.yaml`、`result_requirements.yaml`、`figure_table_plan.yaml`、`derivation_archive.md`、`source_trace.yaml`。
- 跨问合并输出 `shared_background.yaml`、`shared_assumptions.yaml`、`unified_symbols.yaml`、`question_dependencies.yaml`、`figure_table_registry.yaml`、`conflict_report.yaml`、`paper_merge_plan.yaml`、`preprocessing_report.md`。
- 正式绘图读取审核通过的 CSV 或 JSON；当前内置可运行图型为折线图，复用 `画图手/templates/matplotlib/line_chart.py`。其他图型由画图手补充适配后再续跑。
- 多文件流水线的论文工程使用 `ctexart`、XeLaTeX、多章节、三线表、交叉引用、BibTeX 和 `listings` 代码附录；摘要在其他章节和结果落盘后最后生成。正式论文主文件固定为 `main.tex`，最终交付格式固定为 `.tex`；编译生成的 PDF 不替代主文件。此模式与现有论文的单文件修订模式不得混用。
- 本机缺少 XeLaTeX 时仍执行全部静态检查，并把编译状态写成 `skipped_missing_xelatex`；不会宣称编译通过。

## 绘图路由更新

正式绘图现在通过 `画图手/templates/matplotlib/dispatcher.py` 按 `chart_type` 路由到折线、分组柱状、热力、敏感性、误差、空间和三维模板。统一样式由 `_style.py` 提供：低饱和蓝为主色、少量橙色强调、冷灰背景数据、无图内标题、PDF 优先导出。每张图的模板版本、参数、生成时间、数据字段和 SHA-256 均写入 `figure_stage/figure_manifest.yaml`；未接入的流程图或网络图会生成结构化 issue，不会静默使用错误模板。
