from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def compute(x: float, a: float = 2.0, b: float = 1.0) -> float:
    """Implement the confirmed formula y = a*x + b without changing it."""
    return a * x + b


def run(input_path: Path, output_path: Path, diagnostics_path: Path) -> None:
    with input_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    x_values = [float(row["x"]) for row in rows]
    if not x_values:
        raise ValueError("input has no rows")
    if any(value < 0 for value in x_values):
        raise ValueError("confirmed constraint x >= 0 is violated")
    results = [{"x": value, "y": compute(value)} for value in x_values]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["x", "y"])
        writer.writeheader()
        writer.writerows(results)
    diagnostics_path.parent.mkdir(parents=True, exist_ok=True)
    diagnostics = {
        "constraint_checks": [
            {
                "constraint_id": "constraint_q1_nonnegative",
                "status": "passed",
                "statement": "附件中的全部自变量均满足非负约束。",
            }
        ],
        "convergence": {"required": False, "status": "not_applicable"},
        "question_answers": [
            {
                "question_id": "q1",
                "output_ids": ["result_q1"],
                "answer_text": f"在附件给定的 {len(results)} 个点上按已确认公式计算，y 从 {results[0]['y']:g} 增至 {results[-1]['y']:g}。",
                "key_values": [
                    {"label": "最小 y", "value": results[0]["y"], "unit": "m"},
                    {"label": "最大 y", "value": results[-1]["y"], "unit": "m"},
                ],
            }
        ],
    }
    diagnostics_path.write_text(json.dumps(diagnostics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(results)} rows to {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--diagnostics", required=True, type=Path)
    args = parser.parse_args()
    run(args.input, args.output, args.diagnostics)


if __name__ == "__main__":
    main()

