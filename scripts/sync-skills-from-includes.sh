#!/usr/bin/env bash
# Sync SKILL.md files from canonical ~/.claude/includes/*.md sources.
# Preserves SKILL.md frontmatter (---...---), replaces body with include content.
# Targets: the marketplace skills in scripts/skill-include-map.sh, plus every
# existing Codex skill ~/.codex/skills/core-<stem>/SKILL.md (<- <stem>.md).
#
# Usage:
#   ./scripts/sync-skills-from-includes.sh          # sync all mapped skills
#   ./scripts/sync-skills-from-includes.sh --dry-run # show what would change

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
INCLUDES_DIR="$HOME/.claude/includes"
CODEX_SKILLS_DIR="$HOME/.codex/skills"

DRY_RUN=false
if [[ "${1:-}" == "--dry-run" ]]; then
  DRY_RUN=true
fi

# Mapping: skill_path -> include_filename
# Single source of truth lives in scripts/skill-include-map.sh — sourced by
# both this script and scripts/hooks/block-skill-edits.sh (repo-local hook).
# shellcheck source=skill-include-map.sh
source "$SCRIPT_DIR/skill-include-map.sh"

synced=0
skipped=0
errors=0

# sync_one <target SKILL.md> <display label> <include filename>
# Preserves the target's frontmatter and replaces its body with the include.
sync_one() {
  local skill_path="$1" label="$2" include_name="$3"
  local include_path="$INCLUDES_DIR/$include_name"
  local frontmatter include_content new_content current_content

  # Validate both files exist
  if [[ ! -f "$skill_path" ]]; then
    echo "SKIP: $label (skill file not found)"
    skipped=$((skipped + 1))
    return
  fi

  if [[ ! -f "$include_path" ]]; then
    echo "SKIP: $label (include $include_name not found)"
    skipped=$((skipped + 1))
    return
  fi

  # Extract frontmatter (everything between first --- and second ---)
  frontmatter=$(awk '/^---$/{c++; if(c==2){print; exit}} {print}' "$skill_path")

  if [[ -z "$frontmatter" ]] || ! echo "$frontmatter" | head -1 | grep -q '^---$'; then
    echo "ERROR: $label (no valid frontmatter found)"
    errors=$((errors + 1))
    return
  fi

  # Build new SKILL.md: frontmatter + blank line + sync note + blank line + include content
  include_content=$(cat "$include_path")

  new_content="${frontmatter}

<!-- Auto-synced from ~/.claude/includes/${include_name} — do not edit manually -->

${include_content}"

  # Check if content actually changed
  current_content=$(cat "$skill_path")
  if [[ "$current_content" == "$new_content" ]]; then
    echo "OK:   $label (already in sync)"
    skipped=$((skipped + 1))
    return
  fi

  if [[ "$DRY_RUN" == true ]]; then
    echo "WOULD SYNC: $label <- $include_name"
  else
    echo "$new_content" > "$skill_path"
    echo "SYNCED: $label <- $include_name"
  fi
  synced=$((synced + 1))
}

# Marketplace skills (this repo; agy reads them from here directly).
for mapping in "${MAPPINGS[@]}"; do
  skill_rel="${mapping%%:*}"
  sync_one "$REPO_ROOT/$skill_rel" "$skill_rel" "${mapping##*:}"
done

# Codex skills: every existing ~/.codex/skills/core-<stem>/SKILL.md is synced
# from ~/.claude/includes/<stem>.md. Skills that do not exist are never created.
for codex_skill in "$CODEX_SKILLS_DIR"/core-*/SKILL.md; do
  [[ -f "$codex_skill" ]] || continue
  codex_name="$(basename "$(dirname "$codex_skill")")"
  sync_one "$codex_skill" "~/.codex/skills/$codex_name/SKILL.md" "${codex_name#core-}.md"
done

echo ""
echo "--- Summary ---"
echo "Synced:  $synced"
echo "Skipped: $skipped"
echo "Errors:  $errors"

if [[ "$DRY_RUN" == true ]]; then
  echo "(dry run — no files modified)"
fi
