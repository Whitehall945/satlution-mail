from __future__ import annotations

import os
import subprocess
from pathlib import Path

from satlution_mail.models import RuntimeConfig


def run_claude_code(
    config: RuntimeConfig,
    workdir: Path,
    prompt: str,
    model: str,
    max_turns: int,
) -> str:
    env = os.environ.copy()
    env["DEEPSEEK_API_KEY"] = config.llm.api_key
    env["DEEPSEEK_MODEL"] = model

    command = [
        str(config.paths.claude_wrapper),
        "--permission-mode",
        "bypassPermissions",
        "--max-turns",
        str(max_turns),
        "-p",
        prompt,
    ]
    result = subprocess.run(
        command,
        cwd=workdir,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "Claude Code failed\n"
            f"command: {' '.join(command)}\n"
            f"exit_code: {result.returncode}\n"
            f"stdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}"
        )
    return result.stdout

