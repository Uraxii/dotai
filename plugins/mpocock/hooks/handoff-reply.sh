#!/usr/bin/env bash
# Tells the agent the exact reply to write after it creates or edits a
# handoff file, so it does not choose a format itself.
#
# Usage: handoff-reply.sh --harness claude|codex|copilot|devin
# - claude: PostToolUse on Write|Edit|MultiEdit, path in tool_input.file_path.
# - codex: PostToolUse on apply_patch, paths in the patch's file headers.
# - copilot: postToolUse on edit|create, path in toolArgs.
# - devin: PostToolUse on write, edit or apply_patch, path in tool_input or
#   in the patch's file headers.
#
# It acts only on a file that exists and whose name has the form
# handoff_<YYYYMMDDTHHMMSSZ>_<name>.md. When an edit names more than one, the
# last one counts. It reads title and next_session_name from the file's
# header and injects the reply text.
#
# Hook protocol:
# - stdin: the harness's hook input JSON.
# - stdout: JSON that adds the reply text to the agent's context.
# - exit code: 0. Any error or missing data prints nothing. Never crash the
#   session.
#
# It needs only bash and awk; handoff-reply.awk reads the JSON and the header.

harness=
[ "${1:-}" = --harness ] && harness=${2:-}
case "$harness" in claude | codex | copilot | devin) ;; *) exit 0 ;; esac

hooks_dir=${BASH_SOURCE[0]%[/\\]*}
[ "$hooks_dir" = "${BASH_SOURCE[0]}" ] && hooks_dir=.
read_with() {
  LC_ALL=C JSON_MODE= MODE=$1 HARNESS=$harness awk -f "$hooks_dir/hook-json.awk" -f "$hooks_dir/handoff-reply.awk" "${@:2}" 2>/dev/null
}

fields=$(read_with payload) || exit 0
{
  IFS= read -r cwd
  paths=$(cat)
} <<<"$fields"
cwd=${cwd//\\//}
[ -n "$cwd" ] || cwd=${DEVIN_PROJECT_DIR:-$PWD}

file=
while IFS= read -r path; do
  path=${path%$'\r'}
  path=${path//\\//}
  [ -n "$path" ] || continue
  case "$path" in /* | [A-Za-z]:/*) ;; *) path="$cwd/$path" ;; esac
  [[ "${path##*/}" =~ ^handoff_[0-9]{8}T[0-9]{6}Z_[a-z0-9_]+\.md$ ]] || continue
  [ -f "$path" ] && file=$path
done <<<"$paths"
[ -n "$file" ] || exit 0
# Git Bash: pwd -W gives C:/... where pwd gives /c/...; elsewhere -W fails.
dir=${file%/*}
# A file at a root leaves "" or a bare drive such as C:, and cd "" stays put.
case "$dir" in "" | [A-Za-z]:) dir+=/ ;; esac
dir=$(CDPATH= cd -- "$dir" 2>/dev/null && { pwd -W 2>/dev/null || pwd; }) || exit 0
file="${dir%/}/${file##*/}"

header=$(read_with header "$file") || exit 0
title=${header%%$'\n'*}
next_session=${header#*$'\n'}
[ -n "$title" ] && [ -n "$next_session" ] && [ "$title" != "$header" ] || exit 0

# A fence longer than any backtick run in the path, so the path cannot close it.
fence='```'
while [[ $file == *"$fence"* ]]; do fence+='`'; done

context="The handoff file changed: $file
When the handoff is complete, end your turn as follows. If you have a tool that sends files to the user, send this file with it. Then write the text below exactly, and write nothing after it. The title and the next session name are copied from the file header.

Handoff: $title
Next session name: $next_session

$fence
@$file
$fence"
quoted=$(LC_ALL=C JSON_MODE=quote JSON_TEXT=$context awk -f "$hooks_dir/hook-json.awk" 2>/dev/null) || exit 0
[ -n "$quoted" ] || exit 0

if [ "$harness" = copilot ]; then
  printf '{"additionalContext":%s}\n' "$quoted"
else
  printf '{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":%s}}\n' "$quoted"
fi
exit 0
