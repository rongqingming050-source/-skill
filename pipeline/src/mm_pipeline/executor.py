from __future__ import annotations

import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path
from typing import Any

from .common import (
    PipelineError,
    atomic_write_text,
    create_issue,
    dump_yaml,
    load_yaml,
    relative_to,
    sha256_file,
    utc_now,
    write_stage_status,
)


def _venv_python(venv_dir: Path) -> Path:
    return venv_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _run(command: list[str], cwd: Path, timeout: int) -> dict[str, Any]:
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=timeout,
            env={**os.environ, "PYTHONUTF8": "1", "MPLBACKEND": "Agg"},
            check=False,
        )
        return {
            "command": command,
            "exit_code": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "command": command,
            "exit_code": None,
            "stdout": exc.stdout or "",
            "stderr": (exc.stderr or "") + f"\n运行超过 {timeout} 秒上限。",
            "timed_out": True,
        }


def _load_state(path: Path) -> dict[str, Any]:
    if path.exists():
        return load_yaml(path)
    return {"status": "not_started", "attempt_count": 0, "attempts": []}


def execute_code_stage(task_root: Path, *, cleanup_successful_venv: bool = False, force: bool = False) -> None:
    task_root = task_root.resolve()
    stage = task_root / "code_stage"
    manifest_path = stage / "code_manifest.yaml"
    manifest = load_yaml(manifest_path)
    policy = manifest["execution_policy"]
    max_attempts = int(policy["max_debug_attempts"])
    timeout = int(policy["timeout_seconds"])
    runtime = task_root / ".runtime"
    venv_dir = runtime / "venv"
    state_path = runtime / "execution_state.yaml"
    runtime.mkdir(parents=True, exist_ok=True)
    state = _load_state(state_path)
    if state.get("status") == "passed" and not force:
        if manifest.get("status") == "executed":
            return
        state = {
            "status": "not_started",
            "attempt_count": 0,
            "attempts": [],
            "previous_successful_run_replaced": True,
        }
    if int(state.get("attempt_count", 0)) >= max_attempts:
        errors = [f"已达到最大调试次数 {max_attempts}，停止执行并返回主控"]
        write_stage_status(task_root, "execution", "failed", inputs=[manifest_path], outputs=[state_path], errors=errors)
        raise PipelineError("execution", errors, return_to="controller")

    attempt = int(state.get("attempt_count", 0)) + 1
    diagnostic_dir = stage / "diagnostics"
    diagnostic_dir.mkdir(parents=True, exist_ok=True)
    install_log = diagnostic_dir / "install.log"
    environment_existed = _venv_python(venv_dir).exists()
    if not environment_existed:
        venv.EnvBuilder(with_pip=True, clear=False).create(venv_dir)
    python = _venv_python(venv_dir)

    install_result = _run(
        [str(python), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(stage / "requirements.txt")],
        stage,
        timeout,
    )
    atomic_write_text(
        install_log,
        "$ " + " ".join(install_result["command"]) + "\n\n[stdout]\n" + install_result["stdout"] + "\n[stderr]\n" + install_result["stderr"],
    )
    command_records: list[dict[str, Any]] = []
    failed = install_result["exit_code"] != 0 or install_result["timed_out"]
    if not failed:
        for entry in manifest["entrypoints"]:
            test_entrypoint = entry.get("test_entrypoint")
            commands: list[tuple[str, list[str]]] = []
            if test_entrypoint:
                commands.append(("test", [str(python), str(test_entrypoint)]))
            commands.append(("run", [str(python), str(entry["entrypoint"]), *[str(item) for item in entry.get("run_args", [])]]))
            for kind, command in commands:
                result = _run(command, stage, timeout)
                stdout_path = diagnostic_dir / f"attempt_{attempt}_{entry['algorithm_id']}_{kind}_stdout.log"
                stderr_path = diagnostic_dir / f"attempt_{attempt}_{entry['algorithm_id']}_{kind}_stderr.log"
                atomic_write_text(stdout_path, result["stdout"])
                atomic_write_text(stderr_path, result["stderr"])
                command_records.append(
                    {
                        "kind": kind,
                        "algorithm_id": entry["algorithm_id"],
                        "command": command,
                        "exit_code": result["exit_code"],
                        "timed_out": result["timed_out"],
                        "stdout_log": relative_to(stdout_path, task_root),
                        "stderr_log": relative_to(stderr_path, task_root),
                    }
                )
                if result["exit_code"] != 0 or result["timed_out"]:
                    failed = True
                    break
            if failed:
                break

    missing_outputs: list[str] = []
    if not failed:
        for item in [*manifest["result_files"], *manifest.get("diagnostics", [])]:
            path = stage / item["path"]
            if not path.is_file():
                missing_outputs.append(item["path"])
            else:
                item["sha256"] = sha256_file(path)
        if missing_outputs:
            failed = True

    state["attempt_count"] = attempt
    attempt_record = {
        "attempt": attempt,
        "started_in_existing_environment": environment_existed,
        "completed_at": utc_now(),
        "install_exit_code": install_result["exit_code"],
        "install_timed_out": install_result["timed_out"],
        "commands": command_records,
        "missing_outputs": missing_outputs,
        "status": "failed" if failed else "passed",
    }
    state.setdefault("attempts", []).append(attempt_record)
    state["status"] = attempt_record["status"]
    state["venv_path"] = relative_to(venv_dir, task_root)
    dump_yaml(state_path, state)
    dump_yaml(manifest_path, {**manifest, "status": "execution_failed" if failed else "executed"})
    dump_yaml(
        stage / "environment_report.yaml",
        {
            "status": "install_failed" if install_result["exit_code"] != 0 else "installed",
            "environment_type": "per_task_virtualenv",
            "global_python_modified": False,
            "python_executable": str(python),
            "python_version": sys.version.split()[0],
            "venv_path": relative_to(venv_dir, task_root),
            "requirements_file": "code_stage/requirements.txt",
            "install_log": relative_to(install_log, task_root),
            "environment_reused_for_retry": attempt > 1,
        },
    )

    if failed:
        message_parts = []
        if install_result["exit_code"] != 0:
            message_parts.append("依赖安装失败")
        if command_records and command_records[-1]["exit_code"] != 0:
            message_parts.append(f"{command_records[-1]['kind']} 命令退出码为 {command_records[-1]['exit_code']}")
        if command_records and command_records[-1]["timed_out"]:
            message_parts.append("运行超时")
        if missing_outputs:
            message_parts.append("目标输出未真实生成: " + ", ".join(missing_outputs))
        message = "；".join(message_parts) or "代码执行失败"
        issue = create_issue(
            task_root,
            root_stage="execution",
            issue_type="code_execution_failure",
            affected_files=[relative_to(state_path, task_root), "code_stage/src", "code_stage/tests"],
            return_to="code_hand",
            rerun_required=["execution", "result_review", "plotting", "paper", "final_consistency_check", "latex_check"],
            message=message,
        )
        write_stage_status(task_root, "execution", "failed", inputs=[manifest_path], outputs=[state_path, issue], errors=[message], details={"attempt": attempt, "remaining_attempts": max_attempts - attempt})
        raise PipelineError("execution", [message], return_to="code_hand")

    write_stage_status(task_root, "execution", "passed", inputs=[manifest_path], outputs=[state_path, install_log], details={"attempt": attempt})
    if cleanup_successful_venv and venv_dir.exists():
        shutil.rmtree(venv_dir)
        state["venv_removed_after_success"] = True
        dump_yaml(state_path, state)
