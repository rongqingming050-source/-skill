# 国赛优秀论文跨论文写作模式库

> 稳定骨架：`book_writing_knowledge.md`  
> 单篇证据：`award_paper_cards/` 中 115 张蒸馏卡，其中 18 张已补充一等奖原始 PDF 直接证据；处理台账：`../records/award_paper_distillation_progress.md`。

> 数量口径：上述18篇表示历史外部PDF来源追溯与直接证据层，不表示当前 `../reference_papers/` 保存18个PDF；当前实际保存数量见 `../reference_papers/README.md`。

## 1. 本轮结论与证据边界

- 基础轮共处理 2015—2025 年 115 个论文蒸馏文件和 11 个年度索引；本轮没有重跑这 115 篇，只从不同题型选取 18 篇可获得的一等奖原始 PDF 补证，失败 0，待处理 0。
- 2017—2025 年的 91 个来源统一明确过滤摘要修辞、问题重述、章节包装、论文语言和图表美化；2015—2016 年的 24 个来源也未保留原论文页码、摘要原文和图表细节。
- 二次蒸馏层仍只能确认“已有成果可怎样组织成论文”；18 篇原始 PDF 补证层可以确认摘要、章节接口、公式衔接、结果段、图表引用和验证的实际写法，并以页码及公式/图表编号追溯。
- 原始样本没有提供可提升的“全文结论逐问回收”正面共性：18 篇均未设置完整的独立全文结论，只有 1 篇出现分问题局部结论。因此结论骨架继续以 `book_writing_knowledge.md` 为准，不因获奖论文习惯而降级。
- 所有正式模式都服从通用骨架的事实边界、符号一致和禁止编造原则；优秀论文蒸馏不能覆盖这些规则。
- 统一蒸馏模板会制造同质性。只有在 18 篇原始 PDF 中跨年份、跨题型重复且不存在实质冲突的动作，才可标为“较高”；仅有二次蒸馏支持的规则最高仍为“中等”。

## 2. 计数与可信度口径

- **来源论文数**：按独立蒸馏文件计；同一文件对同一模式最多计 1 篇。
- **出现次数**：本轮每张卡对每个抽象动作最多登记 1 次，因此正式模式中通常与来源论文数相同。
- **直接证据**：来源保留了对应任务、目标、验证或风险字段。**结构证据**：可由这些字段安排阅读路径，但没有原论文措辞或版面。
- **原文直接证据**：从一等奖 PDF 逐页核对，并定位到页码、章节、公式、图或表；与二次蒸馏字段分开计数。
- **待观察**：0—1 篇原文直接证据，或存在未消解冲突。**初步**：至少 2 篇。**中等**：至少 3 篇且跨年份或题型重复。**较高**：至少 5 篇原文直接证据、跨年份且无实质冲突；“较高”仍不是事实真理，只表示本样本内重复稳定。

## 3. 通用模式索引

| 模式编号 | 写作环节 | 可执行写作动作 | 适用题型 | 来源论文数 | 出现次数 | 可信度 | 证据性质 |
|---|---|---|---|---:|---:|---|---|
| G-001 | 问题分析 / 全文组织 | 先列输入与输出，再标子问题依赖，最后给全文主线 | 全部题型 | 115 | 115 | 较高 | 二次结构证据；18篇原文均观察到问题或章节接口 |
| G-002 | 模型表达 | 在公式或目标前写用途，后写构造依据与输出关系 | 全部题型 | 115 | 115 | 较高 | 二次字段；18篇原文均有“目的—公式—解释/接口”实例 |
| G-003 | 算法说明 | 把已有求解过程写成阶段链，并标明阶段间中间量 | 全部题型 | 115 | 115 | 较高 | 二次主线字段；18篇原文有阶段或步骤链实例，不评价算法优劣 |
| G-004 | 验证评价 | 按“对象/设置—方法—指标—阈值或结果—支持判断”报告验证 | 全部题型 | 112 | 112 | 较高 | 二次字段；16/18篇原文有完整或接近完整的验证链 |
| G-005 | 结论 / 全文修改 | 把数据、假设、参数和场景风险改写成结论边界 | 全部题型 | 115 | 115 | 中等 | 风险/不适用场景为直接字段；结论措辞为结构推断 |

## 4. 通用模式详细记录

### G-001 先交代交付物与阅读路线

- **写作环节**：问题分析 / 全文组织
- **可执行动作**：列出已有输入和逐问输出；用箭头或短句标明依赖；再进入模型细节。
- **常见反面**：模型名堆在任务前，读者尚不知道模型回答什么。
- **与通用骨架的关系**：补充 `问题分析、全文组织和读者路径` 的实战组织方式，不改变事实边界。
- **来源定位**：§2 任务与题型判断 + §3 建模主线；早期 §1—§2；逐篇来源见 §11 证据台账。
- **来源论文数 / 出现次数**：115 / 115
- **可信度**：较高。二次结构在 115 篇中重复，且 18 篇原文均观察到问题间或章节间的实际接口；不据此反向决定模型。

### G-002 让公式与文字形成前引—表达—后释

- **写作环节**：模型表达
- **可执行动作**：先写该式服务的输出，再给公式或目标，随后解释符号、构造依据和与下一步的接口。
- **常见反面**：只保留公式最小集却没有符号定义，或把蒸馏者判断写成公式成立理由。
- **与通用骨架的关系**：补充 `模型表达、公式与文字衔接、符号一致` 的实战组织方式，不改变事实边界。
- **来源定位**：§5—§7；早期 §3“关键公式最小集”；逐篇来源见 §11 证据台账。
- **来源论文数 / 出现次数**：115 / 115
- **可信度**：较高。18 篇原文均观察到公式前目的句、式后解释或下一步接口中的至少一种，跨年份、跨题型重复。

### G-003 用阶段链说明已有算法

- **写作环节**：算法说明
- **可执行动作**：把来源已有过程压成“输入/目标—阶段动作—中间量—输出—停止或比较”；步骤后补一句意图。
- **常见反面**：扩写代码实现、补造参数和终止条件，或把算法名列表当作算法说明。
- **与通用骨架的关系**：补充 `算法说明；只表达已有成果` 的实战组织方式，不改变事实边界。
- **来源定位**：§3 建模主线 + §10 求解方法；早期 §1—§2；逐篇来源见 §11 证据台账。
- **来源论文数 / 出现次数**：115 / 115
- **可信度**：较高。18 篇原文均可定位到阶段链、步骤链或输入输出接口；规则只约束表达，不补造算法细节。

