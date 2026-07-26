# 小问稿预处理器补充修复验收报告

日期：2026-07-24  
范围：第三阶段成果上的定点补充修复，未重写已通过的 stage status、缓存版本、依赖哈希、局部失效、强制重跑、CLI 退出码和既有业务抽取链。

## 1. 本次补充内容

- 增加默认读取内容审计：直接读取 3 个默认 YAML 的 UTF-8 实际文件文本，用 Python `len(text)` 计数；分别记录模型、算法、结果接口的字符数、比例、内容分解、语义重复证据和审计方法。
- 增加严格公式往返审计：保留生成器内存中的原始公式字符串，写入 YAML 后用 `yaml.safe_load` 读取并逐字符比较；只允许 CRLF/LF 归一化。
- 增加 `formula_ref` 连接逻辑：只有算法公式与 `model_core` 完整公式精确一致时才删除重复公式并保留引用；不存在安全重复时不强行压缩。
- 背景字段统一为 `value / value_status / reason / source_trace`。实际 q1 从“问题分析”和“题目条件说明”抽取 27 条背景事实；真正缺失时输出 `value: null`，不再输出空列表冒充成功抽取。
- 合并层支持动态 qN 图表 ID、中文小问依赖编号规范化，以及参数值、假设、符号、单位、字段定义、接口和依赖语义冲突检测。冲突只记录，不自动改名或覆盖。

## 2. 真实 q1 工作区验收

输出目录：`pipeline/preprocessor_output`

| 命令 | 结果 | 生成/复用 | 退出码 |
|---|---|---:|---:|
| q1 `--force` | executed / passed_with_compression_warning | 10 / 0 | 0 |
| merge `--force` | executed / passed_with_compression_warning | 9 / 0 | 0 |
| q1 普通运行 | up_to_date / passed_with_compression_warning | 0 / 10 | 0 |
| merge 普通运行 | up_to_date / passed_with_compression_warning | 0 / 9 | 0 |

缓存运行未改写业务输出文件；状态历史和日志位于 `pipeline/preprocessor_output/stage_status/` 与 `pipeline/preprocessor_output/logs/`。

## 3. 压缩审计证据

- 原始输入：19,545 chars。
- 默认读取：18,326 chars。
- 压缩比：0.937631。
- 第三阶段基线：0.937631；本次没有删除任何必要公式、参数、决策规则或结果接口，因此比例保持不变。
- `paper_master_default_read` 与 `implementation_default_read` 当前均保留 `model_core.yaml`、`algorithm.yaml`、`result_requirements.yaml`；算法暂不能从默认实现读取中移除。
- `removable_redundancy_detected: false`，`removable_character_estimate: 0`。
- 高于 0.75 的比例由内容证据支撑，状态为 `passed_with_compression_warning`；若缺少审计，状态会是 `needs_revision`。

q1 三个默认读取文件的实际字符数：

| 文件 | chars |
|---|---:|
| `questions/q1/model_core.yaml` | 11,391 |
| `questions/q1/algorithm.yaml` | 4,376 |
| `questions/q1/result_requirements.yaml` | 2,559 |

内容分解：

```yaml
yaml_structure_characters: 12542
formula_characters: 971
description_characters: 1599
source_trace_characters: 2748
repeated_formula_characters: 0
repeated_parameter_characters: 0
repeated_explanation_characters: 0
interface_definition_characters: 466
```

语义比较计数：stable IDs 29、公式 23、参数定义 6、参数含义 6、参数单位 6、source trace 条目 222、接口条目 24。发现 5 组重复 source-trace 值，但没有将其误判为可删除的长源文或模型冗余。

审计文件：

- `pipeline/preprocessor_output/audits/q1_default_read_audit.yaml`
- `pipeline/preprocessor_output/audits/merged_default_read_audit.yaml`

## 4. 公式与背景验收

- `q1_formula_round_trip_audit.yaml`：23 个公式，23 个精确匹配，0 个失败。
- 审计字段包含 stable ID、字段路径、原始 SHA-256、加载后 SHA-256、精确匹配标志和允许的换行归一化。
- 公式变异测试会被审计检测，证明审计不是从变异后的 YAML 重新伪造“原文”。
- q1 `question_core.background.value_status: extracted`，抽取 27 条，来源覆盖 `1. 问题分析` 和 `2. 题目条件说明`。
- 缺失背景的 schema/test 使用 `value: null`、`value_status: not_present_in_source`、原因和 source trace 的统一结构。

## 5. 双小问真实合并验收

夹具：`pipeline/tests/fixtures/two_question_merge/fixture_spec.yaml`  
验收测试：`test_true_two_question_merge_conflicts_and_interfaces`

测试以同一份真实交接稿分别生成 q1、q2，再只在夹具中注入跨问语义差异，确认：

- `merge_index` 动态发现 q1、q2；
- 相同公共假设才进入 shared assumptions，矛盾假设留在 question-specific；
- 相同符号可合并；同符号不同含义不覆盖；同含义不同符号记录 alias 但不改名；
- 参数不同取值、单位冲突、字段定义冲突和依赖语义冲突全部进入 `conflict_report`；
- q1 输出到 q2 输入的兼容接口不误报；不兼容接口记录字段/单位冲突；
- q1/q2 图表注册表保留独立的 `q1_fig_*`、`q2_fig_*` ID；
- 多问冲突状态为 `requires_user_confirmation`，不再使用 `not_applicable_single_question`。

覆盖的冲突类型：

`symbol_meaning_conflict`、`parameter_value_conflict`、`assumption_conflict`、`dependency_semantic_conflict`、`unit_conflict`、`field_definition_conflict`。

## 6. 测试与文件边界

- 完整测试：62 passed。
- 双问夹具测试：passed。
- q1 force/cache 与 merge force/cache：全部退出码 0。
- 新增/修改主要文件：`preprocessor.py`、`preprocessor_state.py`、相关 schemas、`test_preprocessor.py`、`test_validator.py`、双问夹具和本报告。
- 未修改原始输入稿、代码手、绘图手、论文手、模型计算代码、业务参数/公式/决策规则/结果以及下游公开接口。

剩余事项仅是比例警告：默认读取内容较公式密集，当前没有可在不损失独立实现能力的前提下安全删除的内容；后续若要继续压缩，必须先经过同一套审计并保留公式/接口/source trace 证据。
