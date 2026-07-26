from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import yaml

class PipelineError(RuntimeError):
    """A controlled stage failure with user-actionable messages."""

    def __init__(self, stage: str, messages: Iterable[str], *, return_to: str | None = None):
        self.stage = stage
        self.messages = [str(item) for item in messages]
        self.return_to = return_to
        super().__init__("; ".join(self.messages))

class LatexString(str):
    """A string subclass that serializes as a YAML literal block scalar ``|-``.

    Only fields explicitly wrapped in :class:`LatexString` are affected; all
    other strings keep PyYAML's default representation. This keeps LaTeX
    formulas round-trip safe without changing the rest of the serialization.
    """

    __slots__ = ()

class _LatexDumper(yaml.SafeDumper):
    """SafeDumper variant that emits :class:`LatexString` as ``|-``."""

def _represent_latex_string(dumper: yaml.Dumper, data: LatexString) -> yaml.nodes.ScalarNode:
    # literal block scalar (|); PyYAML emits |-\n  ... for strings without a
    # trailing newline, preserving backslashes, braces, spaces and newlines
    # verbatim. Using style="|" (not "literal") is required because PyYAML's
    # emitter only honors the style when it matches one of '', '"', "'", '|', '>'.
    return dumper.represent_scalar("tag:yaml.org,2002:str", str(data), style="|")

_LatexDumper.add_representer(LatexString, _represent_latex_string)

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def load_yaml(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
    except (OSError, yaml.YAMLError) as exc:
        raise PipelineError("yaml_parse", [f"无法解析 YAML {path}: {exc}"]) from exc
    if not isinstance(data, dict):
        raise PipelineError("yaml_parse", [f"YAML 顶层必须是映射: {path}"])
    return data

def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", delete=False, dir=path.parent, suffix=".tmp"
    ) as handle:
        handle.write(content)
        temp_name = handle.name
    os.replace(temp_name, path)

def dump_yaml(path: Path, data: Any) -> None:
    atomic_write_text(
        path,
        yaml.dump(
            data,
            Dumper=_LatexDumper,
            allow_unicode=True,
            sort_keys=False,
            width=110,
            default_flow_style=False,
        ),
    )

def dump_yaml_string(data: Any) -> str:
    """Serialize ``data`` to a YAML string using the LaTeX-aware dumper."""
    return yaml.dump(
        data,
        Dumper=_LatexDumper,
        allow_unicode=True,
        sort_keys=False,
        width=110,
        default_flow_style=False,
    )

def verify_latex_roundtrip(formula: str) -> tuple[bool, str]:
    """Write ``formula`` to YAML, reload it, and compare character-by-character.

    Only CRLF/LF normalization is allowed; everything else must match. Returns
    ``(ok, message)``. Raises :class:`PipelineError` if the YAML cannot be
    parsed at all.
    """
    if not isinstance(formula, str):
        return False, f"公式必须为字符串，实际为 {type(formula).__name__}"
    if re.search(r"\\\\(?=[A-Za-z])", formula):
        return False, "公式含双重转义 \\\\（疑似把 \\ 错误写成 \\\\）"
    wrapped = LatexString(formula)
    dumped = yaml.dump(
        wrapped,
        Dumper=_LatexDumper,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
    )
    try:
        reloaded = yaml.safe_load(dumped)
    except yaml.YAMLError as exc:
        raise PipelineError("latex_roundtrip", [f"公式 YAML 往返解析失败: {exc}"]) from exc
    if not isinstance(reloaded, str):
        return False, f"公式往返后类型变为 {type(reloaded).__name__}"
    expected = formula.replace("\r\n", "\n").replace("\r", "\n")
    actual = reloaded.replace("\r\n", "\n").replace("\r", "\n")
    if expected != actual:
        return False, "公式往返后与写入前不一致（已仅做 CRLF/LF 归一化）"
    if "|-" not in dumped:
        return False, "公式未以 |- 字面块标量写入"
    return True, ""

def assert_no_tab_indentation(text: str) -> list[str]:
    """Return error messages for any line that uses Tab for indentation."""
    errors: list[str] = []
    for index, line in enumerate(text.splitlines(), start=1):
        leading = line[: len(line) - len(line.lstrip(" "))]
        if "\t" in leading or line.startswith("\t"):
            errors.append(f"第 {index} 行使用 Tab 缩进")
    return errors

def dump_json(path: Path, data: Any) -> None:
    atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def relative_to(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()

def require_fields(mapping: dict[str, Any], fields: Iterable[str], context: str) -> list[str]:
    errors: list[str] = []
    for field in fields:
        value = mapping.get(field)
        if value is None or value == "" or value == []:
            errors.append(f"{context} 缺少字段 {field}")
    return errors

def validate_list_items(
    data: dict[str, Any], key: str, fields: Iterable[str], *, allow_empty: bool = False
) -> list[str]:
    items = data.get(key)
    if not isinstance(items, list) or (not items and not allow_empty):
        return [f"{key} 必须是{'可为空的' if allow_empty else '非空'}列表"]
    errors: list[str] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"{key}[{index}] 必须是映射")
            continue
        errors.extend(require_fields(item, fields, f"{key}[{index}]"))
    return errors

def write_stage_status(
    task_root: Path,
    stage: str,
    status: str,
    *,
    inputs: Iterable[Path | str] = (),
    outputs: Iterable[Path | str] = (),
    errors: Iterable[str] = (),
    details: dict[str, Any] | None = None,
) -> Path:
    status_path = task_root / "stage_status" / f"{stage}.yaml"
    payload: dict[str, Any] = {
        "stage": stage,
        "status": status,
        "updated_at": utc_now(),
        "input_files": [str(item).replace("\\", "/") for item in inputs],
        "output_files": [str(item).replace("\\", "/") for item in outputs],
        "errors": list(errors),
    }
    if details:
        payload["details"] = details
    dump_yaml(status_path, payload)
    return status_path

def create_issue(
    task_root: Path,
    *,
    root_stage: str,
    issue_type: str,
    affected_files: Iterable[str],
    return_to: str,
    rerun_required: Iterable[str],
    message: str,
) -> Path:
    issue_dir = task_root / "issues"
    issue_dir.mkdir(parents=True, exist_ok=True)
    existing = sorted(issue_dir.glob("CONSISTENCY-*.yaml"))
    issue_id = f"CONSISTENCY-{len(existing) + 1:03d}"
    path = issue_dir / f"{issue_id}.yaml"
    dump_yaml(
        path,
        {
            "issue_id": issue_id,
            "created_at": utc_now(),
            "root_stage": root_stage,
            "issue_type": issue_type,
            "message": message,
            "affected_files": list(affected_files),
            "return_to": return_to,
            "rerun_required": list(rerun_required),
        },
    )
    return path

def copy_file(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

def copy_tree_contents(source: Path, target: Path) -> None:
    if not source.is_dir():
        raise PipelineError("copy", [f"源目录不存在: {source}"])
    target.mkdir(parents=True, exist_ok=True)
    for item in source.rglob("*"):
        if "__pycache__" in item.parts or item.suffix.lower() in {".pyc", ".pyo"}:
            continue
        relative = item.relative_to(source)
        destination = target / relative
        if item.is_dir():
            destination.mkdir(parents=True, exist_ok=True)
        else:
            copy_file(item, destination)

def resolve_from(base: Path, value: str) -> Path:
    candidate = Path(value)
    return candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()
