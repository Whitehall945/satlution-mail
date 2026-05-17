from __future__ import annotations

from pathlib import Path

import pytest

from satlution_mail.models import (
    DatasetsConfig,
    ExecutionConfig,
    IterationConfig,
    LlmConfig,
    PathsConfig,
    RuntimeConfig,
    ToolsConfig,
)
from satlution_mail.rules import RULE_FILENAMES, check_rule_placeholders


def test_rule_placeholders_required(tmp_path: Path) -> None:
    config = _config(tmp_path)
    config.paths.rule_root.mkdir(parents=True)
    for name in RULE_FILENAMES[:-1]:
        (config.paths.rule_root / name).write_text("", encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        check_rule_placeholders(config)
    (config.paths.rule_root / RULE_FILENAMES[-1]).write_text("", encoding="utf-8")
    check_rule_placeholders(config)


def _config(tmp_path: Path) -> RuntimeConfig:
    paths = PathsConfig(
        project_root=tmp_path,
        cycle_root=tmp_path / "outputs/cycles",
        evaluation_root=tmp_path / "outputs/evaluations",
        report_root=tmp_path / "outputs/reports",
        state_root=tmp_path / "outputs/state",
        log_root=tmp_path / "logs",
        rule_root=tmp_path / ".claude/rules",
        knowledge_root=tmp_path / ".claude/knowledge",
        claude_wrapper=tmp_path / "claude",
    )
    return RuntimeConfig(
        paths=paths,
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
        execution=ExecutionConfig(parallel_workers=1, timeout_seconds=1),
    )
