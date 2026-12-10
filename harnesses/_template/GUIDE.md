# TODO(add-harness): harness name

Facts checked on TODO(add-harness): YYYY-MM-DD against TODO(add-harness): CLI and version. Each fact names its source id from [Sources](#sources), for example [D1].

## Summary

- Tier: TODO(add-harness): `skills`, `hooks`, `agents` or `extension`, with the reason.
- CLI package: TODO(add-harness): package id, pinned version, binary name.

## Install

TODO(add-harness): the command that installs one dotai plugin. Use `<plugin>` as the placeholder. Copy the same command into `README.md`, section Install.

## Skills

TODO(add-harness): where the harness reads `SKILL.md` folders (project and user), which frontmatter fields it honors, and which it ignores.

## Hooks

TODO(add-harness): for tier `skills`, write "Not supported." and the source. For tier `hooks` and up: event list, matcher syntax, stdin shape, output envelope, exit-code meaning, timeouts.

## Windows

TODO(add-harness): the shell the harness runs hook commands in on Windows, the manifest field for Windows, and which of `ps-5.1` and `ps-7` it can start. For tier `skills`, say that no hook runs.

## Tools

TODO(add-harness): the tool names of the harness, or "None" for an installer. Name each dotai tool that has no equivalent.

## Testing

TODO(add-harness): how to run `smoke/test_<id>_skills_load.py`, and the credentials it needs. Keep credentials outside the repository.

## Quirks

TODO(add-harness): known differences and workarounds, each with a source id. Write "None known." if there are none.

## Sources

| Id | Kind | Location | Checked |
|---|---|---|---|
| D1 | doc | TODO(add-harness): URL | TODO(add-harness): YYYY-MM-DD |
