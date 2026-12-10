#!/bin/bash
# Each harness config lints an edited README and adds its FAIL and WARN lines,
# with a pointer to the write-readme skill once per session for each file, on
# Linux and macOS and through the Windows launcher.

PLUGIN_ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=../../../../scripts/hook-test-assertions.sh
. "$PLUGIN_ROOT_DIR/../../scripts/hook-test-assertions.sh"

# A hook only advises, so every run in this file must exit 0.
eval "shared_$(declare -f capture)"
capture() {
  local run="$*"
  shared_capture "$@"
  expect_equal "exits 0: ${run:0:160}" 0 "$STATUS"
}

WORK=$(cd "$(mktemp -d)" && pwd -P)
trap 'rm -rf "$WORK"' EXIT
export PLUGIN_ROOT="$PLUGIN_ROOT_DIR" CLAUDE_PLUGIN_ROOT="$PLUGIN_ROOT_DIR" TMPDIR="$WORK"
hook="$PLUGIN_ROOT_DIR/hooks/readme-lint-feedback"
repo="$WORK/widget"
mkdir -p "$repo/docs" "$WORK/outside"
: >"$repo/LICENSE"
clean='# widget\n\nWidget parses widget files into trees.\n\n## Install\n\n```sh\npip install widget\n```\n\n## Usage\n\n```sh\nwidget parse file.w\n```\n\n## License\n\nMIT. See [LICENSE](LICENSE).\n'
# A README whose intro is a list: one tagline FAIL.
bad='# widget\n\n- parses widget files\n\n## License\n\nMIT. See [LICENSE](LICENSE).\n'
printf "$bad" >"$repo/README.md"
printf "$clean" >"$repo/README.fr.md"
printf "$bad" >"$WORK/outside/README.md"
pointer="has a lint: run the write-readme skill"
tagline_fail="FAIL  $repo/README.md:3 tagline: the intro starts with a list, not a paragraph"

# input HARNESS SESSION PATH...: an edit of each PATH in that harness's shape,
# with the session cwd at the repository.
input() {
  local harness=$1 session=$2 patch
  shift 2
  case "$harness" in
    claude) jq -cn --arg c "$repo" --arg s "$session" --arg f "$1" '{cwd: $c, session_id: $s, tool_input: {file_path: $f}}' ;;
    codex)
      patch=$(printf '*** Begin Patch\n'; printf '*** Update File: %s\n@@\n-a\n+b\n' "$@"; printf '*** End Patch')
      jq -cn --arg c "$repo" --arg s "$session" --arg p "$patch" '{cwd: $c, session_id: $s, tool_input: {command: $p}}'
      ;;
    copilot) jq -cn --arg c "$repo" --arg s "$session" --arg f "$1" '{cwd: $c, sessionId: $s, toolArgs: ({path: $f} | tojson)}' ;;
  esac
}

context() {
  jq -r '.additionalContext // .hookSpecificOutput.additionalContext // empty' <<<"$STDOUT" 2>/dev/null
}

for wiring in "claude hooks/claude-hooks.json PostToolUse" "codex hooks/codex-hooks.json PostToolUse" "copilot hooks.json postToolUse"; do
  read -r harness config event <<<"$wiring"
  command=$(wiring_commands "$harness" "$PLUGIN_ROOT_DIR/$config" "$event")
  session="s-$harness"

  run_wiring "$harness" "$command" <<<"$(input "$harness" "$session" "$repo/README.md")"
  expect_contains "$harness: first edit adds the pointer" "$repo/README.md $pointer" "$(context)"
  expect_contains "$harness: edit reports the FAIL line" "$tagline_fail" "$(context)"
  expect_contains "$harness: context says to confirm with --type" "rerun the lint with --type collection or --type docs to confirm" "$(context)"
  expect_contains "$harness: edit reports the fix line" "      fix: add one plain sentence under the title" "$(context)"
  expect_equal "$harness: ref lines are left out" "" "$(context | grep -F '      ref: ')"
  expect_equal "$harness: INFO findings are left out" "" "$(context | grep -E '^INFO  ')"
  expect_equal "$harness: the summary line is left out" "" "$(context | grep -F 'readme-lint.py: ')"
  if [ "$harness" = copilot ]; then
    expect_equal "copilot: output is top-level context" "" "$(jq -r '.hookSpecificOutput // empty' <<<"$STDOUT")"
  else
    expect_equal "$harness: output is PostToolUse context" PostToolUse "$(jq -r .hookSpecificOutput.hookEventName <<<"$STDOUT")"
  fi

  run_wiring "$harness" "$command" <<<"$(input "$harness" "$session" "$repo/README.md")"
  expect_equal "$harness: the pointer is added once per session" "" "$(context | grep -F "$pointer")"
  expect_contains "$harness: the lint runs again on the next edit" "$tagline_fail" "$(context)"

  run_wiring "$harness" "$command" <<<"$(input "$harness" "$session" "$repo/README.fr.md")"
  expect_equal "$harness: a clean README.fr.md gets only its pointer" "$repo/README.fr.md $pointer (${PLUGIN_ROOT_DIR}/skills/write-readme/SKILL.md) to write or repair it." "$(context)"

  for path in "$repo/notes.md" "$repo/README.txt" "$repo/READMEX.md" "$repo/docs/readme.md" "$WORK/outside/README.md"; do
    run_wiring "$harness" "$command" <<<"$(input "$harness" "$session-other" "$path")"
    expect_equal "$harness: $path adds nothing" "" "$STDOUT"
  done

  [ "$harness" = claude ] && continue
  command=$(windows_commands "$harness" "$PLUGIN_ROOT_DIR/$config" "$event")
  run_windows_wiring "$command" "$PLUGIN_ROOT_DIR/hooks" <<<"$(input "$harness" "$session-win" "$repo/README.md")"
  expect_contains "$harness: Windows command reports the FAIL line" "$tagline_fail" "$(context)"
