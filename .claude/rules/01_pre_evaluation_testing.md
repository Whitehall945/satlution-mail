# Rule 01 - Pre-Evaluation Testing

This rule defines the fast correctness gate that runs before any full benchmark evaluation.

## Purpose

The paper is explicit about the verification pipeline: compile first, then smoke-test on a small known set of CNFs, and only then proceed to deeper correctness checks and performance evaluation. The point of this gate is to catch broken builds, crashes, obvious semantic regressions, and wrapper mistakes before they waste large-scale evaluation time.

This rule is also informed by general artifact-evaluation practice: repeatable computational elements should be exercised through clear commands and a described environment, and test instructions should be part of the artifact rather than hidden in the evaluator.

## Stage 1: build

The candidate solver must compile with the standard build command.

Required behavior:

- use the repository's `starexec_build` entrypoint,
- fail immediately on any compile or link error,
- preserve the build log,
- do not continue to smoke tests if the build fails.

Do not treat a broken build as a warning. It is a failed iteration.

## Stage 2: smoke tests

After a successful build, run the solver on the smoke CNF set.

The paper uses a small set of trivial CNFs to exercise basic behavior such as unit propagation and simple SAT/UNSAT cases. The exact smoke directory is configured outside the repository, but the rule is fixed:

- the smoke set must contain known easy instances,
- it must include both satisfiable and unsatisfiable examples,
- it must be small enough to run quickly,
- it must catch crashes, assertion failures, and blatantly wrong answers.

Any of the following is a smoke-test failure:

- segmentation fault,
- assertion failure,
- exit status indicating a crash,
- malformed stdout,
- wrong SAT/UNSAT claim,
- missing proof or assignment for the claimed result,
- timeout on a trivial instance.

## What to capture

The smoke gate should retain enough evidence to explain the failure:

- the exact command used,
- the CNF path,
- stdout,
- stderr,
- exit code,
- runtime,
- job directory,
- any proof or assignment file that was emitted.

This is not optional. The whole point of the gate is to produce actionable feedback for the next coding pass.

## Allowed outcomes

Only three outcomes are acceptable here:

1. Build fails and the cycle is blocked.
2. Build succeeds but smoke tests fail and the cycle is blocked.
3. Build and smoke tests succeed and the solver can proceed to the deeper correctness gate.

Do not let a candidate advance if it has only been partially validated.

## Agent behavior

The coding agent should use failures from this rule to make a targeted repair in the next cycle. The repair target should be specific: one crash site, one wrapper bug, one build issue, or one obvious output mismatch.

Do not respond by broadening the benchmark or weakening the test. The correct response is to fix the solver or the wrapper, not the gate.

## References

- SATLUTION paper, Section 3: Verification and Correctness Safeguards.
- ACM artifact evaluation guidance on documentation and exercisable artifacts.
- RTSS 2024 artifact instructions on repeatable computational elements.