### G-004 用完整证据链约束验证声明

- **写作环节**：验证评价
- **可执行动作**：先指明验证对象和设置，再报方法、指标、阈值或比较结果，最后只写这些证据能支持的判断。
- **常见反面**：缺少指标或阈值时仍写“模型准确可靠”，或把建议修正写成已实施。
- **与通用骨架的关系**：补充 `验证评价、结果解释、事实边界` 的实战组织方式，不改变事实边界。
- **来源定位**：§8、§11、§12；早期 §4—§5 中的验证/误差线索；逐篇来源见 §11 证据台账。
- **来源论文数 / 出现次数**：112 / 112
- **可信度**：较高。16 篇原文出现可定位的设置、指标、阈值/比较与判断链；另 2 篇只见评价或限制，未计为正面验证实例。

### G-005 把风险写进结论边界

- **写作环节**：结论 / 全文修改
- **可执行动作**：将风险字段按数据、假设、参数、场景分类，在相应结论后写限定条件；不要把风险清单等同于模型失效。
- **常见反面**：结论使用绝对化词语，却不回指验证范围和不适用场景。
- **与通用骨架的关系**：补充 `验证与局限、结论、全文修改` 的实战组织方式，不改变事实边界。
- **来源定位**：§12 建模风险；早期 §5 不适用场景；逐篇来源见 §11 证据台账。
- **来源论文数 / 出现次数**：115 / 115
- **可信度**：中等。跨年份、跨题型重复，但来源经过统一模板重写，且原论文写作表面多数未保留。

## 5. 题型模式索引

| 模式编号 | 适用题型 | 触发条件 | 可执行写作动作 | 来源论文数 | 出现次数 | 来源年份 | 可信度 |
|---|---|---|---|---:|---:|---|---|
| T-01 | 优化 / 决策 | 出现明确决策变量、目标和约束 | 按“决策变量—目标—约束—求解阶段—方案含义—稳定性”说明 | 44 | 44 | 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025 | 中等 |
| T-02 | 预测 / 拟合 | 需要由已有数据给出拟合或外推结果 | 按“数据范围—拟合假设—输出—误差—外推边界”说明 | 21 | 21 | 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2023, 2025 | 中等 |
| T-03 | 几何 / 定位 | 输出依赖坐标、视线、轨迹或空间关系 | 按“坐标对象—几何关系—分情形—边界/退化—结果—几何核验”说明 | 20 | 20 | 2015, 2017, 2021, 2022, 2023, 2024 | 中等 |
| T-04 | 仿真 / 随机 | 结论来自随机过程、重复模拟或离散演化 | 按“状态—更新规则—随机/时间设置—重复次数—分布或稳定性”说明 | 9 | 9 | 2016, 2017, 2018, 2019, 2020, 2023 | 中等 |
| T-05 | 评价 / 分类 | 需要评分、排序、分组或判别 | 按“对象—指标/特征—规则—结果—误判或适用范围”说明 | 9 | 9 | 2015, 2016, 2017, 2018, 2020, 2022 | 中等 |
| T-06 | 机理 / 动力学 | 状态随时间或空间按机理演化 | 按“对象与假设—状态与过程—方程—初边值—标定—验证”说明 | 5 | 5 | 2018, 2019, 2020, 2022, 2024 | 中等 |
| T-07 | 混合 / 其他 | 多类模型或任务通过接口递进 | 先给总路线，再逐层写明各子模型的输入、输出和交接量 | 5 | 5 | 2015, 2016 | 中等 |
| T-08 | 反问题 / 参数估计 | 由观测反推未知参数或隐含状态 | 按“前向关系—观测—偏差—待估量—回代检验”说明 | 2 | 2 | 2015, 2025 | 初步 |

说明：题型由本轮蒸馏卡按主任务粗分，只用于决定表达顺序，不承担读题或模型选择职责。每条题型模式的逐篇来源见 §11。

## 6. 题型模式使用边界

### T-01 优化 / 决策

- **触发条件**：出现明确决策变量、目标和约束。
- **写作动作**：按“决策变量—目标—约束—求解阶段—方案含义—稳定性”说明。
- **不承担的职责**：不判断该题是否应选此类模型，不推导模型，不补代码或新计算。
- **来源论文数 / 出现次数**：44 / 44；来源年份：2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025。
- **可信度**：中等；证据是任务结构重复，原论文具体写法仍未观察。

### T-02 预测 / 拟合

- **触发条件**：需要由已有数据给出拟合或外推结果。
- **写作动作**：按“数据范围—拟合假设—输出—误差—外推边界”说明。
- **不承担的职责**：不判断该题是否应选此类模型，不推导模型，不补代码或新计算。
- **来源论文数 / 出现次数**：21 / 21；来源年份：2015, 2016, 2017, 2018, 2019, 2020, 2021, 2023, 2025。
- **可信度**：中等；证据是任务结构重复，原论文具体写法仍未观察。

### T-03 几何 / 定位

- **触发条件**：输出依赖坐标、视线、轨迹或空间关系。
- **写作动作**：按“坐标对象—几何关系—分情形—边界/退化—结果—几何核验”说明。
- **不承担的职责**：不判断该题是否应选此类模型，不推导模型，不补代码或新计算。
- **来源论文数 / 出现次数**：20 / 20；来源年份：2015, 2017, 2021, 2022, 2023, 2024。
- **可信度**：中等；证据是任务结构重复，原论文具体写法仍未观察。

### T-04 仿真 / 随机

- **触发条件**：结论来自随机过程、重复模拟或离散演化。
- **写作动作**：按“状态—更新规则—随机/时间设置—重复次数—分布或稳定性”说明。
- **不承担的职责**：不判断该题是否应选此类模型，不推导模型，不补代码或新计算。
- **来源论文数 / 出现次数**：9 / 9；来源年份：2016, 2017, 2018, 2019, 2020, 2023。
- **可信度**：中等；证据是任务结构重复，原论文具体写法仍未观察。

