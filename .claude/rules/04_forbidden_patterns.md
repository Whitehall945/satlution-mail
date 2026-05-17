# Rule 04 - Forbidden Patterns

This rule enumerates the patterns the agent must not introduce.

## Purpose

The paper describes forbidden rules as the part of the rulebase that blocks known bad patterns and keeps the solver evolution away from plausible but misleading directions. This rule is meant to be actionable, not rhetorical. It should name the patterns that repeatedly cause unsoundness, non-reproducibility, or wasted cycles.

## Forbidden solver patterns

The solver must not include:

- heuristic-only termination that guesses SAT or UNSAT,
- any change that bypasses assignment checking for SAT claims,
- any change that bypasses proof validation for UNSAT claims,
- hidden benchmark-specific branches,
- hard-coded answers or canned model/proof emission,
- portfolio or parallel solver composition inside the solver binary,
- solver-internal multi-threading when the project contract requires a single-threaded solver,
- stateful shortcuts that depend on one benchmark family only,
- changes that work by breaking the evaluator instead of improving the solver,
- changes that suppress or spoof runtime errors.

## Forbidden repository patterns

The repository must not drift into these shapes:

- missing `HYPOTHESIS.md`, `CHANGELOG.md`, or `RESULTS.md`,
- missing `starexec_build` or `bin/starexec_run_default`,
- rule files absent from `.claude/rules/`,
- evaluation scripts edited to skip verification,
- logs deleted or overwritten to hide failure evidence,
- a custom command path that bypasses the documented build/run contract,
- benchmark data checked into the repository,
- silent behavior changes without any changelog entry.

## Forbidden code patterns

Keep the codebase free of:

- ad-hoc static buffers where the project contract disallows them,
- unsafe manual memory management where the solver conventions forbid it,
- side effects hidden behind helper functions that appear pure,
- catch-all exception swallowing,
- fallback paths that mask an error instead of failing explicitly,
- “if this fails, try something else silently” logic in the main workflow,
- self-modifying evaluation logic,
- evaluation-time conditionals that special-case the current benchmark set.

## Forbidden evaluation patterns

The evaluation pipeline must not:

- accept a candidate that has not passed build and smoke checks,
- benchmark a solver whose correctness gate failed,
- reinterpret unknown or invalid outputs as solved instances,
- hide benchmark failures behind summary aggregation,
- continue large-scale evaluation after a failed correctness gate,
- ignore proof-checker failures,
- suppress crash traces or timeouts.

## How to use this rule

When the post-cycle analyzer discovers a new failure mode, the pattern should be appended here as a concrete banned form, preferably with:

- a short title,
- the code or process pattern,
- the reason it is forbidden,
- the symptom it prevents.

This rule should grow over time, but only by adding genuinely observed failure patterns.

## References

- SATLUTION paper, Section 3: Rule System and Self-Evolution.
- SATLUTION appendix: rule evolution examples.
- DRAT-trim proof verification assumptions.
