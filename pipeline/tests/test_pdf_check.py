from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

import fitz

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline" / "src"))

from mm_pipeline.latex_check import _compile_latex
from mm_pipeline.pdf_check import run_pdf_check


class PdfCheckTests(unittest.TestCase):
    def _pdf(self, path: Path, *, text: str | None) -> None:
        document = fitz.open()
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)
        document.save(path)
        document.close()

    def test_blank_page_is_blocking_and_normal_page_passes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            task = Path(temp_name) / "task"
            project = task / "paper_stage" / "overleaf"
            project.mkdir(parents=True)
            blank = task / "blank.pdf"
            self._pdf(blank, text=None)
            self.assertEqual(run_pdf_check(task, project, blank)["status"], "failed")
            normal = task / "normal.pdf"
            self._pdf(normal, text="A reproducible mathematical modeling paper page.")
            self.assertIn(run_pdf_check(task, project, normal)["status"], {"passed", "passed_with_warnings"})

    def test_missing_latex_engine_is_blocking(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            task = Path(temp_name) / "task"
            project = task / "paper_stage" / "overleaf"
            project.mkdir(parents=True)
            log_path = task / "paper_stage" / "latex_compile.log"
            with patch("mm_pipeline.latex_check.shutil.which", return_value=None):
                result = _compile_latex(task, project, log_path)
            self.assertEqual(result["status"], "blocked_missing_latex_engine")
            self.assertTrue(result["errors"])

    def test_tectonic_is_only_a_fallback_compile(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            task = Path(temp_name) / "task"
            project = task / "paper_stage" / "overleaf"
            project.mkdir(parents=True)
            (project / "main.tex").write_text("test", encoding="utf-8")
            log_path = task / "paper_stage" / "latex_compile.log"

            def fake_run(command, **kwargs):
                self._pdf(Path(kwargs["cwd"]) / "main.pdf", text="Fallback compile preview")
                return CompletedProcess(command, 0, stdout="", stderr="")

            def fake_which(name: str):
                return "tectonic" if name == "tectonic" else None

            with (
                patch("mm_pipeline.latex_check.shutil.which", side_effect=fake_which),
                patch("mm_pipeline.latex_check.subprocess.run", side_effect=fake_run),
            ):
                result = _compile_latex(task, project, log_path)
            self.assertEqual(result["status"], "compiled_with_fallback")
            self.assertTrue(result["pdf_path"].is_file())


if __name__ == "__main__":
    unittest.main()
