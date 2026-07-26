# 最小流水线实施报告

## 实施范围

本次只新增文件驱动的最小闭环，复用现有代码手、画图手和论文手。主控不读题建模、不修改已确认模型、不自动修复阶段内容，也未创建新的 subagent。

## 新增文件

- 入口与文档：`pipeline/run_pipeline.py`、`pipeline/README.md`、`pipeline/requirements.txt`。
- 流水线实现：`pipeline/src/mm_pipeline/` 下的 `common.py`、`normalization.py`、`gate.py`、`code_stage.py`、`executor.py`、`review.py`、`plotting.py`、`paper.py`、`consistency.py`、`latex_check.py`、`orchestrator.py`、`cli.py`。
- 协议模板：`protocols/stage_status.yaml`、`protocols/consistency_issue.yaml`。
- 测试：`pipeline/tests/test_pipeline.py`。
- 最小示例：`pipeline/examples/minimal/input_bundle.yaml`、`source/`、`attachments/`、`code_seed/`。
- 实际示例输出：`pipeline/examples/minimal/demo_run/`，其中 `final_output/` 可整体上传 Overleaf。

## 修改文件

- `README.md`、`project.example.yaml`：说明最小流水线入口、边界与配置。
- `代码手/SKILL.md`：补充隔离执行交付结构，禁止默认商业依赖并要求开源替代。
- `画图手/SKILL.md`：补充正式 PDF/PNG、绘图脚本和数据哈希清单。
- `论文手/SKILL.md`：补充最终 Overleaf 目录、摘要最后生成和错误回退约束。

## 问题处理

1. 增量标准化严格按核心文件、派生文件两阶段逐个原子写入；每个 YAML 写入后重新解析和检查字段。已有成功文件再次运行时跳过，单文件可用 `--retry-file` 重试。
2. 输入门检查逐问映射、变量单位、LaTeX 括号、目标/公式/约束、算法入口、来源文件、逐问输出、来源引用、冲突和无来源推断；失败更新 `normalization_report.md` 并停止。
3. 代码阶段复制已确认实现，输出固定目录、依赖报告和代码清单；不生成求解逻辑，也不改模型。
4. 执行器创建每任务虚拟环境，记录安装日志、stdout、stderr、退出码、超时和尝试次数；失败返回代码手，同一失败任务复用环境，超限返回主控。
5. 结果审查覆盖文件存在性、CSV/JSON 解析、NaN/无穷值、约束、收敛、逐问答案和公式实现映射。
6. 正式绘图只读取审核通过的 CSV/JSON，复用现有折线图模板，输出 PDF、PNG、脚本、任务规格和带源哈希的图表清单；不使用调试图。
7. 论文阶段生成 `ctexart` 多章节工程、公式、三线表、PDF 图引用、交叉引用、BibTeX 和 `listings` 代码附录；摘要最后写入。
8. 一致性检查按原题、模型、代码、结果、图表、论文核对题号、ID 和文件哈希；代码结果变化会使审查、图表和论文失效，并生成结构化问题单。
9. LaTeX 检查覆盖花括号、环境、相对路径、图表公式引用、文献键和特殊字符；在临时目录调用 XeLaTeX，不向正式工程交付论文 PDF。

## 测试结果

- `python -m unittest discover -s pipeline/tests -v`：4 项全部通过。
- 覆盖：增量文件不重写、冲突停门、执行失败返回代码手且复用环境、端到端闭环、代码结果变化后的下游失效路由。
- 端到端命令已成功执行，所有十个阶段状态均为 `passed`，最终工程位于 `pipeline/examples/minimal/demo_run/final_output/`。
- 三个修改后的 `SKILL.md` 已通过 `skill-creator/scripts/quick_validate.py` 校验。

## LaTeX 编译状态

本机没有 XeLaTeX、latexmk 和 BibTeX。静态 LaTeX 检查通过；真实编译未执行，状态明确记录为 `skipped_missing_xelatex`。没有声称编译通过，需在 Overleaf 选择 XeLaTeX 后完成编译。

## 尚存边界

- 内置正式绘图适配器目前只覆盖折线图；其他图型需由现有画图手补充适配后，从 plotting 阶段续跑。
- 主控不调用 LLM，也不把自由文本自动推断成模型；输入必须先由用户或外部 AI 确认并结构化。
- 流水线只做校验和路由，不实现自动代码修复、自动论文修补或反馈自循环。这是有意保留的系统边界。

