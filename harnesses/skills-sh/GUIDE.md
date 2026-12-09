# skills.sh targets

Facts checked on 2026-12-09 against the `skills` CLI 1.10.1. Each fact names its source in [Sources](#sources).

## Summary

- Tier: `skills`. This entry is an installer, not an agent. It copies or links skills into the directories of other agents [P1][P2].
- CLI package: `npm:skills`, pinned `1.10.1` [N1][L1]. Binary: `skills`.
- It covers the agents that have no own entry in `harnesses/`, such as Cursor and Gemini CLI.

## Install

```sh
npx skills@latest add Uraxii/dotai/plugins/<plugin>
```

This form asks which skills and agents to use [L1]. For scripts, name them:

```sh
npx skills@latest add Uraxii/dotai/plugins/<plugin> -s <skill> -a <agent> -y
```

Add `-g` to install to the user directory instead of the project [L1][L3].

## Skills

- Source layout: `skills/<name>/SKILL.md`, and one or two category levels under `skills/` [P3]. dotai's `plugins/<plugin>/skills/<name>/SKILL.md` works: `--list` on `Uraxii/dotai/plugins/pstack` found 61 skills [L2].
- Required frontmatter: `name`, `description` [P3].
- `metadata.internal: true` hides a skill unless `INSTALL_INTERNAL_SKILLS=1` is set [P3].
- Target directories differ per agent. The full table is `docs/agents.md` in the package [P2]. Rows checked here:

| Agent | `--agent` | Project | Global |
|---|---|---|---|
| Cursor | `cursor` | `.agents/skills/` | `~/.cursor/skills/` |
| Gemini CLI | `gemini-cli` | `.agents/skills/` | `~/.gemini/skills/` |

- Default mode: one canonical copy, with symlinks for each agent. `--copy` makes independent copies [P4][L3].
- Project installs record a hash per skill in `skills-lock.json` [P1].

## Hooks

Not supported. The CLI installs `SKILL.md` folders only [P1][L1].

## Windows

Copy mode exists for agents where symlinks are not supported [P4]. No Windows run was done. Shell choice does not apply, because no hook runs.

## Tools

None. Tool names belong to each target agent. See that agent's own entry.

## Testing

Commands and output are in `fixtures/README.md`. No credentials are needed for public GitHub sources.

## Quirks

- `DISABLE_TELEMETRY=1` or `DO_NOT_TRACK=1` turns off telemetry and also skips the skills.sh security audit check [P1][P4].

## Sources

| Id | Kind | Location | Checked |
|---|---|---|---|
| N1 | doc | https://www.npmjs.com/package/skills | 2026-12-09 |
| P1 | doc | skills 1.10.1 `README.md` (https://github.com/vercel-labs/skills#readme) | 2026-12-09 |
| P2 | doc | skills 1.10.1 `docs/agents.md` | 2026-12-09 |
| P3 | doc | skills 1.10.1 `docs/creating-skills.md` | 2026-12-09 |
| P4 | doc | skills 1.10.1 `docs/commands.md` | 2026-12-09 |
| L1 | live | `skills --help` | 2026-12-09 |
| L2 | live | `skills add Uraxii/dotai/plugins/pstack --list` | 2026-12-09 |
| L3 | live | `skills add Uraxii/dotai/plugins/pstack -s poteto-mode -a cursor -y` (run with other agents that dotai no longer supports) | 2026-12-09 |