### T-05 评价 / 分类

- **触发条件**：需要评分、排序、分组或判别。
- **写作动作**：按“对象—指标/特征—规则—结果—误判或适用范围”说明。
- **不承担的职责**：不判断该题是否应选此类模型，不推导模型，不补代码或新计算。
- **来源论文数 / 出现次数**：9 / 9；来源年份：2015, 2016, 2017, 2018, 2020, 2022。
- **可信度**：中等；证据是任务结构重复，原论文具体写法仍未观察。

### T-06 机理 / 动力学

- **触发条件**：状态随时间或空间按机理演化。
- **写作动作**：按“对象与假设—状态与过程—方程—初边值—标定—验证”说明。
- **不承担的职责**：不判断该题是否应选此类模型，不推导模型，不补代码或新计算。
- **来源论文数 / 出现次数**：5 / 5；来源年份：2018, 2019, 2020, 2022, 2024。
- **可信度**：中等；证据是任务结构重复，原论文具体写法仍未观察。

### T-07 混合 / 其他

- **触发条件**：多类模型或任务通过接口递进。
- **写作动作**：先给总路线，再逐层写明各子模型的输入、输出和交接量。
- **不承担的职责**：不判断该题是否应选此类模型，不推导模型，不补代码或新计算。
- **来源论文数 / 出现次数**：5 / 5；来源年份：2015, 2016。
- **可信度**：中等；证据是任务结构重复，原论文具体写法仍未观察。

### T-08 反问题 / 参数估计

- **触发条件**：由观测反推未知参数或隐含状态。
- **写作动作**：按“前向关系—观测—偏差—待估量—回代检验”说明。
- **不承担的职责**：不判断该题是否应选此类模型，不推导模型，不补代码或新计算。
- **来源论文数 / 出现次数**：2 / 2；来源年份：2015, 2025。
- **可信度**：初步；证据是任务结构重复，原论文具体写法仍未观察。

## 7. 一等奖原论文直接写作模式与待观察项

### 7.1 原文样本索引

| 源编号 | 来源论文卡 | 年份 | 主要题型 |
|---|---|---:|---|
| O01 | `2015-A01_solar_shadow_bfgs_fishschool_perspective.md` | 2015 | 几何定位 / 反问题 |
| O02 | `2015-B01_taxi_cluster_grid_welfare_subsidy.md` | 2015 | 评价 / 优化 |
| O03 | `2016-A01_mooring_extreme_value_static_optimization.md` | 2016 | 机理 / 优化 |
| O04 | `2016-C01_battery_discharge_polynomial_current_coupling.md` | 2016 | 预测 / 拟合 |
| O05 | `2017-A01_ct_single_objective_fbp.md` | 2017 | 几何反演 |
| O06 | `2017-B03_crowdsourcing_biobjective_pricing_bp.md` | 2017 | 评价 / 决策优化 |
| O07 | `2018-A01_high_temperature_clothing_transient_conduction.md` | 2018 | 机理 / 参数反演 |
| O08 | `2018-B01_rgv_state_transition_multistage.md` | 2018 | 仿真 / 调度优化 |
| O09 | `2019-C03_airport_taxi_queueing_monte_carlo.md` | 2019 | 排队 / 随机仿真 |
| O10 | `2020-A01_reflow_profile_optimization_control.md` | 2020 | 机理 / 多目标优化 |
| O11 | `2020-C02_credit_strategy_ensemble_xgboost.md` | 2020 | 评价 / 分类决策 |
| O12 | `2021-B007_c4_pls_uniform_design.md` | 2021 | 实验数据 / 预测拟合 |
| O13 | `2021-C066_procurement_topsis_genetic.md` | 2021 | 评价 / 采购优化 |
| O14 | `2022-B030_drone_bearing_geometric_cases.md` | 2022 | 计算几何 |
| O15 | `2023-C126_vegetable_bayesian_var.md` | 2023 | 预测 / 决策 |
| O16 | `2024-B159_production_decision_dynamic_programming.md` | 2024 | 概率 / 多阶段决策 |
| O17 | `2025-B157_epilayer_thickness_joint_fit.md` | 2025 | 参数反演 |
| O18 | `2025-C023_nipt_mixed_effects.md` | 2025 | 统计分类 / 时点决策 |

### 7.2 可提升的原文直接模式

| 模式编号 | 环节 | AI 可执行写作动作 | 适用题型 | 来源论文 | 来源论文数 | 出现次数 | 可信度 | 常见反面 |
|---|---|---|---|---|---:|---:|---|---|
| D-A-01 | 摘要 | 默认按题号或任务顺序组织；问题高度耦合时可按统一主线合并，但须用显式标签、句首提示或结果清单，使每一问的答案可快速定位 | 全部题型 | O01—O18 | 18 | 18 | 较高 | 机械分段割裂统一主线，或合并后未标出各问出口，评阅者无法逐问核对 |
| D-A-02 | 摘要 | 路线后优先写题目要求的关键数值、方案、比较或误差；纯建模问才用“关系/模型出口”代替数值 | 全部题型 | O01、O03—O18 | 17 | 17 | 较高 | 写“得到最优方案/模型良好”却不交付结果；17篇仅表示至少一问做到了，不表示每问都完整 |
| D-P-01 | 问题分析 / 章节过渡 | 开启后续问题时回指上一问的具体输出，说明本问保留项、新增量和接口，不重述前问推导 | 递进型多问 | O01—O18 | 18 | 18 | 较高 | 只写“在前文基础上”，读者不知道复用了什么 |
| D-M-01 | 模型表达 | 公式前写“为得到什么/解决什么”，式后立即解释符号、方向或下一步用途；公式链按中间量推进 | 全部题型 | O01—O18 | 18 | 18 | 较高 | 连续堆公式，最后集中补符号和用途 |
| D-ALG-01 | 算法说明 | 把已有计算写成“输入—阶段动作—中间量—输出—诊断/停止”；复用步骤给准确章节回指 | 全部题型 | O01—O18 | 18 | 18 | 较高 | 只列软件或算法名，或重复代码实现 |
| D-R-01 | 结果分析 | 至少完成一次“数据/图表读数—同口径比较—机制或业务解释—本问结论”，最优值后逐项核约束 | 全部题型 | O01—O18 | 18 | 18 | 较高 | 只贴表、只报最优值，或把解释写成未经证实的事实 |
| D-FIG-01 | 图表 | 在正文准确指图/表，读取决定性数值或形状，再明确它支持哪个判断；图负责形状、表负责精确交付时要分工 | 全部题型 | O01—O18 | 18 | 18 | 较高 | “如图所示”后不读图；图题、正文指代和图中内容不一致 |
| D-V-01 | 验证评价 | 分开写验证对象、设置、指标、阈值/比较结果和可支持的结论；把扰动范围、数据范围和模型前提写进声明 | 全部题型 | O01、O03—O05、O07—O18 | 16 | 16 | 较高 | 把内部一致、链收敛或样本内拟合直接写成外部准确 |

