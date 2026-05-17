# Rule 05 - Automatic Rule Evolution

This rule defines how the rulebase changes after each cycle.

## Purpose

The paper’s rule system is not static. It is intentionally designed to learn from failure patterns, then harden the next cycle. That means the rules must be machine-actionable, versioned, and able to incorporate new constraints without manual rewriting of the whole policy set.

## Cycle flow

After a cycle completes, the framework must:

1. analyze the cycle’s failures and performance regressions,
2. decide whether a new rule or a rule tightening is needed,
3. update the rule files,
4. version the resulting rule set,
5. keep the new rules available to the next planning pass.

The rule evolution mechanism should be driven by actual evidence, not speculation.

## Inputs to the analyzer

The analyzer should inspect:

- compile errors,
- link errors,
- smoke-test crashes,
- SAT/UNSAT mismatches,
- invalid proofs,
- missing documentation,
- forbidden pattern hits,
- suspicious benchmark regressions,
- repeated process failures.

The goal is to infer what should become a permanent prevention rule.

## Update style

Rule updates should be concrete and specific. Prefer:

- one failure pattern per new forbidden block,
- one process weakness per tightening note,
- one verification gap per compliance update,
- one logging gap per mandatory logging update.

Do not rewrite the whole rulebase when only one failure mode changed.

## Versioning requirements

Every rule evolution should produce a versioned snapshot of the rule files. That snapshot should be traceable to the cycle that generated it.

The version manager should preserve:

- the current rule files,
- a version tag,
- the cycle number that triggered the update,
- a record that the new version became active.

## Machine-actionable format

The rule files should stay readable as markdown, but they must also remain easy for scripts to inspect and update.

That means:

- stable file names,
- stable rule numbers,
- clear section headings,
- explicit banned patterns,
- explicit update triggers,
- no ambiguity about which file governs which behavior.

## What not to do

Do not let the rulebase evolve into vague commentary. Avoid rules that say only “be careful” or “prefer correctness” without a testable constraint.

Do not let rule updates bypass review of the cycle evidence. A new rule should map back to an observed failure or repeated process gap.

Do not let the update pipeline silently modify the rules without creating a traceable summary.

## References

- SATLUTION paper, Section 3: Rule System: Initialization and Self-Evolution.
- SATLUTION appendix: automatic rule evolution scripts.
- General reproducibility practice in artifact-driven development.
