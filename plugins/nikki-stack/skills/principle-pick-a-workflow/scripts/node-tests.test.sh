#!/bin/bash
# Lets scripts/run-hook-tests.sh, which runs *.test.sh files, start the Node tests.
exec node --test "$(dirname "${BASH_SOURCE[0]}")"/*.test.mjs
