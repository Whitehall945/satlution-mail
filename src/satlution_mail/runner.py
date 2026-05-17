from __future__ import annotations

from satlution_mail import coding, evaluate, feedback, planning, rules, state, workspace
from satlution_mail.config import ensure_runtime_directories, validate_external_paths
from satlution_mail.logging import runtime_logger
from satlution_mail.models import RuntimeConfig
from satlution_mail.serialization import to_jsonable


def run(config: RuntimeConfig) -> None:
    ensure_runtime_directories(config)
    validate_external_paths(config)
    rules.check_rule_placeholders(config)
    current_state = state.load_state(config)

    while current_state.next_cycle <= config.iteration.max_cycles:
        cycle_id = current_state.next_cycle
        with runtime_logger(config, cycle_id) as logger:
            logger.event("runner", "cycle_start", f"starting cycle {cycle_id}")
            solver_dir = workspace.create_cycle_dir(config, current_state, cycle_id)
            logger.event("workspace", "created", str(solver_dir))
            plan = planning.create_plan(config, solver_dir, current_state)
            logger.event("planning", "created", plan.objective)
            coding.apply_plan(config, solver_dir, plan, current_state)
            logger.event("coding", "applied", "planner decision applied")
            rules.check_compliance(config, solver_dir)
            logger.event("rules", "passed", "rule compliance passed")
            eval_report = evaluate.evaluate_solver(config, solver_dir)
            logger.event("evaluation", "completed", "evaluation completed", metrics=eval_report.metrics)
            feedback_report = feedback.write_feedback(config, solver_dir, eval_report)
            logger.event("feedback", "written", feedback_report.summary)
            rules.evolve_rules(config, solver_dir, eval_report, feedback_report)
            logger.event("rules", "evolved", "rule evolution completed")
            current_state = state.promote_or_reject(
                config=config,
                state=current_state,
                solver_dir=solver_dir,
                feedback=feedback_report,
                metrics=to_jsonable(eval_report.metrics),
            )
            logger.event("runner", "cycle_end", f"finished cycle {cycle_id}")

