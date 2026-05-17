#!/usr/bin/env bash
set -euo pipefail

CYCLE="${1:?usage: cycle_learning_pipeline.sh CYCLE_NUMBER}"
SCRIPT_DIR="scripts"
LOG_DIR=".claude/log"
mkdir -p "$LOG_DIR"

bash "$SCRIPT_DIR/post_cycle_rule_analyzer.sh" "$CYCLE"
bash "$SCRIPT_DIR/auto_rule_updater.sh" "$CYCLE"
bash "$SCRIPT_DIR/rule_version_manager.sh" "$CYCLE"

SUMMARY_LOG="$LOG_DIR/cycle_${CYCLE}_rule_evolution_summary.md"
{
  echo "# Cycle $CYCLE Rule Evolution Summary"
  echo
  echo "Rule evolution pipeline completed."
} > "$SUMMARY_LOG"

