from __future__ import annotations

from pathlib import Path
from typing import Any

from satlution_mail.models import CycleState, FeedbackReport, RuntimeConfig
from satlution_mail.serialization import read_json, write_json


def load_state(config: RuntimeConfig) -> CycleState:
    path = _session_path(config)
    if not path.exists():
        return CycleState()
    payload = read_json(path)
    champion = payload.get("champion_dir")
    return CycleState(
        next_cycle=int(payload["next_cycle"]),
        champion_dir=Path(champion) if champion else None,
        champion_metrics=_dict(payload.get("champion_metrics", {})),
        last_failure=payload.get("last_failure"),
    )


def save_state(config: RuntimeConfig, state: CycleState) -> None:
    write_json(_session_path(config), state)


def promote_or_reject(
    config: RuntimeConfig,
    state: CycleState,
    solver_dir: Path,
    feedback: FeedbackReport,
    metrics: dict[str, Any],
) -> CycleState:
    if feedback.promoted:
        champion_dir: Path | None = solver_dir
        champion_metrics = metrics
        last_failure: str | None = None
    else:
        champion_dir = state.champion_dir
        champion_metrics = state.champion_metrics
        last_failure = feedback.summary
    next_state = CycleState(
        next_cycle=(feedback.cycle_id or state.next_cycle) + 1,
        champion_dir=champion_dir,
        champion_metrics=champion_metrics,
        last_failure=last_failure,
    )
    save_state(config, next_state)
    return next_state


def _session_path(config: RuntimeConfig) -> Path:
    return config.paths.state_root / "session.json"


def _dict(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("Expected JSON object")
    return value
