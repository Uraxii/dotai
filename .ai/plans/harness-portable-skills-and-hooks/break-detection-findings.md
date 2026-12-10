# Plan: harness-portable skills, and hooks in bash and PowerShell

## 12.4.5 Research R findings: detect harness breaking changes

Date: 2026-12-10. Base: `develop` at `fbb567a`. Method: [12.4.2](break-detection-research.md#1242-method). Pilots: Claude Code, Codex, Copilot CLI.

Labels: **M** = measured in this research. **I** = inferred from a measured fact or a source that was read. **G** = guess.

### Decision

**R-no-go.** Drop all staleness ideas.

| Rule 12.4.3 condition | Result | Evidence |
|---|---|---|
| One signal, or S1 plus one other, catches every past and synthetic break | Fails | S2 does not see output-envelope or behavior breaks (I). S3 and S5 exist for 1 of 3 pilots (M). S4 is free text (M). See [Synthetic breaks](#synthetic-breaks). |
| False alarms on past non-breaks at most 1 in 5 | Fails for S4 | S4 flags 3 of 3 real non-break bumps (M). S2 with an any-change rule flags 1 of 3 (M). |
| No per-harness code | Fails for S2, S4, S5 | S2 needs one `capture.py` per harness (171 to 201 lines each) and per-harness stub branches in `scripts/smoke/support.py` (M). S4 needs 3 parsers for 3 feed formats (M). |
| Runs in CI without model credentials | Passes for S1, S2, S3, S5 | Every capture and smoke run below used the local model stub (M). |

Staleness ideas that this decision drops:

| Dropped item | Where the plan had it |
|---|---|
| `scripts/harness-diagnose.py` and its job-summary flow | 12.4.4 |
| New `harness.json` fields `capture`, `changelog`, `validate`, `schema_url` | 12.4.1, 12.4.4 |
| `check-harness.py` check for signal fields | 12.4.4 |
| `checked` dates on doc sources | 12.4.4, H3, 5.x example, phase 0 profiles |
| Staleness mitigations in the risk table | `risks.md` rows 3 and 5 |

### Ground truth: real version bumps

Each pilot moved from its pin to the newest npm release (M, `npm view <pkg> time`, 2026-12-10). Every run used the local model stub. The "Smoke" column is the dotai smoke suite (`scripts/smoke/test_<harness>_*.py`) on the new version.

| Harness | Bump | Releases in range | Smoke at pin | Smoke at new | Class |
|---|---|---|---|---|---|
| Claude Code | 2.1.332 to 2.1.341 | 8 (no 2.1.338 on npm) | 5 of 5 pass (M) | 5 of 5 pass (M) | Non-break |
| Codex | 0.172.0 to 0.175.0 | 3 | 3 of 3 pass (M) | 3 of 3 pass (M) | Non-break |
| Copilot CLI | 1.0.116 to 1.0.124 | 8 | 3 of 3 pass (M) | 3 of 3 pass (M) | Non-break |
| Copilot CLI | 1.0.117, 1.0.118 | n/a | n/a | 3 of 3 pass (M) | Non-break |
| Copilot CLI | 1.0.110 (before the 1.0.111 fix for lost `userPromptSubmitted` context) | n/a | n/a | 3 of 3 pass; fixtures identical (M) | Upstream hook bug; no dotai Copilot manifest registers `userPromptSubmitted` (M), so no dotai impact (I) |

Control: a capture at each pin reproduced the committed fixtures with no diff (M). So each diff below is version drift, not environment noise.

### Candidate signals

| # | Signal | Source used | Works without per-harness code | False-positive evidence | False-negative evidence | Cost |
|---|---|---|---|---|---|---|
| S1 | Pin change attribution | `git log -p mise.toml`; `cli.version` | Yes (I) | None possible: S1 only labels a job that already failed (I) | Silent when no job fails, for example a behavior break that smoke does not cover (I). Silent when the harness runs a version other than the pin: Copilot 1.0.116 ran 1.0.124 from the shared cache (M). Cannot name the change or what to update (I). | Seconds (I) |
| S2 | Fixture drift (capture with new CLI, diff keys and types) | `harnesses/*/fixtures/capture.py` runs at old and new versions | No. One capture script per harness (claude 201, codex 171, copilot 200 lines) plus `harness ==` branches in `support.py` lines 201, 212, 300, 304 (M) | Codex 0.172.0 to 0.175.0: new key `tool_target_is_remote` in 2 fixtures and `permission_mode` value `bypassPermissions` to `default` in 8 fixtures (M). No dotai hook reads either field (M, grep). Smoke passes (M). | Capture records hook stdin and env only (M, read `capture.py`). An output-envelope change is not visible (I). Copilot 1.0.110 bug and the 1.0.119 untrusted-folder fix are not visible, because capture and smoke pass trust flags (`--trust-folder`, `--dangerously-bypass-hook-trust`) (M). | 1 CLI install plus 1 capture run per harness; each run finished inside a 400 s limit (M, not timed exactly) |
| S3 | CLI validates the plugin manifest | `claude plugin validate`; `codex plugin --help`; `copilot plugin --help` | Partly. Claude has `plugin validate` (M). Codex 0.175.0 and Copilot 1.0.124 have no validate command (M). | `plugins/shunt` gets a README warning but passes (M) | Renamed event `PreToolCall`: warning "unknown hook event; entry ignored at runtime", exit code 0 (M). Renamed `type` key: exit non-zero (M). Covers only our manifest, not payloads or envelopes (I). | Seconds (M) |
| S4 | Changelog scan for hook, plugin, skill words | Claude `CHANGELOG.md` (anthropics/claude-code, main); Codex GitHub releases `rust-v0.173.0` to `rust-v0.175.0`; Copilot `changelog.json` bundled in 1.0.124 | No. 3 formats: Markdown file, GitHub release pages, bundled JSON keyed by version (M) | Claude range: 180 keyword lines in 1266 bullets (M). Copilot range: 58 keyword entries in 526 (M). Codex range: 50 keyword lines over 3 releases (I, counted by a summarizing fetch). All 3 bumps are non-breaks, so 3 of 3 flagged (M). | Codex notes do not name `tool_target_is_remote` or the `permission_mode` change (I, summarizing fetch). | One fetch per release; Codex API returned 403 to this session (M); CI rate limit unknown (G) |
| S5 | Published schema diff | `codex-rs/hooks/schema/generated/*.schema.json` at tags `rust-v0.172.0` and `rust-v0.175.0` | No. Only Codex publishes hook input and output schemas (M for Codex). No payload schema is in the Claude or Copilot `harness.json` sources (M); none found (I). | Codex: 4 added properties in `pre-tool-use` input, 3 in `post-tool-use` input, none removed (M). Smoke passes (M). | Same `permission_mode` enum, so the value change is not visible (M). Behavior breaks are not visible (I). | Seconds, 12 raw fetches (M) |

### Past breakages checked

`git log` on `develop` after a fetch to depth 1000 (M). Pins entered `mise.toml` on 2026-11-27 (`83f4978`) and have not changed since (M). So there is no past pin bump to replay.

| Commit | Date | Change | Caused by a harness update? | Which signal would catch it |
|---|---|---|---|---|
| `c129a79` | 2026-11-02 | Copilot `powershell` hook used `${PLUGIN_ROOT}`; PowerShell expands it as an unset variable | No. A latent dotai bug on Windows (I, commit body) | None. No Windows CI (M) |
| `fc2fe77` | 2026-11-26 | steer: Claude transcript not yet written at the first `Write` | No pin existed. Harness behavior, not payload shape (I) | None. Payload keys are the same (I) |
| `d114d19` | 2026-11-27 | Codex: show notices through `systemMessage` | No. dotai feature fix (I, diff) | n/a |
| `1308792` | 2026-11-27 | Codex smoke needs user namespaces on Ubuntu 24.04 | No. CI host setting (M, diff) | n/a |
| `6fade5c` | 2026-09-21 | Codex watcher guard and docs disagreed | No. dotai code and docs (I, commit body) | n/a |

Result: 0 past breaks caused by a harness version change (M for the pin history; I for the commit classification).

### Synthetic breaks

| # | Break | S1 | S2 | S3 | S4 | S5 |
|---|---|---|---|---|---|---|
| B1 | Harness renames an event | Labels the job if smoke covers the event (I) | Catches: no hook fires, `capture.py` exits "no hook ran" (I, read code) | Claude only, as a warning with exit 0 (M) | Only if the notes say so (I) | Codex only: file name changes (I) |
| B2 | Harness moves a payload field | Labels the job if a smoke test reads the field (I) | Catches: key removed (I) | Misses (I) | Only if the notes say so (I) | Codex only (I) |
| B3 | Harness stops reading an output envelope key | Labels the job if smoke covers the envelope (I) | Misses: capture records input only (I) | Misses (I) | Only if the notes say so (I) | Codex only: output schemas exist (M) |
| B4 | Same shapes, new behavior (trust gate, write timing) | Silent unless smoke covers it (I) | Misses (M for the 1.0.110 replay) | Misses (I) | Copilot notes name such fixes after the fact, for example 1.0.119 (M) | Misses (I) |
| B5 | Harness runs a newer version than the pin | Misses: no pin change (M) | Records the wrong version in `facts.cli` (M) | n/a | n/a | n/a |

No signal catches B1 to B5 on all 3 pilots. S1 plus S2 misses B3, B4, and B5 (I).

### Separate finding: the Copilot pin is not always honored

This is not a staleness idea. It affects whether the pin means what it says.

| Fact | Label |
|---|---|
| The Copilot native loader runs the newest version in `$XDG_CACHE_HOME/copilot/pkg` (default `~/.cache`). After 1.0.124 ran once, the 1.0.116 npm install printed `GitHub Copilot CLI 1.0.124.` | M |
| `--no-auto-update` or `COPILOT_AUTO_UPDATE=false` makes each install run its own version | M (both printed the pinned version) |
| `capture.py` reads `copilot --version` with the real `HOME`, so `facts.cli` can name a version that did not run the hooks | M |
| With an empty `HOME` and no sign-in, 1.0.116 did not fetch a newer version | M |
| CI is affected | G: unlikely, because each smoke test uses a fresh `HOME` (M) on a fresh runner |
| No repo script sets `COPILOT_AUTO_UPDATE` or `--no-auto-update` | M (grep) |

Recommended follow-up (not part of R): set `COPILOT_AUTO_UPDATE=false` in the `smoke:copilot` task and in the Copilot capture and envelope scripts, and record the fact in `harnesses/copilot/GUIDE.md`. Severity: correctness of local evidence. Track it as an issue.

### Plan edits that 12.4.4 needs (R-no-go)

Plan text edits:

| # | File | Find | Replace with |
|---|---|---|---|
| E1 | `break-detection-research.md` | End of 12.4.4 | A line: "Result: R-no-go (2026-12-10). See [break-detection-findings.md](break-detection-findings.md). The R-go column is not used." |
| E2 | `README.md` index table | Row `12.4` | Add a row `12.4.5` pointing to `break-detection-findings.md` |
| E3 | `adding-a-harness.md` H3 | "Each `sources[]` entry has a URL or a recorded run (date also required if R-go, 12.4.4)" | "Each `sources.refs` entry has a URL, a repo path, or a recorded run" |
| E4 | `harness-folders.md` example | `"sources": [{"url": "...", "checked": "2026-12-09"}]` | `"sources": [{"url": "..."}]` |
| E5 | `risks.md` row "Fixtures go stale after a harness upgrade" | Mitigation "Smoke tests run the pinned CLI; research R decides if CI can detect it ([12.4](break-detection-research.md))" | "Smoke tests run the pinned CLI. When a pin bump fails smoke, the developer finds the cause and recaptures fixtures." |
| E6 | `risks.md` row "Harness hook schema changes" | Mitigation "One profile per harness; recheck on each pinned CLI upgrade" | "One profile per harness. Smoke tests run the pinned CLI." |
| E7 | `risks.md` | New row | "Copilot runs a newer cached version than the pin. Likelihood: Medium on developer hosts, Low in CI (guess). Impact: local fixtures and facts name the wrong version. Mitigation: `COPILOT_AUTO_UPDATE=false` in smoke and capture runs." |
| E8 | `owner-decisions.md` Q6 | Effect column "Phase R, 12.4, gate X7" | "R-no-go (2026-12-10): all staleness checks dropped. 12.4.5." |
| E9 | `phases.md` gate X7 | No text change | Record X7 as met when E1 to E8 land |

Code edits for phase 4 (the plan already assigns `GUIDE.md` and checker work to phase 4):

| # | File | Change | Count |
|---|---|---|---|
| C1 | `harnesses/*/harness.json` | Remove `checked` from each `sources.refs` entry | 46 keys in 6 files (M) |
| C2 | `scripts/check-harness-profiles.py` | Remove `"checked"` from the allowed `/sources/refs/*` keys (line 118) and from the self-test ref (line 255) | 2 lines (M) |
| C3 | `harnesses/*/GUIDE.md` | Remove "checked 2026-12-09" wording; keep URLs | 12 lines in 4 files (M) |

Owner choice for C1: 12.4.4 says "Sources keep URLs only". Live refs have no URL. This research recommends that live refs keep `run`, `cli`, `os`, and `date`, because the run is the source, not a freshness claim. If the owner wants URLs only, live refs need a different shape.

### Sources read

| Source | Used for |
|---|---|
| `npm view @anthropic-ai/claude-code`, `@openai/codex`, `@github/copilot` (`time`) | Release lists and dates |
| https://raw.githubusercontent.com/anthropics/claude-code/main/CHANGELOG.md | S4, Claude 2.1.333 to 2.1.341 |
| https://github.com/openai/codex/releases/tag/rust-v0.173.0, `rust-v0.174.0`, `rust-v0.175.0` | S4, Codex (read through a summarizing fetch) |
| https://github.com/openai/codex/tree/rust-v0.175.0/codex-rs/hooks/schema/generated and raw files at `rust-v0.172.0` and `rust-v0.175.0` | S5, Codex |
| `changelog.json` in the `@github/copilot` 1.0.124 package | S4, Copilot |
| `npm-loader.js` and the native loader strings in `@github/copilot` 1.0.116 | Copilot cache and `COPILOT_AUTO_UPDATE` |
| `claude plugin --help`, `claude plugin validate`, `codex plugin --help`, `copilot plugin --help` | S3 |
| Repo: `mise.toml`, `.github/workflows/ci.yml`, `scripts/smoke/support.py`, `harnesses/*/fixtures/capture.py`, `harnesses/*/harness.json`, `scripts/check-harness-profiles.py`, git log | Ground truth, cost, edit targets |

### Reproduce

Scripts were in the session scratch directory and are not committed. Steps:

1. Install each CLI version with `npm install --global --prefix <dir> <pkg>@<version>`.
2. For Copilot, call the CLI through a wrapper that adds `--no-auto-update`.
3. From the repository root, with that `bin` directory first on `PATH`, run `python3 -I harnesses/<harness>/fixtures/capture.py` (Claude: set `DOTAI_CAPTURE_CLAUDE_BIN`). Then run `git diff harnesses/<harness>/fixtures`.
4. Run `python3 -m unittest discover -s scripts/smoke -p 'test_<harness>_*.py'`. For Claude, replace `support.install_claude` with the pre-installed `bin` directory, because the built-in npm install passes no proxy variables.

Back to [index](README.md). Research plan: [break-detection-research.md](break-detection-research.md).
