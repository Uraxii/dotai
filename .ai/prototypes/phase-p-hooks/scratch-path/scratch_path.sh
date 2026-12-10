#!/usr/bin/env bash
# Runs the real in_project_allowed from steer's block_markdown_edits.sh, with
# the same symlink rule as its main body. Usage: scratch_path.sh STEER_SH FILE CWD
# Exit 0 = inside <git top>/.ai/.
set -f
# shellcheck source=/dev/null
source <(sed -n '/^lexical()/,/^}/p; /^absolute()/,/^}/p; /^in_project_allowed()/,/^}/p' "$1")
if path=$(absolute "$2" "$3") && [ -L "$path" ]; then exit 1; fi
in_project_allowed "$2" "$3"