### 7.3 仍待观察的结论模式

| 候选编号 | 环节 | 候选动作 | 间接支持卡数 | 原文直接证据数 | 可信度 | 当前观察与待补证据 |
|---|---|---|---:|---:|---|---|
| C-C-01 | 全文结论 | 按子问题回收“输出—关键结果—验证证据—适用边界” | 115 | 0 | 待观察 | O01—O18均无完整独立全文结论；需另补真正具有全文结论且可定位的国赛论文 |
| C-C-02 | 分问题小结 | 每问末用数值、显著性或方案动作收束，并为下一问提供接口 | 115 | 1 | 待观察 | 仅O18连续设置分问题局部结论；单篇不足以提升 |
| C-C-03 | 结论边界 | 在回收结论时同步写验证范围、数据范围和失效条件 | 115 | 0 | 待观察 | 18篇多把边界放在“模型评价/缺点”，尚未观察到稳定的结论内整合实例 |

## 8. 跨论文反模式

| 反模式编号 | 不建议的写法 | 风险 | 替代动作 | 适用范围 | 来源论文数 | 出现次数 | 可信度 |
|---|---|---|---|---|---:|---:|---|
| N-001 | 只列模型、算法或函数名 | 读者看不到输入输出、阶段意图和接口 | 改写为“目标—阶段—中间量—输出—验证” | 算法说明 | 115 | 115 | 中等 |
| N-002 | 把风险、蒸馏判断或修正建议写成已验证事实 | 夸大可靠性，越过事实边界 | 分开标注来源事实、蒸馏判断和结构推断 | 结果 / 验证 / 结论 | 115 | 115 | 中等 |
| N-003 | 从二次蒸馏推断摘要、语言、图表或排版优点 | 制造来源没有保留的证据 | 明写“未观察到”，等待原论文补证 | 蒸馏过程 | 115 | 115 | 中等 |
| N-004 | 用模型评价、优缺点、推广或建议替代独立全文结论 | 各问结果、验证和边界没有形成闭环 | 另设全文结论，按题号回收结果，再写证据与边界 | 结论 / 全文组织 | 18 | 18 | 较高；O01—O18原文直接证据 |
| N-005 | 摘要按题号、任务顺序或统一主线组织，却只报方法、不报关键结果 | 结构看似完整，实质仍未回答题目 | 为每一问设置可快速定位的答案，并至少交付题目要求的数值、方案、比较或误差；纯建模问交付明确的模型出口 | 摘要 | 3 | 3 | 中等；O02、O15、O16有明确缺口 |
| N-006 | 不核对摘要、正文、图号、指标名称和结果方向 | 同一论文内部口径冲突，削弱可信度 | 全文修改时建立“摘要—正文—图表—结论”一致性清单逐项回查 | 全文修改 | 8 | 8 | 较高；O01、O06、O08、O09、O11、O12、O15、O18 |

## 9. 与稳定骨架的合并规则

1. 先执行 `book_writing_knowledge.md` 的事实边界、符号一致、公式衔接、图表自解释、验证与局限规则。
2. 再根据本库的 G-001—G-005 安排已有成果的阅读顺序。
3. 只有题型触发条件明确时才使用 T-01—T-08；不得凭写作模板反向决定模型。
4. 摘要、章节/公式过渡、结果、图表和验证可调用 D-A-01—D-V-01；调用时仍要回到对应卡片核对适用题型与反面证据。
5. 全文结论继续使用稳定骨架；不得因18篇样本普遍缺少独立结论而删除结论，也不得把模型评价拼成结论。
6. 原论文中的数值、命名或图号冲突不作为规则内容；先按 N-006 做一致性核查，再决定可否引用。

## 10. 本轮处理状态

| 项目 | 数量 | 状态 |
|---|---:|---|
| 已处理论文蒸馏 | 115 | 完成 |
| 已处理年度索引 | 11 | 完成 |
| 已补证一等奖原始论文 | 18 | 完成 |
| 新增原文直接证据 | 269 | 已写入18张既有卡片 |
| 失败文件 | 0 | 无 |
| 待处理文件 | 0 | 无 |
| 生成最终 SKILL.md | 1 | 已生成论文手第一版；未进行实战测试 |
| 实战测试 | 0 | 未执行 |

## 11. 逐篇证据台账

本节保留115篇二次蒸馏的结构证据台账；18篇原始PDF的直接证据源编号、出现次数和可信度见§7，每条证据的页码、章节、公式或图表编号见对应卡片的“原论文直接证据补充”。每张卡对 G-001、G-002、G-003、G-005 各贡献 1 个结构实例；对 G-004 仅在来源保留验证或误差线索时计数。题型候选按主要题型计 1 次。

