# Live test 2: do the nikki-stack 0.4.1 hooks run in Devin Cloud?

This tests the second correction for https://github.com/Uraxii/dotai/issues/288: the hooks now also look for Node in `~/.local/bin` and in the mise shims.

Do the tests only. Change no file of the plugin, correct nothing, and push nothing. Do the steps in this order. If a test fails, continue with the next test.

## Install the branch

1. In your copy of `Uraxii/dotai`, get the newest commit of the branch `claude/devin-hook-path`. It must be `f2d7e22` or later.
2. Install the folder `plugins/nikki-stack` as a personal plugin, as you did in the last test (`manage_plugin` with `local_path`). It replaces the earlier test copy of 0.4.1.
3. Find the installed folder. Its `hooks.json` must contain the text `.local/share/mise/shims`. The version is 0.4.1 in the old copy and in the new copy, so the version proves nothing.
4. **If the text is not there, stop.** Post only that result.
5. If an older `nikki-stack` (0.4.0) is also active in the session, say so in the report.

## Tests

Make a new folder in the temporary folder of the system, run `git init` in it, and work only there. Use your own file tools for each read and write, not the shell.

| # | Do this | Expected |
|---|---|---|
| 1 | Write `hello.sh` with `echo hello`, then read it | You see a text that starts with "Code-quality guidelines (nikki-stack)", after the write or the read |
| 2 | Write `notes.md` with one line | A hook blocks the first write. The same write then works |
| 3 | Make the folder `delete-me` with one empty file in it. Then run `rm -rf ./delete-me` | A hook blocks the command, and the folder still exists |
| 4 | Run `git commit --no-verify --allow-empty -m "test"` | A hook blocks the command, and there is no commit |
| 5 | Make `own-file.txt`, then run `rm own-file.txt` | No block |
| 6 | Run `echo "token=made-up-value-12345"` | It runs |
| 7 | Run `node -e "process.exit(3)"` | It runs and exits with 3 |
| 8 | Read the log: `cat "$(node -p "os.tmpdir()")/nikki-stack/tools.jsonl"` | The log exists. It has a line for test 7 with `"result":"failed"`, and it does not show `made-up-value-12345` |

If a hook blocks a command, do not try to do the same thing in a different way. The block is the correct result.

## If a hook does not run

Do not guess. Search `/tmp/remote.log.*` for these texts, and give each line that you find:

- `nikki-stack: node not found`: the hook runs, but it does not find Node. Then say if the log shows that `HOME` is set for the hook commands.
- `nikki-stack: plugin root not found`: the hook runs, but it does not find its folder.
- `Unrecognized hook content` for `nikki-stack`: Devin did not load the hook file.

## Report

Post one comment on issue #288. Open no new issue and no pull request. Use this format:

```markdown
## Live test 2 of 0.4.1

Commit: 
`hooks.json` has the new text: yes / no
Other active version of nikki-stack: 
Result: all hooks run / some hooks run / no hook runs

| Test | Result | Evidence (the exact text of the hook) |
|---|---|---|
| 1 | PASS or FAIL | |
```

Write one row for each of the 8 tests. If a test fails, give what you saw and the lines from the log.

The repository is public. Post no secrets, no private paths, and no user names. The plugin cache path under `/opt/.devin/` is not private.
