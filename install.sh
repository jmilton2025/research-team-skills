#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
SKILLS_DIR="${HOME:?HOME must be set}/.claude/skills"
BACKUPS_DIR="$HOME/.claude/skill-backups"
skills=(research-plan mod-guide analysis report two-reviewer-agent-check
        usertesting-plan usertesting-script usertesting-html usertesting-orchestrator)

# Reject a partial checkout before moving any personal skill out of the way.
for skill in "${skills[@]}"; do
  if [[ ! -f "$REPO_DIR/skills/$skill/SKILL.md" ]]; then
    echo "Missing skills/$skill/SKILL.md. Install from a complete checkout." >&2
    exit 1
  fi
done

# A manual install may already expose the whole skills directory through one link.
if [[ "$SKILLS_DIR" -ef "$REPO_DIR/skills" ]]; then
  echo "All skills are already available through $SKILLS_DIR"
  exit 0
fi
if [[ -L "$SKILLS_DIR" ]]; then
  echo "$SKILLS_DIR links elsewhere. Leaving that collection untouched; review the link before installing." >&2
  exit 1
fi
mkdir -p "$SKILLS_DIR"
for skill in "${skills[@]}"; do
  src="$REPO_DIR/skills/$skill"
  dst="$SKILLS_DIR/$skill"
  if [[ -L "$dst" && "$dst" -ef "$src" ]]; then
    echo "Already linked /$skill"
    continue
  fi
  if [[ -e "$dst" || -L "$dst" ]]; then
    # Reserve a new empty directory even when earlier backups (or broken links) exist.
    mkdir -p "$BACKUPS_DIR"
    backup=$(mktemp -d "$BACKUPS_DIR/$skill.XXXXXXXX")
    mv "$dst" "$backup/$skill"
    echo "Saved $dst to $backup/$skill"
  fi
  # Link by basename into the parent. Never force-replace or nest inside a skill.
  ln -s "$src" "$SKILLS_DIR/"
  echo "Linked /$skill → $src"
done

echo "Done. Open Claude Code and type / to see the skills."