done

run_hook "$hook" --harness other <<<"$(input claude s-x "$repo/README.md")"
expect_equal "an unknown harness adds nothing" "" "$STDOUT"

run_hook "$hook" --harness claude <<<"$(jq -cn --arg c "$repo" '{session_id: "s-rel", cwd: $c, tool_input: {file_path: "README.md"}}')"
expect_contains "a relative path resolves against cwd" "$tagline_fail" "$(context)"

run_hook "$hook" --harness claude <<<'{"session_id": "s-bad", "tool_input": '
expect_equal "malformed JSON adds nothing" "" "$STDOUT"

for i in 1 2; do
  run_hook "$hook" --harness claude <<<"$(jq -cn --arg c "$repo" --arg f "$repo/README.md" '{cwd: $c, tool_input: {file_path: $f}}')"
  expect_contains "with no session id, edit $i adds the pointer" "$pointer" "$(context)"
done

run_hook "$hook" --harness codex <<<"$(input codex s-multi "$repo/README.md" "$repo/README.fr.md" "$repo/README.md")"
expect_equal "a patch that names a README twice lints it once" 1 "$(context | grep -cF "$tagline_fail")"
expect_contains "a patch with two READMEs adds the second pointer" "$repo/README.fr.md $pointer" "$(context)"

patch=$(printf '*** Begin Patch\n*** Delete File: %s\n*** End Patch' "$repo/README.md")
run_hook "$hook" --harness codex <<<"$(jq -cn --arg c "$repo" --arg p "$patch" '{cwd: $c, session_id: "s-del", tool_input: {command: $p}}')"
expect_equal "a deleted README adds nothing" "" "$STDOUT"

# Files outside the session cwd are not read, through .. or a link.
run_hook "$hook" --harness claude <<<"$(input claude s-dotdot "$repo/../outside/README.md")"
expect_equal "a .. path out of cwd adds nothing" "" "$STDOUT"
ln -s "$WORK/outside" "$repo/linked"
run_hook "$hook" --harness claude <<<"$(input claude s-linkdir "$repo/linked/README.md")"
expect_equal "a linked directory out of cwd adds nothing" "" "$STDOUT"
ln -s "$WORK/outside/README.md" "$repo/docs/README.md"
run_hook "$hook" --harness claude <<<"$(input claude s-linkfile "$repo/docs/README.md")"
expect_equal "a linked README adds nothing" "" "$STDOUT"
rm "$repo/linked" "$repo/docs/README.md"

# A path with shell syntax is data, not a command.
evil="$repo/\$(touch $WORK/pwned)"
mkdir -p "$evil"
printf "$bad" >"$evil/README.md"
run_hook "$hook" --harness claude <<<"$(input claude s-evil "$evil/README.md")"
expect_contains "a path with shell syntax is linted as a path" "FAIL  $evil/README.md:3 tagline" "$(context)"
expect_equal "a path with shell syntax runs nothing" no "$([ -e "$WORK/pwned" ] && echo yes || echo no)"

mkdir -p "$repo/gen"
printf '<!-- Generated by scripts/build.py. Do not edit by hand. -->\n\n- x\n' >"$repo/gen/README.md"
run_hook "$hook" --harness claude <<<"$(input claude s-gen "$repo/gen/README.md")"
expect_equal "a README with a generated marker adds nothing" "" "$STDOUT"
printf '# x\n\n<!-- dotai:plugins:start -->\n<!-- dotai:plugins:end -->\n' >"$repo/gen/README.md"
run_hook "$hook" --harness claude <<<"$(input claude s-gen2 "$repo/gen/README.md")"
expect_equal "a README with a dotai: region adds nothing" "" "$STDOUT"

printf -- '- not a README\n' >"$repo/ARCHITECTURE.md"
run_hook "$hook" --harness claude <<<"$(input claude s-arch "$repo/ARCHITECTURE.md")"
expect_contains "ARCHITECTURE.md gets the architecture pointer" "references/architecture-md.md" "$(context)"
expect_equal "ARCHITECTURE.md is not linted as a README" "" "$(context | grep -E '^(FAIL|WARN)  ')"
run_hook "$hook" --harness claude <<<"$(input claude s-arch "$repo/ARCHITECTURE.md")"
expect_equal "the ARCHITECTURE.md pointer is added once per session" "" "$STDOUT"

