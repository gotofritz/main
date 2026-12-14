#!/usr/bin/env bash
# Tests for check-tdd.sh. Run: bash .claude/hooks/test-check-tdd.sh (or make test-hooks)
#
# Ported from nutrisho's TypeScript hook to Python: the hook gates modules
# under src/ and looks for their tests under tests/.
set -uo pipefail

HOOK="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/check-tdd.sh"
PASS=0
FAIL=0

# run <expect: allow|block> <description> <file_path> [files to pre-create...]
run() {
  local expect="$1" desc="$2" file="$3"
  shift 3

  local sandbox
  sandbox=$(mktemp -d)
  ( cd "$sandbox" && git init -q . )

  # the target file itself exists for Edit-like cases only when listed below
  for f in "$@"; do
    mkdir -p "$sandbox/$(dirname "$f")"
    : > "$sandbox/$f"
  done
  mkdir -p "$sandbox/$(dirname "$file")"

  local out actual
  out=$(cd "$sandbox" && printf '{"tool_input":{"file_path":"%s"}}' "$sandbox/$file" \
    | bash "$HOOK" 2>/dev/null)

  if [[ -z "$out" ]]; then
    actual=allow
  elif grep -q '"continue":false' <<<"$out"; then
    actual=block
  else
    actual=allow
  fi

  if [[ "$actual" == "$expect" ]]; then
    PASS=$((PASS + 1))
    printf '  ok   %s\n' "$desc"
  else
    FAIL=$((FAIL + 1))
    printf '  FAIL %s (expected %s, got %s)\n' "$desc" "$expect" "$actual"
    [[ -n "$out" ]] && printf '       output: %s\n' "$out"
  fi

  rm -rf "$sandbox"
}

echo "check-tdd.sh"

# --- gated source without a test -------------------------------------------
run block "module with no test"                src/miyagi/katas.py
run block "nested module with no test"         src/miyagi/store/log.py

# --- gated source with a test ----------------------------------------------
run allow "test at the top of tests/"   src/miyagi/katas.py      tests/test_katas.py
run allow "mirrored tests/ tree"        src/miyagi/store/log.py  tests/store/test_log.py
run allow "test in another folder"      src/miyagi/store/log.py  tests/test_log.py
run allow "suffixed test name"          src/miyagi/katas.py      tests/katas_test.py

# --- a test that does not match ---------------------------------------------
run block "unrelated stem does not count"     src/miyagi/katas.py  tests/test_store.py
run block "prefix of the stem does not count" src/miyagi/katas.py  tests/test_katas_extra.py
run block "a test outside tests/ does not count" src/miyagi/katas.py  scratch/test_katas.py

# --- never gated --------------------------------------------------------------
run allow "package __init__"   src/miyagi/__init__.py
run allow "__main__ entrypoint" src/miyagi/__main__.py
run allow "conftest"           tests/conftest.py
run allow "a test itself"      tests/test_katas.py
run allow "file under tests/"  tests/helpers.py
run allow "markdown"           src/miyagi/README.md
run allow "toml"               pyproject.toml
run allow "hook script"        .claude/hooks/check-tdd.sh
run allow "python outside src/" scripts/tool.py

echo
printf 'passed %d, failed %d\n' "$PASS" "$FAIL"
[[ "$FAIL" -eq 0 ]]
