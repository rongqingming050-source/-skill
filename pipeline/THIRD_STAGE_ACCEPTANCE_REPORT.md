# 第三阶段最终验收报告

验收日期：2026-07-24  
验收对象：第一问预处理器 questions 层、merged 层及第三阶段状态/缓存机制  
最终结论：**通过，仅存在允许的压缩率警告**

## 1. 实际修改文件

实现与契约：

- `pipeline/src/mm_pipeline/preprocessor_state.py`：新增状态、缓存条目、逐文件复验、压缩统计和状态历史公共实现。
- `pipeline/src/mm_pipeline/preprocessor.py`：接入依赖哈希、局部失效、强制重跑、缓存前复验、阻断状态和完整执行记录。
- `pipeline/src/mm_pipeline/validator.py`：增加 validator 版本；支持 Schema 联合类型。
- `pipeline/src/mm_pipeline/cli.py`：增加 `--force`；按 overall status 返回 0/1/2/3。
- `pipeline/src/mm_pipeline/schemas/stage_status.yaml`：升级为第三阶段完整状态 Schema。
- `protocols/stage_status.yaml`：升级状态协议测试夹具。
- `pipeline/tests/test_preprocessor.py`：增加强制/缓存、依赖失效、局部重试、阻断状态和最终契约测试。
- `pipeline/tests/test_validator.py`：增加状态协议夹具 Schema 测试。

强制验收按指令重新写入了既有的 10 个 questions 产物和 9 个 merged 产物；这是强制重跑的预期结果。未改变模型、参数、公式、决策规则、结果字段或下游公开接口的业务含义。另生成/更新：

- `pipeline/preprocessor_output/stage_status/preprocessing_q1.yaml`
- `pipeline/preprocessor_output/stage_status/preprocessing_merge.yaml`
- `pipeline/preprocessor_output/stage_status/history/preprocessing_q1_force.yaml`
- `pipeline/preprocessor_output/stage_status/history/preprocessing_merge_force.yaml`
- `pipeline/preprocessor_output/stage_status/history/preprocessing_q1_cache.yaml`
- `pipeline/preprocessor_output/stage_status/history/preprocessing_merge_cache.yaml`
- `pipeline/preprocessor_output/logs/preprocessing_q1_force.log`
- `pipeline/preprocessor_output/logs/preprocessing_merge_force.log`
- `pipeline/preprocessor_output/logs/preprocessing_q1_cache.log`
- `pipeline/preprocessor_output/logs/preprocessing_merge_cache.log`
- `pipeline/preprocessor_output/logs/third_stage_pytest.xml`
- `pipeline/THIRD_STAGE_ACCEPTANCE_REPORT.md`

## 2. 最终验收命令与退出码

```powershell
$env:MPLBACKEND='Agg'
python -m pytest pipeline/tests -q --junitxml='pipeline/preprocessor_output/logs/third_stage_pytest.xml'
# exit 0；56 passed

python pipeline/run_pipeline.py preprocess-question --source 'D:\QQdownload\第一问_最终建模与推荐图表画图建议.md' --question-id q1 --output-root 'pipeline/preprocessor_output' --force
# exit 0

python pipeline/run_pipeline.py merge-preprocessed --output-root 'pipeline/preprocessor_output' --force
# exit 0

python pipeline/run_pipeline.py preprocess-question --source 'D:\QQdownload\第一问_最终建模与推荐图表画图建议.md' --question-id q1 --output-root 'pipeline/preprocessor_output'
# exit 0

python pipeline/run_pipeline.py merge-preprocessed --output-root 'pipeline/preprocessor_output'
# exit 0
```

退出码映射已实现并测试：

- 0：`passed` 或 `passed_with_compression_warning`
- 1：`needs_revision`
- 2：`failed`
- 3：`blocked`

缺失原始稿和缺失 questions 目录的测试均确认：写入 `blocked` 状态并返回 3，不会复用上一轮成功状态。

## 3. 强制运行结果

