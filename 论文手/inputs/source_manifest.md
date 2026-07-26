# 论文手训练原始输入清单

**登记日期：** 2026-07-14  
**保存原则：** 原始输入保留在工作区原位置，不复制、不覆盖；本目录只保存可追溯的路径、大小和 SHA-256 清单。

下表中的“原位置”是历史外部来源位置，不是当前项目内必须存在的运行路径。当前可直接访问的文件应以本目录中的清单、知识库和 `../reference_papers/README.md` 为准。

## 输入分组

| 输入组 | 原位置 | 文件数 | 详细校验清单 | 使用范围 |
|---|---|---:|---|---|
| 初始写作知识源 | 工作区根目录 | 3 | `source_notes_manifest.csv` | 生成稳定骨架 `../knowledge/book_writing_knowledge.md` |
| 优秀论文二次蒸馏源 | `memory/modeling/source_distills/` | 126（115篇论文 + 11个年度索引） | `source_distills_manifest.csv` | 生成115张基础蒸馏卡和跨论文结构证据 |
| 外部原始论文 PDF 来源追溯记录 | `往年数学建模优秀论文/` | 18条记录 | `original_pdf_manifest.csv` | 记录曾用于为18张既有卡补充269条直接证据的外部来源；不表示当前 `reference_papers/` 保存了18个PDF |

## 初始写作知识源

- `mathematical_writing_ai_notes.md`
- `SIAM计算与表达数学建模_AI技能蒸馏.md`
- `数学论文写作_skill.md`

## 边界说明

- 清单中的来源文件不是论文手运行时必须全部读取的材料；运行时以 `../knowledge/book_writing_knowledge.md` 和 `../knowledge/award_writing_patterns.md` 为入口。
- 单篇实例只在需要核对适用条件或反面证据时定向读取，不能替代稳定骨架。
- 本次整理没有修改上述原始输入，也没有重新处理115篇二次蒸馏材料。
- 当前 `../reference_papers/` 实际保存6个PDF：2024 A/B/C和2025 A/B/C各1个；2023 A/B/C目录为空。该运行目录与18条历史来源追溯记录采用不同统计口径。
