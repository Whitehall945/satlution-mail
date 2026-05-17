from __future__ import annotations

from pathlib import Path

from satlution_mail.models import EvaluationReport, FeedbackReport, RuntimeConfig
from satlution_mail.serialization import write_json


def write_feedback(
    config: RuntimeConfig,
    solver_dir: Path,
    eval_report: EvaluationReport,
) -> FeedbackReport:
    metrics = eval_report.metrics
    promoted = eval_report.correctness_succeeded and metrics.invalid == 0 and metrics.crash == 0
    reward = float(metrics.solved) - metrics.par2 / float(config.execution.timeout_seconds)
    summary = (
        f"solved={metrics.solved}, sat={metrics.sat}, unsat={metrics.unsat}, "
        f"timeout={metrics.timeout}, crash={metrics.crash}, invalid={metrics.invalid}, "
        f"par2={metrics.par2:.6f}"
    )
    results_md = solver_dir / "RESULTS.md"
    results_md.write_text(_results_markdown(eval_report, promoted, reward, summary), encoding="utf-8")
    report = FeedbackReport(
        cycle_id=eval_report.cycle_id,
        promoted=promoted,
        reward=reward,
        summary=summary,
    )
    cycle_name = f"cycle_{eval_report.cycle_id:04d}" if eval_report.cycle_id is not None else solver_dir.name
    write_json(config.paths.report_root / cycle_name / "feedback.json", report)
    return report


def _results_markdown(
    eval_report: EvaluationReport,
    promoted: bool,
    reward: float,
    summary: str,
) -> str:
    return "\n".join(
        [
            "# RESULTS",
            "",
            f"Cycle: {eval_report.cycle_id}",
            f"Promoted: {promoted}",
            f"Reward: {reward:.6f}",
            "",
            "## Summary",
            "",
            summary,
            "",
        ]
    )

