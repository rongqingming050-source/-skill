# 论文手第一版交付清单

**版本：** v1  
**日期：** 2026-07-14  
**状态：** 静态构建完成，尚未进行实战测试

## 最终入口

- `../SKILL.md`：论文手第一版主技能，只保留八项运行流程。

## 知识库

- `../knowledge/book_writing_knowledge.md`：稳定通用写作骨架。
- `../knowledge/award_writing_patterns.md`：跨论文通用、题型、直接证据和反面模式。
- `../knowledge/award_paper_cards/`：115张蒸馏卡，其中18张含269条原始 PDF 直接证据。
- `../knowledge/latex_appendix_code_formatter.md`：LaTeX 附录代码高级排版技能，具备 IDE 级高亮、行号和防溢出功能。

## 模板、记录与追溯

- `../records/award_paper_distillation_progress.md`：处理和补证进度。
- `../inputs/source_manifest.md`：原始输入分组及校验清单入口。
- `../reference_papers/README.md`：当前实际保存的参考 PDF 清单及与来源追溯记录的区别。
- `../templates/latex/main.tex`：可供 Overleaf 使用的 `ctexart` + XeLaTeX 示例工程入口。
- `../../protocols/paper_delivery_manifest.yaml`：论文交付清单协议。

## 完整性摘要

| 项目 | 数量或状态 |
|---|---:|
| 既有蒸馏卡 | 115 |
| 外部原始 PDF 来源追溯记录 | 18 |
| 当前实际保存的参考 PDF | 6（2024 A/B/C、2025 A/B/C） |
| 2023 A/B/C 当前实际保存的 PDF | 0 |
| 补证卡片 | 18 |
| 原始 PDF 直接证据 | 269 |
| 卡片迁移哈希差异 | 0 |
| 技能格式 | 通过静态校验 |
| v1 实战测试 | 未执行 |
| LaTeX 示例工程本机编译 | 未执行；当前环境未安装 XeLaTeX |

## 使用边界

论文手只组织、解释和表达上游已经形成的成果；不重新读题，不选择或修改模型，不编写代码，不重新计算，也不编造数据、结果和验证。材料不足时返回缺失清单。
