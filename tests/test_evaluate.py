from __future__ import annotations

from satlution_mail.evaluate import _compute_metrics, _parse_status
from satlution_mail.models import (
    DatasetsConfig,
    ExecutionConfig,
    IterationConfig,
    LlmConfig,
    PathsConfig,
    RunResult,
    RuntimeConfig,
    ToolsConfig,
)
from pathlib import Path


def test_parse_status_uses_exit_codes_first() -> None:
    assert _parse_status(10, "") == "SAT"
    assert _parse_status(20, "") == "UNSAT"
    assert _parse_status(0, "s UNKNOWN") == "UNKNOWN"


def test_compute_metrics_par2(tmp_path: Path) -> None:
    config = _config(tmp_path)
    results = [
        RunResult(1, tmp_path / "a.cnf", tmp_path / "job1", "SAT", 10, 2.0, None, "", None),
        RunResult(2, tmp_path / "b.cnf", tmp_path / "job2", "TIMEOUT", None, 5.0, None, None, "timeout"),
    ]
    metrics = _compute_metrics(config, results)
    assert metrics.solved == 1
    assert metrics.par2 == 6.0


def _config(tmp_path: Path) -> RuntimeConfig:
    return RuntimeConfig(
        paths=PathsConfig(
            project_root=tmp_path,
            cycle_root=tmp_path / "outputs/cycles",
            evaluation_root=tmp_path / "outputs/evaluations",
            report_root=tmp_path / "outputs/reports",
            state_root=tmp_path / "outputs/state",
            log_root=tmp_path / "logs",
            rule_root=tmp_path / ".claude/rules",
            knowledge_root=tmp_path / ".claude/knowledge",
            claude_wrapper=tmp_path / "claude",
        ),
        seeds={"seed": tmp_path / "seed"},
        datasets=DatasetsConfig(
            smoke_cnf_dir=tmp_path / "smoke",
            verification_cnf_dir=tmp_path / "verification",
            benchmark_dir=tmp_path / "benchmark",
            vbs_file=tmp_path / "vbs.csv",
        ),
        tools=ToolsConfig(drat_checker=tmp_path / "drat-trim"),
        iteration=IterationConfig(max_cycles=1),
        llm=LlmConfig(api_key="key", planner_model="model", coder_model="model"),
        execution=ExecutionConfig(parallel_workers=1, timeout_seconds=5),
    )
