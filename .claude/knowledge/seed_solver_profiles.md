# Seed Solver Profiles

This document summarizes expert knowledge embedded in the seed solvers used by the project. The planning agent should read it every cycle together with `.claude/rules/*.md` and `sat_solver_design_priors.md`.

The goal is not to worship any one seed solver. The goal is to understand what each seed contributes and how changes may affect SAT, UNSAT, memory, and proof generation.

## kissat-sc2024 / Kissat family

Kissat is a modern sequential CDCL solver from the CaDiCaL/Kissat line. It is a strong base for algorithmic evolution because it already combines competitive CDCL engineering with aggressive preprocessing and inprocessing.

Important design themes from the SAT Competition 2024 Kissat description:

- clausal congruence closure,
- syntactic gate extraction,
- bit-level congruence closure,
- probing inprocessing,
- clausal equivalence sweeping,
- bounded variable addition,
- bounded variable elimination,
- dynamic LBD/glue limits,
- tiered learned-clause database reduction,
- vivification with propagation/tick budgets,
- focused and stable modes,
- careful handling of proof-generation compatibility.

Planning implications:

- Kissat is a good place to explore inprocessing scheduling and clause database policy.
- Changes to vivification and database reduction must be measured against propagation cost.
- Stable/focused mode interactions can shift SAT vs. UNSAT performance.
- Proof generation must be checked whenever preprocessing or inprocessing changes.

Risk:

- Kissat is already heavily tuned; broad rewrites are more likely to break invariants than help.

## kissat-mab-binary

Kissat MAB Binary comes from the Kissat MAB family and focuses on preserving selected information from learned clauses during bounded variable elimination.

The SAT Competition 2024 description explains the motivation: when a variable is eliminated, resolvents from original/irredundant clauses are usually kept, while learned/redundant clauses containing that variable may be deleted. This can lose useful learned information. Keeping all learned resolvents is too expensive, so Kissat MAB Binary keeps a limited subset, especially resolvents of binary learned clauses.

Planning implications:

- learned clauses can contain valuable information that should not always be discarded during elimination,
- binary learned clauses are attractive because they are cheap and often powerful,
- preserving learned information must be balanced against memory growth,
- BVE and learned-clause retention should be evaluated with memory and propagation cost.

Risk:

- blindly keeping more resolvents can explode memory and slow propagation.

## kissat-mab-dc

Kissat MAB-DC is based on Kissat MAB. The main idea is to improve the MAB reward function used to choose between branching heuristics such as VSIDS and CHB during restarts.

The SAT Competition 2024 description states that Kissat MAB originally used UCB to choose between VSIDS and CHB at restart boundaries. Kissat MAB-DC changes the reward function to reflect decisions and conflicts since the last restart, with the intuition that a larger decision-to-conflict relationship can indicate a more efficient branching heuristic for the current phase.

Planning implications:

- restart boundaries are natural heuristic-switching points,
- reward functions should be cheap,
- reward functions should reflect CDCL progress rather than superficial counters,
- compare SAT and UNSAT subsets separately because branching choices can shift the trade-off.

Risk:

- the reward function can be gamed by local behavior that does not improve solved count or PAR-2.

## AMSAT

AMSAT, the Amiens Marseille SAT solver, is based on lstech maple, which itself is MiniSAT-derived. Its 2024 solver description emphasizes improvements based on variable activity and formula simplification.

Important design themes:

- failed literal detection,
- implied literal detection,
- equivalent literal detection,
- activity-guided selection of variables for detection,
- bounded variable elimination,
- preserving selected learned-clause resolvents with small LBD and size,
- variable mapping and space compression,
- learned-clause removal using variable activity and LBD,
- reduced frequency or tuned threshold for clause garbage collection.

Planning implications:

- MiniSAT/Maple-style solvers are useful for simpler, transparent heuristic ideas.
- Activity can guide both branching and simplification scheduling.
- Failed/implied/equivalent literal detection is useful but must be budgeted.
- Clause garbage collection frequency is a performance lever, not just memory hygiene.

Risk:

- detection procedures and equivalence substitutions can break model reconstruction if not handled carefully.

## BreakID-Kissat

BreakID-Kissat combines the BreakID symmetry-breaking preprocessor with Kissat. The main idea is to detect formula symmetries, generate symmetry-breaking clauses, and solve the augmented formula with Kissat.

The 2024 system description highlights a proof issue: traditional DRAT support is not enough for general symmetry breaking, so the solver uses VeriPB-style certificates and a VeriPB/CakePB verification pipeline. This is a strong example of the project rule that advanced techniques are only acceptable if their proof obligations remain checkable.

Planning implications:

- symmetry breaking can be powerful on structured instances,
- preprocessing can add clauses that guide search without changing satisfiability,
- proof format compatibility determines whether the technique is usable in verified tracks,
- symmetry-breaking clauses must be tied to a verifiable certificate path.

Risk:

- symmetry techniques can look attractive but fail the proof-generation requirement.

## Cross-seed lessons

The seed solvers suggest a few high-value directions:

- adapt branching rather than replace it wholesale,
- use restarts as mode-switching boundaries,
- make learned-clause deletion sensitive to LBD, size, and recent use,
- budget inprocessing by propagation ticks or conflict counts,
- preserve proof generation when adding simplifications,
- watch memory and propagation cost when preserving more learned information,
- evaluate SAT and UNSAT behavior separately.

The strongest changes are often narrow:

- a better scoring rule,
- a safer inprocessing schedule,
- a more accurate clause retention threshold,
- a limited preservation of useful binary information,
- a proof-safe simplification change.

Avoid large rewrites unless the feedback clearly shows the solver is failing in a broad architectural way.

## Sources

- SAT Competition 2024 Proceedings, CaDiCaL/Gimsatul/IsaSAT/Kissat system description.
- SAT Competition 2024 Proceedings, BreakID-Kissat system description.
- SAT Competition 2024 Proceedings, ESA Solvers, Kissat MAB Binary and AMSAT system description.
- SAT Competition 2024 Proceedings, Kissat MAB-DC system description.
- Cherif, Habet, and Terrioux, Combining VSIDS and CHB Using Restarts in SAT.
- Li et al., A New Variable Ordering for In-processing Bounded Variable Elimination in SAT Solvers.

