#!/bin/bash
set -eu

if ! command -v pwsh >/dev/null 2>&1; then
  printf '%s: skipped (pwsh not installed)\n' "$(basename "$0")"
  exit 0
fi

scripts=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export APPDATA
APPDATA=$(mktemp -d)
trap 'rm -rf "$APPDATA"' EXIT
downloads="$APPDATA/Vortex/downloads/testgame"
staging="$APPDATA/Vortex/testgame/mods"
mkdir -p "$downloads" "$staging/Example-Mod" "$staging/Disabled-Mod"
touch "$downloads/Example-Mod.zip" "$downloads/Archive-Only.zip" "$staging/Example-Mod/example.txt"
printf '%s\n' '{"files":[{"source":"Example-Mod","relPath":"example.txt"}]}' >"$staging/vortex.deployment.json"
printf '\x81\xa6source\xabExample-Mod' >"$staging/vortex.deployment.msgpack"

run_state() {
  pwsh -NoProfile -NonInteractive -File "$scripts/get-vortex-mod-state.ps1" -Game "${2:-testgame}" -Name "$1"
}

expect_output() {
  if [[ "$1" != *"$2"* ]]; then
    printf 'FAIL: expected %s\nActual:\n%s\n' "$2" "$1" >&2
    exit 1
  fi
}

output=$(run_state 'Example-*')
expect_output "$output" 'Download: Example-Mod.zip'
expect_output "$output" 'Staging: yes (1 files)'
expect_output "$output" 'Manifest vortex.deployment.json: 1 text matches'
expect_output "$output" 'Manifest vortex.deployment.msgpack: 1 text matches'
output=$(run_state 'Disabled-*')
expect_output "$output" 'Manifest vortex.deployment.json: 0 text matches'
output=$(run_state 'Archive-Only')
expect_output "$output" 'Staging: no matching folder'
status=0
output=$(run_state 'Missing-*') || status=$?
test "$status" -eq 1
expect_output "$output" "No mod matching 'Missing-*'"

status=0
output=$(run_state 'Example-*' 'test-game-domain') || status=$?
test "$status" -eq 1
expect_output "$output" "No default Vortex folders for 'test-game-domain'."

status=0
output=$(pwsh -NoProfile -NonInteractive -File "$scripts/focus-window.ps1" -ProcessName 'dotai-test-no-such-process' 2>&1) || status=$?
test "$status" -eq 1
expect_output "$output" 'No visible window'

printf '%s: passed (state fixtures and no matching window)\n' "$(basename "$0")"
