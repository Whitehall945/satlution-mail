from __future__ import annotations

from pathlib import Path

from satlution_mail.models import (
    CycleState,
    DatasetsConfig,
    ExecutionConfig,
    IterationConfig,
    LlmConfig,
    PathsConfig,
    RuntimeConfig,
    ToolsConfig,
)
from satlution_mail.workspace import create_cycle_dir


def test_create_cycle_dir_copies_seed(tmp_path: Path) -> None:
    seed = tmp_path / "seed"
    _make_solver(seed)
    config = _config(tmp_path, seed)
    solver = create_cycle_dir(config, CycleState(), 1)
    assert solver.name == "SATLUTION_0001"
    assert (solver / "bin/solver_binary").exists()
    assert (solver / "starexec_build").exists()


def _make_solver(root: Path) -> None:
    (root / "bin").mkdir(parents=True)
    (root / "src").mkdir()
    (root / "build").mkdir()
    for path in (
        root / "bin/solver_binary",
        root / "bin/starexec_run_default",
        root / "CHANGELOG.md",
        root / "HYPOTHESIS.md",
        root / "RESULTS.md",
        root / "starexec_build",
    ):
        path.write_text("", encoding="utf-8")


def _config(tmp_path: Path, seed: Path) -> RuntimeConfig:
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
        seeds={"seed": seed},
        datasets=DatasetsConfig(
            smoke_cnf_dir=tmp_path / "smoke",
            verification_cnf_dir=tmp_path / "verification",
            benchmark_dir=tmp_path / "benchmark",
            vbs_file=tmp_path / "vbs.csv",
        ),
        tools=ToolsConfig(drat_checker=tmp_path / "drat-trim"),
        iteration=IterationConfig(max_cycles=1),
        llm=LlmConfig(api_key="key", planner_model="model", coder_model="model"),
        execution=ExecutionConfig(parallel_workers=1, timeout_seconds=1),
    )
