---
name: mathematical_modeling_question_compressor
description: Use when a GPT-generated long per-question modeling draft must be compressed and structured into traceable YAML artifacts (question/model/algorithm/result/figure plan) for the master controller, code agent, figure agent, and paper agent to read on demand, without remodeling, rerunning, or generating the final paper or formal figures.
---

# 数学建模小问稿压缩与结构化输入生成器

> 本 Skill 是主控前置的压缩整理层。对应实现位于 `pipeline/src/mm_pipeline/preprocessor.py`，CLI 入口为 `pipeline/run_pipeline.py` 的 `preprocess-question` 与 `merge-preprocessed` 子命令。
> 本文件是第 0 步「只本地化 Skill」的产物：统一文件名/目录名、确立 YAML 唯一事实来源、定义 `writing_input.md` 为派生文件。本阶段不修改预处理器业务代码。

## 1. Skill 定位

本 Skill 用于将 GPT 生成的超长"小问独立论文稿"，压缩并整理为数学建模主控、代码手、画图手和论文手可以按需读取的结构化成果。

本 Skill 负责：

- 识别小问的真实任务；
- 提取模型、参数、公式、约束和决策规则；
- 整理可执行算法；
- 提取结果及结果接口；
- 分流详细推导；
- 分流图表要求；
- 保留来源追踪；
- 删除重复套话；
- 生成跨小问合并所需的标准文件。

本 Skill 不负责：

- 重新读题建模；
- 更换模型；
- 修改参数；
- 修改公式；
- 修改计算结果；
- 重新运行模型计算；
- 直接生成最终论文；
- 直接生成正式图表。

发现原稿错误、冲突或结果未经验证时，只能记录和标记，不得擅自修正。

## 2. 本地目录结构

每个小问统一生成（位于 `preprocessor_output/questions/qN/`）：

```text
questions/q1/
├── question_core.yaml
├── model_core.yaml
├── assumptions.yaml
├── symbols.yaml
├── algorithm.yaml
├── result_requirements.yaml
├── figure_table_plan.yaml
├── derivation_archive.md
├── source_trace.yaml          # 来源追踪，按需读取
└── classification_trace.yaml  # 段落分类记录，仅用于审查
```

跨小问统一生成（位于 `preprocessor_output/merged/`）：

```text
merged/
├── merge_index.yaml
├── shared_background.yaml
├── shared_assumptions.yaml
├── unified_symbols.yaml
├── figure_table_registry.yaml
├── conflict_report.yaml
├── paper_merge_plan.yaml
├── question_dependencies.yaml   # 跨问依赖，按需读取
└── preprocessing_report.md      # 派生报告
```

阶段状态统一生成（位于 `preprocessor_output/stage_status/`）：

```text
stage_status/
├── preprocessing_q1.yaml
└── preprocessing_merge.yaml
```

可选生成：

```text
questions/q1/writing_input.md
```

`writing_input.md` 只能由已经验证通过的 YAML 文件自动生成，不得作为独立事实来源，不得单独维护。

> 实现状态备注（第 0 步不改业务代码，仅记录差距）：
> - 现有 `preprocessor.py` 已产出 `question_core/model_core/assumptions/symbols/algorithm/result_requirements/figure_table_plan/derivation_archive/source_trace` 与 merged 层全部文件。
> - 规范要求但**当前业务代码尚未产出**的文件：`classification_trace.yaml`、`merge_index.yaml`。这两个文件留给后续步骤补齐，本 Skill 文档先确立其目标结构。
> - `source_trace.yaml`、`question_dependencies.yaml`、`preprocessing_report.md` 是本项目已有且合法的辅助/派生文件，保留。

## 3. 外来 Skill 文件名映射（本地化结果）

原 Skill 中的旧文件名统一替换为本项目文件名：

