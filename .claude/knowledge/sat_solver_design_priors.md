# SAT Solver Design Priors

This document is stable expert knowledge for the planning agent. It should be read in every cycle before proposing solver changes. It is not a rule gate by itself; it is the background used to generate plausible SAT-solver improvements while the rule files enforce correctness boundaries.

## CDCL baseline

Modern competitive SAT solvers are built around CDCL: Boolean constraint propagation, decisions, conflict analysis, learned clauses, non-chronological backtracking, restarts, and learned-clause deletion. The planner should treat this loop as the backbone of the solver. Changes that improve one component must preserve the invariants of the others.

The core loop is:

```text
propagate assignments
  -> if conflict:
       analyze implication graph
       learn asserting clause
       backjump to assertion level
       bump variables / clauses
       maybe restart
       maybe reduce learned clauses
       maybe invoke inprocessing
  -> else if all variables assigned:
       return SAT with assignment
  -> else:
       choose branch variable and phase
```

The important engineering lesson is that the solver is a coupled system. Branching, restarts, clause minimization, propagation speed, proof logging, and database reduction interact. A change that improves one micro-metric can easily make the whole solver worse.

## Conflict analysis

Conflict analysis should keep producing sound learned clauses. The most common competitive baseline is first-UIP learning with clause minimization and activity updates. When exploring alternatives such as multi-UIP, recursive minimization, reason side bumping, or binary reason handling, preserve these constraints:

- the learned clause must be implied by the current formula,
- the backjump level must make the learned clause asserting,
- clause minimization must not remove a literal unless the implication remains valid,
- proof logging must still justify learned and deleted clauses,
- activity updates must not depend on benchmark identity.

Conflict analysis is a tempting place to optimize because it directly affects branching signals and learned-clause quality. It is also a high-risk area because unsound minimization or proof logging mistakes can yield invalid UNSAT claims.

## Branching heuristics

Branching is one of the highest-leverage components in CDCL. The goal is not merely to pick high-activity variables, but to generate useful conflicts and useful learned clauses with low overhead.

### VSIDS

VSIDS and EVSIDS rank variables by conflict participation with decay. The practical value is that they focus the search on variables recently involved in conflicts. Empirical analysis of VSIDS connects it to temporally focused high-centrality variables and bridge variables in industrial SAT instances.

Useful directions:

- tune bump and decay schedules,
- distinguish conflicts that produce stronger learned clauses,
- avoid overreacting to noisy short bursts,
- preserve very low overhead.

Risk:

- excessive sophistication in scoring can cost more than it saves.

### CHB

CHB treats branching more like an online learning problem. It uses conflict feedback and exponential recency weighting to reward variables that contribute to useful conflicts. CHB can diversify behavior relative to VSIDS and has been shown to outperform VSIDS in some solver settings.

Useful directions:

- use CHB in phases or modes where VSIDS stagnates,
- couple CHB switching to restart boundaries,
- track whether CHB improves SAT, UNSAT, or both.

Risk:

- CHB can have different strengths from VSIDS and may need careful scheduling rather than unconditional replacement.

### LRB

LRB is based on the idea that a variable is useful when it contributes to learning. It estimates a learning rate signal for branching variables. It is particularly relevant when the planner wants to reason about conflicts learned per decision rather than raw activity alone.

Useful directions:

- compare learning signal against decision count,
- track whether the heuristic reduces wasted decisions,
- use LRB-related signals for adaptive switching.

Risk:

- learned-clause quantity is not always learned-clause quality.

### MAB combinations

Kissat MAB-style solvers combine multiple branching heuristics, especially VSIDS and CHB, using a multi-armed bandit policy. The point is to exploit the fact that different instances and phases can favor different heuristics. Restarts provide natural switching points.

Useful directions:

- select between heuristics at restart boundaries,
- keep reward functions cheap and local,
- compare decisions and conflicts since the last restart,
- avoid rewards that can be gamed by increasing superficial activity.

Risk:

- a reward function that does not match CDCL progress can select the wrong heuristic.

## Restarts

Restarts are not just a way to recover from bad decisions. They shape the search distribution, refresh heuristic behavior, and create opportunities to switch phases or branching strategies. Restarts help with heavy-tailed behavior, but too many restarts can starve deep reasoning and too few can trap the solver in poor regions.

Common restart trade-offs:

- frequent restarts help satisfiable and search-space exploration cases,
- slower or more stable phases can help unsatisfiable reasoning,
- restart intervals interact with variable decay and phase saving,
- restart boundaries are good places to switch branching heuristic modes,
- restart policies should be measured separately on SAT and UNSAT subsets.

Do not optimize restart frequency only against total solved count. Look at SAT solved, UNSAT solved, PAR-2, and cutoff distribution.

## Clause database reduction

Learned clauses are necessary for CDCL power, but too many learned clauses slow propagation and memory usage. Competitive solvers retain clauses using signals such as LBD/glue, size, activity, recency, and whether a clause participated in recent conflict analysis.

Important ideas:

