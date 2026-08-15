from __future__ import annotations

import ast
import csv
import json
import math
from pathlib import Path
from typing import Any, Callable

from .common import load_yaml, relative_to


PROFILE_REQUIREMENTS: dict[str, dict[str, str]] = {
    "optimization": {
        "objective_recalculation": "blocking",
        "constraint_feasibility": "blocking",
        "baseline_comparison": "warning",
        "convergence": "warning",
    },
    "prediction": {
        "data_split": "blocking",
        "metric_recalculation": "blocking",
        "residual_or_cross_validation": "warning",
    },
    "classification": {
        "data_split": "blocking",
        "metric_recalculation": "blocking",
        "confusion_or_cross_validation": "warning",
    },
    "stochastic": {
        "random_seed": "blocking",
        "repeated_runs": "warning",
        "uncertainty_interval": "warning",
    },
    "timeseries": {
        "temporal_split": "blocking",
        "metric_recalculation": "blocking",
        "residual_autocorrelation": "warning",
    },
    "differential_equation": {
        "initial_boundary_conditions": "blocking",
        "discretization_error": "warning",
        "stability_or_conservation": "warning",
    },
    "evaluation": {
        "direction_normalization": "blocking",
        "weight_sum": "blocking",
        "ranking_stability": "warning",
    },
    "sensitivity": {
        "parameter_range": "blocking",
        "perturbation_results": "blocking",
        "validity_boundary": "warning",
    },
}


_BINARY_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: lambda left, right: left + right,
    ast.Sub: lambda left, right: left - right,
    ast.Mult: lambda left, right: left * right,
    ast.Div: lambda left, right: left / right,
    ast.Pow: lambda left, right: left**right,
    ast.Mod: lambda left, right: left % right,
}
_UNARY_OPERATORS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: lambda value: value,
    ast.USub: lambda value: -value,
}
_FUNCTIONS: dict[str, Callable[..., float]] = {
    "abs": abs,
    "sqrt": math.sqrt,
    "exp": math.exp,
    "log": math.log,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
}


class VerificationExpressionError(ValueError):
    pass


def _evaluate_node(node: ast.AST, values: dict[str, float]) -> float:
    if isinstance(node, ast.Expression):
        return _evaluate_node(node.body, values)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Name):
        if node.id not in values:
            raise VerificationExpressionError(f"表达式字段不存在: {node.id}")
        return float(values[node.id])
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        return _BINARY_OPERATORS[type(node.op)](
            _evaluate_node(node.left, values), _evaluate_node(node.right, values)
        )
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate_node(node.operand, values))
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in _FUNCTIONS
        and not node.keywords
    ):
        return float(_FUNCTIONS[node.func.id](*[_evaluate_node(arg, values) for arg in node.args]))
    raise VerificationExpressionError(f"表达式包含不允许的语法: {type(node).__name__}")


def evaluate_expression(expression: str, values: dict[str, Any]) -> float:
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise VerificationExpressionError(f"表达式无法解析: {expression}") from exc
    numeric: dict[str, float] = {}
    for key, value in values.items():
        try:
            numeric[str(key)] = float(value)
        except (TypeError, ValueError):
            continue
    result = _evaluate_node(tree, numeric)
    if not math.isfinite(result):
        raise VerificationExpressionError(f"表达式结果不是有限数: {expression}")
    return result


def _load_records(path: Path, format_name: str) -> list[dict[str, Any]]:
    if format_name == "csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            records = list(csv.DictReader(handle))
    elif format_name == "json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, list):
            records = payload
        elif isinstance(payload, dict) and isinstance(payload.get("records"), list):
            records = payload["records"]
        elif isinstance(payload, dict):
            records = [payload]
        else:
            records = []
    else:
        records = []
    if not records or not all(isinstance(item, dict) for item in records):
        raise ValueError(f"验证输入没有可用记录: {path}")
    return records


def _tolerance(spec: dict[str, Any], reference: float) -> float:
    tolerance = spec.get("tolerance") or {}
    absolute = float(tolerance.get("absolute") or 0.0)
    relative = float(tolerance.get("relative") or 0.0)
    return absolute + relative * max(abs(reference), 1.0)


