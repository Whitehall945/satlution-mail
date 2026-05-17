from __future__ import annotations

import csv
import os
import re
import subprocess
import time
from collections.abc import Iterator
from concurrent.futures import Future, ThreadPoolExecutor, wait, FIRST_COMPLETED
from pathlib import Path

from satlution_mail.models import (
    BenchmarkTask,
    EvaluationReport,
    MetricsSummary,
    RunResult,
    RunStatus,
    RuntimeConfig,
)
from satlution_mail.serialization import write_json
from satlution_mail.workspace import ensure_solver_layout


CUTOFFS = (300, 600, 1000, 2000, 3000, 4500)


def evaluate_solver(config: RuntimeConfig, solver_dir: Path) -> EvaluationReport:
    solver_dir = solver_dir.resolve()
    ensure_solver_layout(solver_dir)
    cycle_id = _cycle_id_from_solver_dir(solver_dir)
    evaluation_dir = _evaluation_dir(config, cycle_id, solver_dir)
    evaluation_dir.mkdir(parents=True, exist_ok=False)

    _build_solver(solver_dir)
    smoke_tasks = _discover_tasks(config.datasets.smoke_cnf_dir)
    smoke_results = _run_task_pool(config, solver_dir, smoke_tasks, evaluation_dir / "smoke_jobs")
    _require_no_invalid(smoke_results, "smoke")

    verification_tasks = _discover_tasks(config.datasets.verification_cnf_dir)
    verification_results = _run_task_pool(
        config,
        solver_dir,
        verification_tasks,
        evaluation_dir / "verification_jobs",
    )
    _check_correctness(config, verification_results)

    benchmark_tasks = _discover_tasks(config.datasets.benchmark_dir)
    benchmark_results = _run_task_pool(
        config,
        solver_dir,
        benchmark_tasks,
        evaluation_dir / "jobs",
    )
    metrics = _compute_metrics(config, benchmark_results)
    report = EvaluationReport(
        cycle_id=cycle_id,
        solver_dir=solver_dir,
        evaluation_dir=evaluation_dir,
        build_succeeded=True,
        correctness_succeeded=True,
        smoke_results=smoke_results,
        verification_results=verification_results,
        benchmark_results=benchmark_results,
        metrics=metrics,
    )
    _write_evaluation_outputs(evaluation_dir, report)
    return report


def _build_solver(solver_dir: Path) -> None:
    result = subprocess.run(
        ["bash", "starexec_build"],
        cwd=solver_dir,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Build failed for {solver_dir}\n"
            f"exit_code: {result.returncode}\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )
    solver_binary = solver_dir / "bin" / "solver_binary"
    if not solver_binary.exists():
        raise FileNotFoundError(f"Build did not produce {solver_binary}")


def _discover_tasks(directory: Path) -> list[BenchmarkTask]:
    if not directory.is_dir():
        raise NotADirectoryError(f"CNF directory does not exist: {directory}")
    paths = sorted(path for path in directory.rglob("*.cnf") if path.is_file())
    if not paths:
        raise FileNotFoundError(f"No .cnf files found in {directory}")
    return [BenchmarkTask(task_id=idx + 1, cnf_path=path) for idx, path in enumerate(paths)]


def _run_task_pool(
    config: RuntimeConfig,
    solver_dir: Path,
    tasks: list[BenchmarkTask],
    jobs_root: Path,
) -> list[RunResult]:
    solver_binary = solver_dir / "bin" / "solver_binary"
    jobs_root.mkdir(parents=True, exist_ok=False)
    task_iter = iter(tasks)
    results: list[RunResult] = []
    with ThreadPoolExecutor(max_workers=config.execution.parallel_workers) as pool:
        pending: dict[Future[RunResult], BenchmarkTask] = {}
        for _ in range(config.execution.parallel_workers):
            task = _next_task(task_iter)
            if task is None:
                break
            pending[pool.submit(_run_one_instance, config, solver_binary, task, jobs_root)] = task

        while pending:
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in done:
                task = pending.pop(future)
                results.append(future.result())
                next_task = _next_task(task_iter)
                if next_task is not None:
                    pending[pool.submit(_run_one_instance, config, solver_binary, next_task, jobs_root)] = (
                        next_task
                    )
    return sorted(results, key=lambda result: result.task_id)


def _run_one_instance(
    config: RuntimeConfig,
    solver_binary: Path,
    task: BenchmarkTask,
    jobs_root: Path,
) -> RunResult:
    job_dir = jobs_root / f"{task.task_id:06d}_{_safe_name(task.cnf_path)}"
    job_dir.mkdir(parents=False, exist_ok=False)
    input_path = job_dir / "input.cnf"
    os.symlink(task.cnf_path, input_path)
    stdout_path = job_dir / "stdout.txt"
    stderr_path = job_dir / "stderr.txt"
    command = [str(solver_binary), str(input_path)]
    start = time.monotonic()
    with stdout_path.open("w", encoding="utf-8") as stdout, stderr_path.open(
        "w", encoding="utf-8"
    ) as stderr:
        proc = subprocess.Popen(
            command,
            cwd=job_dir,
            stdout=stdout,
            stderr=stderr,
            env=_single_thread_env(),
            start_new_session=True,
        )
        try:
            exit_code = proc.wait(timeout=config.execution.timeout_seconds)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 9)
            proc.wait()
            runtime = time.monotonic() - start
            result = RunResult(
                task_id=task.task_id,
                cnf_path=task.cnf_path,
                job_dir=job_dir,
                status="TIMEOUT",
                exit_code=None,
                runtime_seconds=runtime,
                memory_mb=None,
                answer=None,
                error="timeout",
            )
            _write_job_meta(config, result, command)
            return result

    runtime = time.monotonic() - start
    stdout_text = stdout_path.read_text(encoding="utf-8", errors="replace")
    stderr_text = stderr_path.read_text(encoding="utf-8", errors="replace")
    status = _parse_status(exit_code, stdout_text)
    result = RunResult(
        task_id=task.task_id,
        cnf_path=task.cnf_path,
        job_dir=job_dir,
        status=status,
        exit_code=exit_code,
        runtime_seconds=runtime,
        memory_mb=None,
        answer=stdout_text,
        error=stderr_text if status == "CRASH" else None,
    )
    _write_job_meta(config, result, command)
    return result


