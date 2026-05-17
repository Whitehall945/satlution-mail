from __future__ import annotations

from pathlib import Path

from satlution_mail.config import load_config


def test_load_config_resolves_paths(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    config_dir = tmp_path / "configs"
    config_dir.mkdir()
    config_path = config_dir / "runtime.toml"
    config_path.write_text(
        """
[paths]
cycle_root = "outputs/cycles"
evaluation_root = "outputs/evaluations"
report_root = "outputs/reports"
state_root = "outputs/state"
log_root = "logs"
rule_root = ".claude/rules"
knowledge_root = ".claude/knowledge"
claude_wrapper = "/tmp/claude"

[seeds]
seed = "/tmp/seed"

[datasets]
smoke_cnf_dir = "/tmp/smoke"
verification_cnf_dir = "/tmp/verification"
benchmark_dir = "/tmp/benchmark"
vbs_file = "/tmp/vbs.csv"

[tools]
drat_checker = "third_party/tools/drat-trim/drat-trim"

[iteration]
max_cycles = 3

[llm]
api_key = "env:DEEPSEEK_API_KEY"
planner_model = "deepseek-v4-pro"
coder_model = "deepseek-v4-pro"

[execution]
parallel_workers = 2
timeout_seconds = 5
""",
        encoding="utf-8",
    )
    config = load_config(config_path)
    assert config.llm.api_key == "test-key"
    assert config.paths.project_root == tmp_path
    assert config.execution.parallel_workers == 2