def _relation(left: float, operator: str, right: float, tolerance: float) -> tuple[bool, float]:
    if operator in {"==", "="}:
        violation = abs(left - right)
        return violation <= tolerance, violation
    if operator == "<=":
        violation = max(0.0, left - right)
        return violation <= tolerance, violation
    if operator == "<":
        violation = max(0.0, left - right)
        return left < right + tolerance, violation
    if operator == ">=":
        violation = max(0.0, right - left)
        return violation <= tolerance, violation
    if operator == ">":
        violation = max(0.0, right - left)
        return left > right - tolerance, violation
    raise ValueError(f"不支持的关系运算符: {operator}")


def _path_value(payload: Any, dotted_path: str) -> Any:
    current = payload
    for part in dotted_path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
            current = current[int(part)]
        else:
            raise KeyError(dotted_path)
    return current


def _check_row_relation(check: dict[str, Any], records: list[dict[str, Any]]) -> dict[str, Any]:
    left_expression = str(check["left_expression"])
    right_expression = str(check["right_expression"])
    operator = str(check["operator"])
    failures: list[dict[str, Any]] = []
    max_violation = 0.0
    for index, row in enumerate(records, start=1):
        left = evaluate_expression(left_expression, row)
        right = evaluate_expression(right_expression, row)
        passed, violation = _relation(left, operator, right, _tolerance(check, right))
        max_violation = max(max_violation, violation)
        if not passed and len(failures) < 10:
            failures.append({"row": index, "left": left, "right": right, "violation": violation})
    return {
        "status": "failed" if failures else "verified",
        "observed": {"row_count": len(records), "max_violation": max_violation, "failures": failures},
        "independent_implementation": True,
    }


def _check_aggregate_relation(check: dict[str, Any], records: list[dict[str, Any]]) -> dict[str, Any]:
    values = [evaluate_expression(str(check["expression"]), row) for row in records]
    reducer = str(check.get("aggregate", "mean"))
    reducers: dict[str, Callable[[list[float]], float]] = {
        "min": min,
        "max": max,
        "sum": sum,
        "mean": lambda items: sum(items) / len(items),
        "count": lambda items: float(len(items)),
    }
    if reducer not in reducers:
        raise ValueError(f"不支持的聚合方式: {reducer}")
    observed = float(reducers[reducer](values))
    expected = float(check["expected_value"])
    passed, violation = _relation(
        observed, str(check["operator"]), expected, _tolerance(check, expected)
    )
    return {
        "status": "verified" if passed else "failed",
        "observed": {"value": observed, "expected": expected, "violation": violation},
        "independent_implementation": True,
    }


def _check_evidence_presence(task_root: Path, check: dict[str, Any]) -> dict[str, Any]:
    raw_path = str(check.get("evidence_file") or "")
    path = task_root / "code_stage" / raw_path
    if not raw_path or not path.is_file():
        return {
            "status": "unverified",
            "observed": {"missing_evidence_file": raw_path or None},
            "independent_implementation": False,
        }
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
    elif path.suffix.lower() in {".yaml", ".yml"}:
        payload = load_yaml(path)
    else:
        payload = {"file_exists": True}
    missing: list[str] = []
    for dotted in check.get("required_paths", []):
        try:
            value = _path_value(payload, str(dotted))
            if value is None or value == "" or value == []:
                missing.append(str(dotted))
        except KeyError:
            missing.append(str(dotted))
    return {
        "status": "unverified" if missing else "partially_verified",
        "observed": {
            "evidence_file": relative_to(path, task_root),
            "missing_paths": missing,
            "reason": "仅核对证据存在性，未独立复算" if not missing else "证据字段不完整",
        },
        "independent_implementation": False,
    }


def _missing_result(check: dict[str, Any], message: str) -> dict[str, Any]:
    return {
        **check,
        "status": "unverified",
        "observed": {"error": message},
        "independent_implementation": False,
    }


def _overall_status(checks: list[dict[str, Any]]) -> str:
    blocking = [item for item in checks if item.get("severity", "blocking") == "blocking"]
    if any(item["status"] == "failed" for item in blocking):
        return "failed"
    if any(item["status"] in {"unverified", "partially_verified"} for item in blocking):
        return "unverified"
    nonblocking = [item for item in checks if item.get("severity", "blocking") != "blocking"]
    if any(item["status"] in {"failed", "unverified", "partially_verified"} for item in nonblocking):
        return "partially_verified"
    return "verified"