| 阶段 | execution_status | generated | reused | failed | blocked | overall_status |
|---|---:|---:|---:|---:|---:|---|
| preprocessing_q1 | executed | 10 | 0 | 0 | 0 | passed_with_compression_warning |
| preprocessing_merge | executed | 9 | 0 | 0 | 0 | passed_with_compression_warning |

两阶段的 syntax、schema、structural、semantic 均为 `passed`。允许的 warning 不影响退出码 0。

## 4. 普通缓存运行结果

| 阶段 | execution_status | generated | reused | failed | blocked | overall_status |
|---|---:|---:|---:|---:|---:|---|
| preprocessing_q1 | up_to_date | 0 | 10 | 0 | 0 | passed_with_compression_warning |
| preprocessing_merge | up_to_date | 0 | 9 | 0 | 0 | passed_with_compression_warning |

强制轮和缓存轮的全部 19 个业务产物 SHA256 完全一致。`up_to_date` 仅表示缓存复用；本轮仍重新执行了存在性、非空、UTF-8、Tab、safe_load、Schema、必填字段、稳定 ID、引用、公式往返、语义、三分支、三图两表及压缩率复算。

缓存条目同时比较：

- 原始输入 SHA256；
- 当前文件全部直接依赖和必要间接依赖 SHA256；
- schema version；
- semantic profile version；
- validator version；
- generator content version；
- 缓存产物自身 SHA256。

任一项变化都会使当前文件及依赖它的下游文件失效。测试确认：

- 修改 `model_core.yaml` 后，questions 层只重建 `model_core.yaml`、`source_trace.yaml`（2/10），merged 层只重建 `conflict_report.yaml`、`preprocessing_report.md`（2/9）。
- 显式重试 `figure_table_plan.yaml` 后，questions 层只重建目标和 `source_trace.yaml`（2/10），merged 层只重建 registry、conflict report、preprocessing report（3/9）。

## 5. 逐文件验证结果

下表“全部通过”指 YAML 解析、Schema、必填字段、稳定 ID、公式往返、语义完整性和引用路径中所有适用检查均通过；不适用项不作为失败。

| 文件 | 验证结果 |
|---|---|
| questions/q1/question_core.yaml | 全部通过 |
| questions/q1/model_core.yaml | 全部通过 |
| questions/q1/assumptions.yaml | 全部通过 |
| questions/q1/symbols.yaml | 全部通过 |
| questions/q1/algorithm.yaml | 全部通过 |
| questions/q1/result_requirements.yaml | 全部通过 |
| questions/q1/figure_table_plan.yaml | 全部通过 |
| questions/q1/source_trace.yaml | 全部通过 |
| questions/q1/classification_trace.yaml | 全部通过 |
| merged/merge_index.yaml | 全部通过 |
| merged/shared_background.yaml | 全部通过 |
| merged/shared_assumptions.yaml | 全部通过 |
| merged/unified_symbols.yaml | 全部通过 |
| merged/question_dependencies.yaml | 全部通过 |
| merged/figure_table_registry.yaml | 全部通过 |
| merged/conflict_report.yaml | 全部通过 |
| merged/paper_merge_plan.yaml | 全部通过 |

补充结果：

- `questions/q1/derivation_archive.md`：UTF-8、非空、无 Tab 问题。
- `merged/preprocessing_report.md`：UTF-8、非空，且不在默认读取列表。
- 共发现 23 个 `formula_latex`，23/23 使用安全块标量并通过加载—转储—加载往返。
- `question_core.background` 为 0 项，但源稿没有独立“背景”段；题意上下文由 3 个可追溯 task 项保留。merged 的 shared/local background 与 questions 输入严格一致，因此不是无故丢失。
- derivation archive 保留详细推导；未纳入默认读取分子。

## 6. 语义覆盖率

