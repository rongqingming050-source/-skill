from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from mm_pipeline.revision_check import check_single_file_revision


ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "论文手" / "templates" / "latex" / "main.tex"


class SingleFileRevisionCheckTests(unittest.TestCase):
    def test_repository_template_passes(self) -> None:
        result = check_single_file_revision(TEMPLATE)
        self.assertTrue(result.passed, result.errors)

    def test_forbidden_external_assets_and_conclusion_are_rejected(self) -> None:
        source = TEMPLATE.read_text(encoding="utf-8")
        source = source.replace(
            r"\section{模型检验与评价}",
            "\n".join(
                (
                    r"\input{sections/result}",
                    r"\includegraphics{figure.png}",
                    r"\bibliography{references}",
                    r"\section{结论}",
                    r"\section{模型检验与评价}",
                )
            ),
        )
        with tempfile.TemporaryDirectory() as temp_name:
            tex_path = Path(temp_name) / "main_revised.tex"
            tex_path.write_text(source, encoding="utf-8")
            result = check_single_file_revision(tex_path)

        self.assertFalse(result.passed)
        joined = "\n".join(result.errors)
        self.assertIn(r"\input", joined)
        self.assertIn("外部图片", joined)
        self.assertIn("独立 .bib", joined)
        self.assertIn("结论", joined)

    def test_abstract_and_appendix_rules_are_enforced(self) -> None:
        source = TEMPLATE.read_text(encoding="utf-8")
        source = source.replace(
            "\n".join(
                (
                    r"\begin{abstract}",
                    r"\setlength{\parindent}{2em}",
                    r"\setlength{\parskip}{0pt}",
                )
            ),
            "\n".join(
                (
                    r"\begin{abstract}",
                    r"\setlength{\parindent}{0pt}",
                    r"\setlength{\parskip}{0pt}",
                )
            ),
            1,
        )
        source = source.replace(
            r"\begin{lstlisting}[caption={核心计算程序},label={lst:core}]",
            r"\begin{minted}{python}",
        )
        source = source.replace(r"\end{lstlisting}", r"\end{minted}")
        with tempfile.TemporaryDirectory() as temp_name:
            tex_path = Path(temp_name) / "main_revised.tex"
            tex_path.write_text(source, encoding="utf-8")
            result = check_single_file_revision(tex_path)

        self.assertFalse(result.passed)
        joined = "\n".join(result.errors)
        self.assertIn("首行缩进 2em", joined)
        self.assertIn("minted", joined)
        self.assertIn("lstlisting", joined)

    def test_forced_page_layout_is_reported_as_warning(self) -> None:
        source = TEMPLATE.read_text(encoding="utf-8").replace(
            r"\section{问题三：[模型名称]与[任务]}",
            "\n".join(
                (
                    r"\clearpage",
                    r"\begin{figure}[H]",
                    r"\centering",
                    r"\caption{示意图}",
                    r"\end{figure}",
                    r"\FloatBarrier",
                    r"\section{问题三：[模型名称]与[任务]}",
                )
            ),
        )
        with tempfile.TemporaryDirectory() as temp_name:
            tex_path = Path(temp_name) / "main_revised.tex"
            tex_path.write_text(source, encoding="utf-8")
            result = check_single_file_revision(tex_path)

        self.assertTrue(result.passed, result.errors)
        joined = "\n".join(result.warnings)
        self.assertIn("[H]", joined)
        self.assertIn("clearpage", joined)

    def test_unblocked_float_before_problem_section_is_rejected(self) -> None:
        source = TEMPLATE.read_text(encoding="utf-8").replace(
            "\n".join(
                (
                    r"\end{table}",
                    "",
                    r"\FloatBarrier",
                    "",
                    r"\section{问题一：[模型名称]与[任务]}",
                )
            ),
            "\n".join(
                (
                    r"\end{table}",
                    "",
                    r"\section{问题一：[模型名称]与[任务]}",
                )
            ),
            1,
        )
        with tempfile.TemporaryDirectory() as temp_name:
            tex_path = Path(temp_name) / "main_revised.tex"
            tex_path.write_text(source, encoding="utf-8")
            result = check_single_file_revision(tex_path)

        self.assertFalse(result.passed)
        joined = "\n".join(result.errors)
        self.assertIn(r"\FloatBarrier", joined)
        self.assertIn("不得进入下一问题章节", joined)


if __name__ == "__main__":
    unittest.main()