def _check_correctness(config: RuntimeConfig, results: list[RunResult]) -> None:
    for result in results:
        if result.status == "SAT":
            _check_sat_assignment(result)
        elif result.status == "UNSAT":
            _check_unsat_proof(config, result)
        elif result.status in ("UNKNOWN", "TIMEOUT"):
            continue
        else:
            raise RuntimeError(f"Correctness check failed for {result.cnf_path}: {result.status}")


def _check_sat_assignment(result: RunResult) -> None:
    if result.answer is None:
        raise ValueError(f"SAT result has no stdout answer: {result.cnf_path}")
    assignment = _parse_assignment(result.answer)
    clauses = _read_dimacs_clauses(result.cnf_path)
    for clause in clauses:
        if not any(_literal_satisfied(literal, assignment) for literal in clause):
            raise ValueError(f"SAT assignment does not satisfy clause {clause} in {result.cnf_path}")


def _check_unsat_proof(config: RuntimeConfig, result: RunResult) -> None:
    proof = result.job_dir / "proof.drat"
    if not proof.exists():
        raise FileNotFoundError(f"UNSAT result did not produce proof.drat for {result.cnf_path}")
    check = subprocess.run(
        [str(config.tools.drat_checker), str(result.cnf_path), str(proof)],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check.returncode != 0:
        raise RuntimeError(
            f"DRAT check failed for {result.cnf_path}\n"
            f"exit_code: {check.returncode}\n"
            f"stdout:\n{check.stdout}\n"
            f"stderr:\n{check.stderr}"
        )


def _compute_metrics(config: RuntimeConfig, results: list[RunResult]) -> MetricsSummary:
    total = len(results)
    sat = sum(1 for result in results if result.status == "SAT")
    unsat = sum(1 for result in results if result.status == "UNSAT")
    unknown = sum(1 for result in results if result.status == "UNKNOWN")
    timeout = sum(1 for result in results if result.status == "TIMEOUT")
    crash = sum(1 for result in results if result.status == "CRASH")
    invalid = sum(1 for result in results if result.status == "INVALID")
    solved = sat + unsat
    par2_values = [
        result.runtime_seconds if result.status in ("SAT", "UNSAT") else config.execution.timeout_seconds * 2
        for result in results
    ]
    memories = [result.memory_mb for result in results if result.memory_mb is not None]
    cutoff_solved = {
        cutoff: sum(
            1
            for result in results
            if result.status in ("SAT", "UNSAT") and result.runtime_seconds <= cutoff
        )
        for cutoff in CUTOFFS
    }
    return MetricsSummary(
        total=total,
        sat=sat,
        unsat=unsat,
        unknown=unknown,
        timeout=timeout,
        crash=crash,
        invalid=invalid,
        solved=solved,
        par2=(sum(par2_values) / total) if total else 0.0,
        average_memory_mb=(sum(memories) / len(memories)) if memories else None,
        max_memory_mb=max(memories) if memories else None,
        cutoff_solved=cutoff_solved,
    )


def _write_evaluation_outputs(evaluation_dir: Path, report: EvaluationReport) -> None:
    write_json(evaluation_dir / "summary.json", report)
    rows = [
        {
            "task_id": result.task_id,
            "cnf_path": str(result.cnf_path),
            "status": result.status,
            "exit_code": result.exit_code,
            "runtime_seconds": result.runtime_seconds,
            "memory_mb": result.memory_mb,
            "job_dir": str(result.job_dir),
        }
        for result in report.benchmark_results
    ]
    with (evaluation_dir / "summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "task_id",
                "cnf_path",
                "status",
                "exit_code",
                "runtime_seconds",
                "memory_mb",
                "job_dir",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)


def _write_job_meta(config: RuntimeConfig, result: RunResult, command: list[str]) -> None:
    payload = {
        "task_id": result.task_id,
        "cnf_path": result.cnf_path,
        "command": command,
        "status": result.status,
        "exit_code": result.exit_code,
        "runtime_seconds": result.runtime_seconds,
        "memory_mb": result.memory_mb,
        "timeout_seconds": config.execution.timeout_seconds,
        "error": result.error,
    }
    write_json(result.job_dir / "meta.json", payload)


def _parse_status(exit_code: int, stdout_text: str) -> RunStatus:
    if exit_code == 10:
        return "SAT"
    if exit_code == 20:
        return "UNSAT"
    upper = stdout_text.upper()
    if "UNSATISFIABLE" in upper or re.search(r"\bUNSAT\b", upper):
        return "UNSAT"
    if "SATISFIABLE" in upper or re.search(r"\bSAT\b", upper):
        return "SAT"
    if "UNKNOWN" in upper:
        return "UNKNOWN"
    if exit_code == 0:
        return "UNKNOWN"
    return "CRASH"


def _parse_assignment(answer: str) -> dict[int, bool]:
    assignment: dict[int, bool] = {}
    for line in answer.splitlines():
        stripped = line.strip()
        if stripped.startswith("v "):
            for token in stripped[2:].split():
                literal = int(token)
                if literal == 0:
                    continue
                assignment[abs(literal)] = literal > 0
    if not assignment:
        raise ValueError("SAT answer did not contain a DIMACS assignment line")
    return assignment


def _read_dimacs_clauses(path: Path) -> list[list[int]]:
    clauses: list[list[int]] = []
    current: list[int] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("c") or stripped.startswith("p"):
            continue
        for token in stripped.split():
            literal = int(token)
            if literal == 0:
                if current:
                    clauses.append(current)
                    current = []
            else:
                current.append(literal)
    if current:
        raise ValueError(f"DIMACS clause missing terminating 0 in {path}")
    return clauses


def _literal_satisfied(literal: int, assignment: dict[int, bool]) -> bool:
    value = assignment.get(abs(literal))
    if value is None:
        return False
    return value if literal > 0 else not value


def _single_thread_env() -> dict[str, str]:
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    env["NUMEXPR_NUM_THREADS"] = "1"
    return env


def _next_task(task_iter: Iterator[BenchmarkTask]) -> BenchmarkTask | None:
    try:
        return next(task_iter)
    except StopIteration:
        return None


def _safe_name(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", path.stem)


def _cycle_id_from_solver_dir(solver_dir: Path) -> int | None:
    match = re.search(r"SATLUTION_(\d+)$", solver_dir.name)
    if match is None:
        return None
    return int(match.group(1))


def _evaluation_dir(config: RuntimeConfig, cycle_id: int | None, solver_dir: Path) -> Path:
    if cycle_id is not None:
        return config.paths.evaluation_root / f"cycle_{cycle_id:04d}"
    return config.paths.evaluation_root / solver_dir.name


def _require_no_invalid(results: list[RunResult], label: str) -> None:
    invalid = [result for result in results if result.status in ("CRASH", "INVALID")]
    if invalid:
        items = "\n".join(f"{result.cnf_path}: {result.status}" for result in invalid)
        raise RuntimeError(f"{label} checks failed:\n{items}")