def run_verification(task_root: Path) -> dict[str, Any]:
    package = task_root / "normalized_package"
    spec = load_yaml(package / "verification_spec.yaml")
    models = load_yaml(package / "model_spec.yaml")["models"]
    manifest = load_yaml(task_root / "code_stage" / "code_manifest.yaml")
    outputs = {item["output_id"]: item for item in manifest["result_files"]}
    results: list[dict[str, Any]] = []
    covered_artifacts: set[str] = set()
    evidence_by_model: dict[str, set[str]] = {}

    for check in spec.get("checks", []):
        record = {**check}
        if check.get("check_type") != "not_applicable":
            covered_artifacts.update(str(item) for item in check.get("covers", []))
        if check.get("model_id") and check.get("evidence_type"):
            evidence_by_model.setdefault(str(check["model_id"]), set()).add(str(check["evidence_type"]))
        check_type = check.get("check_type")
        try:
            if check_type == "not_applicable":
                outcome = {
                    "status": "not_applicable",
                    "observed": {"reason": check.get("reason")},
                    "independent_implementation": True,
                }
            elif check_type == "evidence_presence":
                outcome = _check_evidence_presence(task_root, check)
            else:
                output_id = str(check.get("output_id") or "")
                output = outputs.get(output_id)
                if not output:
                    results.append(_missing_result(record, f"未知结果文件: {output_id}"))
                    continue
                path = task_root / "code_stage" / output["path"]
                records = _load_records(path, output["format"])
                if check_type == "row_relation":
                    outcome = _check_row_relation(check, records)
                elif check_type == "aggregate_relation":
                    outcome = _check_aggregate_relation(check, records)
                else:
                    results.append(_missing_result(record, f"未知验证类型: {check_type}"))
                    continue
                outcome["source_file"] = relative_to(path, task_root)
        except (OSError, ArithmeticError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            outcome = {
                "status": "unverified",
                "observed": {"error": str(exc)},
                "independent_implementation": False,
            }
        results.append({**record, **outcome})

    required_artifacts = {
        str(item[id_key])
        for model in models
        for key, id_key in (
            ("formulas", "formula_id"),
            ("constraints", "constraint_id"),
            ("objectives", "objective_id"),
        )
        for item in model.get(key, [])
    }
    for artifact_id in sorted(required_artifacts - covered_artifacts):
        results.append(
            {
                "check_id": f"missing_verification_{artifact_id}",
                "check_type": "coverage",
                "severity": "blocking",
                "covers": [artifact_id],
                "status": "unverified",
                "observed": {"error": f"核心公式、目标或约束 {artifact_id} 没有独立验证项"},
                "independent_implementation": False,
            }
        )

    for model in models:
        model_id = str(model["model_id"])
        available = evidence_by_model.get(model_id, set())
        for profile in model.get("evidence_profiles", []):
            requirements = PROFILE_REQUIREMENTS.get(str(profile), {})
            for evidence_type, severity in requirements.items():
                if evidence_type in available:
                    continue
                results.append(
                    {
                        "check_id": f"missing_{model_id}_{evidence_type}",
                        "model_id": model_id,
                        "check_type": "profile_evidence",
                        "evidence_profile": profile,
                        "evidence_type": evidence_type,
                        "severity": severity,
                        "status": "unverified",
                        "observed": {"error": f"证据配置 {profile} 缺少 {evidence_type}"},
                        "independent_implementation": False,
                    }
                )

    overall = _overall_status(results)
    return {
        "protocol_version": "1.0",
        "overall_status": overall,
        "verified_items": [item["check_id"] for item in results if item["status"] == "verified"],
        "partially_verified_items": [item["check_id"] for item in results if item["status"] == "partially_verified"],
        "unverified_items": [item["check_id"] for item in results if item["status"] == "unverified"],
        "failed_items": [item["check_id"] for item in results if item["status"] == "failed"],
        "checks": results,
    }
