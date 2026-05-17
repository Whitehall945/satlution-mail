from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from satlution_mail.agents import run_claude_code
from satlution_mail.models import ChangeRequest, CycleState, PlannerDecision, RuntimeConfig
from satlution_mail.serialization import write_json


def create_plan(config: RuntimeConfig, solver_dir: Path, state: CycleState) -> PlannerDecision:
    cycle_id = _cycle_id_from_solver_dir(solver_dir)
    prompt = _build_prompt(config, solver_dir, state, cycle_id)
    raw_response = run_claude_code(
        config=config,
        workdir=solver_dir,
        prompt=prompt,
        model=config.llm.planner_model,
        max_turns=4,
    )
    payload = _extract_json_object(raw_response)
    decision = PlannerDecision(
        cycle_id=cycle_id,
        objective=_required_str(payload, "objective"),
        rationale=_required_str(payload, "rationale"),
        change_requests=[
            ChangeRequest(
                target=_required_str(item, "target"),
                action=_required_str(item, "action"),
                instruction=_required_str(item, "instruction"),
                reason=_required_str(item, "reason"),
                expected_effect=_required_str(item, "expected_effect"),
            )
            for item in _required_list(payload, "change_requests")
        ],
        validation_focus=[str(item) for item in _required_list(payload, "validation_focus")],
        risks=[str(item) for item in _required_list(payload, "risks")],
        coder_instruction=_required_str(payload, "coder_instruction"),
        raw_response=raw_response,
    )
    write_json(config.paths.report_root / f"cycle_{cycle_id:04d}" / "planner_decision.json", decision)
    return decision


def _build_prompt(
    config: RuntimeConfig,
    solver_dir: Path,
    state: CycleState,
    cycle_id: int,
) -> str:
    rules = _read_rules(config.paths.rule_root)
    knowledge = _read_knowledge(config.paths.knowledge_root)
    previous = _read_existing_cycle_docs(solver_dir)
    return f"""You are the planning agent for SATLUTION cycle {cycle_id}.

Create a concrete SAT solver modification plan for this repository.

Return exactly one JSON object, with no markdown fences and no surrounding prose, matching:
{{
  "objective": "string",
  "rationale": "string",
  "change_requests": [
    {{
      "target": "string",
      "action": "string",
      "instruction": "string",
      "reason": "string",
      "expected_effect": "string"
    }}
  ],
  "validation_focus": ["string"],
  "risks": ["string"],
  "coder_instruction": "string"
}}

Current solver directory: {solver_dir}
Current champion: {state.champion_dir}
Champion metrics: {json.dumps(state.champion_metrics, sort_keys=True)}
Last failure: {state.last_failure}

Rules:
{rules}

Stable SAT solver expert knowledge:
{knowledge}

Existing cycle documents:
{previous}
"""


def _read_rules(rule_root: Path) -> str:
    files = sorted(rule_root.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No rule files found in {rule_root}")
    chunks = []
    for path in files:
        chunks.append(f"## {path.name}\n{path.read_text(encoding='utf-8')}")
    return "\n\n".join(chunks)


def _read_knowledge(knowledge_root: Path) -> str:
    files = sorted(knowledge_root.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No knowledge files found in {knowledge_root}")
    chunks = []
    for path in files:
        chunks.append(f"## {path.name}\n{path.read_text(encoding='utf-8')}")
    return "\n\n".join(chunks)


def _read_existing_cycle_docs(solver_dir: Path) -> str:
    chunks = []
    for name in ("CHANGELOG.md", "HYPOTHESIS.md", "RESULTS.md"):
        path = solver_dir / name
        if path.exists():
            chunks.append(f"## {name}\n{path.read_text(encoding='utf-8')}")
    return "\n\n".join(chunks)


def _extract_json_object(raw_response: str) -> dict[str, Any]:
    text = raw_response.strip()
    if text.startswith("{"):
        parsed = json.loads(text)
    else:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match is None:
            raise ValueError(f"Planner response did not contain a JSON object:\n{raw_response}")
        parsed = json.loads(match.group(0))
    if not isinstance(parsed, dict):
        raise ValueError("Planner JSON root must be an object")
    return parsed


def _required_str(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"Planner JSON field {key} must be a non-empty string")
    return value


def _required_list(payload: dict[str, Any], key: str) -> list[Any]:
    value = payload.get(key)
    if not isinstance(value, list):
        raise ValueError(f"Planner JSON field {key} must be a list")
    return value


def _cycle_id_from_solver_dir(solver_dir: Path) -> int:
    match = re.search(r"SATLUTION_(\d+)$", solver_dir.name)
    if match is None:
        raise ValueError(f"Cannot infer cycle id from solver directory name: {solver_dir.name}")
    return int(match.group(1))