| 原文件名 | 本项目文件名 | 本项目状态 |
| --- | --- | --- |
| `Q1/` | `questions/q1/` | 已采用 |
| `result_core.yaml` | `result_requirements.yaml` | 已采用 |
| `algorithm_interface.yaml` | `algorithm.yaml` | 已采用 |
| `figure_manifest.yaml`（小问图表计划层） | `figure_table_plan.yaml` | 已采用 |
| `appendix_trace.yaml` | `derivation_archive.md` | 已采用 |
| 未定义的段落分类记录 | `classification_trace.yaml` | 待补齐 |
| `writing_input.md` | 保留为可选派生视图 | 已定义为派生文件 |

不得新建一套与现有 questions 层平行的输出结构。

> 重要区分：`figure_manifest.yaml` 在本项目中有**两种合法身份**，不得混淆：
> - 预处理器小问层：旧名 `figure_manifest.yaml` 已重命名为 `figure_table_plan.yaml`（小问图表计划，局部编号）。
> - 画图手正式图表清单：`protocols/figure_manifest.yaml` 与 `figure_stage/figure_manifest.yaml` 是**正式论文图的来源登记清单**，是当前在用的合法文件，不属于本 Skill 的旧名范围。

## 4. 适用输入

适用于：

- 单个小问的完整建模稿；
- 建模、求解和画图建议混合稿；
- 包含大量公式推导的技术稿；
- 代码手生成的结果说明稿；
- 按正式论文格式分别生成的超长小问稿。

不适用于：

- 尚未完成建模的问题；
- 只有题目、没有模型或结果的材料；
- 需要重新选择模型的任务；
- 需要重新运行代码才能得到结果的任务；
- 需要改变原模型含义的任务。

## 5. 核心原则

### 5.1 先保证信息完整，再决定存放位置

处理一段内容时，依次判断：

1. 内容是否与原稿一致；
2. 内容是否完整；
3. 来源是否明确；
4. 应进入核心文件、按需归档、代码接口还是图表接口；
5. 是否属于主控默认读取内容。

不得因为论文手不需要某段细节，就直接删除该内容。

### 5.2 唯一事实来源

以下 YAML 文件是小问的结构化事实来源：

- `question_core.yaml`
- `model_core.yaml`
- `assumptions.yaml`
- `symbols.yaml`
- `algorithm.yaml`
- `result_requirements.yaml`
- `figure_table_plan.yaml`

`derivation_archive.md` 是按需读取的推导归档。
`source_trace.yaml` 是按需读取的来源追踪。
`classification_trace.yaml` 仅用于审查，不属于主控默认读取内容。

`writing_input.md`、`preprocessing_report.md` 和日志均为派生文件，不得反向覆盖 YAML 中已经验证的内容。

### 5.3 不改模型

压缩过程中禁止：

- 更换或补充模型；
- 修改参数及其来源；
- 修改公式；
- 修改约束；
- 修改决策规则；
- 修改数值结果；
- 将近似结果改写成精确结果；
- 将模型假设写成题目条件；
- 将未验证结果写成已验证结果。

发现问题时使用：

```yaml
value: null
value_status: unverified
reason: ...
source_trace: ...
```

### 5.4 信息分流优先于删除

原稿中的重要信息只能：

- 保留在核心文件；
- 转入详细推导；
- 转入算法文件；
- 转入图表任务文件；
- 转入冲突或未验证记录。

不得直接删除无法放入论文核心的重要信息。

## 6. 段落分类标签

读取原稿后，为每个段落或信息块分配标签。分类结果记录在 `questions/qN/classification_trace.yaml`（仅用于审查，不属于主控默认读取文件）。

### `PAPER_CORE`

包括：真实任务；模型选择原因；参数；变量；核心公式；约束；决策规则；关键结果；结果解释；模型限制。
处理方式：提取到对应核心 YAML 文件。

### `DERIVATION_DETAIL`

包括：详细证明；边界推导；复杂公式展开；辅助引理；中间等式；近似公式来源。
处理方式：最终公式仍保留在 `model_core.yaml`；完整推导进入 `derivation_archive.md`；核心文件记录推导位置。

### `CODE_DETAIL`

