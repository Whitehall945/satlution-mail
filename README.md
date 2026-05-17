# satlution-mail

`satlution-mail` is a SATLUTION-style SAT solver self-evolution framework. It keeps the SAT domain, uses Claude Code through a custom Anthropic-compatible API, and stores framework rules under `.claude/rules/`.

The repository intentionally does not contain benchmark data, smoke CNFs, verification CNFs, VBS files, or seed solver source trees. All external paths are configured in `configs/runtime.toml`.

## Environment

The conda environment created for this project is:

```bash
conda activate satlution-mail
```

Install the package in editable mode:

```bash
pip install -e ".[dev]"
```

## Claude Code API

The framework calls Claude Code through `~/claude_code_deepseek_test/run_claude_code_deepseek.sh`. Export API variables before running agent-backed commands:

```bash
export DEEPSEEK_API_KEY='sk-...'
export DEEPSEEK_MODEL='deepseek-v4-pro'
```

The wrapper maps these values to Claude Code's `ANTHROPIC_*` environment variables.

## Commands

```bash
satlution-mail run --config configs/runtime.toml
satlution-mail evaluate outputs/cycles/SATLUTION_0001 --config configs/runtime.toml
satlution-mail audit-rules outputs/cycles/SATLUTION_0001 --config configs/runtime.toml
```

## Rule Files

Framework rules live in `.claude/rules/`. Stable SAT solver expert knowledge lives in `.claude/knowledge/` and is injected into the planning agent every cycle.
