# critical-vulns fixture

A runbook-shaped directory for the flow-runner tests. It is not a skill: it
has no `SKILL.md` and no vendored runner. Run it with the master copy:

```text
python3 plugins/skills/skills/skill-quality/scripts/flow --skill <this directory> start critical-vulns --set repo=github.com/acme/billing-api
```

The scripts are stubs. `scripts/ox-app.py` accepts one application for one
repository and exits 1 for any other. `scripts/ox-issues.py` exits 2 when
`OX_API_KEY` is not set.
