# zsh script guidelines

**65 guidelines for zsh script files.** Each guideline stands alone, and its examples are for zsh only.

- **Tested** says what ran in zsh 5.9.3 on Linux, with `zsh -f`, on 2026-12-30. macOS was not available.
- **Lint** is "none known" for each guideline, because ShellCheck does not support zsh.
- A guideline with no **When** always applies.

## Contents

| Subject | Guidelines |
|---|---|
| [Delete and data safety](#delete-and-data-safety) | 7 |
| [Errors and status](#errors-and-status) | 11 |
| [Input and security](#input-and-security) | 17 |
| [Files and formats](#files-and-formats) | 5 |
| [Structure and style](#structure-and-style) | 17 |
| [Logging](#logging) | 7 |
| [Portability](#portability) | 1 |

## Delete and data safety

### zsh.delete.prove-scope

**Guidance:** Before a recursive delete, move, or `chmod` of a path that is not fixed, resolve it with `:P`. Continue only if the result is inside the expected folder, and use only the result. Stop at an empty argument: it resolves to the current folder.

**Bad**

```zsh
rm -rf -- "dist/$1"
```

**Good**

```zsh
root=${0:a:h}/dist
root=${root:P}
target=${1:?no folder given}
target=${target:P}
[[ -d $target && $target == "$root"/?* ]] || {
  print -u2 -r -- "not a folder inside $root: $1"
  exit 1
}
rm -rf -- "${target:?}"
```

- **Prevents:** A delete of the wrong folder through `..`, a link, or an empty argument.
- **When:** The path comes from an argument, a file, the environment, or a command.
- **Source:** [CWE-22](https://cwe.mitre.org/data/definitions/22.html), [zsh modifiers](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/expn.yo)
- **Lint:** none known
- **Tested:** Good: a folder in `dist` passed. The root itself, `..`, a link to the outside, a missing folder, and an empty argument stopped. Bad: `..` and an empty argument reached `rm`. `rm` was replaced by `echo`. Limit: it does not protect against a change of the folder between the check and the delete.

### zsh.delete.empty-variable

**Guidance:** Write `"${dir:?}"` in each recursive delete, so that an empty variable stops the script. To delete a full folder, write no `/` after it. This finds only an empty value, not a wrong one.

**Bad**

```zsh
rm -rf -- "$site_dir/build/cache"
```

**Good**

```zsh
rm -rf -- "${site_dir:?}/build/cache"
```

- **Prevents:** A delete that starts at the root of the disk.
- **Source:** [ShellCheck SC2115](https://www.shellcheck.net/wiki/SC2115)
- **Lint:** none known
- **Tested:** Good: an empty variable stopped the script before `rm`. Bad: with an empty variable, `rm` got `/build/cache`. `rm` was replaced by `echo`.

### zsh.directory.cd-check

**Guidance:** Write `|| exit 1` after each `cd`, and `|| return 1` in a function. For a variable, write `cd -- "${dir:?}" || exit 1`, because `cd ""` succeeds.

**Bad**

```zsh
cd build
rm -f -- *.o(N)
```

**Good**

```zsh
cd build || exit 1
rm -f -- *.o(N)
```

- **Prevents:** The next lines, such as a delete, that run in the wrong folder.
- **Source:** [ShellCheck SC2164](https://www.shellcheck.net/wiki/SC2164), [BashPitfalls 19](https://mywiki.wooledge.org/BashPitfalls#pf19), [Bash in the Wild](https://cs.uwaterloo.ca/~cnsun/public/publication/tosem22/tosem22.pdf)
- **Lint:** none known
- **Tested:** `cd ""` gave status 0 and stayed in the folder. With no `build` folder. Good: status 1, and `rm` did not start. Bad: `rm` got the `.o` file of the wrong folder. `rm` was replaced by `echo`.

### zsh.temporary.folder

**Guidance:** Make a temporary folder with `mktemp -d`, stop if it fails, and make the variable `readonly`. Delete it with one `trap ... EXIT` at the top level: in a function, it runs when the function ends, and a second one replaces the first. Add the three signal traps, because `EXIT` does not run after a signal.

**Bad**

```zsh
make_work_dir() {
  work_dir=$(mktemp -d)
  trap 'rm -rf -- "$work_dir"' EXIT
}
make_work_dir
print -r -- result >"$work_dir/out"
```

**Good**

```zsh
work_dir=$(mktemp -d) || exit 1
readonly work_dir
trap 'rm -rf -- "${work_dir:?}"' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
print -r -- result >"$work_dir/out" || exit 1
```

- **Prevents:** A folder that stays on the disk, a folder that disappears too early, or a cleanup that deletes a different folder.
- **When:** The script needs temporary files.
- **Source:** [POSIX, `trap`](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html#trap), [zsh `trap`](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/builtins.yo)
- **Lint:** none known
- **Tested:** With the real delete of its own folder. A `mktemp` that fails gave status 1. Good: the folder was gone after a normal end, and after HUP, INT, and TERM, with status 129, 130, and 143. With only the `EXIT` trap, the folder stayed after TERM. Bad: the folder was gone before `print` used it.

### zsh.file.complete-result

**Guidance:** Never write directly to a file that the same command reads, or that others use. Write to a temporary name in the same folder, then move it. Copy an existing file first with `cp -p` to keep its permissions. For private data, do not copy the mode: make the temporary file with `mktemp`.

**Bad**

```zsh
sort names.txt >names.txt
```

**Good**

```zsh
cp -p names.txt names.txt.tmp \
  && sort names.txt >names.txt.tmp \
  && mv -- names.txt.tmp names.txt \
  || exit 1
```

- **Prevents:** A file that becomes empty or half written, or a private file that others can read.
- **Source:** [ShellCheck SC2094](https://www.shellcheck.net/wiki/SC2094), [BashPitfalls 13](https://mywiki.wooledge.org/BashPitfalls#pf13), [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md)
- **Lint:** none known
- **Tested:** Good: sorted, and the mode stayed. A failed step gave status 1, and the old file stayed. Bad: the file was empty, with status 0.

### zsh.change.dry-run

**Guidance:** If a script changes or deletes something, accept `--dry-run`, stop at each unknown argument, and do all checks in both modes. Send each change, as separate arguments, through one function that prints or runs it. Never write `change cmd > file`: the `>` also works in a dry run. Put it in a function, and give that to `change`.

**Bad**

```zsh
[[ $1 == --dry-run ]] && dry_run=true
[[ $dry_run == true ]] || mkdir out
print -r -- 'a b.txt' >out/list.txt
```

**Good**

```zsh
dry_run=false
for arg; do
  case $arg in
    -h|--help) print 'usage: build.zsh [--dry-run]'; exit 0 ;;
    --dry-run) dry_run=true ;;
    *) print -u2 -r -- "unknown argument: $arg"; exit 2 ;;
  esac
done
change() {
  if [[ $dry_run == true ]]; then
    print -u2 -r -- "dry run: ${(j: :)${(q-)@}}"
  else
    "$@"
  fi
}
write_list() { print -r -- "$2" >"$1"; }

[[ -f 'in file.txt' ]] || { print -u2 'missing: in file.txt'; exit 1; }
change mkdir out || exit 1
change write_list out/list.txt 'a b.txt' || exit 1
```

- **Prevents:** A change that nobody could try first, or a wrong option such as `--dryrun` that makes the real change.
- **When:** The script changes or deletes something other than its own temporary folder.
- **Source:** [rsync](https://download.samba.org/pub/rsync/rsync.1), [CLI Guidelines](https://clig.dev/)
- **Lint:** none known
- **Tested:** Good: `--dry-run` made no file and printed the two commands with correct quotes, no argument made the file, `--dryrun` gave status 2, and `--help` gave status 0. A failed `mkdir` gave status 1. Bad: `--dryrun` made the real change.

### zsh.process.kill-own

**Guidance:** Stop only the processes that the script started. Save the process ID from `$!`. Never use `pkill -f` or `killall`.

**Bad**

```zsh
node server.js &
pkill -f server.js
```

**Good**

```zsh
node server.js &
server_pid=$!
rc=0
curl --fail --silent --max-time 60 --retry 5 --retry-connrefused \
  "$url" || rc=$?
kill "$server_pid"
exit $rc
```

- **Prevents:** A command that stops a different project, or the script itself.
- **When:** The script stops a process.
- **Source:** [pgrep manual](https://man7.org/linux/man-pages/man1/pgrep.1.html)
- **Lint:** none known
- **Tested:** Good: the server answered, then stopped, and a second `server.js` process continued. A failed `curl` stopped the server, and gave the status of `curl`. Bad: not run, because it can stop other processes.

## Errors and status

### zsh.error.hidden

**Guidance:** Do not hide errors with `2>/dev/null` or `|| true`. Check for the one case that you expect, and let all other errors show.

**Bad**

```zsh
cp settings.conf backup/ 2>/dev/null || true
```

**Good**

```zsh
if [[ -e settings.conf ]]; then
  cp settings.conf backup/ || exit 1
fi
```

- **Prevents:** A failure that looks like success.
- **Source:** [Google, "Checking Return Values"](https://google.github.io/styleguide/shellguide.html#s8.1-checking-return-values)
- **Lint:** none known
- **Tested:** Good: no file gave status 0, and a missing `backup` folder gave an error and status 1. Bad: the missing folder gave no message and status 0.

### zsh.logging.failure-status

**Guidance:** When a command fails, save `$?` immediately as `rc`, then stop with it. The next command replaces `$?`, and in `if ! cmd; then` it is 0.

**Bad**

```zsh
if ! ./build.zsh; then
  print -u2 "build failed: status $?"
  exit $?
fi
```

**Good**

```zsh
./build.zsh || {
  rc=$?
  print -u2 "build failed: status $rc"
  exit $rc
}
```

- **Prevents:** A failure that CI reports as success.
- **Source:** [Elasticsearch](https://github.com/elastic/elasticsearch/blob/HEAD/.buildkite/AGENTS.md), [Google, "Checking Return Values"](https://google.github.io/styleguide/shellguide.html#s8.1-checking-return-values)
- **Lint:** none known
- **Tested:** With a build that gives status 3. Good: logged 3, and ended with 3. Bad: logged 0, and ended with 0.

### zsh.status.pipe

**Guidance:** A pipe gives the status of its last command. Put `set -o pipefail` at the start, and check the pipe. With `cmd | head`, a correct command can give status 141.

**Bad**

```zsh
npm test | tee test.log || exit 1
```

**Good**

```zsh
set -o pipefail
npm test | tee test.log || exit 1
```

- **Prevents:** A script that reports success after failed tests.
- **Source:** [BashPitfalls 60](https://mywiki.wooledge.org/BashPitfalls#pf60), [zsh options, `PIPE_FAIL`](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/options.yo)
- **Lint:** none known
- **Tested:** With a simulated `npm` that gives status 1. Good: status 1. Bad: status 0.

### zsh.status.set-e-limits

**Guidance:** `set -e` is not required, and it is off in a function that is called from `if`, `&&`, or `||`. Check each important command.

**Bad**

```zsh
set -e
deploy() { ./build.zsh; ./copy.zsh; }
deploy || exit 1
print 'deployed'
```

**Good**

```zsh
deploy() {
  ./build.zsh || return 1
  ./copy.zsh || return 1
}
deploy || exit 1
print 'deployed'
```

- **Prevents:** A function that continues after a failure and reports success.
- **Source:** [nvm](https://github.com/nvm-sh/nvm/blob/HEAD/AGENTS.md), [melange](https://github.com/chainguard-dev/melange/blob/HEAD/AGENTS.md), [ShellCheck SC2310](https://www.shellcheck.net/wiki/SC2310)
- **Lint:** none known
- **Tested:** With a build that fails. Good: no copy, no `deployed`, and status 1. Bad: the copy ran, and the script printed `deployed`.

### zsh.status.local-assign

**Guidance:** Never write `$(...)` on the line of `local`, `export`, or `readonly`: its status is lost. Use `local` first, then assign. For `readonly` and `export`, assign first. Put `local` before a loop, because a second `local x` prints the old value.

**Bad**

```zsh
latest_tag() {
  local tag=$(git describe --tags) || return 1
  print -r -- "$tag"
}
latest_tag || exit 1
```

**Good**

```zsh
latest_tag() {
  local tag
  tag=$(git describe --tags) || return 1
  print -r -- "$tag"
}
latest_tag || exit 1
```

- **Prevents:** A failed command that nobody sees, also with `set -e`.
- **Source:** [ShellCheck SC2155](https://www.shellcheck.net/wiki/SC2155), [BashPitfalls 27](https://mywiki.wooledge.org/BashPitfalls#pf27)
- **Lint:** none known
- **Tested:** With a `git` that fails. Good: status 1. Bad: an empty line and status 0. `readonly`, `export`, and the loop were also run, and had the failure.

### zsh.status.grep-quiet

**Guidance:** With `pipefail`, do not use `cmd | grep -q x`: `grep` stops early, and `cmd` then fails with status 141. Save the output first.

**Bad**

```zsh
set -o pipefail
seq 200000 | grep -q '^5$' && print 'found'
```

**Good**

```zsh
set -o pipefail
numbers=$(seq 200000) || exit 1
grep -q '^5$' <<<"$numbers" && print 'found'
```

- **Prevents:** A text that is there, but is reported as not found.
- **When:** The script uses `pipefail`.
- **Source:** [laurigates](https://github.com/laurigates/claude-plugins/blob/HEAD/.claude/rules/shell-scripting.md), [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md)
- **Lint:** none known
- **Tested:** Good: `found`. Bad: status 141, and no `found`.

### zsh.status.background

**Guidance:** Wait for each background job by its ID, and check the status. `wait` with no ID always gives 0.

**Bad**

```zsh
./build.zsh &
wait || exit 1
```

**Good**

```zsh
./build.zsh &
build_pid=$!
wait "$build_pid" || exit 1
```

- **Prevents:** A failed job that looks successful.
- **When:** The script starts background jobs.
- **Source:** [NVIDIA Dynamo](https://github.com/ai-dynamo/dynamo/blob/HEAD/.ai/bash-launch-guidelines.md), [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md)
- **Lint:** none known
- **Tested:** With a build that fails. Good: status 1. Bad: status 0.

### zsh.loop.stdin

**Guidance:** In a `while read` loop, give `</dev/null` to programs that read stdin, such as `ssh` and `ffmpeg`.

**Bad**

```zsh
while IFS= read -r host || [[ -n $host ]]; do
  ssh "$host" uptime
done <hosts.txt
```

**Good**

```zsh
while IFS= read -r host || [[ -n $host ]]; do
  ssh "$host" uptime </dev/null || exit 1
done <hosts.txt || exit 1
```

- **Prevents:** A loop that stops after the first line.
- **Source:** [ShellCheck SC2095](https://www.shellcheck.net/wiki/SC2095)
- **Lint:** none known
- **Tested:** With a simulated `ssh` that reads stdin, and three hosts. Good: three calls. A failed call and a missing `hosts.txt` gave status 1. Bad: one call. The real `ssh`: not tested.

### zsh.check.zero-items

**Guidance:** A check that examined nothing must fail. Count the items, and stop if the count is 0.

**Bad**

```zsh
for file in src/*.json(N); do
  jq empty "$file" || exit 1
done
print 'all files are valid'
```

**Good**

```zsh
files=(src/*.json(N))
(( $#files > 0 )) || { print -u2 'no files to check'; exit 1; }
for file in $files; do
  jq empty "$file" || exit 1
done
print "$#files files are valid"
```

- **Prevents:** A green result from a check that never ran.
- **When:** The script checks or tests something.
- **Source:** [Trail of Bits](https://github.com/trailofbits/skills/blob/HEAD/AGENTS.md), [laurigates](https://github.com/laurigates/claude-plugins/blob/HEAD/.claude/rules/shell-scripting.md), [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md)
- **Lint:** none known
- **Tested:** Good: no file gave status 1, two files gave status 0, and a broken file gave status 1. Bad: no file gave `all files are valid` and status 0.

### zsh.command.check-installed

**Guidance:** Before the first change, check each tool that is not standard with `command -v`.

**Bad**

```zsh
mkdir out || exit 1
jq -er .name package.json >out/name || exit 1
```

**Good**

```zsh
command -v jq >/dev/null || { print -u2 'jq is missing'; exit 1; }
mkdir out || exit 1
jq -er .name package.json >out/name || exit 1
```

- **Prevents:** A script that stops after half of its changes.
- **When:** The script uses a tool that is not standard.
- **Source:** [ECMWF](https://sites.ecmwf.int/docs/ifs-arpege-coding-standards/shell/guidelines/index.html), [laurigates](https://github.com/laurigates/claude-plugins/blob/HEAD/.claude/rules/shell-scripting.md)
- **Lint:** none known
- **Tested:** Good: with no `jq`, status 1 and no folder `out`. A missing `name` and a failed `mkdir` gave status 1. Bad: the folder and an empty file stayed.

### zsh.json.empty-value

**Guidance:** Read a value with `jq -er`, check the status, and check that the text is not empty. With no `-e`, a missing field gives `null` and status 0. For a boolean, use `jq -er '.flag|booleans|tostring'`, because `-e` fails for `false`, and `// true` changes `false` to `true`.

**Bad**

```zsh
id=$(jq -r .id data.json)
debug=$(jq -r '.debug // true' data.json)
print -r -- "$id $debug"
```

**Good**

```zsh
id=$(jq -er .id data.json) || exit 1
[[ -n $id ]] || { print -u2 'id is empty'; exit 1; }
debug=$(jq -er '.debug|booleans|tostring' data.json) || exit 1
print -r -- "$id $debug"
```

- **Prevents:** The text `null` that is used as an ID or a path, or a `false` that becomes `true`.
- **When:** The script reads JSON.
- **Source:** [Elasticsearch](https://github.com/elastic/elasticsearch/blob/HEAD/.buildkite/AGENTS.md)
- **Lint:** none known
- **Tested:** Good: `{"id":7,"debug":false}` gave `7 false`, and a missing `id` or `debug`, or an empty `id`, stopped the script. Bad: `{"debug":false}` gave `null true` and status 0.

## Input and security

### zsh.input.no-code

**Guidance:** Never put a value from outside into text that a shell reads: `eval`, `zsh -c`, `${(e)x}`, `ssh host "cmd $x"`, or a CI step with `${{ ... }}`. Quotes are not sufficient. Give it as an argument or an environment variable, and to `ssh` on stdin.

**Bad**

```zsh
zsh -c "print -r -- '$title'"
```

**Good**

```zsh
zsh -c 'print -r -- "$1"' zsh "$title"
```

- **Prevents:** A value, such as the title of a pull request, that runs as a command.
- **When:** A value comes from outside the script.
- **Source:** [melange](https://github.com/chainguard-dev/melange/blob/HEAD/AGENTS.md), [Microsoft dev-proxy](https://github.com/microsoft/dev-proxy/blob/HEAD/.github/instructions/scripts-workflows.instructions.md), [OWASP, command injection](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html)
- **Lint:** none known
- **Tested:** With the title `'; print RAN; '`. Good: printed the title. Bad: ran the command. `eval` and `(e)` also ran a value. `ssh` and CI: not tested.

### zsh.input.allowed-values

**Guidance:** If an argument selects an environment, a mode, or a target, accept only the known values. Never use the dangerous value as the default.

**Bad**

```zsh
target=${1:-prod}
print -r -- "deploy to $target"
```

**Good**

```zsh
target=${1:-}
case $target in
  dev|prod) ;;
  *) print -u2 'usage: deploy.zsh dev|prod'; exit 2 ;;
esac
print -r -- "deploy to $target"
```

- **Prevents:** An empty argument that selects production, or a wrong one, such as `dve`.
- **When:** The possible values are a short list.
- **Source:** [OWASP, command injection](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html)
- **Lint:** none known
- **Tested:** Good: `dev` gave status 0, `dve` and no argument gave status 2. Bad: no argument selected `prod`.

### zsh.secret.exposure

**Guidance:** Never put a password or a token in a script, in the arguments of a command, or in the output. Read it from the environment or stdin, and stop if it is empty. Turn off `set -x` near it.

**Bad**

```zsh
curl --fail --max-time 60 -H "Authorization: Bearer $TOKEN" "$url"
```

**Good**

```zsh
: "${TOKEN:?}"
print -r -- "Authorization: Bearer $TOKEN" \
  | curl --fail --max-time 60 -H @- "$url" || exit 1
```

- **Prevents:** Secrets in CI logs and in the list of processes.
- **When:** The script uses a secret.
- **Source:** [OpenShift](https://github.com/openshift/release/blob/HEAD/AGENTS.md), [Elasticsearch](https://github.com/elastic/elasticsearch/blob/HEAD/.buildkite/AGENTS.md)
- **Lint:** none known
- **Tested:** With a local server. Good: the server got the token, and the arguments of `curl` did not have it. An empty `TOKEN` sent nothing and gave status 1. Bad: the arguments of `curl` had it.

### zsh.file.private-mode

**Guidance:** Write private data to a new file from `mktemp`, which only you can read, then move it to its name. Do not use `chmod` after the write, and never `chmod 777`. `umask 077` does not change a file that exists.

**Bad**

```zsh
print -r -- "$key" >api.key
chmod 600 api.key
```

**Good**

```zsh
: "${key:?}"
key_tmp=$(mktemp api.key.XXXXXX) || exit 1
print -r -- "$key" >"$key_tmp" \
  && mv -- "$key_tmp" api.key \
  || exit 1
```

- **Prevents:** Other users who read the file before `chmod`.
- **When:** The script writes keys, tokens, or other private data.
- **Source:** [CWE-732](https://cwe.mitre.org/data/definitions/732.html), [Apple](https://developer.apple.com/library/archive/documentation/OpenSource/Conceptual/ShellScripting/ShellScriptSecurity/ShellScriptSecurity.html)
- **Lint:** none known
- **Tested:** Good: mode 0600, also when `api.key` was there with mode 0644. An empty `key` gave status 1, and the old file stayed. Bad: mode 0644 between the two lines. `umask 077` with an existing file: the mode stayed 0644.

### zsh.config.no-source

**Guidance:** Do not load a settings file with `source` if other people or programs can write it. Read it line by line, accept only known names, and stop if a necessary value is missing.

**Bad**

```zsh
source ./app.env
print -r -- "read the settings of $NAME"
```

**Good**

```zsh
name='' token=''
while IFS= read -r line || [[ -n $line ]]; do
  case $line in
    NAME=*) name=${line#*=} ;;
    TOKEN=*) token=${line#*=} ;;
  esac
done <app.env || exit 1
: "${name:?}" "${token:?}"
print -r -- "read the settings of $name"
```

- **Prevents:** A setting that runs a command, or that changes `PATH`.
- **When:** The file is not in the same trusted repository.
- **Source:** [Bash Hackers Wiki](https://flokoe.github.io/bash-hackers-wiki/howto/conffile/), community
- **Lint:** none known
- **Tested:** Good: `TOKEN=abc=` kept its last `=`, a last line with no newline was read, `PATH=/x` was ignored, and `$(...)` stayed text. A missing file, an empty value, and a missing name gave status 1, also with `name` in the environment. Bad: `$(...)` ran.

### zsh.download.verify

**Guidance:** Never use `curl --insecure`, and never pipe a download into a shell. Save it, compare it with a checksum that is written in the script, then run it. Write `|| exit 1` after each step. On macOS, use `shasum -a 256`.

**Bad**

```zsh
curl -s "$url" | sh
```

**Good**

```zsh
sha256=1b9763c31f0cd81ac3967e149c80487a78cbbf9c801d80cee4aa0bba44c9dac5
curl --fail --location --max-time 60 --output install.sh "$url" || exit 1
print -r -- "$sha256  install.sh" | sha256sum --check - || exit 1
sh install.sh || exit 1
```

- **Prevents:** Changed or incomplete code that runs.
- **When:** The script runs or installs the download. Not for data.
- **Source:** [CWE-494](https://cwe.mitre.org/data/definitions/494.html), [curl manual](https://curl.se/docs/manpage.html)
- **Lint:** none known
- **Tested:** With a local server, and a file that has the checksum of the example. Good: the correct checksum ran the file, and a wrong one gave status 1 and ran nothing. A 404 and an empty `url` gave a status that is not 0. Bad: ran the file with no check. `shasum -a 256 --check` accepted the same line. macOS: not tested.

### zsh.operation.least-privilege

**Guidance:** Use `sudo` for the one command that needs it, not for the full script. Set a fixed `PATH` at the start.

**Bad**

```zsh
# Started with: sudo ./restart.zsh
./build.zsh
systemctl restart site
```

**Good**

```zsh
PATH=/usr/bin:/bin:/usr/sbin:/sbin
./build.zsh || exit 1
sudo systemctl restart site
```

- **Prevents:** A small defect with root rights, or a false program in the `PATH` of the caller.
- **When:** The script runs as root or on a schedule.
- **Source:** [Apple](https://developer.apple.com/library/archive/documentation/OpenSource/Conceptual/ShellScripting/ShellScriptSecurity/ShellScriptSecurity.html)
- **Lint:** none known
- **Tested:** Not tested, because of `sudo`: only the syntax, with `zsh -n`. The `PATH` line alone: a false `date` in the `PATH` of the caller did not run.

### zsh.operation.single-run

**Guidance:** Take a lock at the start with `zsystem flock`, and stop if a different run has it. Use a fixed path, such as the folder of the script: a relative path gives a new lock in each folder. Do not use the presence of a file as the lock, because it stays after a crash.

**Bad**

```zsh
[[ -e deploy.lock ]] && exit 1
touch deploy.lock
./deploy_site.zsh
rm -f -- deploy.lock
```

**Good**

```zsh
script_dir=${0:a:h}
lock_file=$script_dir/deploy.lock
zmodload zsh/system || exit 1
: >>"$lock_file" || exit 1
zsystem flock -t 0 "$lock_file" || {
  print -u2 'a different run has the lock'
  exit 1
}
"$script_dir/deploy_site.zsh"
```

- **Prevents:** Changes that are lost because two runs mix.
- **When:** Two runs of the script are possible at the same time, such as on a schedule.
- **Source:** [flock](https://man7.org/linux/man-pages/man1/flock.1.html), [zsh `zsystem flock`](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/mod_system.yo)
- **Lint:** none known
- **Tested:** Good: a second run, also from a different folder, gave status 1 during the first, and status 0 after the first was stopped with KILL. A failed deploy gave its status. Bad: after KILL, the next run stopped with status 1. macOS: not tested.

### zsh.variable.quote

**Guidance:** Put double quotes around each `$(...)`, and around a string variable that can be empty. For an array, write `$list`, or `"${list[@]}"` if an item can be empty: `"$list"` joins all items into one argument. In single quotes, `$v` stays text, and `"~/x"` is not the home folder: write `"$HOME/x"`.

**Bad**

```zsh
wc -c $(print -r -- 'my notes.txt')
ls -d '$HOME/x' "~/x"
```

**Good**

```zsh
wc -c "$(print -r -- 'my notes.txt')" || exit 1
ls -d "$HOME/x"
```

- **Prevents:** A name that becomes two arguments, an argument that disappears, or a command that uses the wrong text or folder.
- **Source:** [ShellCheck SC2016](https://www.shellcheck.net/wiki/SC2016), [ShellCheck SC2088](https://www.shellcheck.net/wiki/SC2088), [zsh expansion](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/expn.yo)
- **Lint:** none known
- **Tested:** Good: both paths were found, and a missing file gave status 1. Bad: `wc` looked for `my` and `notes.txt`, and `ls` found neither path. With no quotes, an empty variable gave one argument fewer. `"$list"` gave one argument, and `"${list[@]}"` kept an empty item.

### zsh.path.leading-dash

**Guidance:** Put `--` or `./` before a path from outside when you give it to a program.

**Bad**

```zsh
cat "$file"
```

**Good**

```zsh
cat -- "$file"
```

- **Prevents:** A file with the name `-n` or `-rf` that is read as an option.
- **Source:** [Wheeler](https://dwheeler.com/essays/filenames-in-shell.html), [Google, "Wildcard Expansion of Filenames"](https://google.github.io/styleguide/shellguide.html), [OWASP, command injection](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html)
- **Lint:** none known
- **Tested:** With a file `-n`. Good: printed the file. Bad: `cat` read stdin and not the file.

### zsh.number.compare

**Guidance:** Before you use a value from outside in `(( ))`, `$(( ))`, or `[[ -gt ]]`, check it with `[[ $n == <-> && $#n -le 18 ]]`, which accepts only digits, and no number that is too large for zsh. A value there can run a command. Compare numbers with `(( a > b ))`: `>` in `[[ ]]` compares text.

**Bad**

```zsh
[[ $n > 9 ]] && print 'text: more than 9'
(( n > 9 )) && print 'number: more than 9'
```

**Good**

```zsh
[[ $n == <-> && $#n -le 18 ]] || {
  print -u2 -r -- "not a number, or too long: $n"
  exit 2
}
if (( n > 9 )); then print 'number: more than 9'; fi
```

- **Prevents:** `[[ 10 > 9 ]]` that is false, and input that runs as code.
- **Source:** [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md), [porada](https://github.com/porada/domfiles/blob/HEAD/skills/posix-shell-scripting/SKILL.md), [Lustre](https://wiki.lustre.org/Lustre_Script_Coding_Style), [ShellCheck SC2071](https://www.shellcheck.net/wiki/SC2071), [zsh arithmetic](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/arith.yo)
- **Lint:** none known
- **Tested:** Good: `10` and `010` were more than 9, and an empty value, `abc`, `-3`, and `path[$(...)]` gave status 2. A number of 18 digits was correct, and one of 19 digits gave status 2. Bad: `10` was not more than 9 in the first line, and `path[$(print RAN >&2)]` ran in the second line.

### zsh.loop.file-list

**Guidance:** Do not loop over the output of `ls` or `find`. Use a glob with `(N)`, which accepts no match. For all subfolders, use `./**/*(N.)`.

**Bad**

```zsh
for file in $(ls); do
  wc -c "$file"
done
```

**Good**

```zsh
for file in ./**/*.txt(N.); do
  wc -c "$file" || exit 1
done
```

- **Prevents:** A name with a space that becomes two names.
- **Source:** [ShellCheck SC2045](https://www.shellcheck.net/wiki/SC2045), [ShellCheck SC2044](https://www.shellcheck.net/wiki/SC2044), [ShellCheck SC2038](https://www.shellcheck.net/wiki/SC2038), [BashPitfalls 1](https://mywiki.wooledge.org/BashPitfalls#pf1), [zsh glob qualifiers](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/expn.yo)
- **Lint:** none known
- **Tested:** Good: `a b.txt`, a file in a subfolder, and an empty folder were correct. A failed `wc` gave status 1. Bad: `a b.txt` became `a` and `b.txt`.

### zsh.input.read-raw

**Guidance:** Read lines with `IFS= read -r`. Add `|| [[ -n $line ]]` for a last line with no newline.

**Bad**

```zsh
while read line; do
  print -r -- "$line"
done <paths.txt
```

**Good**

```zsh
while IFS= read -r line || [[ -n $line ]]; do
  print -r -- "$line"
done <paths.txt || exit 1
```

- **Prevents:** Backslashes, spaces, and the last line that disappear.
- **Source:** [ShellCheck SC2162](https://www.shellcheck.net/wiki/SC2162), [Bash in the Wild](https://cs.uwaterloo.ca/~cnsun/public/publication/tosem22/tosem22.pdf)
- **Lint:** none known
- **Tested:** Good: each line was the same as in the file, and a missing file gave status 1. Bad: the first spaces, the backslash, and the last line were lost.

### zsh.output.printf

**Guidance:** Print a value with `print -r --` or `printf '%s\n'`, not with `echo`, which changes `\t` to a tab in zsh. Never use a value as the format of `printf`.

**Bad**

```zsh
echo "$value"
printf "$value"
```

**Good**

```zsh
print -r -- "$value"
printf '%s\n' "$value"
```

- **Prevents:** A value such as `-n` that prints nothing, or a path such as `C:\temp` that changes.
- **Source:** [ChromiumOS](https://www.chromium.org/chromium-os/developer-library/reference/style-guides/shell/), [ShellCheck SC2059](https://www.shellcheck.net/wiki/SC2059), [zsh builtins](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/builtins.yo)
- **Lint:** none known
- **Tested:** With `-n`, `C:\temp`, and `100%d`. Good: each value printed with no change. Bad: `echo` lost `-n` and changed `\t`, and `printf` changed `%d` to `0`.

### zsh.variable.no-split

**Guidance:** Keep options in an array. zsh does not split a variable into words.

**Bad**

```zsh
curl_flags='--fail --silent --max-time 60'
curl $curl_flags "$url"
```

**Good**

```zsh
curl_flags=(--fail --silent --max-time 60)
curl $curl_flags "$url"
```

- **Prevents:** Several options that reach the command as one argument.
- **Source:** [zsh FAQ 3.1](https://github.com/zsh-users/zsh/blob/master/Etc/FAQ.yo)
- **Lint:** none known
- **Tested:** With a local server. Good: status 0. Bad: `curl` refused the option `--fail --silent --max-time 60`.

### zsh.variable.special-name

**Guidance:** Never name your own variable `path`, `status`, `argv`, or `options`. They belong to zsh, also with `local`: `path` is the list form of `PATH`, `status` is read-only, and `argv` holds the arguments.

**Bad**

```zsh
show_folder() {
  local path=$1
  ls -d -- "$path"
}
show_folder .
```

**Good**

```zsh
show_folder() {
  local folder=$1
  ls -d -- "$folder"
}
show_folder .
```

- **Prevents:** Programs that are not found, or a script that stops.
- **Source:** [zsh parameters](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/params.yo)
- **Lint:** none known
- **Tested:** Good: printed `.`. Bad: `command not found: ls`. `status=1` stopped the script, `argv=(z)` changed `$1`, and `options=(-l -d)` gave an error.

### zsh.glob.no-match

**Guidance:** A glob with no match stops the script, or the command does not start. Use `(N)` in an array, and check the count before you use it: with an empty array, `ls $files` lists all files. Put quotes around a fixed text with `?`, `*`, or `[`, such as a URL.

**Bad**

```zsh
files=(*.log)
ls $files
```

**Good**

```zsh
files=(*.log(N))
if (( $#files > 0 )); then
  ls $files
fi
```

- **Prevents:** A script that stops, or that works on the wrong files.
- **Source:** [zsh expansion](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/expn.yo)
- **Lint:** none known
- **Tested:** Good: no match gave status 0 and no list, and two files were listed. Bad: no match stopped the script. `print https://x.test/a?b=1` also stopped it.

## Files and formats

### zsh.path.script-folder

**Guidance:** Find the files of a script from its own folder, not from the current one. Set `script_dir=${0:a:h}` at the top level, before the first `cd`: in a function, `$0` is the name of the function.

**Bad**

```zsh
config=$(<config.txt) || exit 1
print -r -- "$config"
```

**Good**

```zsh
script_dir=${0:a:h}
config=$(<"$script_dir/config.txt") || exit 1
print -r -- "$config"
```

- **Prevents:** A script that works only when it starts in one folder.
- **When:** The script uses files next to it.
- **Source:** [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md), [zsh modifiers](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/expn.yo)
- **Lint:** none known
- **Tested:** Started from a different folder. Good: read the file, and a missing file gave status 1. Bad: `no such file`. In a function, `${0:a:h}` gave the current folder.

### zsh.download.http-status

**Guidance:** Use `curl --fail --max-time`, and check the result. With no `--fail`, a 404 page is saved, and the status is 0.

**Bad**

```zsh
curl --silent --output tool.zip "$url"
```

**Good**

```zsh
curl --fail --location --silent --show-error \
  --max-time 60 --output tool.zip "$url" || exit 1
```

- **Prevents:** An error page that is used as the file, or a script that waits with no end.
- **When:** The script downloads something.
- **Source:** [curl manual](https://curl.se/docs/manpage.html)
- **Lint:** none known
- **Tested:** With a local server. Good: a file gave status 0, and a 404 gave status 1 and no file. Bad: a 404 page was saved, with status 0. A slow answer stopped with `--max-time 1`.

### zsh.json.tool

**Guidance:** Do not build JSON from text. Write it with `jq`, and give it values with `--arg`. Write to a temporary name, then move it.

**Bad**

```zsh
print -r -- "{\"name\": \"$name\"}" >user.json
```

**Good**

```zsh
: "${name:?}"
jq --null-input --arg name "$name" '{name: $name}' >user.json.tmp \
  && mv -- user.json.tmp user.json \
  || exit 1
```

- **Prevents:** JSON that is not valid, because of a quote in a value.
- **When:** The script writes JSON.
- **Source:** [jq manual](https://jqlang.org/manual/#--arg)
- **Lint:** none known
- **Tested:** With the name `a "b"`. Good: `jq` read the same name back. An empty name and a `jq` that fails gave status 1, and the old file stayed. Bad: `jq` refused the file.

### zsh.text.sed-in-place

**Guidance:** Do not use `sed -i`, which is different on macOS and Linux. Never put a variable into a `sed` program, because `&`, `\`, and the separator change it. Use `${text//$old/$new}`, write to a temporary file, then move it. Stop if `$old` is empty: it matches everywhere.

**Bad**

```zsh
sed -i "s/OLD/$new/" app.conf
```

**Good**

```zsh
: "${old:?}" "${new?}"
text=$(<app.conf) || exit 1
cp -p app.conf app.conf.tmp \
  && print -r -- "${text//$old/$new}" >app.conf.tmp \
  && mv -- app.conf.tmp app.conf \
  || exit 1
```

- **Prevents:** A script that works on only one system, or a value that breaks the text or runs a command.
- **When:** The script changes text in a file.
- **Source:** [POSIX sed](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/sed.html) has no `-i`. [zsh parameter expansion](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/expn.yo)
- **Lint:** none known
- **Tested:** With `a/b&c\1|d` as the new text. Good: the text was exact, and mode 0600 stayed. An empty `old`, an unset `new`, and a missing file gave status 1, and the file did not change. Bad: `sed` stopped with an error, and `x&y` became `xOLDy`. `sed -i` on macOS: not tested.

### zsh.source.exit

**Guidance:** In a file that other scripts load with `source`, use `return`, not `exit`. Do not change the options or the folder of the caller. If a function needs an option, set it in the function, after `setopt local_options`.

**Bad**

```zsh
# lib/release.zsh
setopt null_glob
[[ -d releases ]] || exit 1
```

**Good**

```zsh
# lib/release.zsh
[[ -d releases ]] || { print -u2 'no folder releases'; return 1; }
release_files() {
  setopt local_options null_glob
  print -l -- releases/*
}
```

- **Prevents:** A file that stops the script, or the shell of the user.
- **When:** The file is loaded with `source`.
- **Source:** [acme.sh](https://github.com/acmesh-official/acme.sh/blob/HEAD/.github/copilot-instructions.md), [nvm](https://github.com/nvm-sh/nvm/blob/HEAD/AGENTS.md)
- **Lint:** none known
- **Tested:** Good: with no folder, the caller continued and got status 1, and `null_glob` stayed off in the caller. Bad: the caller stopped, or kept `null_glob`.

## Structure and style

### zsh.script.header

**Guidance:** Start a script with `#!/usr/bin/env zsh`, and a comment that says what it does, and what it reads, changes, and deletes.

**Bad**

```zsh
files=(src/*(N))
print $#files
```

**Good**

```zsh
#!/usr/bin/env zsh
# Counts the source files.
# Reads: src/. Changes: nothing. Deletes: nothing.
files=(src/*(N))
print $#files
```

- **Prevents:** A script that runs in the wrong shell, and a reader who must read all the code before it is safe to run.
- **Source:** [Google, "File Header"](https://google.github.io/styleguide/shellguide.html), [ShellCheck SC2148](https://www.shellcheck.net/wiki/SC2148)
- **Lint:** none known
- **Tested:** Started as a program from Bash. Good: printed the count. Bad: a syntax error, because Bash read it.

### zsh.function.max-size

**Guidance:** Keep each function at 40 lines or fewer, and nesting at 3 levels or fewer. Leave early, or extract a named function.

**Bad**

```zsh
count_lines() {
  if [[ -f $1 ]]; then
    if [[ -r $1 ]]; then
      wc -l <"$1"
    fi
  fi
}
count_lines notes.txt
```

**Good**

```zsh
count_lines() {
  local file=$1
  [[ -f $file && -r $file ]] || return 1
  wc -l <"$file"
}
count_lines notes.txt
```

- **Prevents:** A function that a reader cannot hold in mind.
- **Source:** The same subject as `all.function.max-lines`, `all.nesting.max-depth`, [Lustre](https://wiki.lustre.org/Lustre_Script_Coding_Style)
- **Lint:** none known
- **Tested:** Good: gave the count, and status 1 for a missing file. Bad: a missing file gave status 0. The limits are not a test subject.

### zsh.naming.effect-names

**Guidance:** Name a function, a variable, and a file for the thing and its effect. Do not use empty words, such as `data`, `tmp2`, `helper`, or `process`.

**Bad**

```zsh
process() { gzip -- "$1"; }
data=server.log
process "$data"
```

**Good**

```zsh
compress_log() { gzip -- "$1"; }
log_file=server.log
compress_log "$log_file"
```

- **Prevents:** A reader who must read the code to know what a name means.
- **Source:** The same subject as `all.naming.no-filler-words`, [Google, "Naming Conventions"](https://google.github.io/styleguide/shellguide.html)
- **Lint:** none known
- **Tested:** Both run and make `server.log.gz`. The names are not a test subject.

### zsh.literal.named-constant

**Guidance:** Give a number or a limit that has a meaning a name with its unit, at the top of the script. Exit codes 0, 1, and 2, file modes, and the value of a long option, such as `--max-time 60`, need no name.

**Bad**

```zsh
size=$(wc -c <report.txt) || exit 1
(( size <= 5000000 )) || exit 1
```

**Good**

```zsh
readonly MAX_REPORT_BYTES=5000000

size=$(wc -c <report.txt) || exit 1
(( size <= MAX_REPORT_BYTES )) || exit 1
```

- **Prevents:** A value that nobody can explain, or that changes in one place only.
- **Source:** The same subject as `all.literal.no-magic-numbers`
- **Lint:** none known
- **Tested:** Both gave status 0 for a small file, and status 1 for a missing or a large one. The name is not a test subject.

### zsh.string.second-language

**Guidance:** Put a program in a different language into its own file, not into a string or a heredoc. A short `awk`, `sed`, or `jq` program is allowed.

**Bad**

```zsh
python3 -c "
import json
print(len(json.load(open('$report'))))
"
```

**Good**

```zsh
script_dir=${0:a:h}
python3 "$script_dir/count_reports.py" "$report"
```

- **Prevents:** Code that no tool checks, and quotes inside quotes.
- **Source:** The same subject as `all.string.second-language`, [BashGuide](https://mywiki.wooledge.org/BashGuide/Practices)
- **Lint:** none known
- **Tested:** With a file `it's.json`. Good: printed the count. Bad: a Python syntax error.

### zsh.comment.no-dead-code

**Guidance:** Delete code that is not used. Do not keep it as a comment, because Git has the old version.

**Bad**

```zsh
# cp report.txt archive/
mv report.txt archive/
```

**Good**

```zsh
mv report.txt archive/
```

- **Prevents:** A reader who does not know if the line is still necessary.
- **Source:** The same subject as `all.comment.no-commented-out-code`
- **Lint:** none known
- **Tested:** Both run and move the file. The comment is not a test subject.

### zsh.line.max-length

**Guidance:** Keep lines at 80 characters or fewer, and never above 100. A long URL can stay whole. If a pipeline does not fit on one line, put each command on its own line, with the pipe first. Put a long option list in an array, one option on each line.

**Bad**

```zsh
set -o pipefail
git log --no-merges --since=2020-01-01 --format='%an' | sort | uniq -c | sort -rn || exit 1
```

**Good**

```zsh
set -o pipefail
log_options=(
  --no-merges
  --since=2020-01-01
  --format='%an'
)
git log $log_options \
  | sort \
  | uniq -c \
  | sort -rn \
  || exit 1
```

- **Prevents:** Lines that nobody can read, and a diff that does not show which step changed.
- **Source:** The same subject as `all.line.max-length`, [Google, "Line Length and Long Strings"](https://google.github.io/styleguide/shellguide.html), [Lustre](https://wiki.lustre.org/Lustre_Script_Coding_Style), [Dave Eddy](https://github.com/bahamas10/bash-style-guide)
- **Lint:** none known
- **Tested:** In a test repository. Both gave the same output. With no repository, both gave status 1. A script found no line above 80 characters in the Good examples of this file.

### zsh.script.structure

**Guidance:** Order a script: options, constants, functions, then the main code. Put no commands between functions. If the script has functions, put the main code in `main`, and end with `main "$@"; exit` on one line. A short script with no functions needs no `main`.

**Bad**

```zsh
clean() { mkdir -p out; }
clean
build() { print -r -- "$1" >out/name; }
build "$1"
```

**Good**

```zsh
set -o pipefail

readonly OUT_DIR=out

clean() { mkdir -p "$OUT_DIR"; }
build() { print -r -- "$1" >"$OUT_DIR/name"; }

main() {
  local site_name=${1:?no name given}
  clean || return 1
  build "$site_name"
}

main "$@"; exit
```

- **Prevents:** A reader who cannot find where the script starts.
- **Source:** [Google, "main"](https://google.github.io/styleguide/shellguide.html)
- **Lint:** none known
- **Tested:** Both made `out/name`. Good: a failed `mkdir` and an empty name gave status 1. The order is not a test subject.

### zsh.script.when-not-shell

**Guidance:** Use a shell script to call other programs. If a new script needs more than about 100 lines, nested data, or complex logic, write it in a language that the project already uses. Do not rewrite an existing script unless the user asks.

**Bad**

```zsh
typeset -A totals
while IFS=, read -r team name hours; do
  (( totals[$team] += hours ))
done <hours.csv
print -r -- "$totals[web]"
```

**Good**

```zsh
#!/usr/bin/env zsh
# Prints the hours of each team. Reads: hours.csv.
exec python3 "${0:a:h}/team_hours.py" hours.csv
```

- **Prevents:** Logic with no types, no tests, and weak error handling.
- **Source:** [Google, "When to use Shell"](https://google.github.io/styleguide/shellguide.html), [ECMWF](https://sites.ecmwf.int/docs/ifs-arpege-coding-standards/shell/guidelines/index.html), [GitLab](https://docs.gitlab.com/development/shell_scripting_guide/), [BashGuide](https://mywiki.wooledge.org/BashGuide/Practices)
- **Lint:** none known
- **Tested:** With a line that has a quoted team, `"web"`. Good: started the Python file, with the correct total. Bad: lost the hours of that line, with status 0.

### zsh.function.local-variable

**Guidance:** Declare the variables of a function with `local`. On the first line, give each argument a name, and do not use `$1` and `$2` later. A function with only one line can use `$1`.

**Bad**

```zsh
backup() {
  name=$2
  cp -- "$1" "$name"
}
name=site
backup a.txt a.bak || exit 1
print -r -- "$name"
```

**Good**

```zsh
backup() {
  local source=$1 target=$2
  cp -- "$source" "$target"
}
name=site
backup a.txt a.bak || exit 1
print -r -- "$name"
```

- **Prevents:** A function that changes a variable of the caller, and arguments that nobody can read.
- **Source:** [Google, "Use Local Variables"](https://google.github.io/styleguide/shellguide.html), [Lustre](https://wiki.lustre.org/Lustre_Script_Coding_Style)
- **Lint:** none known
- **Tested:** Good: printed `site`, and a missing file gave status 1. Bad: printed `a.bak`.

### zsh.naming.case

**Guidance:** Use `lower_case` for functions and variables. Use `UPPER_CASE` only for constants and exported variables.

**Bad**

```zsh
PATH=$1
ls -d -- "$PATH"
```

**Good**

```zsh
readonly MAX_LINES=3
file=$1
head -n $MAX_LINES -- "$file"
```

- **Prevents:** A script that changes `PATH` or `HOME` by accident. The case also shows what is fixed or shared.
- **Source:** [Google, "Naming Conventions"](https://google.github.io/styleguide/shellguide.html), [Lustre](https://wiki.lustre.org/Lustre_Script_Coding_Style), [OpenStack DevStack](https://docs.openstack.org/devstack/latest/hacking.html), [Dave Eddy](https://github.com/bahamas10/bash-style-guide)
- **Lint:** none known
- **Tested:** Good: printed three lines. Bad: `command not found: ls`.

### zsh.source.shared-functions

**Guidance:** Put functions that two scripts use in one `.zsh` file that only defines functions and constants. Start each function name with its subject. Load the file at the top of the script, and stop if it is missing.

**Bad**

```zsh
# deploy.zsh and publish.zsh both contain:
version() { git describe --tags; }
version
```

**Good**

```zsh
# lib/release.zsh contains:
#   # Prints the newest tag. Fails if there is none.
#   release_version() { git describe --tags; }
source "${0:a:h}/lib/release.zsh" || exit 1
release_version
```

- **Prevents:** The same code in two scripts. The first word of a name shows where it comes from.
- **When:** Two or more scripts use the function.
- **Source:** [Google, "Source Filenames"](https://google.github.io/styleguide/shellguide.html), [OpenStack DevStack](https://docs.openstack.org/devstack/latest/hacking.html), [ECMWF](https://sites.ecmwf.int/docs/ifs-arpege-coding-standards/shell/guidelines/index.html)
- **Lint:** none known
- **Tested:** In a test repository. Both printed the tag. Good: a missing file gave a status that is not 0.

### zsh.option.usage

**Guidance:** If a script takes options, read them in one `while` and `case` loop. Accept `-h` and `--help`, and exit with 2 for an unknown option. Do not use positions for on and off values.

**Bad**

```zsh
target=$1 force=$3
print -r -- "target=$target force=$force"
```

**Good**

```zsh
target='' force=false
while (( $# > 0 )); do
  case $1 in
    -h|--help) print 'usage: x --target NAME [--force]'; exit 0 ;;
    --target) target=${2:?--target needs a value}; shift 2 ;;
    --force) force=true; shift ;;
    *) print -u2 -r -- "unknown argument: $1"; exit 2 ;;
  esac
done
[[ -n $target && $target != -* ]] || {
  print -u2 'missing: --target NAME'
  exit 2
}
print -r -- "target=$target force=$force"
```

- **Prevents:** A call such as `deploy.zsh prod "" 1` that nobody can read.
- **When:** The script takes options.
- **Source:** [ChromiumOS](https://www.chromium.org/chromium-os/developer-library/reference/style-guides/shell/), [CLI Guidelines](https://clig.dev/), [BashFAQ 035](https://mywiki.wooledge.org/BashFAQ/035). Status 2 is our choice
- **Lint:** none known
- **Tested:** Good: `--target prod --force` was correct, `--help` gave status 0, `--forse` gave status 2, and `--target` with no value gave status 1. No `--target`, and `--target --force`, gave status 2. Bad: `prod --forse` gave no error.

### zsh.command.long-options

**Guidance:** In a script, use long options if each target system has them. Common short ones, such as `mkdir -p`, are fine. macOS tools often have only short ones.

**Bad**

```zsh
grep -rlF 'TODO' src
```

**Good**

```zsh
grep --recursive --files-with-matches --fixed-strings 'TODO' src
```

- **Prevents:** A reader who needs the manual for `-rlF`.
- **Source:** [CLI Guidelines](https://clig.dev/)
- **Lint:** none known
- **Tested:** Both gave the same list. macOS: not tested.

### zsh.syntax.one-form

**Guidance:** Write `name() {`, not `function name`. Write `$(...)`, not backticks. Test with `[[ ]]`, not `[ ]`, where `==` is an error.

**Bad**

```zsh
function file_stem { basename "${1:?}" .txt }
stem=`file_stem notes.txt` || exit 1
[ $stem == notes ] && print 'correct'
```

**Good**

```zsh
file_stem() { basename "${1:?}" .txt; }
stem=$(file_stem notes.txt) || exit 1
[[ $stem == notes ]] && print 'correct'
```

- **Prevents:** Two forms for the same thing, backticks that need escapes, and a test that stops the script.
- **Source:** [Google, "Command Substitution"](https://google.github.io/styleguide/shellguide.html), [ShellCheck SC2006](https://www.shellcheck.net/wiki/SC2006), [ShellCheck SC2292](https://www.shellcheck.net/wiki/SC2292), [ShellCheck SC2112](https://www.shellcheck.net/wiki/SC2112), [zsh conditional expressions](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/cond.yo)
- **Lint:** none known
- **Tested:** Good: `correct`, and an empty argument gave status 1. Bad: `= not found`, and the script stopped.

### zsh.function.doc

**Guidance:** Above a function in a shared file, say what it does, its arguments, what it prints, and what it returns. Comment other functions only for a reason that the code cannot show.

**Bad**

```zsh
# release function
release_newest() {
  local folder=${1:?no folder given}
  local files=("$folder"/*.zip(Nom))
  (( $#files > 0 )) || return 1
  print -r -- "$files[1]"
}
```

**Good**

```zsh
# Prints the newest .zip file in folder $1. Returns 1 if there is none.
release_newest() {
  local folder=${1:?no folder given}
  local files=("$folder"/*.zip(Nom))
  (( $#files > 0 )) || return 1
  print -r -- "$files[1]"
}
```

- **Prevents:** A reader who must read the function to use it.
- **When:** The function is in a shared file.
- **Source:** [Google, "Function Comments"](https://google.github.io/styleguide/shellguide.html), [Lustre](https://wiki.lustre.org/Lustre_Script_Coding_Style)
- **Lint:** none known
- **Tested:** Good: the newest of two files, and status 1 for an empty folder, as the comment says. An empty argument stopped the script. The comment is not a test subject.

### zsh.format.indent

**Guidance:** Follow the file, then `.editorconfig`. If there is none, indent by 2 spaces, with `; then` and `; do` on the line of `if` and `for`. Do not reformat lines that you do not change.

**Bad**

```zsh
for file in *.txt(N)
do
    if [[ -s $file ]]
    then
        print -r -- "$file"
    fi
done
```

**Good**

```zsh
for file in *.txt(N); do
  if [[ -s $file ]]; then
    print -r -- "$file"
  fi
done
```

- **Prevents:** Large diffs that hide the real change.
- **Source:** [Google, "Indentation"](https://google.github.io/styleguide/shellguide.html), [ECMWF](https://sites.ecmwf.int/docs/ifs-arpege-coding-standards/shell/guidelines/index.html). The sources disagree: DevStack 4 spaces, Lustre and Eddy tabs
- **Lint:** none known
- **Tested:** Both gave the same output. The form is not a test subject.

## Logging

### zsh.output.stdout-data

**Guidance:** Print only the result to stdout. Send messages and errors to stderr with `print -u2`.

**Bad**

```zsh
newest_log() {
  print 'searching for logs'
  print -r -- app.log
}
log_file=$(newest_log) || exit 1
print -r -- "file: $log_file"
```

**Good**

```zsh
newest_log() {
  print -u2 'searching for logs'
  print -r -- app.log
}
log_file=$(newest_log) || exit 1
print -r -- "file: $log_file"
```

- **Prevents:** `x=$(f)` that contains message text together with the result.
- **Source:** [Google, "STDOUT vs STDERR"](https://google.github.io/styleguide/shellguide.html#s3.1-stdout-vs-stderr), [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md)
- **Lint:** none known
- **Tested:** Good: `file: app.log`. Bad: the message was in the value.

### zsh.logging.before-change

**Guidance:** Log each delete, overwrite, move, or deploy before the script does it, with the real path or target. Do not log each small step.

**Bad**

```zsh
mv -- "$old_dir" "$new_dir" || exit 1
print -u2 'moved the folder'
```

**Good**

```zsh
: "${old_dir:?}" "${new_dir:?}"
print -u2 -r -- "moving ${old_dir:P} to ${new_dir:P}"
mv -- "$old_dir" "$new_dir" || exit 1
```

- **Prevents:** No record of the change that was running when the script stopped.
- **When:** The script changes or deletes something.
- **Source:** [OWASP, logging](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html), [Google SRE](https://sre.google/sre-book/effective-troubleshooting/). "Before" is our conclusion
- **Lint:** none known
- **Tested:** With a move that fails. Good: the log had both full paths. An empty value gave status 1 and no log line. Bad: the log had no line from the script.

### zsh.logging.function

**Guidance:** Write log lines through one small function: UTC time, one line for each message, to stderr. Replace control characters.

**Bad**

```zsh
print -u2 "deleting $name"
```

**Good**

```zsh
log() {
  print -u2 -r -- \
    "$(date -u +%Y-%m-%dT%H:%M:%SZ) ${*//[[:cntrl:]]/ }"
}
log "deleting ${name:?}"
```

- **Prevents:** False log lines, and times that are not clear.
- **When:** The script has more than about three log lines, or no person watches it.
- **Source:** [Google, "STDOUT vs STDERR"](https://google.github.io/styleguide/shellguide.html#s3.1-stdout-vs-stderr), [CWE-117](https://cwe.mitre.org/data/definitions/117.html), [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339.txt)
- **Lint:** none known
- **Tested:** With a newline, a tab, and an escape character in the name. Good: one line, with none of them. An empty name stopped the script. Bad: two lines.

### zsh.logging.destination

**Guidance:** Write to stderr, and let the caller, cron, systemd, or CI keep the log. Write a log file only if somebody asks for one. Then exit with `$pipestatus[1]`, create the file under `umask 077`, and tell Git to ignore it.

**Bad**

```zsh
main "$@" 2>&1 | tee -a deploy.log
```

**Good**

```zsh
(umask 077; : >>deploy.log) || exit 1
main "$@" 2>&1 | tee -a deploy.log
exit $pipestatus[1]
```

- **Prevents:** A lost status, a log with a missing end, or a log that others can read.
- **When:** The script has a log file.
- **Source:** [cron](https://man7.org/linux/man-pages/man8/cron.8.html), [systemd.exec](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html), [NIST SP 800-92](https://csrc.nist.gov/pubs/sp/800/92/final), [BashFAQ 106](https://mywiki.wooledge.org/BashFAQ/106)
- **Lint:** none known
- **Tested:** With a `main` that gives status 5. Good: status 5, a complete log, and mode 0600. Bad: status 0, and mode 0644.

### zsh.logging.end-line

**Guidance:** Log the start. At the end, log the status, the duration, and the number of items, from an `EXIT` trap at the top level. Stop at a failed item, and count only after a success. Add traps for HUP, INT, and TERM that call `exit`, because `EXIT` does not run after a signal.

**Bad**

```zsh
print -u2 'start'
count=0
for file in in/*(N); do
  gzip -- "$file" && (( ++count ))
done
print -u2 "end: $count files"
```

**Good**

```zsh
count=0
finish() {
  local rc=$?
  print -u2 "end: status $rc, $SECONDS s, $count files"
}
trap finish EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

print -u2 'start'
for file in in/*(N); do
  gzip -- "$file" || exit 1
  (( ++count ))
done
```

- **Prevents:** A scheduled job that stops early, and nobody sees it.
- **When:** Only scheduled or long scripts.
- **Source:** [OWASP, logging](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html). The duration and the count: our advice
- **Lint:** none known
- **Tested:** Good: `end: status 0` and the count, and after HUP, INT, and TERM the status 129, 130, and 143 in the log and from the script. A failed `gzip` on the first file gave `end: status 1`, and 0 files. Bad: no end line after TERM.

### zsh.logging.debug

**Guidance:** Show details only with `DEBUG=1`. In the function, use `if`, not `&&`. For a trace, run `zsh -x script`, and do not leave `set -x` in the script.

**Bad**

```zsh
set -e
debug() { [[ ${DEBUG:-} == 1 ]] && print -u2 -r -- "$*"; }
debug 'reading the list'
print 'finished'
```

**Good**

```zsh
set -e
debug() {
  if [[ ${DEBUG:-} == 1 ]]; then print -u2 -r -- "$*"; fi
}
debug 'reading the list'
print 'finished'
```

- **Prevents:** With `set -e`, the form with `&&` stops the script with no message.
- **When:** The script has debug lines.
- **Source:** [CLI Guidelines](https://clig.dev/)
- **Lint:** none known
- **Tested:** Good: `finished` with and without `DEBUG=1`. Bad: with no `DEBUG`, status 1 and no output.

### zsh.redirect.order

**Guidance:** Write `cmd >log 2>&1`, not `cmd 2>&1 >log`.

**Bad**

```zsh
ls missing.txt 2>&1 >ls.log
```

**Good**

```zsh
ls missing.txt >ls.log 2>&1
```

- **Prevents:** A log with no errors in it.
- **Source:** [ShellCheck SC2069](https://www.shellcheck.net/wiki/SC2069)
- **Lint:** none known
- **Tested:** Good: the error was in the file. Bad: the file was empty.

## Portability

### zsh.command.gnu-and-bsd

**Guidance:** If a script runs on macOS and Linux, do not use options that only GNU tools have, such as `grep -P`, `readlink -f`, and `date -d`. In zsh, use `${file:P}` for the real path, and `strftime` for a date.

**Bad**

```zsh
readlink -f "$file"
date -d "@$seconds" +%F
```

**Good**

```zsh
zmodload zsh/datetime || exit 1
: "${file:?}" "${seconds:?}"
print -r -- "${file:P}"
strftime %F "$seconds"
```

- **Prevents:** A script that works on Linux and fails on macOS.
- **When:** The script runs on both systems.
- **Source:** [Microsoft dev-proxy](https://github.com/microsoft/dev-proxy/blob/HEAD/.github/instructions/scripts-workflows.instructions.md), [laurigates](https://github.com/laurigates/claude-plugins/blob/HEAD/.claude/rules/shell-scripting.md), [zsh/datetime](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/mod_datetime.yo)
- **Lint:** none known
- **Tested:** Linux only: Good and Bad gave the same path and date. Good: an empty value gave status 1. macOS: not tested.

## Merges, splits, and omissions

The inventory lists 66 guidelines for zsh. One was left out, one was merged into another, and one became two, so this file has 65.

| Inventory | Here | Reason |
|---|---|---|
| `bash.quote.no-expansion` | Merged into `zsh.variable.quote` | The review asked to merge it into `bash.variable.quote`. The inventory lists that one for Bash only. A part of it applies in zsh: `$(...)` with no quotes is split, and an empty variable disappears |
| `bash.line.break-commands` | Merged into `zsh.line.max-length` | The second review asked for it: both are about long lines |
| `shell.operation.root-or-scheduled` | Split into `zsh.operation.least-privilege` and `zsh.operation.single-run` | The review found five rules in one. "Replace the script with `mv`, not `cp`" is left out: `zsh.file.complete-result` already says to write a file that others use to a temporary name, then move it. `main "$@"; exit` on one line is in `zsh.script.structure` |
| The names `path` and `status` in three guidelines | Only in `zsh.variable.special-name` | The review found the repetition. `argv` and `options` are new there, because tests showed similar failures |
| `bash.testing.run-script` | Left out | Weak source, and the decision of the review |
| `bash.loop.pipe-subshell` | Not for zsh | The failure does not occur: the last part of a pipe runs in the present shell. A counter kept its value in a test |
| `bash.version.portable` | Not for zsh | It is about Bash 3.2 and `sh` |
| The part of `bash.number.compare` about `010` and `10#` | Left out | The failure does not occur: zsh reads `010` as 10 |
| The part of `shell.logging.end-line` about Bash status 0 after TERM | Changed | In zsh, the `EXIT` trap does not run at all after a signal, so the signal traps are necessary |
