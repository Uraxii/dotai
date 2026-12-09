# Plan: harness-portable skills, and hooks in bash and PowerShell

## 12. Phases (continued)

### 12.4 Research R: detect harness breaking changes

**Question.** When a harness update breaks dotai, can CI detect it reliably and print guidance that names the harness, the change, and what to update?

**Hard requirement.** Adding a harness must stay easy. A detector may use only fields in `harness.json`. No per-harness detector code.

#### 12.4.1 Candidate signals

| # | Signal | How it works | Data from `harness.json` | Expected weakness |
|---|---|---|---|---|
| S1 | Pin change attribution | On CI failure, diff `cli.version` of each harness against the merge base. A changed pin plus a failing job for that harness points at the harness. | `cli.package`, `cli.version` | Only works when the bump is its own commit or PR |
| S2 | Fixture drift | Run the new CLI with the model stub, capture hook payloads, and compare their JSON structure (keys and types) with the stored fixtures. | `cli`, `capture` (new: how to start the CLI headless) | Needs a capture recipe per harness; payload changes are not always breaking |
| S3 | Manifest validation by the CLI | Ask the CLI to validate the generated plugin or hook manifest, if it has such a command. | `validate` (new, optional command) | Not every CLI has one |
| S4 | Changelog scan | Fetch release notes between old and new version; flag entries that name hooks, plugins, skills, or events. | `changelog` (new: release feed URL) | Free text; keyword matches give false alarms and misses |
| S5 | Published schema diff | Diff the harness's own published hook or plugin schema between versions. | `schema_url` (new, optional) | Few harnesses publish one |

#### 12.4.2 Method

```mermaid
flowchart TD
  A[Collect ground truth] --> B[Past breaks: dotai commits that fixed a harness update<br/>git log after each pin bump in mise.toml]
  A --> C[Past non-breaks: pin bumps that needed no fix]
  B --> D[Replay each signal on each past bump]
  C --> D
  D --> E[Score per signal: breaks caught, false alarms,<br/>harness.json fields needed, needs credentials?]
  E --> F{Decision rule 12.4.3}
  F -->|pass| GO[R-go]
  F -->|fail| NOGO[R-no-go]
```

Notes on method:

| Item | Detail |
|---|---|
| History | The clone is shallow. Fetch with a bounded depth (for example `git fetch --depth=1000 origin develop`) to find pin bumps and fixes. |
| Scope | Claude Code, Codex, Copilot CLI: they have pinned versions and smoke tests today. |
| Too few past breaks | Make synthetic breaks: rename an event, move a payload field, change an envelope key in a fixture or stub. Score signals against those too. |

#### 12.4.3 Decision rule

| Outcome | Condition (all must hold) |
|---|---|
| R-go | One signal, or S1 plus one other, catches every past and synthetic break; false alarms on past non-breaks at most 1 in 5; no per-harness code; runs in CI without model credentials. |
| R-no-go | Any condition above fails. |

#### 12.4.4 Effect on the plan

| Item | If R-go | If R-no-go |
|---|---|---|
| CI | Add `scripts/harness-diagnose.py`, run on job failure. It writes guidance to the job summary (flow below). | Nothing. |
| `harness.json` | Add only the fields the chosen signals need (for example `capture`, `changelog`). `_template` and `add-harness` skill include them. | No new fields. |
| `check-harness.py` | New check: the chosen signal fields are present and work for this harness. | No change. |
| `GUIDE.md` | Keep `sources[].checked` dates. | Remove `sources[].checked`. Sources keep URLs only. |
| Risk table | Mitigation for stale fixtures points at the detector. | Remove every staleness idea. The developer finds the cause when smoke tests fail. |

Guidance flow if R-go:

```mermaid
flowchart LR
  F[CI job fails] --> D[harness-diagnose.py]
  D --> P{Harness pin changed<br/>since merge base?}
  P -->|no| X[No harness guidance; normal failure]
  P -->|yes| R[Run chosen signals for that harness]
  R --> O[Job summary: harness, old to new version,<br/>signal findings, GUIDE.md sections and fixtures to update,<br/>add-harness steps to rerun]
```

Back to [index](README.md). Phase table: [phases.md](phases.md).
