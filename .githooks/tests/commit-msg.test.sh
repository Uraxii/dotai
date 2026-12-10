#!/bin/bash
# Behavior tests for the commit-msg Git hook.

HOOKS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=../../scripts/hook-test-assertions.sh
. "$HOOKS_DIR/../scripts/hook-test-assertions.sh"

HOOK="$HOOKS_DIR/commit-msg"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

# commit_msg MESSAGE: runs the hook under POSIX sh on a message file.
commit_msg() {
  printf '%s' "$1" >"$WORK/COMMIT_EDITMSG"
  capture sh "$HOOK" "$WORK/COMMIT_EDITMSG"
}

accepts() {
  commit_msg "$2"
  expect_equal "accepts $1" 0 "$STATUS$STDERR"
}

rejects() {
  commit_msg "$2"
  expect_equal "rejects $1" 1 "$STATUS"
  expect_contains "names the subject for $1" "  Subject:  $3"$'\n' "$STDERR"
}

accepts "a plain type" $'ci: run the harness profile checker\n'
accepts "a scope" $'fix(steer): drop the Hermes plan-file allowance\n'
accepts "a scope with a slash" $'fix(harnesses/pi): guard the stub kill\n'
accepts "a breaking change" $'feat(pstack)!: rename the poteto agent\n'
accepts "a breaking change with no scope" $'refactor!: drop Node 20\n'
accepts "a body and footers" $'docs: add CONTRIBUTING.md\n\nWhy.\n\nCo-Authored-By: A <a@b.c>\n'
accepts "comment and blank lines before the subject" $'# Please enter the commit message\n\nchore: bump\n# comment\n'
accepts "CRLF line endings" $'test(smoke): cover Copilot\r\n\r\nBody.\r\n'
accepts "a fixup! subject" $'fixup! feat(harnesses): add opencode profile\n'
accepts "a squash! subject" $'squash! fix: typo\n'
accepts "an amend! subject" $'amend! wip\n\nfeat: real message\n'

rejects "an unknown type" $'feature: add profile\n' "feature: add profile"
rejects "an uppercase type" $'Fix: crash\n' "Fix: crash"
rejects "a default merge-branch message" $'Merge branch \'develop\' into topic\n' "Merge branch 'develop' into topic"
rejects "a default merge-pull-request message" \
  $'Merge pull request #268 from Uraxii/topic\n\nfeat: x\n' "Merge pull request #268 from Uraxii/topic"
rejects "a default revert message" $'Revert "feat: add x"\n' 'Revert "feat: add x"'
rejects "an empty description" $'fix(steer): \n' "fix(steer): "
rejects "a description of spaces" $'fix:    \n' "fix:    "
rejects "no space after the colon" $'fix:drop it\n' "fix:drop it"
rejects "an empty scope" $'fix(): drop it\n' "fix(): drop it"
rejects "a scope with a space" $'fix(steer hook): drop it\n' "fix(steer hook): drop it"
rejects "the ! before the scope" $'feat!(pstack): drop it\n' "feat!(pstack): drop it"
rejects "a missing type" $'add the profile checker\n' "add the profile checker"
rejects "an empty message" $'# only a comment\n\n' ""

commit_msg $'wip\n'
expect_contains "shows the rule" "<type>(<scope>)!: <description>" "$STDERR"
expect_contains "lists the types" "feat fix docs test refactor perf build ci chore revert" "$STDERR"
expect_contains "gives an example" "Example:  fix(steer): drop the Hermes plan-file allowance" "$STDERR"
expect_contains "names the escape hatch" "git commit --no-verify" "$STDERR"
expect_equal "prints nothing on stdout" "" "$STDOUT"

finish
