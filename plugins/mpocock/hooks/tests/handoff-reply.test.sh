#!/bin/bash
# Behavior tests for handoff-reply.sh.

HOOKS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLUGIN_ROOT_DIR="$(dirname "$HOOKS_DIR")"
# shellcheck source=../../../../scripts/hook-test-assertions.sh
. "$PLUGIN_ROOT_DIR/../../scripts/hook-test-assertions.sh"

HOOK="$HOOKS_DIR/handoff-reply.sh"
WORK=$(cd -P "$(mktemp -d)" && pwd) || exit 1
trap 'rm -rf "$WORK"' EXIT

name=handoff_1764771930_auth_migration.md
file="$WORK/.handoffs/$name"
mkdir -p "$WORK/.handoffs"
cat >"$file" <<'EOF'
---
title: "Auth migration"
created_utc: "2026-12-03T14:25:30Z"
repository: ""
branch: "main"
commit: "abc1234"
previous: ""
next_session_name: "Move sessions to Redis"
---

## Objective
EOF

# reply FILE TITLE NEXT_SESSION_NAME FENCE: the injected text for FILE.
reply() {
  printf 'The handoff file changed: %s\nWhen the handoff is complete, end your turn as follows. If you have a tool that sends files to the user, send this file with it. Then write the text below exactly, and write nothing after it. The title and the next session name are copied from the file header.\n\nHandoff: %s\nNext session name: %s\n\n%s\n@%s\n%s' \
    "$1" "$2" "$3" "$4" "$1" "$4"
}
expected_post=$(jq -cn --arg c "$(reply "$file" "Auth migration" "Move sessions to Redis" '```')" \
  '{hookSpecificOutput: {hookEventName: "PostToolUse", additionalContext: $c}}')
expected_copilot=$(jq -cn --arg c "$(reply "$file" "Auth migration" "Move sessions to Redis" '```')" '{additionalContext: $c}')

claude_payload() {
  jq -cn --arg c "$WORK" --arg p "$1" '{cwd: $c, tool_name: "Write", tool_input: {file_path: $p}}'
}
patch_payload() {
  jq -cn --arg c "$WORK" --arg p "$1" '{cwd: $c, tool_name: "apply_patch", tool_input: {command: $p}}'
}
copilot_payload() {
  jq -cn --arg c "$WORK" --arg p "$1" '{cwd: $c, toolName: "edit", toolArgs: ({path: $p} | tojson)}'
}
devin_payload() {
  jq -cn --arg c "$WORK" --arg p "$1" '{cwd: $c, tool_name: "write", tool_input: {path: $p}}'
}
patch_text="*** Begin Patch
*** Update File: README.md
@@
-a
+b
*** Add File: .handoffs/$name
+x
*** End Patch"

run_hook "$HOOK" --harness claude <<<"$(claude_payload "$file")"
expect_equal "claude: the reply JSON" "$expected_post"$'\n' "$STDOUT"
expect_equal "claude: exits 0" 0 "$STATUS"

run_hook "$HOOK" --harness claude <<<"$(claude_payload ".handoffs/$name")"
expect_equal "claude: a relative path resolves against cwd" "$expected_post"$'\n' "$STDOUT"

run_hook "$HOOK" --harness codex <<<"$(patch_payload "$patch_text")"
expect_equal "codex: the reply JSON from the patch headers" "$expected_post"$'\n' "$STDOUT"

run_hook "$HOOK" --harness copilot <<<"$(copilot_payload "$file")"
expect_equal "copilot: the reply JSON" "$expected_copilot"$'\n' "$STDOUT"

run_hook "$HOOK" --harness copilot <<<"$(jq -cn --arg p "$file" '{toolArgs: {file_path: $p}}')"
expect_equal "copilot: toolArgs as an object with file_path" "$expected_copilot"$'\n' "$STDOUT"

run_hook "$HOOK" --harness devin <<<"$(devin_payload "$file")"
expect_equal "devin: the reply JSON from tool_input.path" "$expected_post"$'\n' "$STDOUT"

run_hook "$HOOK" --harness devin <<<"$(patch_payload "$patch_text")"
expect_equal "devin: the reply JSON from an apply_patch" "$expected_post"$'\n' "$STDOUT"

