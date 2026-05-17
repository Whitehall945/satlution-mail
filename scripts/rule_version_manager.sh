#!/usr/bin/env bash
set -euo pipefail

CYCLE="${1:?usage: rule_version_manager.sh CYCLE_NUMBER}"
RULE_DIR=".claude/rules"
VERSION="$(date +%Y%m%d)-cycle-${CYCLE}"

mkdir -p "$RULE_DIR/versions/$VERSION"
cp "$RULE_DIR"/*.md "$RULE_DIR/versions/$VERSION/"
echo "$VERSION" > "$RULE_DIR/CURRENT_VERSION"

