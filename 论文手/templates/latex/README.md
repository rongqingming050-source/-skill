# XeLaTeX 单文件修订模板

入口为 `main.tex`，实际交付时复制为 `main_revised.tex`。模板使用 `ctexart`，在 Overleaf 中选择 XeLaTeX 编译器即可；本地命令示例：

```text
xelatex main.tex
xelatex main.tex
```

第二次编译用于更新目录和交叉引用。

单文件修订模式不使用 `\input`、`\include`、`\includegraphics`、独立 `.bib` 或外部代码文件。图形直接用 TikZ/pgfplots 写入主文件，参考文献使用 `thebibliography`，附录代码直接写入 `lstlisting`。参考文献只填写正文实际引用的外部文献；竞赛题目及其附件是题设和数据来源，不得列入参考文献或使用 `\cite` 引用。`sections/` 目录只保留为历史多文件流水线素材，不属于单文件交付。

提交前运行只读检查：

```text
python pipeline/run_pipeline.py check-revision --tex 论文手/templates/latex/main.tex
```

当前工作区在2026-07-22检查时未安装 XeLaTeX，因此仓库内未生成或提交编译产物，也未声称本机编译通过。
