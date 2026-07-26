---
name: visualization-skill
description: Use when turning mathematical-modeling data, model outputs, algorithms, validation results, force systems, spatial geometry, or comparison tables into publication-ready statistical charts, force/free-body diagrams, 3D surfaces or paths, structure/flow diagrams, three-line tables, captions, and layout specifications for a competition paper. Also use when choosing a chart type, revising an unclear figure, or planning a multi-panel evidence sequence with 2D projections or contours. Do not use to invent data, infer unknown forces, choose the mathematical model itself, create CAD/FEA drawings, or replace the paper-writing workflow.
---

# 图表表达 Skill

## 核心约束

先生成图表规格，再调用模板。没有真实数据或可定位的建模结果时，只交付规格与数据需求，不生成虚构图表。案例卡片提供启发和证据，不覆盖数据语义、模型假设或论文版式要求。

本 Skill 负责所有正式论文图表。代码手提供的临时调试图只能用于排查；正式图必须由本 Skill 基于可追溯的 CSV/JSON 或已确认数据重新生成。外部流水线登记数据来源，单文件修订则直接使用主文件中已确认的数据并禁止新建辅助文件。

先按论文交付方式选择图表输出模式：

- `embedded_latex`：用户提供现有 `.tex`、要求只交付 `main_revised.tex`，或明确禁止外部图片时使用。正式图必须直接写成 TikZ/pgfplots；允许在终端或内存中按 MATLAB/Python 计算逻辑核对数据，但不得落盘生成脚本、PNG、PDF、CSV、JSON 或预览图。
- `external_figure_pipeline`：只有流水线或用户明确要求多文件 Overleaf 工程时使用。按现有 Matplotlib 模板输出 PDF/PNG 并登记清单。

两种模式不得混用。`embedded_latex` 的完整排版约束读取 `../论文手/knowledge/single_file_revision_standard.md`。

## 调用时机

在下列任务中调用本 Skill：

- 把建模结果转成统计图、空间结果图、结构图、流程图或三线表；
- 选择“用图还是用表”，或在多个候选图表之间做路由；
- 设计散点拟合、残差诊断、敏感性、收敛、置信区间或多面板证据链；
- 把基础力学模型整理成原结构图、自由体图、力分解图或整体—局部受力图；
- 表达三维几何、三维响应曲面、空间点/路径，并配套二维投影、等高线或精确值表；
- 统一图题、轴、单位、图例、颜色、字体、图注和论文版面；
- 检查已有图表是否可独立解释、是否存在视觉误导。

若任务只是求解模型、决定算法或撰写整篇论文，不单独用本 Skill 代替相应工作流。

## 必需输入

开始前读取或向上游索取：

1. `question_to_answer`：本图或表需要让读者完成的判断；
2. 真实数据位置：文件、数据对象、模型输出或计算结果；优先同时读取 `../protocols/code_result_manifest.yaml` 格式的代码结果清单；
3. 变量定义、单位、取值范围、排序和缺失值含义；
4. 比较组、基准方案、误差/区间的统计定义；
5. 论文版面：单栏/双栏、目标宽度、图号/表号、输出格式；
6. 正文上下文：图前提出的问题和图后要支持的结论。

受力图另需：隔离对象、结构/连接/接触、受力状态、作用点、方向或正向假设、坐标系、需要支持的平衡/运动方程与明确忽略项。三维图另需：`x/y/z` 的物理含义与单位、数据形态（网格/散点/有序路径）、坐标系、关键对象、建议投影以及精确读数来源。

任一关键变量、单位或统计区间含义未确认时，在规格中标为待确认，不自行补值。

## 执行顺序

完整流程见 [docs/00_visualization_workflow.md](docs/00_visualization_workflow.md)。强制顺序为：

1. 明确问题与输入；
2. 在图、表、结构图、流程图之间路由；
3. 检索相似案例卡片；
4. 填写 [templates/chart_spec_template.yaml](templates/chart_spec_template.yaml)；
5. 选择模板并替换参数；
6. 按 [docs/08_visual_style_spec.md](docs/08_visual_style_spec.md) 应用样式；
7. 完成信息与版式自检；
8. 输出图/表、规格、图注和正文引用建议。

`external_figure_pipeline` 调用 `templates/matplotlib/dispatcher.py`，并以 `templates/chart_type_registry.yaml` 作为机器可读的类型登记，由 `chart_type` 统一路由到折线图、分组柱状图、热力图、敏感性图、误差图、空间图和三维模板；模板共享 `_style.py` 的低饱和蓝—少量橙色—冷灰样式。图内标题不绘制，正式导出按 PDF 矢量图优先、PNG 预览随后执行，并把模板版本、参数和数据源哈希写入 `figure_manifest.yaml`。

`embedded_latex` 直接在主文件中生成可编译的 TikZ/pgfplots 代码。默认图宽为 `0.80\textwidth`—`0.88\textwidth`，文字使用 `\small` 或 `\normalsize`，数值精度按正文统一；节点、箭头、标签和边框不得重叠。流程图回路沿外侧返回，横向条形图给中文标签预留左边距，长关系优先改表格。默认使用 `[!htbp]`，不依赖大量 `[H]`、强制分页或负间距填空白。