包括：初始化；循环；状态更新；判断分支；停止条件；随机种子；输入输出文件；运行参数。
处理方式：可执行逻辑进入 `algorithm.yaml`；结果字段进入 `result_requirements.yaml`；不将代码实现细节重复写入论文核心。

### `FIGURE_DETAIL`

包括：图表类型；数据字段；横纵轴；图例；标注；图表用途；正文位置；数据来源。
处理方式：进入 `figure_table_plan.yaml`。字体、颜色、线宽、画布大小等绘图规范可以保留在图表文件中，但不得膨胀论文核心输入。

### `REDUNDANT_CANDIDATE`

疑似重复内容先标记为候选，不得立即删除。必须比较：语义；数值；单位；适用范围；来源状态。完全一致时才允许合并。存在任何差异时，转入冲突或未验证记录。

### `PAPER_FILLER`

包括：无实际信息的过渡句；重复论文套话；无证据的优势描述；不影响模型和结果的空泛论述。
处理方式：删除。

### `UNVERIFIED`

包括：来源不清；未经计算；原稿内部矛盾；无法确认是否成立；声称已验证但没有证据。
处理方式：不得作为确定结论；保留原始内容；标记未验证原因；说明所需验证方式。

## 7. questions 层生成规则

### 7.1 question_core.yaml

提取：小问真实任务；研究对象；已知条件；目标；输出要求；模型设定；精简背景；与前后小问的关系。

不得把以下内容识别为任务：排版建议；正文模板；解释性过渡句；图表摆放建议；方法适用范围；章节标题。

原稿存在背景时不得为空。原稿没有的信息统一记录：

```yaml
value: null
value_status: not_present_in_source
reason: ...
source_trace: ...
```

### 7.2 model_core.yaml

必须保留：模型名称；模型选择原因；参数；参数来源；决策变量；状态变量；目标函数；完整核心公式；约束；决策规则；公式之间的逻辑关系；模型限制；source_trace。

公式按照逻辑主链组织：`输入参数 → 基础定义 → 核心模型 → 转换公式 → 决策规则 → 输出结果`。

稳定 ID 必须按语义命名，例如：

```yaml
parameter_p0
parameter_alpha
formula_likelihood_ratio
formula_wald_upper_boundary
formula_reject_count_boundary
decision_reject_batch
```

禁止使用：`F-Q1-01`；列表序号；随机 UUID；内容哈希。

### 7.3 assumptions.yaml

只保留会影响公式、算法或结果的假设。每条假设至少记录：

```yaml
stable_id: ...
content: ...
reason: ...
affected_models: []
scope: question_specific
source_trace: ...
```

删除：与题意重复的假设；"数据真实可靠"等无计算作用的套话；不影响模型的空泛描述。不得擅自新增原稿没有的假设。

### 7.4 symbols.yaml

只保留：决策变量；状态变量；核心参数；目标函数变量；约束变量；结果解释需要引用的符号。只在详细推导中使用的辅助符号进入 `derivation_archive.md`。

每个符号记录：

```yaml
stable_id: ...
symbol: ...
meaning: ...
unit: dimensionless
scope: question_specific
aliases: []
source_trace: ...
```

单位统一使用：`dimensionless`、具体单位、`not_applicable`。不得统一填写"未说明"。

### 7.5 algorithm.yaml

算法必须能直接指导代码手实现。统一结构：`输入 → 初始化 → 循环抽样或迭代 → 状态更新 → 条件判断 → 停止 → 输出`。

每一步记录：

```yaml
stable_id: ...
step_type: ...
inputs: []
outputs: []
variables_created: []
formula_latex: null
condition: ...
actions: []
next_steps: []
source_trace: ...
```

论文摘要可以压缩为 5 至 10 步，但 `algorithm.yaml` 不得为了控制步数而删除变量、公式、分支和停止条件。

### 7.6 result_requirements.yaml

记录代码必须输出的结构化结果，而不是只保存论文中的结果描述。每项至少包含：

```yaml
stable_id: ...
field_name: ...
data_type: ...
unit: ...
nullable: false
description: ...
verification_status: ...
output_format: csv
recommended_path: ...
source_trace: ...
```

