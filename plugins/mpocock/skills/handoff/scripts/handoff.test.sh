#!/bin/bash
# handoff create writes a file in the template layout, and handoff check
# passes it and fails each broken copy. Runs offline in a temp git repo.

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=../../../../../scripts/hook-test-assertions.sh
. "$SKILL_DIR/../../../../scripts/hook-test-assertions.sh"

handoff="$SKILL_DIR/scripts/handoff"
WORK=$(cd -P "$(mktemp -d)" && pwd) || exit 1
trap 'rm -rf "$WORK"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1

repo="$WORK/repo"
mkdir -p "$repo/sub"
git -C "$repo" init -q -b feature/auth
git -C "$repo" remote add origin https://user:token@example.com/o/r.git
git -C "$repo" -c user.name=t -c user.email=t@example.com commit -q --allow-empty -m init
commit=$(git -C "$repo" rev-parse --short HEAD)

name_pattern='^handoff_[0-9]{8}T[0-9]{6}Z_[a-z0-9_]+\.md$'
# The value of KEY in FILE's header, as written.
header_line() {
  sed -n "s/^$1: //p" "$2"
}

path=$(cd "$repo/sub" && "$handoff" create --title "Auth migration" --next-session "Move sessions to Redis" --dir "$repo/.handoffs")
expect_equal "create exits 0" 0 "$?"
expect_equal "create writes into --dir" "$repo/.handoffs" "${path%/*}"
expect_equal "the file name has the handoff form" match \
  "$([[ "${path##*/}" =~ $name_pattern ]] && echo match || echo "${path##*/}")"
expect_equal "the friendly name comes from the title" _auth_migration.md "${path: -18}"
expect_equal "title" '"Auth migration"' "$(header_line title "$path")"
expect_equal "credentials are stripped from the repository URL" \
  '"https://example.com/o/r.git"' "$(header_line repository "$path")"
expect_equal "branch" '"feature/auth"' "$(header_line branch "$path")"
expect_equal "commit" "\"$commit\"" "$(header_line commit "$path")"
expect_equal "previous is empty by default" '""' "$(header_line previous "$path")"
expect_equal "next_session_name" '"Move sessions to Redis"' "$(header_line next_session_name "$path")"
stamp=${path##*/handoff_}
stamp=${stamp:0:16}
expect_equal "created_utc is the instant in the file name" \
  "\"${stamp:0:4}-${stamp:4:2}-${stamp:6:2}T${stamp:9:2}:${stamp:11:2}:${stamp:13:2}Z\"" \
  "$(header_line created_utc "$path")"
expect_equal "the token appears nowhere" 0 "$(grep -c token "$path")"
expect_equal "header keys are in template order" \
  "title created_utc repository branch commit previous next_session_name" \
  "$(sed -n '2,8s/:.*//p' "$path" | tr '\n' ' ' | sed 's/ $//')"

notice='> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.'
expect_equal "a fresh file has the do-not-edit notice" 1 "$(grep -cxF -- "$notice" "$path")"

capture "$handoff" check "$path"
expect_equal "check passes a fresh file" "0:" "$STATUS:$STDOUT"

capture "$handoff" create --title x --next-session n --dir .handoffs
expect_equal "a relative --dir is refused" "1:handoff: error: --dir must be an absolute path: .handoffs" \
  "$STATUS:${STDERR%$'\n'}"
capture "$handoff" create --title x --next-session n
expect_equal "a missing --dir is refused" 2 "$STATUS"
expect_contains "the error names --dir" "the following arguments are required: --dir" "$STDERR"

other="$WORK/other"
mkdir "$other" && git -C "$other" init -q -b other
git -C "$other" -c user.name=t -c user.email=t@example.com commit -q --allow-empty -m other
made=$(cd "$other" && "$handoff" create --title "From elsewhere" --next-session n --dir "$repo/new/nested")
expect_equal "git facts come from --dir, not the current directory" "\"feature/auth\" \"$commit\"" \
  "$(header_line branch "$made") $(header_line commit "$made")"

remotes="$repo/remotes"
for case in 'scp_token|user:tok@host.com:o/r.git|"host.com:o/r.git"' \
  'scp_user|git@git.example.org:o/r.git|"git.example.org:o/r.git"' \
  'ssh_url|ssh://git:pw@host.com/o/r.git|"ssh://host.com/o/r.git"' \
  'abs_path|/home/alice/repo|""' \
  'file_url|file:///home/alice/repo|""' \
  'win_path|C:\Users\alice\repo|""' \
  'win_slash|C:/Users/alice/repo|""' \
  'rel_path|../x|""'; do
  IFS='|' read -r title url expected <<<"$case"
  git -C "$repo" remote set-url origin "$url"
  made=$(cd "$repo" && "$handoff" create --title "$title" --next-session n --dir "$remotes")
  expect_equal "repository for $url" "$expected" "$(header_line repository "$made")"
done
git -C "$repo" remote set-url origin https://user:token@example.com/o/r.git

touch "$WORK/a-file"
capture "$handoff" create --title x --next-session n --dir "$WORK/a-file"
expect_equal "a --dir that is a file is refused" "1:handoff: error: $WORK/a-file: not a directory" \
  "$STATUS:${STDERR%$'\n'}"

# Every second the next run could land in is already taken.
taken="$WORK/taken"
mkdir "$taken"
# One process and a wide window, so a slow runner cannot outrun the taken seconds.
python3 -c '
import sys, time
now = int(time.time())
for t in range(now, now + 120):
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(t))
    open(sys.argv[1] + "/handoff_" + stamp + "_same.md", "w").write("mine\n")
' "$taken"
capture "$handoff" create --title same --next-session next --dir "$taken"
expect_equal "create refuses to overwrite" 1 "$STATUS"
expect_contains "the error names the file" "already exists and was not changed" "$STDERR"
expect_equal "no file was changed" 120 "$(grep -lx mine "$taken"/*.md | wc -l | tr -d ' ')"
expect_equal "no file was added" 120 "$(find "$taken" -type f | wc -l | tr -d ' ')"

outside="$WORK/outside"
mkdir "$outside"
hostile=$(cd "$outside" && "$handoff" create --title $'../../etc/x: "hi"\nboom' --next-session $'a\tb # c' --dir "$WORK/hostile" --previous "$path")
expect_equal "a hostile title stays inside the directory" "$WORK/hostile" "${hostile%/*}"
expect_equal "a hostile title becomes a safe name" _etc_x_hi_boom.md "${hostile: -17}"
expect_equal "a hostile title is one quoted line" '"../../etc/x: \"hi\" boom"' "$(header_line title "$hostile")"
expect_equal "a tab and # are safe in a value" '"a b # c"' "$(header_line next_session_name "$hostile")"
expect_equal "previous" "\"$path\"" "$(header_line previous "$hostile")"
expect_equal "outside a git repo the git fields are empty" '"" "" ""' \
  "$(header_line repository "$hostile") $(header_line branch "$hostile") $(header_line commit "$hostile")"
expect_equal "the header parses as YAML with the same title" '../../etc/x: "hi" boom' \
  "$(python3 -c 'import json, sys; print(json.loads(sys.argv[1]))' "$(header_line title "$hostile")")"
capture "$handoff" check "$hostile"
expect_equal "check passes the hostile file" "0:" "$STATUS:$STDOUT"

capture "$handoff" create --title "   " --next-session next --dir "$WORK/empty"
expect_equal "an empty title is refused" "1:handoff: error: --title must not be empty" "$STATUS:${STDERR%$'\n'}"
capture "$handoff" create --title x --next-session $'\n' --dir "$WORK/empty"
expect_equal "an empty next session is refused" "1:handoff: error: --next-session must not be empty" \
  "$STATUS:${STDERR%$'\n'}"

broken="$WORK/broken"
mkdir "$broken"
base=${path##*/}
cp "$path" "$broken/notes.md"
capture "$handoff" check "$broken/notes.md"
expect_equal "check fails a bad name" \
  "1:$broken/notes.md: file name does not match handoff_<YYYYMMDDTHHMMSSZ>_<name>.md" "$STATUS:${STDOUT%$'\n'}"

mkdir "$broken/no-next"
grep -v '^next_session_name:' "$path" >"$broken/no-next/$base"
capture "$handoff" check "$broken/no-next/$base"
expect_equal "check fails a missing next_session_name" \
  "1:$broken/no-next/$base: missing header field: next_session_name" "$STATUS:${STDOUT%$'\n'}"

mkdir "$broken/empty-next"
sed 's/^next_session_name: .*/next_session_name: ""/' "$path" >"$broken/empty-next/$base"
capture "$handoff" check "$broken/empty-next/$base"
expect_equal "check fails an empty next_session_name" \
  "1:$broken/empty-next/$base: empty header field: next_session_name" "$STATUS:${STDOUT%$'\n'}"

mkdir "$broken/no-heading"
grep -v '^## Open items$' "$path" >"$broken/no-heading/$base"
capture "$handoff" check "$broken/no-heading/$base"
expect_equal "check fails a missing heading" \
  "1:$broken/no-heading/$base: missing heading: ## Open items" "$STATUS:${STDOUT%$'\n'}"

mkdir "$broken/no-notice"
grep -vxF -- "$notice" "$path" >"$broken/no-notice/$base"
capture "$handoff" check "$broken/no-notice/$base"
expect_equal "check fails a missing notice" \
  "1:$broken/no-notice/$base: missing notice: $notice" "$STATUS:${STDOUT%$'\n'}"

mkdir "$broken/time"
sed 's/^created_utc: .*/created_utc: "2001-01-01T00:00:00Z"/' "$path" >"$broken/time/$base"
capture "$handoff" check "$broken/time/$base"
expect_equal "check fails a mismatched time" \
  "1:$broken/time/$base: created_utc does not match the time in the file name" "$STATUS:${STDOUT%$'\n'}"

capture "$handoff" check "$path" "$broken/time/$base"
expect_equal "check reports only the broken file of two" \
  "1:$broken/time/$base: created_utc does not match the time in the file name" "$STATUS:${STDOUT%$'\n'}"

finish
