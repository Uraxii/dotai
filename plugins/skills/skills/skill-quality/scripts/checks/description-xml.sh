#!/bin/bash
# Fails when the description has an XML tag, which can inject instructions.

. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../lib.sh" "$@"

skill_description | grep -qE '</?[A-Za-z][^>]*>' &&
  fail "$skill" "description has an XML tag, which can inject instructions" "use plain text"
finish
