# Contributing

## Branches

- Do all work on `develop` or on a branch made from `develop`.
- Open pull requests into `develop`.
- Change `main` only when you merge `develop` into `main` for a release.

## Conventional Commits

All commit messages, pull request titles, and merge commit messages must follow [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/).

Use this format:

```text
<type>(<scope>): <description>

<body>

<footers>
```

- `type` is required. Use one of these types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`, `revert`.
- `scope` is optional. Use the plugin name or the area that the change is in, for example `steer`, `pstack`, `harnesses`, or `smoke`.
- `description` is required. Write it in the imperative mood and in lowercase. Do not end it with a period.
- `body` is optional. Tell why you made the change.
- Footers are optional. Use the `Token: value` form, for example `Co-Authored-By: Name <email>`.
- For a breaking change, put `!` after the type or scope, as in `feat(pstack)!: ...`. You can also add a `BREAKING CHANGE: <description>` footer.

Examples:

```text
feat(harnesses): add Codex profile and live hook fixtures
fix(steer): drop the Hermes plan-file allowance
ci: run the harness profile checker in mise run ci
chore(release): bump plugins changed since main
```

### Check commit messages locally

The repository has a `commit-msg` Git hook in `.githooks/`. It rejects a commit when the subject does not follow the format above. Git does not run hooks from a clone by itself, so turn the hook on once in each clone:

```sh
git config core.hooksPath .githooks
```

The hook is a POSIX `sh` script. It runs in Git Bash on Windows and in the shell on macOS and Linux. It does not need mise or other tools.

- It accepts `fixup!`, `squash!`, and `amend!` subjects, because `git rebase --autosquash` removes them.
- It rejects the default Git `Merge ...` and `Revert "..."` subjects. Write `revert: ...` or a Conventional Commits merge message.

## Pull requests

- CI checks each commit in a pull request and the pull request title with the same hook. A change to the title only does not start CI again. Push a commit or run the job again.

- The pull request title must be a Conventional Commits subject line. A squash merge uses the title as the commit subject.
- Merge with **Squash and merge**. If you use a merge commit, change its message to a Conventional Commits message. Do not keep the default `Merge pull request #...` message.
- Before you open a pull request, run `mise run ci` and make sure that it passes.