`external_figure_pipeline` 的正式图表必须登记到 `../protocols/figure_manifest.yaml` 格式的图表清单。每张图或表都要记录其源结果 ID、相对文件路径和实际使用字段，使论文手能够从图表回查到代码结果；未登记来源的调试图不得进入正式论文。`embedded_latex` 不额外生成清单文件，只在既有主文件中保留标签、图题、数据注释和正文引用。

在最小流水线中，正式图放入 `figure_stage/figures/`，同时输出 PDF 和 PNG；复用或补充的绘图脚本放入 `figure_stage/scripts/`，并由 `figure_stage/figure_manifest.yaml` 记录源结果哈希、字段、图注、坐标轴、单位和题号。结果审查未通过时不得进入此阶段。

## 图、表、结构图和流程图路由

| 读者要完成的任务 | 首选载体 | 补充条件 |
|---|---|---|
| 查精确数值、参数、排名、可行性 | 三线表 | 行列过多且主要看模式时改热力图，并保留精确值表 |
| 看趋势、关系、分布、误差、空间模式 | 统计图或空间图 | 必须给轴、单位、尺度和必要的不确定性 |
| 建立平衡/运动方程并交代约束 | 自由体图/受力分析图 | 原结构与 FBD 分开；整体和局部按方程需要配合 |
| 解释三维几何、空间路径或双变量响应面 | 三维图 + 二维辅助图 | 第三维必须有真实语义；精确读数由投影、等高线或表支撑 |
| 理解变量、模块、因果或层级关系 | 模型结构图 | 不承载算法时序；边必须有明确语义 |
| 追踪步骤、分支、循环和停止条件 | 算法流程图 | 复杂子过程拆成子流程，不把公式推导塞进节点 |
| 快速预览全文建模链 | 技术路线图 | 只保留输入—问题—模型—求解—验证—输出主线 |

细分统计图类型时读取 [docs/01_chart_selection_router.md](docs/01_chart_selection_router.md) 和 [docs/02_statistical_chart_rules.md](docs/02_statistical_chart_rules.md)。

## 检索案例卡片

`data/chart_style_cards.jsonl` 每行是一张可独立解析的卡片。按以下顺序筛选：

1. `对应问题`：先匹配论证任务；
2. `图表类型`：再匹配候选载体；
3. `输入数据形式`：检查数据形态是否相似；
4. `题号`、`年份`：只用于缩小范围，不作为质量代理；
5. `证据状态`：优先“已确认”，其次“部分确认”；“未确认”只能作通用启发。

可用全文检索组合字段，例如：

```text
rg '"图表类型":"敏感性分析图"' data/chart_style_cards.jsonl
rg '"对应问题":"展示误差、残差或验证结果"' data/chart_style_cards.jsonl
rg '"输入数据形式":".*时间.*"' data/chart_style_cards.jsonl
rg '"图表类型":"(自由体图|受力分析图)"' data/chart_style_cards.jsonl
rg '"图表类型":"(三维曲面图|三维路径图|三维图 \+ 二维辅助图)"' data/chart_style_cards.jsonl
```

每次选择 1—3 张最相似卡片，把 `source_id` 写入规格的 `reference_cards`。只复用抽象规则，不复制论文专属数值、变量、配色缺陷或版面。

## 生成图表设计方案

先复制 YAML 规格模板并完整填写。设计方案至少明确：

- 一句话问题、图表类型和数据来源；
- 上游结果清单、源结果 ID、相对数据路径和实际使用字段；
- x/y 变量、单位、分组、排序、尺度和缺失值处理；
- 颜色、线型、标记、区间、阈值和注释的固定语义；
- 单图/多面板布局及证据阅读顺序；
- 参考卡片、样式配置、输出路径/格式和可独立解释的图注。

受力图规格还要写清系统边界、作用点、坐标正向、内部力省略规则和箭长口径；默认视觉语义固定为“真实外力=深灰实线、分量/投影/分解线=橙色虚线、坐标轴/速度/运动趋势=蓝色”。三维规格还要写清视角、三轴单位、色域、`box_aspect`、投影/等高线组合与精确值去向；三维几何图默认用 `projection_mode: auto` 从 `xy/xz/yz` 中按 0—1 信息量得分选择最高的 1—2 个投影，只有论证需要或用户明确指定 `force_projections` 时才保留低信息投影。三维几何标签采用三级优先级：单对象显式配置 → 调用函数/规格中的全局 `label_defaults` → Skill 默认配置；支持 `label_offset`、`label_anchor`、`use_leader_line`、`leader_line_style`，绘图后的投影选择、得分、跳过原因和退化对象从 `fig.visualization_metadata["projection_selection"]` 获取。

规格不能回答“图要证明什么”时，不进入绘图步骤。

## 模板选择

