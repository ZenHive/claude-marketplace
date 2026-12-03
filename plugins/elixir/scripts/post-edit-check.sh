#!/usr/bin/env bash
# Post-edit hook for Elixir files: compile with warnings-as-errors, run the
# matching test file. Deterministic mechanics only — no style nudges, no
# project-wide analyzers (those belong to the reviewer, CI and post-merge QA
# per verification-policy.md). The file is never rewritten: phxagents'
# format-elixir.sh checks formatting on edit (step 0 covers where it can't), and pre-commit-unified.sh checks it
# before a commit. Rewriting the file in a PostToolUse hook also races the
# next Edit ("file modified since read").

set -eo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../lib/lib.sh"
source "$SCRIPT_DIR/../lib/postedit-utils.sh"

MAX_OUTPUT_LINES=50
OUTPUT_SECTIONS=""

add_section() {
  local title="$1"
  local content="$2"
  if [[ -n "$content" ]]; then
    OUTPUT_SECTIONS="${OUTPUT_SECTIONS}## ${title}\n${content}\n\n"
  fi
}

read_hook_input
parse_postedit_input || { emit_suppress_json; exit 0; }
is_elixir_file "$HOOK_FILE_PATH" || { emit_suppress_json; exit 0; }
PROJECT_ROOT=$(find_mix_project_root_from_file "$HOOK_FILE_PATH") || { emit_suppress_json; exit 0; }
SESSION_DIR="${CLAUDE_PROJECT_DIR:-$PWD}"  # before cd: the dir phxagents' format check looks at
cd "$PROJECT_ROOT"

# phxagents (elixir-phoenix@<marketplace>) enabled in the effective settings?
# Precedence user < project < local, like Claude Code. Any error -> "no".
phx_enabled() {
  command -v jq >/dev/null 2>&1 || return 1
  local cfg="${CLAUDE_CONFIG_DIR:-$HOME/.claude}" v f files=()
  for f in "$cfg/settings.json" "$SESSION_DIR/.claude/settings.json" \
           "$SESSION_DIR/.claude/settings.local.json"; do
    [[ -f "$f" ]] && files+=("$f")
  done
  [[ ${#files[@]} -gt 0 ]] || return 1
  v=$(jq -rs '[.[] | .enabledPlugins // {} | to_entries[]
               | select(.key | startswith("elixir-phoenix@"))] | last | .value // false' \
        "${files[@]}" 2>/dev/null) || return 1
  [[ "$v" == "true" ]]
}

# 0. Format check, read-only. Skipped only where phxagents' format-elixir.sh
#    already reports it: phxagents is enabled and the session's project dir
#    itself has mix.exs (phx is silent for a nested Mix project such as
#    monorepo-root/backend/, and absent without the plugin or under Cursor).
#    ZENHIVE_FORCE_FORMAT_CHECK=1 (set by the Cursor adapter) always checks.
if [[ "${ZENHIVE_FORCE_FORMAT_CHECK:-0}" == "1" ]] || ! { [[ -f "$SESSION_DIR/mix.exs" ]] && phx_enabled; }; then
  set +e
  FORMAT_OUTPUT=$(mix format --check-formatted "$HOOK_FILE_PATH" 2>&1)
  FORMAT_EXIT=$?
  set -e
  if [[ $FORMAT_EXIT -ne 0 ]]; then
    add_section "Format" "Not formatted: ${HOOK_FILE_PATH} (run mix format)\n$(truncate_output "$FORMAT_OUTPUT" 10 "mix format --check-formatted")"
  fi
fi

# 1. Compile with warnings-as-errors (success is silent)
set +e
COMPILE_OUTPUT=$(mix compile --warnings-as-errors 2>&1)
COMPILE_EXIT=$?
set -e
if [[ $COMPILE_EXIT -ne 0 ]]; then
  COMPILE_TRUNCATED=$(truncate_output "$COMPILE_OUTPUT" "$MAX_OUTPUT_LINES" "mix compile --warnings-as-errors")
  add_section "Compile" "$COMPILE_TRUNCATED"
fi

# 2. Matching test: lib/foo.ex → test/foo_test.exs, or the edited test file itself
CORRESPONDING_TEST=""
if [[ "$HOOK_FILE_PATH" =~ _test\.exs$ ]]; then
  CORRESPONDING_TEST="$HOOK_FILE_PATH"
elif [[ "$HOOK_FILE_PATH" =~ ^(.*/)?lib/(.+)\.ex$ ]]; then
  RELATIVE_PATH="${BASH_REMATCH[2]}"
  CANDIDATE="${PROJECT_ROOT}/test/${RELATIVE_PATH}_test.exs"
  [[ -f "$CANDIDATE" ]] && CORRESPONDING_TEST="$CANDIDATE"
fi

if [[ -n "$CORRESPONDING_TEST" ]] && has_mix_dependency "ex_unit_json" "$PROJECT_ROOT"; then
  set +e
  TEST_OUTPUT=$(mix test.json "$CORRESPONDING_TEST" 2>&1)
  TEST_EXIT=$?
  set -e
  if [[ $TEST_EXIT -ne 0 ]]; then
    TEST_TRUNCATED=$(truncate_output "$TEST_OUTPUT" "$MAX_OUTPUT_LINES" "mix test.json \"$CORRESPONDING_TEST\"")
    add_section "Test (${CORRESPONDING_TEST##*/})" "$TEST_TRUNCATED"
  fi
fi

if [[ -z "$OUTPUT_SECTIONS" ]]; then
  emit_suppress_json
else
  FINAL_OUTPUT=$(echo -e "$OUTPUT_SECTIONS" | sed 's/\\n/\n/g')
  emit_context_json "$FINAL_OUTPUT"
fi

exit 0
