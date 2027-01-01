#!/bin/bash
exec node --test "$(dirname "${BASH_SOURCE[0]}")"/*.test.mjs