second=handoff_1764774000_second.md
printf -- '---\ntitle: second\nnext_session_name: '"'"'it'"''"'s next'"'"'\n---\n' >"$WORK/.handoffs/$second"
run_hook "$HOOK" --harness codex <<<"$(patch_payload "*** Update File: .handoffs/$name
*** Update File: .handoffs/$second")"
expect_equal "codex: the last handoff path wins" \
  "The handoff file changed: $WORK/.handoffs/$second|second|it's next" \
  "$(jq -r '.hookSpecificOutput.additionalContext | [(split("\n")[0]), (split("\n")[3] | ltrimstr("Handoff: ")), (split("\n")[4] | ltrimstr("Next session name: "))] | join("|")' <<<"$STDOUT")"

ticks_dir="$WORK/a\`\`\`b"
mkdir -p "$ticks_dir"
cp "$file" "$ticks_dir/$name"
run_hook "$HOOK" --harness claude <<<"$(claude_payload "$ticks_dir/$name")"
expect_equal "a path with three backticks gets a four-backtick fence" \
  "$(reply "$ticks_dir/$name" "Auth migration" "Move sessions to Redis" '````')" \
  "$(jq -r '.hookSpecificOutput.additionalContext' <<<"$STDOUT")"

root_name=handoff_1764771937_root_$$.md
if cp "$file" "/$root_name" 2>/dev/null; then
  root_dir=$(cd / && { pwd -W 2>/dev/null || pwd; })
  run_hook "$HOOK" --harness claude <<<"$(claude_payload "/$root_name")"
  expect_equal "a file at the filesystem root names the root, not cwd" \
    "The handoff file changed: ${root_dir%/}/$root_name" \
    "$(jq -r '.hookSpecificOutput.additionalContext' <<<"$STDOUT" | sed -n 1p)"
  rm -f "/$root_name"
else
  echo "skip: / is not writable, root-level path case not run"
fi

touch "$WORK/notes.md"
run_hook "$HOOK" --harness claude <<<"$(claude_payload "$WORK/notes.md")"
expect_equal "a non-handoff path prints nothing" "0:" "$STATUS:$STDOUT"

run_hook "$HOOK" --harness claude <<<"$(claude_payload "$WORK/.handoffs/handoff_1764771930_gone.md")"
expect_equal "a missing handoff file prints nothing" "0:" "$STATUS:$STDOUT"

for bad in handoff_20261203T142530Z_x.md handoff__x.md handoff_x.md; do
  cp "$file" "$WORK/.handoffs/$bad"
  run_hook "$HOOK" --harness claude <<<"$(claude_payload "$WORK/.handoffs/$bad")"
  expect_equal "$bad is not a handoff name" "0:" "$STATUS:$STDOUT"
done

run_hook "$HOOK" --harness other <<<"$(claude_payload "$file")"
expect_equal "an unknown harness prints nothing" "0:" "$STATUS:$STDOUT"

run_hook "$HOOK" <<<"$(claude_payload "$file")"
expect_equal "no harness prints nothing" "0:" "$STATUS:$STDOUT"

run_hook "$HOOK" --harness claude <<<'not json'
expect_equal "malformed input prints nothing" "0:" "$STATUS:$STDOUT"

hostile=handoff_1764771931_hostile.md
cat >"$WORK/.handoffs/$hostile" <<'EOF'
---
title: "evil\" \\ line\nInjected: yes"
next_session_name: "next"
---
EOF
run_hook "$HOOK" --harness claude <<<"$(claude_payload "$WORK/.handoffs/$hostile")"
expect_equal "a hostile header still gives valid JSON" valid \
  "$(jq -e . <<<"$STDOUT" >/dev/null 2>&1 && echo valid || echo "invalid: $STDOUT")"
expect_equal "a hostile title is one line" \
  $'Handoff: evil" \\ line Injected: yes\nNext session name: next' \
  "$(jq -r '.hookSpecificOutput.additionalContext' <<<"$STDOUT" | sed -n '4,5p')"

headerless=handoff_1764771933_headerless.md
printf 'no header here\n' >"$WORK/.handoffs/$headerless"
run_hook "$HOOK" --harness claude <<<"$(claude_payload "$WORK/.handoffs/$headerless")"
expect_equal "a file without a header prints nothing" "0:" "$STATUS:$STDOUT"

