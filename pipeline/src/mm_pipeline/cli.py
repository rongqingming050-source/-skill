from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .common import PipelineError
from .gate import run_input_gate
from .normalization import normalize
from .orchestrator import STAGES, resume_from, run_full
from .revision_check import check_single_file_revision, format_revision_check


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Minimal confirmed-artifact modeling paper delivery pipeline")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="Run the confirmed-input delivery pipeline")
    run.add_argument("--input", required=True, type=Path)
    run.add_argument("--work-dir", required=True, type=Path)
    run.add_argument("--keep-venv", action="store_true")

    normal = commands.add_parser("normalize", help="Run deterministic normalization only")
    normal.add_argument("--input", required=True, type=Path)
    normal.add_argument("--work-dir", required=True, type=Path)
    normal.add_argument("--retry-file", choices=[
        "problem_map.yaml", "model_spec.yaml", "assumptions.yaml", "symbol_table.yaml",
        "algorithm_spec.yaml", "output_requirements.yaml", "verification_spec.yaml", "figure_requirements.yaml",
        "paper_requirements.yaml", "source_trace.yaml", "project_manifest.yaml",
    ])

    gate = commands.add_parser("check-input", help="Run the confirmed-input gate")
    gate.add_argument("--work-dir", required=True, type=Path)

    resume = commands.add_parser("resume", help="Resume from an explicit downstream stage")
    resume.add_argument("--work-dir", required=True, type=Path)
    resume.add_argument("--from-stage", required=True, choices=STAGES)
    resume.add_argument("--keep-venv", action="store_true")

    revision = commands.add_parser(
        "check-revision",
        help="Check a single-file ctexart/XeLaTeX paper revision without generating artifacts",
    )
    revision.add_argument("--tex", required=True, type=Path)
    revision.add_argument(
        "--compile",
        action="store_true",
        help="Compile in an isolated temporary directory and run objective PDF checks",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "run":
            final = run_full(args.input, args.work_dir, keep_venv=args.keep_venv)
            print(f"pipeline completed: {final}")
        elif args.command == "normalize":
            normalize(args.input, args.work_dir, retry_file=args.retry_file)
            print(f"normalization completed: {args.work_dir / 'normalized_package'}")
        elif args.command == "check-input":
            run_input_gate(args.work_dir)
            print("input gate passed")
        elif args.command == "resume":
            final = resume_from(args.work_dir, args.from_stage, keep_venv=args.keep_venv)
            print(f"resume completed: {final}")
        elif args.command == "check-revision":
            result = check_single_file_revision(args.tex, compile_pdf=args.compile)
            print(format_revision_check(args.tex, result))
            return 0 if result.passed else 2
        return 0
    except PipelineError as exc:
        print(f"[{exc.stage}] pipeline stopped", file=sys.stderr)
        for message in exc.messages:
            print(f"- {message}", file=sys.stderr)
        if exc.return_to:
            print(f"return_to: {exc.return_to}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
