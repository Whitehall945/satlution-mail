# Rule 03 - Mandatory Logging

This rule makes logs part of the correctness process, not an optional debugging aid.

## Purpose

SATLUTION’s loop is only useful when each cycle leaves an auditable trail. The paper emphasizes `CHANGELOG.md`, `HYPOTHESIS.md`, `RESULTS.md`, and runtime feedback as part of the iteration record. The implementation also keeps structured runtime logs and JSONL events so that the next agent pass can reason about what changed, what failed, and what was promoted.

## Required documents

Every solver cycle must maintain these repository documents:

- `HYPOTHESIS.md`: what the agent intended to change and why.
- `CHANGELOG.md`: what was actually changed in the repository.
- `RESULTS.md`: what the evaluation showed and how to interpret it.

The files must exist in the solver directory. They are part of the artifact lineage and must be updated each cycle.

## Required runtime logs

The framework must produce logs for:

- the overall runtime,
- each cycle,
- planning,
- coding,
- rule compliance,
- evaluation,
- feedback,
- rule evolution.

The log stream should include enough information to reconstruct the cycle:

- cycle id,
- step name,
- worker id when relevant,
- task or instance id,
- command executed,
- duration,
- exit code,
- failure message,
- metric summary.

## What must be recorded

At a minimum, each cycle should leave records of:

- the current cycle number,
- the champion/challenger boundary,
- the planning decision summary,
- the files modified by the coding agent,
- the compliance result,
- the build result,
- the smoke-test result,
- the correctness-check result,
- the large-benchmark summary,
- the feedback/reward summary,
- the rule evolution outcome.

This is not only for humans. The next planning pass depends on these artifacts.

## Operational standards

Use structured logging whenever possible. Plain text logs are acceptable for narrative summaries, but every important event should also be represented in machine-readable form.

Recommended artifacts:

- `logs/runtime/app.log`
- `logs/runtime/app.jsonl`
- `logs/cycles/cycle_x/events.jsonl`
- `logs/cycles/cycle_x/*.log`

Do not hide information by over-compressing logs into a single sentence.

## Prohibited behavior

Do not:

- delete logs after a failed cycle,
- suppress crash information,
- overwrite the previous cycle’s evidence,
- skip `RESULTS.md`,
- leave `HYPOTHESIS.md` or `CHANGELOG.md` stale,
- write empty logs that do not identify the cause of failure,
- modify logs to make a bad iteration look good.

If a cycle fails, the failure must be visible.

## Why this matters

The paper’s rule system is explicitly designed to turn rules into active gates with measurable effectiveness. Logging is how those gates become auditable and learnable. Without logs, automatic rule evolution has nothing reliable to inspect.

## References

- SATLUTION paper, Section 3: Logging and Rule System.
- SATLUTION paper, appendix rule-evolution scripts.
- ACM artifact guidance on evidence of execution and validation.
