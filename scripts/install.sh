#!/usr/bin/env sh
# Install /token-save as a personal Claude Code skill (~/.claude/skills/token-save).
set -eu
src="$(cd "$(dirname "$0")/.." && pwd)/skills/token-save"
dest="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/token-save"
mkdir -p "$(dirname "$dest")"
rm -rf "$dest"
cp -R "$src" "$dest"
echo "Installed to $dest. Start a new Claude Code session, then run /token-save"
