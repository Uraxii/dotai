#!/bin/bash

[ -d "${1:-}" ] || { echo "usage: lint-skills.sh SKILL_DIR" >&2; exit 2; }
checks="${BASH_SOURCE[0]%/*}/checks"
status=0
output=
for check in "$checks"/*.sh; do
  out=$(bash "$check" "$1") || status=1
  [ -n "$out" ] && printf '%s\n' "$out" && output="$output$out
"
done
printf 'lint-skills.sh: %s: %d failed, %d warnings\n' "$(cd "$1" && pwd)" \
  "$(grep -c '^FAIL' <<<"$output")" "$(grep -c '^WARN' <<<"$output")"
exit "$status"
