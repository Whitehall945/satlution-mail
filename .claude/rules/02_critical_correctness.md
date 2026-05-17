# Rule 02 - Critical Correctness

This rule defines the soundness boundary. Performance improvements are irrelevant if the solver is not correct.

## Purpose

The paper treats correctness as non-negotiable. SATLUTION does not allow heuristic-only termination, predictive answers, or any change that bypasses proof or solution validation. The SAT Competition output contract gives the operational form of that requirement: SAT answers need a satisfying assignment, UNSAT answers need a proof, and the harness must be able to verify the claim.

## Core correctness contract

The solver may only emit one of the following honest outcomes:

- `SATISFIABLE` with a valid satisfying assignment,
- `UNSATISFIABLE` with a valid proof artifact when required by the track,
- `UNKNOWN` when the solver genuinely cannot conclude.

Never convert uncertainty into a guessed SAT or UNSAT answer.

For satisfiable results:

- the output must follow the solver output format,
- the assignment must satisfy every clause of the original formula,
- partial assignments are acceptable only if every clause is still satisfied,
- the emitted values must be internally consistent.

For unsatisfiable results:

- the solver must produce the required proof file,
- the proof must be checkable by the configured checker,
- the proof artifact must correspond to the exact instance that was solved.

For unknown results:

- the solver must be honest about the failure to conclude,
- the candidate is not promoted as a solved instance,
- the evaluator must not reinterpret `UNKNOWN` as a proof of correctness.

## No instance-specific cheating

Do not introduce logic that special-cases benchmark names, benchmark families, or known instance identifiers to manufacture good-looking outputs.

Forbidden patterns include:

- `if instance_name == ...: return SAT`,
- benchmark-only branches that bypass the search procedure,
- hidden result tables that map input names to final answers,
- output scripts that emit canned assignments or proofs without actually deriving them,
- tuning code that only behaves correctly on the current evaluation set.

The solver must generalize beyond the current benchmark split.

## No solver-internal parallel portfolio mode

The framework may run many solver *processes* in parallel during evaluation. The solver binary itself must remain sequential and single-threaded.

Do not add:

- thread pools inside the solver,
- portfolio branches between different solvers inside one binary,
- speculative multi-worker solving inside the target solver,
- race-prone shared state across workers.

This is not a performance tuning project inside the solver. It is a repository-scale evolutionary workflow with sequential solver semantics.

## Proof and assignment validation

The evaluator must be able to verify solver claims externally:

- SAT claims are checked by validating the returned assignment against the formula.
- UNSAT claims are checked by validating the proof with the configured proof checker.

For the current SAT track, the output convention from the competition is:

- `s SATISFIABLE`
- `s UNSATISFIABLE`
- `s UNKNOWN`

and UNSAT certificates are written to `proof.out` in the competition format.

## What a correctness regression looks like

Treat the following as correctness regressions:

- the solver returns SAT and the model does not satisfy the formula,
- the solver returns UNSAT and the proof checker rejects the proof,
- the solver claims a result that the output parser cannot verify,
- the solver crashes on an instance that should be routine,
- the solver only works when the evaluator is modified to hide failures.

These are blockers. They are not performance trade-offs.

## References

- SAT Competition 2024 output format and certificate requirements.
- DRAT-trim documentation for UNSAT proof checking.
- SATLUTION paper, Section 3: Verification and Correctness Safeguards.
