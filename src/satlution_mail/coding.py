from __future__ import annotations

from pathlib import Path

from satlution_mail.agents import run_claude_code
from satlution_mail.models import CycleState, PlannerDecision, RuntimeConfig
from satlution_mail.serialization import write_json


def apply_plan(
    config: RuntimeConfig,
    solver_dir: Path,
    plan: PlannerDecision,
    state: CycleState,
) -> None:
    prompt = _build_prompt(config, solver_dir, plan, state)
    raw_response = run_claude_code(
        config=config,
        workdir=solver_dir,
        prompt=prompt,
        model=config.llm.coder_model,
        max_turns=12,
    )
    write_json(
        config.paths.report_root / f"cycle_{plan.cycle_id:04d}" / "coding_response.json",
        {"raw_response": raw_response},
    )


def _build_prompt(
    config: RuntimeConfig,
    solver_dir: Path,
    plan: PlannerDecision,
    state: CycleState,
) -> str:
    rules = "\n\n".join(
        f"## {path.name}\n{path.read_text(encoding='utf-8')}"
        for path in sorted(config.paths.rule_root.glob("*.md"))
    )
    return f"""You are the coding agent for SATLUTION cycle {plan.cycle_id}.

Apply the planner decision to this solver repository. Edit only files inside the current repository.
Do not run long benchmarks. Do not modify framework files outside this solver directory.
If the requested change is impossible, fail explicitly.

Planner objective:
{plan.objective}

Planner rationale:
{plan.rationale}

Change requests:
{_format_change_requests(plan)}

Validation focus:
{chr(10).join("- " + item for item in plan.validation_focus)}

Risks:
{chr(10).join("- " + item for item in plan.risks)}

Coder instruction:
{plan.coder_instruction}

Champion directory: {state.champion_dir}
Solver directory: {solver_dir}

Rules:
{rules}
"""


def _format_change_requests(plan: PlannerDecision) -> str:
    lines = []
    for idx, request in enumerate(plan.change_requests, start=1):
        lines.append(
            "\n".join(
                [
                    f"{idx}. target: {request.target}",
                    f"   action: {request.action}",
                    f"   instruction: {request.instruction}",
                    f"   reason: {request.reason}",
                    f"   expected_effect: {request.expected_effect}",
                ]
            )
        )
    return "\n".join(lines)