| 规格中的图表类型 | 默认模板 |
|---|---|
| 折线、时间趋势 | `templates/matplotlib/line_chart.py` |
| 散点、拟合、区间 | `templates/matplotlib/scatter_fit.py` |
| 分组柱状比较 | `templates/matplotlib/grouped_bar.py` |
| 矩阵、相关性、参数平面 | `templates/matplotlib/heatmap.py` |
| 敏感性、参数扫描、收敛 | `templates/matplotlib/sensitivity_plot.py` |
| 残差、模型诊断 | `templates/matplotlib/residual_plot.py` |
| 点位、路径、区域结果 | `templates/matplotlib/spatial_result.py` |
| 多面板证据链 | `templates/matplotlib/multi_panel.py` |
| 基础受力分析组合 | `templates/diagrams/force_analysis.md` |
| 单体自由体图 | `templates/diagrams/free_body_diagram.md` |
| 三维响应曲面 | `templates/matplotlib/3d_surface.py` |
| 三维散点/路径 | `templates/matplotlib/3d_scatter_path.py` |
| 曲面 + 二维等高线 | `templates/matplotlib/contour_with_surface.py` |
| 三维总体 + 正交投影 | `templates/matplotlib/3d_multi_panel.py` |
| 三维平面、法向、射线和交点 | `templates/matplotlib/3d_geometry.py` |
| 技术路线 | `templates/diagrams/technical_route.md` |
| 模型结构 | `templates/diagrams/model_structure.md` |
| 算法流程 | `templates/diagrams/algorithm_flowchart.md` |
| 精确数值汇总 | `templates/tables/three_line_table.md` |

不匹配时先调整规格或组合基础模板，不为单题复制新模板。

## 交付前自检

- 图表是否直接回答规格中的问题，正文能否写出对应结论；
- 数据范围、筛选、排序、基准和统计区间是否可追溯；
- 图题、轴题、单位、图例、色标、注释、子图编号是否齐全；
- 颜色语义是否全文固定，灰度和常见色觉差异下是否仍可区分；
- 比较图是否同尺度、同条件，是否存在截断轴、面积/3D 误导；
- 拟合是否配残差或误差证据，误差带是否写明 SD/SE/CI；
- 多面板是否按“输入/数据→主要结果→诊断→决策”阅读；
- 受力图是否明确隔离对象、作用点、方向、坐标和内/外力边界，图中符号是否逐项对应方程；
- 受力图真实外力、分量/辅助线、坐标/运动是否分别使用黑实线、橙虚线、蓝色，接触点附近标签是否用偏移或细引线避免重叠；
- 三维图的第三维是否真实，视角是否遮挡，三轴/色标是否有单位，关键结论是否有二维辅助证据；
- 三维几何图的 `n`、`r`、`I`、平面名称等标签是否通过 `label_defaults` 和单对象覆盖配置指向正确对象；自动/强制投影的 `scores`、`score_components`、`selected_projections`、`skipped_projections`、`degenerate_objects`、`skip_reasons` 是否已在 `fig.visualization_metadata["projection_selection"]` 中记录；
- 最小字号和线宽在最终插入尺寸下是否满足样式规范；
- 单文件模式是否完全内嵌、未引用外部图片，宽度是否在 `0.80\textwidth`—`0.88\textwidth`，中文标签是否未旋转且未越界；
- 浮动体是否停留在所属问题章节，是否避免不必要的 `[H]`、强制分页、`\Needspace` 和负 `\vspace`；
- 图注能否脱离正文说明对象、条件、编码和结论边界；
- 没有真实数据时是否停止在规格，而未生成虚构结果。

## 与其他 Skill 衔接

- **用户/外部 AI 的建模环节 → 本 Skill**：接收已确认的模型定义、受力假设、坐标系和统计定义。本项目不包含建模手，本 Skill 不改变模型、未知力方向的物理判定、算法或计算结果。
- **代码手 → 本 Skill**：接收代码结果清单、CSV/JSON、字段定义、单位和诊断数据。代码手的临时调试图只用于排查，不作为正式论文图的视觉输入。
- **本 Skill → 论文写作 Skill**：交付图/表文件、YAML 规格、图题/表题、图注候选、变量与单位说明、正文引用位置和一条受证据支持的结论句。论文写作 Skill 负责章节叙述、编号和全文交叉引用。
- 两侧输入冲突时，以已确认的模型变量、统计定义和论文版面要求为准，并在规格中记录冲突，不静默改写。

## 资源路由

- 图表选择：`docs/01_chart_selection_router.md`
- 统计图与诊断：`docs/02_statistical_chart_rules.md`
- 模型结构：`docs/03_model_structure_diagrams.md`
- 算法流程：`docs/04_algorithm_flowchart_rules.md`
- 三线表：`docs/05_table_design_rules.md`
- 图注与版面：`docs/06_caption_and_layout_rules.md`
- 失败检查：`docs/07_common_visualization_failures.md`
- 统一样式：`docs/08_visual_style_spec.md`
- 受力分析：`docs/09_force_analysis_diagrams.md`
- 三维图与二维辅助图：`docs/10_3d_visualization_rules.md`
- 来源与证据：`docs/00_source_catalog.md`、`data/chart_style_cards.jsonl`
