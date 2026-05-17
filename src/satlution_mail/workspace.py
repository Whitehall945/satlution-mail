from __future__ import annotations

import shutil
from pathlib import Path

from satlution_mail.models import CycleState, RuntimeConfig


REQUIRED_SOLVER_PATHS = (
    "bin",
    "bin/solver_binary",
    "bin/starexec_run_default",
    "src",
    "build",
    "CHANGELOG.md",
    "HYPOTHESIS.md",
    "RESULTS.md",
    "starexec_build",
)


def create_cycle_dir(config: RuntimeConfig, state: CycleState, cycle_id: int) -> Path:
    destination = config.paths.cycle_root / f"SATLUTION_{cycle_id:04d}"
    if destination.exists():
        raise FileExistsError(f"Cycle directory already exists: {destination}")
    source = state.champion_dir or _first_seed(config)
    if not source.exists():
        raise FileNotFoundError(f"Source solver does not exist: {source}")
    shutil.copytree(source, destination, symlinks=True)
    ensure_solver_layout(destination)
    return destination


def ensure_solver_layout(solver_dir: Path) -> None:
    missing = [relative for relative in REQUIRED_SOLVER_PATHS if not (solver_dir / relative).exists()]
    if missing:
        raise FileNotFoundError(
            f"{solver_dir} does not satisfy SATLUTION solver layout; missing: {', '.join(missing)}"
        )


def _first_seed(config: RuntimeConfig) -> Path:
    first_key = sorted(config.seeds)[0]
    return config.seeds[first_key]

