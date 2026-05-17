from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal


RunStatus = Literal["SAT", "UNSAT", "UNKNOWN", "TIMEOUT", "CRASH", "INVALID"]


@dataclass(frozen=True)
class PathsConfig:
    project_root: Path
    cycle_root: Path
    evaluation_root: Path
    report_root: Path
    state_root: Path
    log_root: Path
    rule_root: Path
    knowledge_root: Path
    claude_wrapper: Path


@dataclass(frozen=True)
class DatasetsConfig:
    smoke_cnf_dir: Path
    verification_cnf_dir: Path
    benchmark_dir: Path
    vbs_file: Path


@dataclass(frozen=True)
class ToolsConfig:
    drat_checker: Path


@dataclass(frozen=True)
class IterationConfig:
    max_cycles: int


@dataclass(frozen=True)
class LlmConfig:
    api_key: str
    planner_model: str
    coder_model: str


@dataclass(frozen=True)
class ExecutionConfig:
    parallel_workers: int
    timeout_seconds: int


@dataclass(frozen=True)
class RuntimeConfig:
    paths: PathsConfig
    seeds: dict[str, Path]
    datasets: DatasetsConfig
    tools: ToolsConfig
    iteration: IterationConfig
    llm: LlmConfig
    execution: ExecutionConfig


@dataclass(frozen=True)
class CycleState:
    next_cycle: int = 1
    champion_dir: Path | None = None
    champion_metrics: dict[str, Any] = field(default_factory=dict)
    last_failure: str | None = None


@dataclass(frozen=True)
class ChangeRequest:
    target: str
    action: str
    instruction: str
    reason: str
    expected_effect: str


@dataclass(frozen=True)
class PlannerDecision:
    cycle_id: int
    objective: str
    rationale: str
    change_requests: list[ChangeRequest]
    validation_focus: list[str]
    risks: list[str]
    coder_instruction: str
    raw_response: str


@dataclass(frozen=True)
class BenchmarkTask:
    task_id: int
    cnf_path: Path
    expected_result: str | None = None


@dataclass(frozen=True)
class RunResult:
    task_id: int
    cnf_path: Path
    job_dir: Path
    status: RunStatus
    exit_code: int | None
    runtime_seconds: float
    memory_mb: float | None
    answer: str | None
    error: str | None


@dataclass(frozen=True)
class MetricsSummary:
    total: int
    sat: int
    unsat: int
    unknown: int
    timeout: int
    crash: int
    invalid: int
    solved: int
    par2: float
    average_memory_mb: float | None
    max_memory_mb: float | None
    cutoff_solved: dict[int, int]


@dataclass(frozen=True)
class EvaluationReport:
    cycle_id: int | None
    solver_dir: Path
    evaluation_dir: Path
    build_succeeded: bool
    correctness_succeeded: bool
    smoke_results: list[RunResult]
    verification_results: list[RunResult]
    benchmark_results: list[RunResult]
    metrics: MetricsSummary


@dataclass(frozen=True)
class FeedbackReport:
    cycle_id: int | None
    promoted: bool
    reward: float
    summary: str


@dataclass(frozen=True)
class RuleUpdateReport:
    cycle_id: int | None
    updated_files: list[Path]