- low-LBD clauses are often valuable,
- binary and short clauses are cheap and powerful,
- clauses used recently deserve protection,
- tiered databases can separate clauses kept unconditionally from those given a second chance,
- reduction schedules should avoid memory blow-ups and propagation slowdown,
- deletion policies should preserve proof logging correctness.

Kissat-style dynamic glue limits are an example of adapting retention thresholds to actual observed clause-use statistics. This is usually safer than hard-coding one threshold for all instances.

Risks:

- deleting too aggressively can harm UNSAT proofs,
- keeping too much can slow BCP,
- using a metric without understanding mode-specific behavior can overfit.

## Preprocessing and inprocessing

Preprocessing transforms the formula before search. Inprocessing runs transformations during search. These can be powerful, but they must be proof-safe and assignment-reconstruction-safe.

Common techniques:

- bounded variable elimination,
- blocked clause elimination,
- self-subsuming resolution,
- clause vivification,
- equivalent literal detection,
- failed literal detection,
- subsumption,
- probing,
- gate extraction,
- congruence closure,
- symmetry breaking when supported by proof logging.

Safe use requires:

- preserving satisfiability,
- updating reconstruction data if variables are eliminated or substituted,
- emitting valid proof steps for UNSAT tracks,
- respecting propagation or tick budgets,
- avoiding transformations whose proof format cannot justify them.

The SAT Competition 2024 Kissat description is a useful warning: a pure-literal-related implementation was deactivated because it was not compatible with DRAT proof checking. The answer may be correct while the proof is not. In this project, that is still a failed candidate.

## Bounded variable elimination and ESA

BVE can reduce formulas, but the variable order is crucial. ESA, variable Elimination Scheduled by Activity, orders in-processing BVE using variable activity so that variables heavily involved in recent conflicts are protected from elimination. The intuition is that those variables may be important for future resolution steps.

Useful directions:

- eliminate low-activity variables first,
- preserve variables involved in recent conflicts,
- limit resolvent growth,
- vivify generated resolvents,
- keep only high-quality resolvents from learned clauses when memory is a risk.

Risk:

- BVE can make an instance harder even if it reduces one local metric.

## Clause vivification

Vivification can remove redundant literals or discover stronger clauses by probing candidate clauses under partial assumptions. It is useful but expensive, so competitive solvers often allocate budgets based on propagation ticks, clause tiers, or glue/size.

Useful directions:

- vivify high-value learned clauses first,
- use leftover budget carefully across tiers,
- revisit clauses marked as not yet vivified,
- separate irredundant and redundant clause handling,
- keep proof logging valid for every strengthening.

Risk:

- spending too much time vivifying can reduce throughput,
- unsound strengthening invalidates proofs.

## Proof generation

Proof production is a hard correctness boundary. If a transformation cannot be justified in the proof format used by the evaluator, it must not be enabled for verified UNSAT runs.

Safe planning assumptions:

- every learned clause must be justified,
- every deletion must be compatible with the proof format,
- preprocessing and inprocessing must emit the required proof steps,
- assignment reconstruction must remain valid after simplification,
- proof checker failure blocks the cycle.

Do not optimize by weakening proof obligations.

## Sequential solver constraint

The framework can run many solver processes in parallel across benchmark instances. The solver binary itself must remain a sequential solver. This distinction matters.

Allowed:

- many independent solver processes during evaluation,
- one solver process per CNF,
- OS-level parallelism across tasks.

Not allowed:

- internal portfolio mode,
- solver-internal thread pools,
- multiple engines racing inside one solver binary,
- thread-dependent nondeterminism inside the candidate.

## Planning heuristics for this project

Prefer modifications that are:

- local enough to evaluate,
- compatible with proof generation,
- measurable by SAT/UNSAT split,
- unlikely to hide correctness issues,
- grounded in known CDCL mechanisms.

Be skeptical of changes that:

- only improve easy SAT instances,
- make UNSAT proof generation fragile,
- increase memory without clear benefit,
- depend on one benchmark family,
- require changing the evaluator to look successful.

## Sources

- Marques-Silva and Sakallah, GRASP: A Search Algorithm for Propositional Satisfiability.
- Moskewicz et al., Chaff: Engineering an Efficient SAT Solver.
- Een and Sorensson, An Extensible SAT-solver.
- Audemard and Simon, Predicting Learnt Clauses Quality in Modern SAT Solvers.
- Biere and Frohlich, Evaluating CDCL Variable Scoring Schemes.
- Liang et al., Understanding VSIDS Branching Heuristics in CDCL SAT Solvers.
- Liang et al., Learning Rate Based Branching Heuristic for SAT Solvers.
- Liang et al., Exponential Recency Weighted Average Branching Heuristic for SAT Solvers.
- Cherif, Habet, and Terrioux, Combining VSIDS and CHB Using Restarts in SAT.
- Li et al., A New Variable Ordering for In-processing Bounded Variable Elimination in SAT Solvers.
- SAT Competition 2024 solver descriptions.