| 验收项 | 命中 | 要求 | 覆盖率 |
|---|---:|---:|---:|
| model_core SPRT 必需 ID | 12 | 12 | 100% |
| algorithm 必需 ID | 8 | 8 | 100% |
| result_requirements 必需 ID | 8 | 8 | 100% |
| 辅助公式/模型特征 | 8 | 8 | 100% |
| reject/accept/continue 分支 | 3 | 3 | 100% |

`merge_index.yaml` 动态发现 q1；单元测试以 q2 调用构建器时得到 q2，没有写死 q1。

## 7. 三图两表接口

- questions `figure_table_plan.yaml`：3 个 figure 接口、2 个 table 接口，全部包含 stable ID、数据文件、必需字段和 source refs。
- merged `figure_table_registry.yaml`：完整继承 3 图 2 表。
- 绘图手可直接按接口读取数据，不需要重新读取原始长文。

## 8. 压缩统计

统一口径使用 UTF-8 实际文本和 Python `len(text)`：

- 分母：原始稿 `D:\QQdownload\第一问_最终建模与推荐图表画图建议.md`
- 原始稿字符数：19,545
- 分子文件：
  - `pipeline/preprocessor_output/questions/q1/model_core.yaml`
  - `pipeline/preprocessor_output/questions/q1/algorithm.yaml`
  - `pipeline/preprocessor_output/questions/q1/result_requirements.yaml`
- 默认读取字符数：18,326
- 比例：`18326 / 19545 = 0.937631`
- 目标：0.60
- compression status：`passed_with_compression_warning`
- warning：`true`
- reason：`formula_dense_content_required_for_correctness`
- removable_redundancy_detected：`false`

比例高于 0.75，但默认读取内容由核心参数、23 个安全公式/算法表达、完整三分支和结果接口构成；未发现可在不破坏正确性及接口完整性的可删除冗余。因此按指令保留内容并发出允许的压缩警告。

## 9. conflicts、retry targets 与未解决问题

- `conflict_report.status`：`not_applicable_single_question`
- conflicts：0
- missing items：0
- 最终强制轮 retry_targets：空
- 最终缓存轮 retry_targets：空
- 未解决的阻断项：0
- 唯一非通过状态：允许的压缩率 warning，原因已明确记录。

## 10. 状态与日志证据

最终最新状态：

- `pipeline/preprocessor_output/stage_status/preprocessing_q1.yaml`
- `pipeline/preprocessor_output/stage_status/preprocessing_merge.yaml`

强制/缓存历史：

- `pipeline/preprocessor_output/stage_status/history/preprocessing_q1_force.yaml`
- `pipeline/preprocessor_output/stage_status/history/preprocessing_merge_force.yaml`
- `pipeline/preprocessor_output/stage_status/history/preprocessing_q1_cache.yaml`
- `pipeline/preprocessor_output/stage_status/history/preprocessing_merge_cache.yaml`

运行日志：

- `pipeline/preprocessor_output/logs/preprocessing_q1_force.log`
- `pipeline/preprocessor_output/logs/preprocessing_merge_force.log`
- `pipeline/preprocessor_output/logs/preprocessing_q1_cache.log`
- `pipeline/preprocessor_output/logs/preprocessing_merge_cache.log`
- `pipeline/preprocessor_output/logs/third_stage_pytest.xml`

以上 6 份状态文件均重新通过 `stage_status` Schema。状态中的输入、依赖、输出、缓存键、日志和压缩分子/分母均使用项目相对路径或 `external_inputs/<文件名>` 外部输入别名；执行命令保留真实源路径用于复现。

## 11. 禁止模块确认

本阶段未修改：

- 代码手；
- 画图手；
- 论文手；
- 原始输入稿（SHA256：`ec92ba37b93b8ac3afcd2eb20ab070ce2c1e15622d1513fc8ef977d214a48220`）；
- 模型计算代码；
- 下游公开接口；
- 与本任务无关的模块。

questions/merged 业务产物只因强制验收被重新生成；第三阶段代码改动限于状态、缓存、依赖哈希、局部重建/重试、压缩统计、强制入口、退出码和对应测试。