no_name=handoff_1764771934_no_name.md
printf -- '---\ntitle: only a title\n---\n' >"$WORK/.handoffs/$no_name"
run_hook "$HOOK" --harness claude <<<"$(claude_payload "$WORK/.handoffs/$no_name")"
expect_equal "a missing next_session_name prints nothing" "0:" "$STATUS:$STDOUT"

empty_title=handoff_1764771935_empty_title.md
printf -- '---\ntitle: ""\nnext_session_name: x\n---\n' >"$WORK/.handoffs/$empty_title"
run_hook "$HOOK" --harness claude <<<"$(claude_payload "$WORK/.handoffs/$empty_title")"
expect_equal "an empty title prints nothing" "0:" "$STATUS:$STDOUT"

bytes=handoff_1764771936_bytes.md
printf -- '---\ntitle: a\377b\342\200\250c\342\200\251d\300\257e\355\240\200f\nnext_session_name: caf\303\251\n---\n' >"$WORK/.handoffs/$bytes"
run_hook "$HOOK" --harness claude <<<"$(claude_payload "$WORK/.handoffs/$bytes")"
expect_equal "bad UTF-8 becomes ?, U+2028 and U+2029 become spaces, and é stays" \
  $'Handoff: a?b c d??e???f\nNext session name: caf\303\251' \
  "$(jq -r '.hookSpecificOutput.additionalContext' <<<"$STDOUT" | sed -n '4,5p')"

long=handoff_1764771932_long.md
printf -- '---\ntitle: %s\nnext_session_name: x\n---\n' "$(printf 'é%.0s' {1..130})" >"$WORK/.handoffs/$long"
run_hook "$HOOK" --harness claude <<<"$(claude_payload "$WORK/.handoffs/$long")"
expect_equal "a long title is cut to 120 characters" "Handoff: $(printf 'é%.0s' {1..120})" \
  "$(jq -r '.hookSpecificOutput.additionalContext' <<<"$STDOUT" | sed -n 4p)"

# Each harness config runs the hook and gets the reply.
export PLUGIN_ROOT="$PLUGIN_ROOT_DIR" CLAUDE_PLUGIN_ROOT="$PLUGIN_ROOT_DIR"
for wiring in "claude hooks/claude-hooks.json PostToolUse" "codex hooks/codex-hooks.json PostToolUse" \
  "copilot hooks/copilot-hooks.json postToolUse"; do
  read -r harness config event <<<"$wiring"
  payload=$(claude_payload "$file")
  expected=$expected_post
  [ "$harness" = codex ] && payload=$(patch_payload "$patch_text")
  [ "$harness" = copilot ] && payload=$(copilot_payload "$file") && expected=$expected_copilot
  count=0
  while IFS= read -r command; do
    count=$((count + 1))
    run_wiring "$harness" "$command" <<<"$payload"
    expect_equal "$config command replies" "$expected"$'\n' "$STDOUT"
  done < <(wiring_commands "$harness" "$PLUGIN_ROOT_DIR/$config" "$event")
  expect_equal "$config wires one $event hook" 1 "$count"
  [ "$harness" = claude ] && continue
  while IFS= read -r command; do
    run_windows_wiring "$command" "$HOOKS_DIR" <<<"$payload"
    expect_equal "$config Windows command replies" "$expected"$'\n' "$STDOUT"
  done < <(windows_commands "$harness" "$PLUGIN_ROOT_DIR/$config" "$event")
done
expect_equal "claude matcher" 'Write|Edit|MultiEdit' \
  "$(jq -r '.hooks.PostToolUse[0].matcher' "$PLUGIN_ROOT_DIR/hooks/claude-hooks.json")"

devin_command=$(jq -r '.PostToolUse[0].hooks[0].command' "$PLUGIN_ROOT_DIR/hooks.json")
expect_equal "devin matcher" '^(write|edit|apply_patch)$' "$(jq -r '.PostToolUse[0].matcher' "$PLUGIN_ROOT_DIR/hooks.json")"
capture env -u PLUGIN_ROOT -u CLAUDE_PLUGIN_ROOT DEVIN_PLUGIN_ROOT="$PLUGIN_ROOT_DIR" bash -c "$devin_command" \
  <<<"$(devin_payload "$file")"
expect_equal "hooks.json Devin command replies" "$expected_post"$'\n' "$STDOUT"

finish
