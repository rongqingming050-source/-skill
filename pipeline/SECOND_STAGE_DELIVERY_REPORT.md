# 第二阶段交付报告

日期：2026-07-23

状态：通过

## 1. 输入与范围

- 输入稿：`D:/QQdownload/第一问_最终建模与推荐图表画图建议.md`
- 输入稿 SHA-256：`ec92ba37b93b8ac3afcd2eb20ab070ce2c1e15622d1513fc8ef977d214a48220`
- 处理问题：`q1`
- 输出目录：`pipeline/preprocessor_output/`
- 本阶段仅处理 questions 层生成、merged 层合并、相关验证器兼容性和测试；未改动模型计算、代码手、画图手、论文手或下游公开接口。

## 2. 修改文件

- `pipeline/src/mm_pipeline/preprocessor.py`
  - 拆分拒收/接收计数边界公式的主题与 stable ID。
  - 支持 `\\mu(p_0)`、`\\mu(p_1)`、`E_{p_0}`、`E_{p_1}` 等 ASN 写法，并保留 p0/p1 两条公式。
  - 纳入深层 Wald 上下边界章节，生成 `formula_wald_upper_boundary` 和 `formula_wald_lower_boundary`。
  - 为 dependencies 补 stable ID；修复 source-marked conflict 和 symbol conflict 的非法 ID。
  - 清理未知 TeX/中文符号的 fallback stable ID；修复表接口生成时错误读取 figure-only 的 annotations。
  - 保证重复 objective/constraint stable ID 不会造成结构校验失败。
- `pipeline/src/mm_pipeline/validator.py`
  - 允许 schema 明确声明 `type: null` 的必填字段取 `null`，使 `final_number: null` 按接口约定通过。
  - 将短内容标记限定为整段或独立行，避免长模型文本因包含“如下”被误判为空。
- `pipeline/tests/test_validator.py`
  - 同步 `figure_table_plan` 兼容性夹具的新增必填字段。
- `pipeline/tests/test_preprocessor.py`
  - 新增 SPRT 真实稿件集成测试，覆盖逐文件校验、公式/参数/分支覆盖、图表接口、merged 层和公式往返。
- `pipeline/preprocessor_output/`
  - 生成 q1 questions 层 9 个 YAML/Markdown 输出和 merged 层 8 个 YAML/报告输出。

## 3. 覆盖与接口检查

- SPRT 必需公式：8/8
  - `formula_likelihood_ratio`
  - `formula_wald_upper_boundary`
  - `formula_wald_lower_boundary`
  - `formula_log_likelihood_ratio`
  - `formula_reject_count_boundary`
  - `formula_accept_count_boundary`
  - `formula_asn_at_p0`
  - `formula_asn_at_p1`
- 必需参数：4/4（`p0`、`p1`、`alpha`、`beta`；另含 Wald 的 `A`、`B`）。
- 决策分支：拒收、接收、继续抽样和 `stop_and_output` 均存在。
- 图表接口：3 图、2 表；本地 stable ID 为 `q1_fig_1`–`q1_fig_3`、`q1_tab_1`–`q1_tab_2`。
- 结果要求：8 个 SPRT 必需 stable ID 全部存在。
- 公式往返：YAML dump/reload 后公式文本逐字符一致，无双重反斜杠转义。

## 4. 验证结果

- 预处理器和验证器 AST 语法检查：通过。
- `MPLBACKEND=Agg python -m pytest pipeline/tests`：49 passed。
- questions/merged 层结构化 YAML：17 个文件全部通过第一阶段 `validate_structure`；model、algorithm、result_requirements 额外通过 `sprt_acceptance_sampling` 语义校验。
- q1 预处理 stage status：`passed`。
- merged 预处理 stage status：`passed`。

## 5. warnings、conflicts、retry_targets、未解决问题

- warnings：无。
- conflicts：0；单问题状态为 `not_applicable_single_question`。
- missing_items：0。
- retry_targets：无；q1 的 `question_core.yaml` 因已存在且验证通过而按增量策略跳过重写，其余文件重新生成并验证。
- `final_number` 保持 `null`，这是图表编号留给后续论文阶段的既定接口，不是缺失错误。

仓库级 `python -m pytest` 仍会触碰本阶段之外的两个环境问题：交付物测试缺少 `pulp`，示例目录有同名 `test_main` 的 pytest 收集冲突。它们不影响 `pipeline/tests`；绘图测试在 `MPLBACKEND=Agg` 下已通过。

## 6. 交付边界

输出仍需由后续代码、画图和论文阶段消费；本阶段没有补写模型计算结果、最终图号、最终论文或任何未在源稿中给出的数值。
