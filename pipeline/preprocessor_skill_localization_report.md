# 预处理器 Skill 本地化报告（第 0 步：只本地化 Skill）

本报告对应 `mathematical_modeling_question_compressor` Skill 的第 0 步：仅本地化 Skill，不修改预处理器业务代码。

## 1. 第 0 步目标

- 备份现有 Skill；
- 用本地化后的 Skill 替换或修订现有 SKILL.md；
- 统一文件名和目录名；
- 搜索项目中是否仍引用旧名称：`result_core.yaml`、`algorithm_interface.yaml`、`figure_manifest.yaml`、`appendix_trace.yaml`、`Q1/`；
- 输出旧名称到新名称的引用清单。

## 2. 备份现有 Skill

搜索结论：项目内不存在预处理器 Skill 的既有 SKILL.md 文件。

全仓 `find -iname '*skill*'` 仅返回四个既有 SKILL.md，均为其他模块：

- `代码手/SKILL.md`
- `画图手/SKILL.md`
- `论文手/SKILL.md`
- `论文手/revisions/R000_baseline/SKILL.md`

预处理器此前没有独立的 SKILL.md，其规范散落在 `pipeline/README.md` 与 `pipeline/src/mm_pipeline/preprocessor.py` 的实现中。因此本次为**首次本地化创建**，无需备份旧 Skill 文件。本地化产物写入 `pipeline/SKILL.md`。

## 3. 本地化产物

- 新建：`pipeline/SKILL.md`（`mathematical_modeling_question_compressor`）
- 配套报告：`pipeline/preprocessor_skill_localization_report.md`（本文件）
- 未改动：`pipeline/src/mm_pipeline/preprocessor.py` 及所有业务代码（第 0 步禁止修改）

## 4. 旧名称 → 新名称引用清单

| 旧名称 | 新名称（本项目） | 全仓搜索结果 | 处置 |
| --- | --- | --- | --- |
| `Q1/` | `questions/q1/` | 0 处匹配 | 预处理器输出已用 `questions/qN/`，无需清理 |
| `result_core.yaml` | `result_requirements.yaml` | 0 处匹配 | 已统一 |
| `algorithm_interface.yaml` | `algorithm.yaml` | 0 处匹配 | 已统一 |
| `appendix_trace.yaml` | `derivation_archive.md` | 0 处匹配 | 已统一 |
| `figure_manifest.yaml`（小问图表计划层） | `figure_table_plan.yaml` | 预处理器层面 0 处误用 | 已统一 |

搜索覆盖范围：`*.md`、`*.yaml`、`*.py`、`*.json`、`*.tex`，排除 `.runtime/`、`node_modules/`。

## 5. 关于 `figure_manifest.yaml` 的双重身份

`figure_manifest.yaml` 在本项目中有两种合法身份，本次本地化未混淆：

1. **预处理器小问层（本 Skill 范围）**：旧名 `figure_manifest.yaml` 已重命名为 `figure_table_plan.yaml`。搜索确认 `preprocessor.py` 与 `preprocessor_output/questions/qN/` 均使用新名，无旧名误用。
2. **画图手正式图表清单（非本 Skill 范围）**：`protocols/figure_manifest.yaml`、`figure_stage/figure_manifest.yaml`、`deliverables/.../figure_manifest.yaml` 是正式论文图的来源登记清单，由画图手/流水线使用，是当前在用的合法文件。下列引用均为合法用途，不属于旧名称误用：

   - `README.md`、`project.example.yaml`、`protocols/example_minimal.yaml`
   - `画图手/SKILL.md`、`画图手/docs/00_visualization_workflow.md`
   - `论文手/SKILL.md`
   - `pipeline/README.md`、`pipeline/src/mm_pipeline/{plotting,paper,consistency}.py`、`pipeline/tests/test_plotting_dispatch.py`
   - `deliverables/campus_bike_dispatch_paper/` 下脚本与清单

## 6. 现有实现与规范的目标结构差距

第 0 步不改业务代码，仅记录差距，留给后续步骤处理：

| 文件 | 规范要求 | 现有实现 | 差距处置 |
| --- | --- | --- | --- |
| `questions/qN/classification_trace.yaml` | 必须产出（段落分类记录） | 未产出 | 后续步骤补齐 |
| `merged/merge_index.yaml` | 必须产出（主控入口） | 未产出 | 后续步骤补齐 |
| `questions/qN/source_trace.yaml` | 按需来源追踪 | 已产出 | 保留 |
| `merged/question_dependencies.yaml` | 跨问依赖 | 已产出 | 保留 |
| `merged/preprocessing_report.md` | 派生报告 | 已产出 | 保留为派生文件 |
| 其余 questions/merged 文件 | 核心事实来源 | 已产出 | 保留 |

## 7. 验收清单

- [x] Skill 中不再出现错误的旧输出结构（`Q1/`、`result_core.yaml`、`algorithm_interface.yaml`、`appendix_trace.yaml`、小问层 `figure_manifest.yaml`）；
- [x] 没有新增平行文件体系，questions/merged 两层与现有 `preprocessor.py` 输出对齐；
- [x] 明确 YAML 是唯一事实来源（`pipeline/SKILL.md` 第 5.2 节）；
- [x] `writing_input.md` 被定义为派生文件（`pipeline/SKILL.md` 第 2、5.2 节）；
- [x] 旧→新名称引用清单已输出（本文件第 4 节）；
- [x] 本阶段未修改预处理器业务代码。

## 8. 后续步骤预告

- 第 1 步及以后：在 `preprocessor.py` 中补齐 `classification_trace.yaml` 与 `merge_index.yaml` 的产出与校验，并对齐 Schema/语义校验、阶段状态字段（`execution_status`/`overall_status`）、稳定 ID 语义命名等规范要求。这些属于业务代码改动，不在第 0 步范围内。