必须区分：参数结果；数值结果；决策结果；规律结果；敏感性结果；模拟路径；停止点；图表接口；表格接口。解释性文字不得冒充计算结果。

### 7.7 figure_table_plan.yaml

每幅图表记录：

```yaml
stable_id: q1_fig_1
visual_type: ...
required: true
data_file: ...
required_fields: []
x_axis: ...
y_axis: ...
annotations: []
core_conclusion: ...
recommended_position: ...
source_trace: ...
source_range: ...
final_number: null
```

不得提前生成最终论文编号。画图手完成图表时，不应再次读取原始长文。

### 7.8 derivation_archive.md

归档：定理证明；复杂公式推导；边界推导；中间计算；近似条件；辅助符号；ASN 等详细推导。文件必须保留 `default_master_read: false`。进入归档的公式，其最终形式仍必须存在于 `model_core.yaml`。

### 7.9 classification_trace.yaml

记录每个段落/信息块的分类标签、归属文件、来源行号与处理决定。仅用于审查，不属于主控默认读取文件，不作为事实来源。

## 8. merged 层规则

### 8.1 merge_index.yaml

作为唯一主控入口，动态发现 `questions/q1`、`questions/q2`、`questions/q3` ……，不得写死 q1。主控默认读取每个小问的 model、algorithm、results；按需读取 question、figures、assumptions、symbols、derivation。

### 8.2 shared_background.yaml

保留：整道题公共背景；每个小问的精简背景。原稿存在背景时不得为空。

### 8.3 shared_assumptions.yaml

只有确认跨小问均成立的假设才能合并。必须区分 `shared_assumptions` 与 `question_specific_assumptions`。

### 8.4 unified_symbols.yaml

只有语义、单位、对象和作用范围均一致的符号才能合并。必须检测：同符号不同含义；同含义不同符号；同符号不同单位；同符号不同数据类型。不得静默覆盖冲突。

### 8.5 figure_table_registry.yaml

继承 questions 层的 stable_id、类型、数据文件、数据字段、坐标轴、标注、来源范围、是否必需。保留局部编号 `q1_fig_1`、`q1_table_1`。最终论文编号保持 `final_number: null`。

### 8.6 conflict_report.yaml

单小问时：`status: not_applicable_single_question`。多小问时检测：符号冲突；参数冲突；假设冲突；输入输出含义冲突；单位冲突；字段冲突；结果定义冲突。只有语义完全一致的格式或命名差异可以自动统一。

### 8.7 question_dependencies.yaml

只列出在 `question_core.yaml` 中显式发现的跨问依赖，不推断。

### 8.8 preprocessing_report.md

派生报告，统计原始规模、主控默认读取规模、按需归档规模、图表/表任务数量、待补项与冲突数量。不得作为事实来源。

## 9. Schema 与语义校验

每个 YAML 文件必须包含：

```yaml
schema_name: ...
schema_version: ...
content_version: ...
```

验证分为：

### 通用结构验证

检查：YAML 解析；Schema；字段类型；必填字段；稳定 ID；路径引用；公式非空；算法分支；数据接口；source_trace。

### 问题类型语义验证

具体题型要求放入 `semantic_profiles/`，例如：

```yaml
semantic_profile: sprt_acceptance_sampling
semantic_profile_version: "1.0.0"
```

不得把 SPRT 专属规则写死在通用验证器中。

## 10. YAML 与 LaTeX

复杂公式统一使用：

```yaml
formula_latex: |-
  \frac{1-\beta}{\alpha}
```

