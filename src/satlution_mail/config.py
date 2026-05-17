from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any

from satlution_mail.models import (
    DatasetsConfig,
    ExecutionConfig,
    IterationConfig,
    LlmConfig,
    PathsConfig,
    RuntimeConfig,
    ToolsConfig,
)


def load_config(path: Path) -> RuntimeConfig:
    config_path = path.resolve()
    project_root = config_path.parent.parent
    raw = tomllib.loads(config_path.read_text(encoding="utf-8"))

    paths_raw = _section(raw, "paths")
    paths = PathsConfig(
        project_root=project_root,
        cycle_root=_resolve(project_root, _string(paths_raw, "cycle_root")),
        evaluation_root=_resolve(project_root, _string(paths_raw, "evaluation_root")),
        report_root=_resolve(project_root, _string(paths_raw, "report_root")),
        state_root=_resolve(project_root, _string(paths_raw, "state_root")),
        log_root=_resolve(project_root, _string(paths_raw, "log_root")),
        rule_root=_resolve(project_root, _string(paths_raw, "rule_root")),
        knowledge_root=_resolve(project_root, _string(paths_raw, "knowledge_root")),
        claude_wrapper=_resolve(project_root, _string(paths_raw, "claude_wrapper")),
    )

    seeds = {
        name: Path(value).expanduser().resolve()
        for name, value in _section(raw, "seeds").items()
        if isinstance(value, str)
    }
    if not seeds:
        raise ValueError("configs/runtime.toml [seeds] must contain at least one seed solver path")

    datasets_raw = _section(raw, "datasets")
    datasets = DatasetsConfig(
        smoke_cnf_dir=Path(_string(datasets_raw, "smoke_cnf_dir")).expanduser().resolve(),
        verification_cnf_dir=Path(_string(datasets_raw, "verification_cnf_dir")).expanduser().resolve(),
        benchmark_dir=Path(_string(datasets_raw, "benchmark_dir")).expanduser().resolve(),
        vbs_file=Path(_string(datasets_raw, "vbs_file")).expanduser().resolve(),
    )

    tools_raw = _section(raw, "tools")
    tools = ToolsConfig(drat_checker=_resolve(project_root, _string(tools_raw, "drat_checker")))

    iteration_raw = _section(raw, "iteration")
    iteration = IterationConfig(max_cycles=_positive_int(iteration_raw, "max_cycles"))

    llm_raw = _section(raw, "llm")
    llm = LlmConfig(
        api_key=_resolve_env(_string(llm_raw, "api_key")),
        planner_model=_string(llm_raw, "planner_model"),
        coder_model=_string(llm_raw, "coder_model"),
    )

    execution_raw = _section(raw, "execution")
    execution = ExecutionConfig(
        parallel_workers=_positive_int(execution_raw, "parallel_workers"),
        timeout_seconds=_positive_int(execution_raw, "timeout_seconds"),
    )

    return RuntimeConfig(
        paths=paths,
        seeds=seeds,
        datasets=datasets,
        tools=tools,
        iteration=iteration,
        llm=llm,
        execution=execution,
    )


def ensure_runtime_directories(config: RuntimeConfig) -> None:
    for path in (
        config.paths.cycle_root,
        config.paths.evaluation_root,
        config.paths.report_root,
        config.paths.state_root,
        config.paths.log_root,
        config.paths.rule_root,
        config.paths.knowledge_root,
    ):
        path.mkdir(parents=True, exist_ok=True)


def validate_external_paths(config: RuntimeConfig) -> None:
    missing = []
    for label, path in config.seeds.items():
        if not path.exists():
            missing.append(f"seed {label}: {path}")
    for label, path in (
        ("smoke_cnf_dir", config.datasets.smoke_cnf_dir),
        ("verification_cnf_dir", config.datasets.verification_cnf_dir),
        ("benchmark_dir", config.datasets.benchmark_dir),
        ("vbs_file", config.datasets.vbs_file),
        ("drat_checker", config.tools.drat_checker),
        ("claude_wrapper", config.paths.claude_wrapper),
        ("knowledge_root", config.paths.knowledge_root),
    ):
        if not path.exists():
            missing.append(f"{label}: {path}")
    if missing:
        raise FileNotFoundError("Missing configured paths:\n" + "\n".join(missing))


def _section(raw: dict[str, Any], name: str) -> dict[str, Any]:
    value = raw.get(name)
    if not isinstance(value, dict):
        raise ValueError(f"Missing [{name}] section")
    return value


def _string(raw: dict[str, Any], key: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"Expected non-empty string for {key}")
    return value


def _positive_int(raw: dict[str, Any], key: str) -> int:
    value = raw.get(key)
    if not isinstance(value, int) or value <= 0:
        raise ValueError(f"Expected positive integer for {key}")
    return value


def _resolve(project_root: Path, value: str) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = project_root / path
    return path.resolve()


def _resolve_env(value: str) -> str:
    prefix = "env:"
    if not value.startswith(prefix):
        return value
    env_name = value[len(prefix) :]
    env_value = os.environ.get(env_name)
    if not env_value:
        raise ValueError(f"Environment variable {env_name} is required")
    return env_value
