# satlution-mail Architecture

The framework keeps the SATLUTION cycle structure, stores framework rules under `.claude/rules/`, and stores stable SAT solver expert knowledge under `.claude/knowledge/`.

```text
load config
  -> create SATLUTION_x
  -> planning agent through Claude Code
  -> coding agent through Claude Code
  -> rule compliance
  -> evaluate(SATLUTION_x)
       -> build
       -> smoke CNF check
       -> SAT/UNSAT correctness check
       -> parallel benchmark
       -> metrics
  -> feedback
  -> rule evolution
  -> champion update
```

The planning agent reads both rule files and knowledge files each cycle. Rule files define gates and constraints; knowledge files provide stable SAT-solver design priors and seed-solver profiles.
