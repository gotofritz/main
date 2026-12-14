#!/usr/bin/env bash
# Block writing a Python module under src/ when no matching test exists.
#
# Ported from nutrisho's TypeScript hook: only src/ is gated, and only a test
# under tests/ counts. A module `katas.py` is satisfied by `test_katas.py` or
# `katas_test.py` anywhere under tests/ (a mirrored tree or flat).
#
# Escape hatch: SKIP_TDD_HOOK=1. AGENTS.md allows skipping TDD only for
# throwaway prototypes, generated code, and config — ask first.
set -uo pipefail

[[ "${SKIP_TDD_HOOK:-}" == "1" ]] && exit 0

FILE=$(jq -r '.tool_input.file_path // empty' 2>/dev/null)
[[ -n "$FILE" ]] || exit 0

ROOT=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
REL="${FILE#"$ROOT"/}"

# --- only Python source under src/ is gated ---------------------------------
case "$REL" in
  src/*.py) ;;
  *) exit 0 ;;
esac

BASE=$(basename "$REL")

# --- package markers and thin entrypoints -----------------------------------
case "$BASE" in
  __init__.py | __main__.py | conftest.py) exit 0 ;;
esac

# --- does a matching test exist? --------------------------------------------
STEM="${BASE%.py}"
TESTS="$ROOT/tests"

if [[ -d "$TESTS" ]]; then
  hit=$(find "$TESTS" \
    -type d \( -name __pycache__ -o -name .pytest_cache \) -prune -o \
    -type f \( -name "test_$STEM.py" -o -name "${STEM}_test.py" \) -print -quit 2>/dev/null)
  [[ -n "$hit" ]] && exit 0
fi

# --- block ------------------------------------------------------------------
jq -nc --arg stem "$STEM" --arg rel "$REL" \
  '{continue:false,
    stopReason:("TDD violation: no test covers \($rel). Write tests/.../test_\($stem).py FIRST, watch it fail, then implement.")}'
exit 0
