# 最小可运行流水线

该目录把现有代码手、画图手和论文手串成文件驱动的最小闭环。主控只整理用户已确认的建模草稿，不读题建模、不替换算法、不补造公式。它也不会自动修复代码或论文；阶段失败后会写日志和结构化问题单并停止，修复须由对应模块或用户完成，再显式续跑。

## 快速运行

在项目根目录执行：

```powershell
python pipeline/run_pipeline.py run `
  --input pipeline/examples/minimal/input_bundle.yaml `
  --work-dir pipeline/examples/minimal/demo_run
```

数学复核、XeLaTeX 正式编译和 PDF 客观页面检查均通过后，将 `pipeline/examples/minimal/demo_run/final_output/` 整个目录上传 Overleaf。最终论文主文件固定为 `main.tex`（扩展名必须是 `.tex`）；临时 PDF 只用于本地验收，不复制到正式交付目录。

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
- 不在论文目录中保留 PDF、外部图片、数据文件或独立代码文件。

可运行只读静态检查：

```powershell
python pipeline/run_pipeline.py check-revision --tex <main_revised.tex>
```

该命令只向终端输出错误和警告，不修改论文，也不生成检查报告。检查内容包括单文件依赖、章节编号、摘要排版、附录边界、禁用命令、环境与花括号配对，以及可能造成大面积空白的强制分页写法。完整规则见 `论文手/knowledge/single_file_revision_standard.md`。

需要同时执行真实编译和 PDF 客观页面检查时使用：

```powershell
python pipeline/run_pipeline.py check-revision --tex <main_revised.tex> --compile
```

该模式在系统临时目录复制并编译主文件，检查结束后删除 PDF、日志和逐页预览，不改变原论文目录。即使 XeLaTeX 与客观页面检查通过，仍标记 `visual_review_required`，因为临时自动检查不能替代人工最终浏览。

## 输入约定

可运行输入的完整示例位于 `examples/minimal/input_bundle.yaml`。原题、附件和 GPT 草稿保留为独立文件，YAML 只记录已确认的逐问映射、假设、符号、LaTeX 公式、参数、约束、算法入口、结果、图表和论文要求及其 `source_refs`。缺少目标、公式、约束、算法、单位、数据文件、逐问输出或来源时，输入门停止。

`paper.references` 只允许正文实际引用的外部学术文献、标准或技术资料。每条文献必须提供 `source_kind`，取值只能是 `external_academic`、`standard` 或 `technical`；没有合格外部文献时使用空列表。竞赛题目、题目附件、内部成果、代码输出和本文结果会在标准化、论文生成及 LaTeX 检查阶段被拒绝。

代码手的可执行实现由 `algorithms[].executable.source_dir` 指向。主控只复制这份已确认实现，不生成或改写求解代码。商业依赖默认拒绝；若确实使用，必须同时登记并提供可运行的开源替代方案。

`verification.checks` 用机器可执行的 `row_relation` 或 `aggregate_relation` 从正式 CSV/JSON 重新计算公式、目标和约束；只核对证据文件存在性的 `evidence_presence` 最多得到 `partially_verified`。模型的 `model_tags` 只描述模型，只有显式填写的 `evidence_profiles` 才会加载对应证据要求。核心验证缺失时可以生成带边界说明的草稿，但不得标记为 `ready_for_overleaf`。

`paper.section_plan` 兼容旧的章节名称字符串，也支持带 `section_id`、`kind`、`title`、`enabled`、`question_ids`、`model_ids`、`depends_on` 和 `reuse` 的结构化章节。`reuse` 可以引用前文已经呈现的章节 ID、模型 ID 或算法 ID；未声明复用却重复完整介绍同一模型/算法时，输入门会阻断。启用的第一节必须是摘要，最后一节必须是附录；每一问、每个模型和每个算法都必须有且只有一个实际承载位置。章节顺序、标题和内容范围直接控制生成的 `main.tex`，未启用的固定章节文件不会再生成。

`paper.claims` 用于登记需要进入正文的明确结论，并通过 `result_ids`、`figure_ids` 和 `evidence_check_ids` 建立证据链。全局最优、高可靠性和显著优越性分别需要 `optimality_certificate`、`reliability_validation` 和 `statistical_significance` 类型的已验证证据；整体验证通过但缺少对应证据类型时，强声明仍会被阻断。

## 阶段产物

每个阶段都在 `<task_dir>/stage_status/<stage>.yaml` 记录输入、输出、状态和错误。主要目录如下：

```text
<task_dir>/
├── normalized_package/       # 核心文件先生成并逐个验证，随后才生成派生文件
├── inputs/                   # 复制给代码阶段的附件
├── code_stage/               # src/tests/results/diagnostics 及环境、代码、审查清单
├── .runtime/                 # 每任务虚拟环境、执行状态和尝试次数
├── figure_stage/             # 正式 PDF/PNG、绘图脚本和 figure_manifest.yaml
├── paper_stage/overleaf/     # 检查前的多文件 ctexart 工程
├── paper_stage/pdf_preview/  # 临时编译 PDF 与逐页 PNG；仅用于验收
├── issues/                   # 每次回退的结构化 YAML 问题单
├── stage_status/             # 全阶段状态
└── final_output/             # 可上传 Overleaf 的正式工程；论文主文件固定为 .tex，不含编译 PDF
```

代码失败时虚拟环境会保留并供同一任务下一次执行复用；整个流水线成功后默认删除虚拟环境，但保留安装日志、标准输出、错误输出、退出码和执行状态。若希望保留，给 `run` 或 `resume` 加 `--keep-venv`。

## 多文件流水线的当前能力边界

- 标准化是确定性字段映射，不接入 LLM，也不重新建模。
- 结果审查不再相信主程序自报的 `passed`；通用关系由独立表达式引擎复算，专业证据不足时降低验证状态，不反向评价模型选择。
- 正式绘图读取审核通过的 CSV 或 JSON，并按 `chart_type` 路由到二维、空间和三维模板。
- 多文件流水线的论文工程使用 `ctexart`、XeLaTeX、多章节、三线表、交叉引用、BibTeX 和 `listings` 代码附录；摘要在其他章节和结果落盘后最后生成。正式论文主文件固定为 `main.tex`，最终交付格式固定为 `.tex`；编译生成的 PDF 不替代主文件。此模式与现有论文的单文件修订模式不得混用。
- 编译顺序为 `latexmk + XeLaTeX`、多轮 XeLaTeX、Tectonic。缺少全部编译器时状态为 `blocked_missing_latex_engine` 并停止交付；只有 Tectonic 通过时状态为 `compiled_with_fallback`，不得标记为 `ready_for_overleaf`。
- PDF 检查只自动阻断空白页、越界内容、乱码、缺页等客观错误；留白、孤立标题和整体美观仅列为警告或人工复核项。

## 绘图路由更新

正式绘图现在通过 `画图手/templates/matplotlib/dispatcher.py` 按 `chart_type` 路由到折线、分组柱状、热力、敏感性、误差、空间和三维模板。统一样式由 `_style.py` 提供：低饱和蓝为主色、少量橙色强调、冷灰背景数据、无图内标题、PDF 优先导出。每张图的模板版本、参数、生成时间、数据字段和 SHA-256 均写入 `figure_stage/figure_manifest.yaml`；未接入的流程图或网络图会生成结构化 issue，不会静默使用错误模板。
