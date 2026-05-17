from __future__ import annotations

import subprocess
from pathlib import Path

from satlution_mail.models import EvaluationReport, FeedbackReport, RuleUpdateReport, RuntimeConfig


RULE_FILENAMES = (
    "00_rule_compliance_verification.md",
    "01_pre_evaluation_testing.md",
    "02_critical_correctness.md",
    "03_mandatory_logging.md",
    "04_forbidden_patterns.md",
    "05_automatic_rule_evolution.md",
)


def check_rule_placeholders(config: RuntimeConfig) -> None:
    missing = [name for name in RULE_FILENAMES if not (config.paths.rule_root / name).exists()]
    if missing:
        raise FileNotFoundError(f"Missing rule placeholder files: {', '.join(missing)}")


def check_compliance(config: RuntimeConfig, solver_dir: Path) -> None:
    check_rule_placeholders(config)
    script = config.paths.project_root / "scripts" / "rule_compliance_checker.sh"
    _run_script(config, script, solver_dir)


def evolve_rules(
    config: RuntimeConfig,
    solver_dir: Path,
    eval_report: EvaluationReport,
    feedback_report: FeedbackReport,
) -> RuleUpdateReport:
    cycle_id = eval_report.cycle_id or feedback_report.cycle_id
    if cycle_id is None:
        raise ValueError("Rule evolution requires a cycle id")
    script = config.paths.project_root / "scripts" / "cycle_learning_pipeline.sh"
    _run_script(config, script, Path(str(cycle_id)))
    return RuleUpdateReport(cycle_id=cycle_id, updated_files=[])


def _run_script(config: RuntimeConfig, script: Path, argument: Path) -> None:
    if not script.exists():
        raise FileNotFoundError(f"Missing rule script: {script}")
    result = subprocess.run(
        ["bash", str(script), str(argument)],
        cwd=config.paths.project_root,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Rule script failed: {script}\n"
            f"exit_code: {result.returncode}\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )
