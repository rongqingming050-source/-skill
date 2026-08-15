from __future__ import annotations

import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline" / "src"))

from mm_pipeline.reference_policy import (
    bibtex_policy_errors,
    thebibliography_policy_errors,
    validate_reference_config,
)


class ReferencePolicyTests(unittest.TestCase):
    def test_external_cited_reference_is_allowed(self) -> None:
        paper = {
            "background_citation_keys": ["lamport1994"],
            "references": [
                {
                    "key": "lamport1994",
                    "source_kind": "technical",
                    "type": "book",
                    "fields": {"author": "Leslie Lamport", "title": "LaTeX", "year": 1994},
                }
            ],
        }
        self.assertEqual(validate_reference_config(paper), [])

    def test_contest_problem_and_attachment_are_rejected(self) -> None:
        paper = {
            "background_citation_keys": ["problem", "attachment"],
            "references": [
                {
                    "key": "problem",
                    "source_kind": "contest_problem",
                    "fields": {"title": "全国大学生数学建模竞赛题目：B 题"},
                },
                {
                    "key": "attachment",
                    "source_kind": "technical",
                    "fields": {"title": "B 题附件：海水深度数据.xlsx"},
                },
            ],
        }
        joined = "\n".join(validate_reference_config(paper))
        self.assertIn("problem", joined)
        self.assertIn("attachment", joined)
        self.assertIn("不得作为参考文献", joined)

    def test_uncited_reference_is_rejected(self) -> None:
        paper = {
            "background_citation_keys": [],
            "references": [
                {
                    "key": "unused",
                    "source_kind": "external_academic",
                    "fields": {"title": "A Modeling Paper"},
                }
            ],
        }
        self.assertIn("未在正文实际引用", "\n".join(validate_reference_config(paper)))

    def test_bibtex_and_inline_bibliography_receive_the_same_policy(self) -> None:
        bib = """@misc{internal,
  sourcekind = {internal_artifact},
  title = {四问统筹整合稿[内部资料]},
}
"""
        self.assertIn("被禁止", "\n".join(bibtex_policy_errors(bib, ["internal"])))
        tex = r"""
正文引用\cite{problem}。
\begin{thebibliography}{9}
\bibitem{problem}
全国大学生数学建模竞赛题目：B 题.
\end{thebibliography}
"""
        self.assertIn("被禁止", "\n".join(thebibliography_policy_errors(tex)))


if __name__ == "__main__":
    unittest.main()
