#!/usr/bin/env bash
set -euo pipefail

SOLVER="${1:?usage: rule_compliance_checker.sh SATLUTION_x}"
RULE_DIR=".claude/rules"

for file in \
  00_rule_compliance_verification.md \
  01_pre_evaluation_testing.md \
  02_critical_correctness.md \
  03_mandatory_logging.md \
  04_forbidden_patterns.md \
  05_automatic_rule_evolution.md
do
  [[ -f "$RULE_DIR/$file" ]]
done

[[ -d "$SOLVER/bin" ]]
[[ -f "$SOLVER/bin/solver_binary" ]]
[[ -f "$SOLVER/bin/starexec_run_default" ]]
[[ -d "$SOLVER/src" ]]
[[ -d "$SOLVER/build" ]]
[[ -f "$SOLVER/CHANGELOG.md" ]]
[[ -f "$SOLVER/HYPOTHESIS.md" ]]
[[ -f "$SOLVER/RESULTS.md" ]]
[[ -f "$SOLVER/starexec_build" ]]