# Without python3 the hook adds nothing.
nopy="$WORK/nopy-bin"
mkdir -p "$nopy"
for tool in bash awk sed grep cat cksum cut head; do ln -s "$(command -v "$tool")" "$nopy/$tool"; done
capture env PATH="$nopy" bash "$hook" --harness claude <<<"$(input claude s-nopy "$repo/README.md")"
expect_equal "without python3 the hook adds nothing" "" "$STDOUT$STDERR"

# A python3 older than 3.11 cannot run the lint, so the hook adds nothing.
oldpy="$WORK/oldpy-bin"
mkdir -p "$oldpy"
printf '#!/bin/bash\ncase "$*" in *version_info*) exit 1 ;; esac\necho "FAIL  old python ran the lint"\n' >"$oldpy/python3"
chmod +x "$oldpy/python3"
capture env PATH="$oldpy:$PATH" bash "$hook" --harness claude <<<"$(input claude s-oldpy "$repo/README.md")"
expect_equal "with python3 older than 3.11 the hook adds nothing" "" "$STDOUT$STDERR"

# The lint runs isolated: a module on PYTHONPATH does not shadow the stdlib.
plant="$WORK/plant"
mkdir -p "$plant"
printf 'open(%s, "w").close()\n' "'$WORK/planted'" >"$plant/json.py"
capture env PYTHONPATH="$plant" bash "$hook" --harness claude <<<"$(input claude s-plant "$repo/README.md")"
expect_contains "the lint runs with PYTHONPATH set" "$tagline_fail" "$(context)"
expect_equal "a planted module on PYTHONPATH is not imported" no "$([ -e "$WORK/planted" ] && echo yes || echo no)"

# A README that is not Markdown is not linted.
printf 'widget\n======\n\n- list\n' >"$repo/README.rst"
run_hook "$hook" --harness claude <<<"$(input claude s-rst "$repo/README.rst")"
expect_equal "a README.rst adds nothing" "" "$STDOUT"

# A nested README is linted against its git repository root when that root
# is under the session cwd, and against its own folder otherwise.
nested="$repo/nested"
mkdir -p "$nested/pkg"
git -C "$nested" init -q
: >"$nested/LICENSE"
printf '# pkg\n\nPkg parses pkg files into trees.\n\n## Install\n\n```sh\npip install pkg\n```\n\n## Usage\n\n```sh\npkg parse file.w\n```\n' >"$nested/pkg/README.md"
run_hook "$hook" --harness claude <<<"$(input claude s-nested "$nested/pkg/README.md")"
expect_equal "a nested README uses its git root under cwd" "$nested/pkg/README.md $pointer ($PLUGIN_ROOT_DIR/skills/write-readme/SKILL.md) to write or repair it." "$(context)"
run_hook "$hook" --harness claude <<<"$(jq -cn --arg c "$nested/pkg" --arg f "$nested/pkg/README.md" '{cwd: $c, session_id: "s-nested-out", tool_input: {file_path: $f}}')"
expect_contains "a git root above cwd is not used" "WARN  $nested/pkg/README.md:1 license-present" "$(context)"
rm -rf "$nested" "$repo/README.rst"

# Lint text is bounded: 200 bytes a line, 40 lines in all, 32,000 bytes.
{
  printf '# widget\n\nWidget parses widget files into trees.\n\n## Usage\n\n'
  printf '[x](%s.md)\n' "$(head -c 400 /dev/zero | tr '\0' y)"
  for i in $(seq 30); do printf '[x](gone%s.md)\n' "$i"; done
  printf '\n## License\n\nMIT. See [LICENSE](LICENSE).\n'
} >"$repo/README.md"
run_hook "$hook" --harness claude <<<"$(input claude s-many "$repo/README.md")"
expect_equal "a long lint line is cut to 200 bytes" 200 "$(context | grep -F "link target 'yyy" | LC_ALL=C awk '{ print length($0) }')"
expect_equal "40 lint lines are kept" 20 "$(context | grep -c '^FAIL  ')"
expect_contains "the dropped lines get a notice" "[22 more lint lines are not shown." "$(context)"

patch=$(printf '*** Begin Patch\n'; for i in $(seq 150); do
  d="$repo/many/$i-$(printf '%0200d' 0)"
  mkdir -p "$d"
  printf '# x\n' >"$d/README.md"
  printf '*** Update File: %s/README.md\n@@\n-a\n+b\n' "$d"
done; printf '*** End Patch')
run_hook "$hook" --harness codex <<<"$(jq -cn --arg c "$repo" --arg p "$patch" '{cwd: $c, session_id: "s-cap", tool_input: {command: $p}}')"
expect_contains "a context over 32,000 bytes is cut with a notice" "[The rest of this context was cut at 32000 bytes.]" "$(context)"
expect_equal "the cut context stays small" 1 "$(context | LC_ALL=C wc -c | awk '{ print ($1 <= 32100) }')"

finish