禁止：用复杂双引号字符串保存公式；无意义地把 `\` 全部改为 `\\`；使用 Tab；自动修改空格、花括号、反斜杠和 LaTeX 命令。

每个公式必须执行：`写入前公式 → YAML 写入 → yaml.safe_load() → 读取公式 → 逐字符比较`。只允许统一 CRLF 和 LF。

## 11. 压缩原则

压缩优先级：`模型和公式完整性 > 算法可执行性 > 结果接口完整性 > 来源可追溯性 > 压缩比例`。

轻度、中度和重度压缩只表示分流力度，不是强制删减比例。默认使用中度压缩。

不得为了达到字符比例删除：核心公式；参数来源；决策规则；约束；结果；算法分支；图表数据接口；必要来源定位。

## 12. 阶段状态

阶段状态必须区分：

```yaml
execution_status: ...   # executed | up_to_date | partial | failed | blocked
overall_status: ...     # passed | passed_with_compression_warning | needs_revision | failed | blocked
```

文件存在不代表可以跳过。缓存复用前必须重新执行：YAML 解析；Schema；稳定 ID；公式往返；语义完整性；压缩比例；文件引用检查。

## 13. 禁止事项

禁止：

1. 按字数比例机械删减；
2. 新建与现有 questions 层平行的文件体系；
3. 让 Markdown 和 YAML 分别维护同一事实；
4. 删除参数来源；
5. 删除人为设定说明；
6. 删除模型限制；
7. 把完整公式压缩成自然语言碎片；
8. 把不同约束合并成模糊的一句话；
9. 删除关键结果数值；
10. 把未验证内容写成确定结果；
11. 重新建模；
12. 重新生成正式论文；
13. 为完成图表而让画图手重读原始长文；
14. 因缓存文件存在而跳过语义校验。

## 14. 执行流程

读取当前小问完整建模稿后，按顺序执行：

1. 识别小问和输出要求；
2. 对段落进行分类（写入 `classification_trace.yaml`）；
3. 提取背景、任务和已知条件；
4. 提取参数及来源；
5. 提取假设和符号；
6. 建立模型公式主链；
7. 提取约束和决策规则；
8. 整理可执行算法；
9. 提取结果及结果接口；
10. 分流详细推导；
11. 分流图表要求；
12. 生成 questions 层文件；
13. 生成 merged 层文件；
14. 执行 Schema 和语义校验；
15. 记录 stage status；
16. 只重试失败文件及失效下游文件。

最终输出必须是：信息完整、重复较少、来源明确、可按需读取、能够稳定支持代码手、画图手和论文手的结构化建模材料。

## 15. 与本项目实现的对应

- 实现模块：`pipeline/src/mm_pipeline/preprocessor.py`
- CLI 入口：`pipeline/run_pipeline.py preprocess-question`、`pipeline/run_pipeline.py merge-preprocessed`
- 输出根目录：`preprocessor_output/`（可用 `--output-root` 覆盖）
- 逐问输出：`preprocessor_output/questions/qN/`
- 合并输出：`preprocessor_output/merged/`
- 阶段状态：`preprocessor_output/stage_status/preprocessing_qN.yaml`、`preprocessor_output/stage_status/preprocessing_merge.yaml`
- 重试：`--retry-file` 只重写指定失败文件，已通过文件不重写；源小问稿 SHA-256 变化时拒绝混用旧成果。
- 主控默认读取：`merged/` 全部文件 + 每小问 `model_core.yaml`、`algorithm.yaml`、`result_requirements.yaml`。
- 按需读取：`derivation_archive.md`、`figure_table_plan.yaml`、`source_trace.yaml`、`assumptions.yaml`、`symbols.yaml`、`question_core.yaml`。

## 16. 第 0 步本地化验收

- Skill 中不再出现错误的旧输出结构（`Q1/`、`result_core.yaml`、`algorithm_interface.yaml`、`appendix_trace.yaml`，以及小问层的 `figure_manifest.yaml`）；
- 没有新增平行文件体系，questions/merged 两层与现有 `preprocessor.py` 输出对齐；
- 明确 YAML 是唯一事实来源，`writing_input.md`、`preprocessing_report.md` 为派生文件；
- 旧→新名称引用清单见 `pipeline/preprocessor_skill_localization_report.md`；
- 本阶段未修改预处理器业务代码；`classification_trace.yaml`、`merge_index.yaml` 的产出留给后续步骤。