| 来源论文卡 | 年份 | 主要题型 | 通用候选 | 题型候选 | 原始蒸馏来源 |
|---|---:|---|---|---|---|
| `award_paper_cards/2015-A01_solar_shadow_bfgs_fishschool_perspective.md` | 2015 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/A01_solar_shadow_bfgs_fishschool_perspective.md` |
| `award_paper_cards/2015-A02_solar_shadow_lm_projection_fit.md` | 2015 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/A02_solar_shadow_lm_projection_fit.md` |
| `award_paper_cards/2015-A03_solar_shadow_multiobjective_multisearch.md` | 2015 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/A03_solar_shadow_multiobjective_multisearch.md` |
| `award_paper_cards/2015-A04_solar_shadow_grid_pso_hough.md` | 2015 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/A04_solar_shadow_grid_pso_hough.md` |
| `award_paper_cards/2015-A05_solar_shadow_ratio_azimuth_hierarchical.md` | 2015 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/A05_solar_shadow_ratio_azimuth_hierarchical.md` |
| `award_paper_cards/2015-A06_solar_shadow_ga_annealing_similarity.md` | 2015 | 反问题 / 参数估计 | G-001、G-002、G-003、G-005、G-004 | T-08 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/A06_solar_shadow_ga_annealing_similarity.md` |
| `award_paper_cards/2015-B01_taxi_cluster_grid_welfare_subsidy.md` | 2015 | 优化 / 决策 | G-001、G-002、G-003、G-005 | T-01 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/B01_taxi_cluster_grid_welfare_subsidy.md` |
| `award_paper_cards/2015-B02_taxi_nearest_radius_scurve_subsidy.md` | 2015 | 混合 / 其他 | G-001、G-002、G-003、G-005、G-004 | T-07 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/B02_taxi_nearest_radius_scurve_subsidy.md` |
| `award_paper_cards/2015-B03_taxi_balance_distance_dynamic_region_subsidy.md` | 2015 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/B03_taxi_balance_distance_dynamic_region_subsidy.md` |
| `award_paper_cards/2015-B04_taxi_fuzzy_regression_difficulty_dynamic_subsidy.md` | 2015 | 评价 / 分类 | G-001、G-002、G-003、G-005 | T-05 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/B04_taxi_fuzzy_regression_difficulty_dynamic_subsidy.md` |
| `award_paper_cards/2015-B05_taxi_waiting_time_floyd_policy.md` | 2015 | 混合 / 其他 | G-001、G-002、G-003、G-005 | T-07 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/B05_taxi_waiting_time_floyd_policy.md` |
| `award_paper_cards/2015-C01_moon_dusk_hour_angle_intersection.md` | 2015 | 混合 / 其他 | G-001、G-002、G-003、G-005、G-004 | T-07 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/C01_moon_dusk_hour_angle_intersection.md` |
| `award_paper_cards/2015-C02_moon_dusk_coordinate_screening.md` | 2015 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2015_cumcm_excellent_papers/C02_moon_dusk_coordinate_screening.md` |
| `award_paper_cards/2016-A01_mooring_extreme_value_static_optimization.md` | 2016 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2016_cumcm_excellent_papers/A01_mooring_extreme_value_static_optimization.md` |
| `award_paper_cards/2016-A02_mooring_force_balance_bisection.md` | 2016 | 混合 / 其他 | G-001、G-002、G-003、G-005、G-004 | T-07 | `memory/modeling/source_distills/2016_cumcm_excellent_papers/A02_mooring_force_balance_bisection.md` |
| `award_paper_cards/2016-A03_mooring_virtual_work_catenary.md` | 2016 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2016_cumcm_excellent_papers/A03_mooring_virtual_work_catenary.md` |
| `award_paper_cards/2016-A04_mooring_weighted_multiobjective_search.md` | 2016 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2016_cumcm_excellent_papers/A04_mooring_weighted_multiobjective_search.md` |
| `award_paper_cards/2016-B01_community_opening_road_stitching_anp.md` | 2016 | 评价 / 分类 | G-001、G-002、G-003、G-005、G-004 | T-05 | `memory/modeling/source_distills/2016_cumcm_excellent_papers/B01_community_opening_road_stitching_anp.md` |
| `award_paper_cards/2016-B02_community_opening_fuzzy_entropy_circuit.md` | 2016 | 评价 / 分类 | G-001、G-002、G-003、G-005、G-004 | T-05 | `memory/modeling/source_distills/2016_cumcm_excellent_papers/B02_community_opening_fuzzy_entropy_circuit.md` |
| `award_paper_cards/2016-B03_community_opening_projection_pursuit_cellular_automata.md` | 2016 | 仿真 / 随机 | G-001、G-002、G-003、G-005、G-004 | T-04 | `memory/modeling/source_distills/2016_cumcm_excellent_papers/B03_community_opening_projection_pursuit_cellular_automata.md` |
| `award_paper_cards/2016-B04_community_opening_fuzzy_entropy_circuit_variant.md` | 2016 | 混合 / 其他 | G-001、G-002、G-003、G-005、G-004 | T-07 | `memory/modeling/source_distills/2016_cumcm_excellent_papers/B04_community_opening_fuzzy_entropy_circuit_variant.md` |
| `award_paper_cards/2016-B05_community_opening_cluster_ahp_vissim.md` | 2016 | 评价 / 分类 | G-001、G-002、G-003、G-005、G-004 | T-05 | `memory/modeling/source_distills/2016_cumcm_excellent_papers/B05_community_opening_cluster_ahp_vissim.md` |
| `award_paper_cards/2016-C01_battery_discharge_polynomial_current_coupling.md` | 2016 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2016_cumcm_excellent_papers/C01_battery_discharge_polynomial_current_coupling.md` |
| `award_paper_cards/2016-C02_battery_discharge_exponential_piecewise.md` | 2016 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2016_cumcm_excellent_papers/C02_battery_discharge_exponential_piecewise.md` |
| `award_paper_cards/2017-A01_ct_single_objective_fbp.md` | 2017 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/A01_ct_single_objective_fbp.md` |
| `award_paper_cards/2017-A02_ct_projection_fitting_morphology.md` | 2017 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/A02_ct_projection_fitting_morphology.md` |
| `award_paper_cards/2017-A03_ct_discrete_rl_filter_reconstruction.md` | 2017 | 评价 / 分类 | G-001、G-002、G-003、G-005、G-004 | T-05 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/A03_ct_discrete_rl_filter_reconstruction.md` |
| `award_paper_cards/2017-A04_ct_nonlinear_optimization_fbp_art.md` | 2017 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/A04_ct_nonlinear_optimization_fbp_art.md` |
| `award_paper_cards/2017-A05_ct_parallel_beam_calibration_fbp.md` | 2017 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/A05_ct_parallel_beam_calibration_fbp.md` |
| `award_paper_cards/2017-B01_crowdsourcing_pricing_attraction_simulation.md` | 2017 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/B01_crowdsourcing_pricing_attraction_simulation.md` |
| `award_paper_cards/2017-B02_crowdsourcing_pricing_isodata_potential.md` | 2017 | 仿真 / 随机 | G-001、G-002、G-003、G-005、G-004 | T-04 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/B02_crowdsourcing_pricing_isodata_potential.md` |
| `award_paper_cards/2017-B03_crowdsourcing_biobjective_pricing_bp.md` | 2017 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/B03_crowdsourcing_biobjective_pricing_bp.md` |
| `award_paper_cards/2017-B04_crowdsourcing_spatiotemporal_matching_roulette.md` | 2017 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/B04_crowdsourcing_spatiotemporal_matching_roulette.md` |
| `award_paper_cards/2017-B05_crowdsourcing_lof_pricing_dbscan.md` | 2017 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/B05_crowdsourcing_lof_pricing_dbscan.md` |
| `award_paper_cards/2017-B06_crowdsourcing_bayes_nash_packaging.md` | 2017 | 评价 / 分类 | G-001、G-002、G-003、G-005、G-004 | T-05 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/B06_crowdsourcing_bayes_nash_packaging.md` |
| `award_paper_cards/2017-B07_crowdsourcing_maxflow_pricing_allocation.md` | 2017 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/B07_crowdsourcing_maxflow_pricing_allocation.md` |
| `award_paper_cards/2017-C01_color_concentration_multiregression.md` | 2017 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/C01_color_concentration_multiregression.md` |
| `award_paper_cards/2017-C02_color_concentration_gray_logit.md` | 2017 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/C02_color_concentration_gray_logit.md` |
| `award_paper_cards/2017-C03_color_concentration_model_selection_mm.md` | 2017 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2017_cumcm_excellent_papers/C03_color_concentration_model_selection_mm.md` |
| `award_paper_cards/2018-A01_high_temperature_clothing_transient_conduction.md` | 2018 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2018_cumcm_excellent_papers/A01_high_temperature_clothing_transient_conduction.md` |
| `award_paper_cards/2018-A02_high_temperature_clothing_heat_equation_chasing.md` | 2018 | 机理 / 动力学 | G-001、G-002、G-003、G-005、G-004 | T-06 | `memory/modeling/source_distills/2018_cumcm_excellent_papers/A02_high_temperature_clothing_heat_equation_chasing.md` |
| `award_paper_cards/2018-A03_high_temperature_clothing_unsteady_conduction_search.md` | 2018 | 仿真 / 随机 | G-001、G-002、G-003、G-005、G-004 | T-04 | `memory/modeling/source_distills/2018_cumcm_excellent_papers/A03_high_temperature_clothing_unsteady_conduction_search.md` |
| `award_paper_cards/2018-B01_rgv_state_transition_multistage.md` | 2018 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2018_cumcm_excellent_papers/B01_rgv_state_transition_multistage.md` |
| `award_paper_cards/2018-B02_rgv_zero_one_planning_heuristic.md` | 2018 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2018_cumcm_excellent_papers/B02_rgv_zero_one_planning_heuristic.md` |
| `award_paper_cards/2018-B03_rgv_eight_step_bundle_strategy.md` | 2018 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2018_cumcm_excellent_papers/B03_rgv_eight_step_bundle_strategy.md` |
| `award_paper_cards/2018-B04_rgv_multi_principle_monte_carlo.md` | 2018 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2018_cumcm_excellent_papers/B04_rgv_multi_principle_monte_carlo.md` |
| `award_paper_cards/2018-C01_member_portrait_kmeans_markov_fpgrowth.md` | 2018 | 评价 / 分类 | G-001、G-002、G-003、G-005、G-004 | T-05 | `memory/modeling/source_distills/2018_cumcm_excellent_papers/C01_member_portrait_kmeans_markov_fpgrowth.md` |
| `award_paper_cards/2018-C02_member_portrait_rfms_mining.md` | 2018 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2018_cumcm_excellent_papers/C02_member_portrait_rfms_mining.md` |
| `award_paper_cards/2018-C03_member_portrait_rfmt_activation.md` | 2018 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2018_cumcm_excellent_papers/C03_member_portrait_rfmt_activation.md` |
| `award_paper_cards/2019-A01_oil_pressure_numerical_simulation.md` | 2019 | 仿真 / 随机 | G-001、G-002、G-003、G-005、G-004 | T-04 | `memory/modeling/source_distills/2019_cumcm_excellent_papers/A01_oil_pressure_numerical_simulation.md` |
| `award_paper_cards/2019-A02_oil_pressure_density_control.md` | 2019 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2019_cumcm_excellent_papers/A02_oil_pressure_density_control.md` |
| `award_paper_cards/2019-A03_oil_pressure_target_search_control.md` | 2019 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2019_cumcm_excellent_papers/A03_oil_pressure_target_search_control.md` |
| `award_paper_cards/2019-B01_concentric_drum_dynamics_quaternion.md` | 2019 | 机理 / 动力学 | G-001、G-002、G-003、G-005、G-004 | T-06 | `memory/modeling/source_distills/2019_cumcm_excellent_papers/B01_concentric_drum_dynamics_quaternion.md` |
| `award_paper_cards/2019-B02_concentric_drum_collision_rotation.md` | 2019 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2019_cumcm_excellent_papers/B02_concentric_drum_collision_rotation.md` |
| `award_paper_cards/2019-B03_concentric_drum_rigidbody_annealing.md` | 2019 | 仿真 / 随机 | G-001、G-002、G-003、G-005、G-004 | T-04 | `memory/modeling/source_distills/2019_cumcm_excellent_papers/B03_concentric_drum_rigidbody_annealing.md` |
| `award_paper_cards/2019-C01_airport_taxi_decision_queue_simulation.md` | 2019 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2019_cumcm_excellent_papers/C01_airport_taxi_decision_queue_simulation.md` |
| `award_paper_cards/2019-C02_airport_taxi_system_simulation.md` | 2019 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2019_cumcm_excellent_papers/C02_airport_taxi_system_simulation.md` |
| `award_paper_cards/2019-C03_airport_taxi_queueing_monte_carlo.md` | 2019 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2019_cumcm_excellent_papers/C03_airport_taxi_queueing_monte_carlo.md` |
| `award_paper_cards/2020-A01_reflow_profile_optimization_control.md` | 2020 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2020_cumcm_excellent_papers/A01_reflow_profile_optimization_control.md` |
| `award_paper_cards/2020-A02_reflow_profile_mechanism_model.md` | 2020 | 机理 / 动力学 | G-001、G-002、G-003、G-005、G-004 | T-06 | `memory/modeling/source_distills/2020_cumcm_excellent_papers/A02_reflow_profile_mechanism_model.md` |
| `award_paper_cards/2020-A03_reflow_profile_heat_equation_model.md` | 2020 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2020_cumcm_excellent_papers/A03_reflow_profile_heat_equation_model.md` |
| `award_paper_cards/2020-B01_desert_game_dp_statistics_static_game.md` | 2020 | 仿真 / 随机 | G-001、G-002、G-003、G-005、G-004 | T-04 | `memory/modeling/source_distills/2020_cumcm_excellent_papers/B01_desert_game_dp_statistics_static_game.md` |
| `award_paper_cards/2020-B02_desert_game_dp_markov_game.md` | 2020 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2020_cumcm_excellent_papers/B02_desert_game_dp_markov_game.md` |
| `award_paper_cards/2020-B03_desert_game_mdp_cooperation_game.md` | 2020 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2020_cumcm_excellent_papers/B03_desert_game_mdp_cooperation_game.md` |
| `award_paper_cards/2020-B04_desert_game_expectation_backtracking_game.md` | 2020 | 仿真 / 随机 | G-001、G-002、G-003、G-005、G-004 | T-04 | `memory/modeling/source_distills/2020_cumcm_excellent_papers/B04_desert_game_expectation_backtracking_game.md` |
| `award_paper_cards/2020-C01_credit_strategy_pca_bp_ga.md` | 2020 | 评价 / 分类 | G-001、G-002、G-003、G-005、G-004 | T-05 | `memory/modeling/source_distills/2020_cumcm_excellent_papers/C01_credit_strategy_pca_bp_ga.md` |
| `award_paper_cards/2020-C02_credit_strategy_ensemble_xgboost.md` | 2020 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2020_cumcm_excellent_papers/C02_credit_strategy_ensemble_xgboost.md` |
| `award_paper_cards/2020-C03_credit_strategy_logistic_planning.md` | 2020 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2020_cumcm_excellent_papers/C03_credit_strategy_logistic_planning.md` |
| `award_paper_cards/2020-C04_credit_strategy_entropy_topsis_raroc.md` | 2020 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2020_cumcm_excellent_papers/C04_credit_strategy_entropy_topsis_raroc.md` |
| `award_paper_cards/2021-A028_fast_rotation_monte_carlo.md` | 2021 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2021_cumcm_excellent_papers/A028_fast_rotation_monte_carlo.md` |
| `award_paper_cards/2021-A115_fast_variable_step_objective.md` | 2021 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2021_cumcm_excellent_papers/A115_fast_variable_step_objective.md` |
| `award_paper_cards/2021-A217_fast_bfgs_monte_carlo.md` | 2021 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2021_cumcm_excellent_papers/A217_fast_bfgs_monte_carlo.md` |
| `award_paper_cards/2021-B007_c4_pls_uniform_design.md` | 2021 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2021_cumcm_excellent_papers/B007_c4_pls_uniform_design.md` |
| `award_paper_cards/2021-B026_c4_two_factor_anova.md` | 2021 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2021_cumcm_excellent_papers/B026_c4_two_factor_anova.md` |
| `award_paper_cards/2021-B050_c4_regression_bpnn.md` | 2021 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2021_cumcm_excellent_papers/B050_c4_regression_bpnn.md` |
| `award_paper_cards/2021-B106_c4_polynomial_orthogonal.md` | 2021 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2021_cumcm_excellent_papers/B106_c4_polynomial_orthogonal.md` |
| `award_paper_cards/2021-C066_procurement_topsis_genetic.md` | 2021 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2021_cumcm_excellent_papers/C066_procurement_topsis_genetic.md` |
| `award_paper_cards/2021-C085_procurement_bilevel_stochastic.md` | 2021 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2021_cumcm_excellent_papers/C085_procurement_bilevel_stochastic.md` |
| `award_paper_cards/2021-C169_procurement_projection_pursuit.md` | 2021 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2021_cumcm_excellent_papers/C169_procurement_projection_pursuit.md` |
| `award_paper_cards/2021-C283_procurement_greedy_inventory.md` | 2021 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2021_cumcm_excellent_papers/C283_procurement_greedy_inventory.md` |
| `award_paper_cards/2022-A001_wave_energy_rk4_genetic.md` | 2022 | 机理 / 动力学 | G-001、G-002、G-003、G-005、G-004 | T-06 | `memory/modeling/source_distills/2022_cumcm_excellent_papers/A001_wave_energy_rk4_genetic.md` |
| `award_paper_cards/2022-A022_wave_energy_steady_state_power.md` | 2022 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2022_cumcm_excellent_papers/A022_wave_energy_steady_state_power.md` |
| `award_paper_cards/2022-A171_wave_energy_laplace_circuit.md` | 2022 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2022_cumcm_excellent_papers/A171_wave_energy_laplace_circuit.md` |
| `award_paper_cards/2022-B030_drone_bearing_geometric_cases.md` | 2022 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2022_cumcm_excellent_papers/B030_drone_bearing_geometric_cases.md` |
| `award_paper_cards/2022-B035_drone_bearing_computational_geometry.md` | 2022 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2022_cumcm_excellent_papers/B035_drone_bearing_computational_geometry.md` |
| `award_paper_cards/2022-B086_drone_bearing_local_adjustment.md` | 2022 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2022_cumcm_excellent_papers/B086_drone_bearing_local_adjustment.md` |
| `award_paper_cards/2022-C155_glass_compositional_decision_tree.md` | 2022 | 评价 / 分类 | G-001、G-002、G-003、G-005、G-004 | T-05 | `memory/modeling/source_distills/2022_cumcm_excellent_papers/C155_glass_compositional_decision_tree.md` |
| `award_paper_cards/2023-A092_heliostat_field_genetic_layout.md` | 2023 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2023_cumcm_excellent_papers/A092_heliostat_field_genetic_layout.md` |
| `award_paper_cards/2023-A127_heliostat_field_honeycomb_rotation.md` | 2023 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2023_cumcm_excellent_papers/A127_heliostat_field_honeycomb_rotation.md` |
| `award_paper_cards/2023-A165_heliostat_field_mechanism_monte_carlo.md` | 2023 | 仿真 / 随机 | G-001、G-002、G-003、G-005、G-004 | T-04 | `memory/modeling/source_distills/2023_cumcm_excellent_papers/A165_heliostat_field_mechanism_monte_carlo.md` |
| `award_paper_cards/2023-A175_heliostat_field_ray_bundle_optimization.md` | 2023 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2023_cumcm_excellent_papers/A175_heliostat_field_ray_bundle_optimization.md` |
| `award_paper_cards/2023-B226_multibeam_lines_greedy_annealing.md` | 2023 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2023_cumcm_excellent_papers/B226_multibeam_lines_greedy_annealing.md` |
| `award_paper_cards/2023-B311_multibeam_overlap_definition.md` | 2023 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2023_cumcm_excellent_papers/B311_multibeam_overlap_definition.md` |
| `award_paper_cards/2023-B477_multibeam_partition_firefly.md` | 2023 | 仿真 / 随机 | G-001、G-002、G-003、G-005、G-004 | T-04 | `memory/modeling/source_distills/2023_cumcm_excellent_papers/B477_multibeam_partition_firefly.md` |
| `award_paper_cards/2023-C050_vegetable_pricing_simulated_annealing.md` | 2023 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2023_cumcm_excellent_papers/C050_vegetable_pricing_simulated_annealing.md` |
| `award_paper_cards/2023-C126_vegetable_bayesian_var.md` | 2023 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2023_cumcm_excellent_papers/C126_vegetable_bayesian_var.md` |
| `award_paper_cards/2023-C228_vegetable_elasticity_lstm_nsga2.md` | 2023 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2023_cumcm_excellent_papers/C228_vegetable_elasticity_lstm_nsga2.md` |
| `award_paper_cards/2023-C235_vegetable_prophet_genetic.md` | 2023 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2023_cumcm_excellent_papers/C235_vegetable_prophet_genetic.md` |
| `award_paper_cards/2024-A016_bench_dragon_geometry.md` | 2024 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/A016_bench_dragon_geometry.md` |
| `award_paper_cards/2024-A053_bench_dragon_objective_optimization.md` | 2024 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/A053_bench_dragon_objective_optimization.md` |
| `award_paper_cards/2024-A163_bench_dragon_path_geometry.md` | 2024 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/A163_bench_dragon_path_geometry.md` |
| `award_paper_cards/2024-A178_bench_dragon_spiral_simulation.md` | 2024 | 几何 / 定位 | G-001、G-002、G-003、G-005、G-004 | T-03 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/A178_bench_dragon_spiral_simulation.md` |
| `award_paper_cards/2024-A242_bench_dragon_dynamic_search.md` | 2024 | 机理 / 动力学 | G-001、G-002、G-003、G-005、G-004 | T-06 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/A242_bench_dragon_dynamic_search.md` |
| `award_paper_cards/2024-B159_production_decision_dynamic_programming.md` | 2024 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/B159_production_decision_dynamic_programming.md` |
| `award_paper_cards/2024-B195_production_decision_multistage_simulation.md` | 2024 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/B195_production_decision_multistage_simulation.md` |
| `award_paper_cards/2024-B196_production_decision_monte_carlo_metaheuristics.md` | 2024 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/B196_production_decision_monte_carlo_metaheuristics.md` |
| `award_paper_cards/2024-C038_crop_strategy_dega_cvar.md` | 2024 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/C038_crop_strategy_dega_cvar.md` |
| `award_paper_cards/2024-C063_crop_strategy_risk_decision.md` | 2024 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/C063_crop_strategy_risk_decision.md` |
| `award_paper_cards/2024-C094_crop_strategy_stochastic_optimization.md` | 2024 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/C094_crop_strategy_stochastic_optimization.md` |
| `award_paper_cards/2024-C234_crop_strategy_genetic_algorithm.md` | 2024 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2024_cumcm_excellent_papers/C234_crop_strategy_genetic_algorithm.md` |
| `award_paper_cards/2025-A196_drone_smoke_strategy.md` | 2025 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2025_cumcm_excellent_papers/A196_drone_smoke_strategy.md` |
| `award_paper_cards/2025-B060_epilayer_thickness_inverse.md` | 2025 | 反问题 / 参数估计 | G-001、G-002、G-003、G-005、G-004 | T-08 | `memory/modeling/source_distills/2025_cumcm_excellent_papers/B060_epilayer_thickness_inverse.md` |
| `award_paper_cards/2025-B157_epilayer_thickness_joint_fit.md` | 2025 | 预测 / 拟合 | G-001、G-002、G-003、G-005、G-004 | T-02 | `memory/modeling/source_distills/2025_cumcm_excellent_papers/B157_epilayer_thickness_joint_fit.md` |
| `award_paper_cards/2025-C023_nipt_mixed_effects.md` | 2025 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2025_cumcm_excellent_papers/C023_nipt_mixed_effects.md` |
| `award_paper_cards/2025-C132_nipt_meta_learning.md` | 2025 | 优化 / 决策 | G-001、G-002、G-003、G-005、G-004 | T-01 | `memory/modeling/source_distills/2025_cumcm_excellent_papers/C132_nipt_meta_learning.md` |

## 12. 更新自检

- [x] 每条正式模式可回到单篇卡和源蒸馏小节。
- [x] 来源论文数与出现次数分开记录。
- [x] 通用、题型、个例和反面写法分开。
- [x] 只有跨年份、跨题型重复的原文直接证据提升为较高可信；单篇习惯仍留在卡内或待观察区。
- [x] 摘要、结果段、图表和验证已由18篇原文补证；全文结论因0篇完整正例继续列为待观察。
- [x] 原论文中的摘要结果缺席、口径冲突、图号错位和结论缺席已单列为反模式，没有因获奖身份弱化。
- [x] 没有复制大段原文，没有混入模型选择、算法设计或代码实现。
- [x] 没有覆盖稳定骨架的事实边界和禁止编造原则。

最近更新：2026-07-14
