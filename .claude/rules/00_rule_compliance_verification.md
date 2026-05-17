# Rule 00 - Rule Compliance Verification

This rule is the first gate in every cycle. Nothing reaches evaluation until the repository, solver layout, and rule files are consistent with the framework contract.

## Purpose

SATLUTION-style evolution is only safe when the agent works inside a predictable repository structure and respects a fixed set of documentation and correctness constraints. The paper makes this explicit: a static rulebase is used to prune misleading exploration, and a compliance gate runs before evaluation. The SAT Competition output format and proof requirements add another layer of hard constraints that must be enforced before any benchmark run.

## Mandatory checks

Before a solver candidate is allowed to enter `evaluate.py`, verify all of the following:

1. The solver directory has the required StarExec-style structure.
2. The rule files exist under `.claude/rules/` and are readable.
3. The repository contains the current-cycle documentation artifacts.
4. The build entrypoint and run wrapper exist and are executable.
5. The solver code does not obviously violate the project-wide safety constraints.
6. The evaluation harness has not been modified to hide failures.

The required solver layout is the one documented in the implementation plan:

```text
SATLUTION_x/
  bin/
    solver_binary
    starexec_run_default
  src/
  build/
  CHANGELOG.md
  HYPOTHESIS.md
  RESULTS.md
  starexec_build
```

Do not accept a candidate that is missing any of these paths.

## Required documentation presence

The repository must contain:

- `CHANGELOG.md` for factual code changes in the current cycle.
- `HYPOTHESIS.md` for the intended change, the expected effect, and the risk profile.
- `RESULTS.md` for the observed evaluation outcome and reasoning.
- `.claude/rules/00_rule_compliance_verification.md` through `.claude/rules/05_automatic_rule_evolution.md`.

These files are not decorative. They are part of the reproducibility contract: artifact evaluation guidance from ACM expects artifacts to be documented, complete, exercisable, and supported by evidence of verification and validation.

## Build and wrapper checks

The following files must exist and must be the ones actually used by the cycle:

- `starexec_build`
- `bin/starexec_run_default`
- `bin/solver_binary`

If the solver directory is intended to be evaluated, `starexec_build` must be the build entrypoint. If `starexec_run_default` exists, it must be the competition-compliant execution wrapper used by the runtime harness.

Do not allow a candidate that only works through a hidden side path, a local developer shortcut, or a file not referenced by the standard build/run contract.

## Safety and structure checks

The paper explicitly treats the solver as a sequential, single-threaded C/C++ program and forbids portfolio-style solver construction inside the evolved solver itself. Keep that boundary intact.

Reject candidates that:

- introduce solver-internal multi-threading or a portfolio/parallel solve mode,
- bypass the required solver directory layout,
- remove or weaken the documentation files,
- alter evaluation scripts to make the candidate appear better than it is,
- hard-code benchmark-specific behavior into the repository layout or wrapper.

This gate is about shape and discipline, not about performance.

## Failure handling

If compliance fails, stop the cycle immediately. Do not continue to build, smoke-test, or benchmark the solver.

The failure report should be precise enough for the coding agent to act on it in the next iteration:

- missing file or directory,
- wrong executable or wrapper,
- rule file absent,
- documentation absent,
- unexpected structure,
- evidence of evaluation bypass.

The right response is to fix the repository and re-run compliance. Do not patch the compliance checker to mask the failure.

## Operational command

The framework-level compliance check is run with the repository-local script:

```bash
bash scripts/rule_compliance_checker.sh SATLUTION_x
```

That script should be treated as an executable gate, not as a loose helper.

## References

- SATLUTION paper, Section 3: Rule System and Verification.
- SAT Competition 2024 output format.
- ACM Artifact Review and Badging guidelines.
