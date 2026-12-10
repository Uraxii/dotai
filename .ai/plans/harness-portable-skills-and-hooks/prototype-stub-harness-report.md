# Phase P report: stub harness half (gate X5 setup)

Branch: `prototype/phase-p-stub-harness` (local only, from `develop` at `fbb567a`). Throwaway prototype. Do not merge.

Labels: **M** = measured in this session. **I** = inferred from files. **G** = guess.

## 1. What I built

| Item | Path | Status |
|---|---|---|
| Harness template | `harnesses/_template/` (`harness.json`, `GUIDE.md`, `fixtures/README.md`, `smoke/test_ID_skills_load.py`) | Every value to fill carries the marker `TODO(add-harness)`. `check-harness.py _template` fails on H0, H1, H9, H11 (M). `check-harness-profiles.py` passes on it (M). |
| Draft checker | `scripts/check-harness.py` | Checks one id, or `--all` (skips `_template`). Has `--self-test` (passes, M). Reads only `harness.json` fields and repository files. No branch on a harness id (I, by code reading). |
| Vocabulary change | `scripts/check-harness-profiles.py` | Adds `/ci` with keys `smoke` and `reason`. The 6 profiles still pass (M). |
| Draft skill | `.agents/skills/add-harness/SKILL.md` | The steer hook did not block the write (M). `skill-quality` `lint-skills.sh` exits 0 (M). Not dry-run tested (by design). |
| Dry-run brief | `.ai/plans/harness-portable-skills-and-hooks/prototype-stub-harness-dryrun-brief.md` | Coordinator setup, X5 pass rules, and the exact text for the fresh agent, with a fact sheet for the fake harness `quill`. |

### 1.1 Checker design

| Check | Tier | Prototype status |
|---|---|---|
| H0 no `TODO(add-harness)` marker left in the folder | all | New check, for T8 (M) |
| H1 profile: `check-harness-profiles.py` rules, required top-level fields, `id` equals folder, tier known, tier fields present | all | Real (M) |
| H2 `GUIDE.md` has the 9 sections of 5.3, in order | all | Real (M) |
| H3 each `sources.refs` entry has `url`/`path`/`run` and `checked`/`date` | all | Real (M) |
| H4 generated tool tables | all | SKIP: no generator (phase 4) |
| H5 manifest events map to `/hooks/events` | hooks, agents | Real. Hook files come from profile fields: plugin manifest search order, the manifest's `hooks` field, then `default_manifest`, then `/hooks/manifest` (M) |
| H6 one fixture per mapped event, valid JSON | hooks, agents | Real (M) |
| H7 generated manifests current | hooks, agents | SKIP: no generator `--check` (phase 2) |
| H8 contract tests | hooks, agents | SKIP: no contract runner (phase 1) |
| H9 smoke tests exist: `test_<id>_skills_load`, one per hooked plugin, `test_<id>_agent_file` for tier `agents` | all | Real. Looks in `harnesses/<id>/smoke/` and `scripts/smoke/` (shortcut until phase 4) (M) |
| H10 smoke tests pass | all | SKIP: needs CLIs and credentials |
| H11 one `/install` string appears in `README.md`; `/ci` is `smoke: true` with the id in the CI matrix, or `smoke: false` with a `reason` | all | Real (M) |

`SKIP` does not block exit 0. 4 of 12 checks are SKIP (M).

## 2. `check-harness.py --all` on the 6 harnesses (M)

Command: `python3 scripts/check-harness.py --all`. Exit code 1. Last line: `0 of 6 harnesses pass. Failed: claude, codex, copilot, devin, pi, skills-sh.` 22 FAIL lines. Full output is in the appendix.

| Harness | Tier | H0 | H1 | H2 | H3 | H5 | H6 | H9 | H11 |
|---|---|---|---|---|---|---|---|---|---|
| claude | agents | PASS | FAIL | PASS | PASS | FAIL | PASS | FAIL | FAIL |
| codex | hooks | PASS | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL |
| copilot | agents | PASS | FAIL | PASS | PASS | FAIL | FAIL | FAIL | FAIL |
| devin | hooks | PASS | FAIL | PASS | PASS | PASS | FAIL | FAIL | FAIL |
| pi | extension | PASS | FAIL | PASS | PASS | n/a | n/a | FAIL | FAIL |
| skills-sh | skills | PASS | FAIL | PASS | PASS | n/a | n/a | FAIL | FAIL |

### 2.1 Each failure

| Harness | Check | Failure | Cause | Label |
|---|---|---|---|---|
| all 6 | H1 | `/ci: required field is missing` | New field from this prototype. No profile has it yet. | M |
| all 6 | H11 | `/ci` not set | Same cause. | M |
| claude | H11 | No `/install` string in `README.md` | Profile has `claude plugin install <plugin>@Uraxii`. README uses the slash form `/plugin install <plugin>@Uraxii`. | M |
| claude | H5 | `plugins/ox-vibesec/hooks/hooks.json`: `PostToolUseFailure` not in `/hooks/events` | `/hooks/events` lists only the events dotai used in phase 0, not every Claude Code event. | M |
| copilot | H5 | `plugins/ox-vibesec/hooks.json` and `hooks/hooks.json`: `UserPromptSubmit`, `PostToolUse`, `PostToolUseFailure` not mapped | ox-vibesec has no Copilot manifest. Copilot finds it through `.claude-plugin/plugin.json` (search order) and reads the Claude-format default files. `/hooks/claude_format_events` maps only `SessionStart`, `PreToolUse`, `Stop`. Either the profile is short, or ox-vibesec hooks do not fire on Copilot. | M (failure); I (cause) |
| copilot | H6 | No fixture for `post-tool-use`, `user-prompt-submit` | Both are in `/hooks/events`. Phase 0 did not capture them. | M |
| devin | H6 | No fixture for any of 10 mapped events | Devin facts are doc-only (handoff, open items). | M |
| claude | H9 | Missing `skills_load`, `agent_file`, and smoke for `codebase-memory`, `mpocock`, `ox-vibesec`, `pstack`, `skills` | Existing smoke tests cover 3 plugins (`PLUGINS` in `scripts/smoke/support.py`), and none is named `skills_load`. | M |
| codex | H9 | Missing `skills_load`, and smoke for `mpocock`, `pstack`, `skills` | Same. | M |
| copilot | H9 | Missing `skills_load`, `agent_file`, and smoke for `codebase-memory`, `ox-vibesec`, `pstack`, `skills` | Same. | M |
| devin | H9 | Missing `skills_load`, and smoke for `ox-vibesec`, `shunt`, `steer` | `test_devin_native_plugins.py` exists, but its name does not follow `test_<id>_<plugin>_*`. | M |
| pi, skills-sh | H9 | Missing `skills_load` | Pi has `fixtures/skills-load.sh`. skills-sh has a manual run in `fixtures/README.md`. Neither is a smoke test file. | M |

### 2.2 The end state is reachable (M)

In a scratch copy of the branch, a script copied `_template/` to `harnesses/quill/`, set tier `skills` values, deleted every marker, and added one README install block. Result: `check-harness.py quill` exit 0 (H0 to H3, H9, H11 PASS; H4, H10 SKIP). `check-harness-profiles.py`: `8 harness profiles pass.` The template smoke test: `OK (skipped=1)` (no `quill` binary). The script is scratch only and is not committed.

This run also shows a weakness. The script deleted the markers and left the guide sections with no facts. The checker still passed (M). See gap N11.

## 3. Gaps in the plan

| # | Gap | Where | Label |
|---|---|---|---|
| N1 | H11 says "or a recorded reason", but no file holds the reason. `harness.json` (5.4) has no CI field. | 6.3, 5.4 | M |
| N2 | The set of plugins a harness loads depends on the plugin manifest fallback order. `harness.json` has `plugin_manifest_search` for Copilot only. Devin's fallback order (`.devin-plugin`, `.claude-plugin`, root `plugin.json`) is in `GUIDE.md` only. So H5 and H9 do not see `codebase-memory` on Devin. | 5.4, `harnesses/devin/` | M |
| N3 | No field says if a manifest `hooks` field merges with the default hooks file (Claude Code `GUIDE.md`: merges) or replaces it. The prototype assumes "replaces" (code comment `shortcut:`). For Copilot it is also unknown if both default files load or only the first. | 5.4 | M (field missing); I (semantics) |
| N4 | `/hooks/manifest` has two meanings: dotai's file name (`hooks/codex-hooks.json`) for claude, codex, copilot, and the harness's fixed path (`hooks.json`) for devin. This is the same type of problem as `hooks.windows.runner`. | 5.4 | M |
| N5 | `/hooks/events` holds only the events dotai used in phase 0. H5 then fails on a real event that a plugin uses (`PostToolUseFailure`). The plan does not say if the map is "all harness events" or "dotai events". | 5.4, 6.3 H5 | M |
| N6 | ox-vibesec on Copilot: Copilot reads its Claude-format `hooks/hooks.json` through the `.claude-plugin` fallback, and 3 of its events have no Copilot mapping. | `plugins/ox-vibesec/` | I |
| N7 | H9 names: the plan wants smoke "skills load" for every tier and one hook test per hooked plugin. No harness has a `skills_load` test, and smoke covers 3 of the hooked plugins. The phase 4 move must also rename. | 6.3 H9, 12 phase 4 | M |
| N8 | Plan 6.2 says done is `mise run harness:check -- Y`. That task does not exist. The skill uses `python3 scripts/check-harness.py <id>`. | 6.2 | M |
| N9 | Tier `extension` (5.2: "extension build and test") has no H check. | 5.2, 6.3 | M |
| N10 | `check-harness-profiles.py` globs `harnesses/*/harness.json`, so it also checks `_template/`. The phase 1 schema must accept the template's marker strings, or exclude `_template`. | 5.1, phase 1 | M |
| N11 | H0 to H3 do not prove content. A guide with 9 empty sections passes. The checker does not check the `checked` format (`YYYY-MM-DD`). A fresh agent can reach exit 0 with no facts. | 6.3 H2, H3 | M |
| N12 | `scripts/smoke/support.py` holds per-harness code (`MANIFESTS` map, one model-stub method per harness). The "no per-harness code" rule covers detectors and checks. The plan does not say if it covers smoke support. | 5.1, handoff decisions | I |
| N13 | The add-harness flow edits Markdown outside `.ai/` (`GUIDE.md`, `fixtures/README.md`, `README.md`). The steer hook blocks this unless the owner allows it, so every new harness needs an owner message. In this session the hook did not block `harnesses/_template/GUIDE.md` or the skill. | 6.1, steer | M (no block here); G (why: the coordinator's prompt names Markdown) |
| N14 | `plugin-dev:skill-development` is not installed in this session. I used `mpocock:writing-for-agents` and the `skill-quality` lint. | task | M |
| N15 | Claude Code does not read `.agents/skills/`. Discovery needs the owner's pointer line in `CLAUDE.md`/`AGENTS.md` (6.2 already says this). Not tested. | 6.2 | I |

## 4. Plan changes I propose

| # | Change | Fixes | File |
|---|---|---|---|
| C1 | Add `/ci: {"smoke": bool, "reason": str}` to the 5.4 sketch and the phase 1 schema. H11: `smoke: true` needs the id in the CI matrix; `smoke: false` needs a `reason`. Add `/ci` to the 6 profiles. | N1 | `harness-folders.md` 5.4, `adding-a-harness.md` 6.3 |
| C2 | Add `/skills/plugin_manifest_search` to every profile that has a fallback (Devin first). Add `/hooks/manifest_mode`: `merge`, `replace`, or `first-found`. | N2, N3 | 5.4 |
| C3 | Split `/hooks/manifest` into `dotai_manifest` (the file dotai writes) and `harness_manifest` (the path the harness reads when no field names a file). | N4 | 5.4 |
| C4 | Define `/hooks/events` as "every event the harness has", with `null` for an event dotai has no name for. H5 then fails only on a real unknown event. | N5, N6 | 5.4, 6.3 H5 |
| C5 | Make H2 require a non-empty body and one source tag (`[X1]`) per section, except "Not supported." under Hooks. Make H3 require `YYYY-MM-DD`. Make H3 require each `GUIDE.md` Sources id to appear in the text. | N11 | 6.3 |
| C6 | Set the H9 name scheme now: `test_<id>_skills_load.py`, `test_<id>_<plugin>_<behavior>.py`, `test_<id>_agent_file.py`. Phase 4 renames the existing tests when it moves them. | N7 | 6.3 H9, phase 4 |
| C7 | Add H12 for tier `extension`: the profile's `/extension/entry` exists, and a build or load test for it exists. | N9 | 6.3 |
| C8 | Change the 6.2 done command to `python3 scripts/check-harness.py <id>` until phase 4 adds the mise task. Then point the skill at the task. | N8 | 6.2 |
| C9 | Add `_template` handling to phase 1: the schema allows marker strings only under `harnesses/_template/`, or `check-harness-profiles` skips it. | N10 | phase 1 |
| C10 | Add a precondition to the X5 gate: the dry-run agent can edit Markdown. Ask the owner if the steer hook should allow `harnesses/*/GUIDE.md` and `harnesses/*/fixtures/README.md`. | N13 | 12.2 X5 |
| C11 | Decide if `scripts/smoke/support.py` may keep per-harness code. If not, move the model-stub shapes into `harness.json` envelopes. | N12 | 5.1 or phase 4 |

## 5. What this prototype decides

| Question | Answer | Label |
|---|---|---|
| Can one checker check all harnesses from `harness.json` fields only? | Yes for H0 to H3, H5, H6, H9, H11. To be correct for every harness, it needs 3 profile fields that do not exist yet (C1, C2, C3). | M (runs); I (fields needed) |
| Can a tier-`skills` harness reach exit 0 from `_template/`? | Yes, mechanically. | M |
| Does exit 0 prove a good harness folder? | No. Without C5, an empty guide passes. | M |
| Does the skill alone get a fresh agent to exit 0 (X5)? | Not measured. The coordinator runs the dry run with the brief. | n/a |

## Appendix: full `check-harness.py --all` output (M)

```text
PASS claude H0 no placeholder left
FAIL claude H1 harness.json fields
  /ci: required field is missing
  fix: edit harness.json; see harnesses/codex/
PASS claude H2 GUIDE.md sections
PASS claude H3 sources have a location and a date
SKIP claude H4 generated tool tables list the harness (no tool-table generator yet, phase 4)
FAIL claude H5 manifest events map to /hooks/events
  plugins/ox-vibesec/hooks/hooks.json: event 'PostToolUseFailure' is not in /hooks/events
  fix: map the event in /hooks/events, or remove it from the manifest
PASS claude H6 one fixture per mapped event
SKIP claude H7 generated manifests are current (no manifest generator --check yet, phase 2)
SKIP claude H8 contract tests pass (no hook-contract-tests.py yet, phase 1)
FAIL claude H9 smoke tests exist
  smoke/test_claude_skills_load.py is missing
  smoke/test_claude_codebase_memory_*.py is missing
  smoke/test_claude_mpocock_*.py is missing
  smoke/test_claude_ox_vibesec_*.py is missing
  smoke/test_claude_pstack_*.py is missing
  smoke/test_claude_skills_*.py is missing
  smoke/test_claude_agent_file.py is missing
  fix: copy harnesses/_template/smoke/test_ID_skills_load.py to harnesses/<id>/smoke/ and replace ID
SKIP claude H10 smoke tests pass (needs the CLI and credentials; run the smoke task by hand)
FAIL claude H11 README install row and CI smoke entry
  README.md: no /install command from harness.json
  /ci: set smoke true and list the id in the CI matrix, or set smoke false and give a reason
  fix: add an install block to README.md and set /ci in harness.json
PASS codex H0 no placeholder left
FAIL codex H1 harness.json fields
  /ci: required field is missing
  fix: edit harness.json; see harnesses/codex/
PASS codex H2 GUIDE.md sections
PASS codex H3 sources have a location and a date
SKIP codex H4 generated tool tables list the harness (no tool-table generator yet, phase 4)
PASS codex H5 manifest events map to /hooks/events
PASS codex H6 one fixture per mapped event
SKIP codex H7 generated manifests are current (no manifest generator --check yet, phase 2)
SKIP codex H8 contract tests pass (no hook-contract-tests.py yet, phase 1)
FAIL codex H9 smoke tests exist
  smoke/test_codex_skills_load.py is missing
  smoke/test_codex_mpocock_*.py is missing
  smoke/test_codex_pstack_*.py is missing
  smoke/test_codex_skills_*.py is missing
  fix: copy harnesses/_template/smoke/test_ID_skills_load.py to harnesses/<id>/smoke/ and replace ID
SKIP codex H10 smoke tests pass (needs the CLI and credentials; run the smoke task by hand)
FAIL codex H11 README install row and CI smoke entry
  /ci: set smoke true and list the id in the CI matrix, or set smoke false and give a reason
  fix: add an install block to README.md and set /ci in harness.json
PASS copilot H0 no placeholder left
FAIL copilot H1 harness.json fields
  /ci: required field is missing
  fix: edit harness.json; see harnesses/codex/
PASS copilot H2 GUIDE.md sections
PASS copilot H3 sources have a location and a date
SKIP copilot H4 generated tool tables list the harness (no tool-table generator yet, phase 4)
FAIL copilot H5 manifest events map to /hooks/events
  plugins/ox-vibesec/hooks.json: event 'UserPromptSubmit' is not in /hooks/events
  plugins/ox-vibesec/hooks.json: event 'PostToolUse' is not in /hooks/events
  plugins/ox-vibesec/hooks/hooks.json: event 'UserPromptSubmit' is not in /hooks/events
  plugins/ox-vibesec/hooks/hooks.json: event 'PostToolUse' is not in /hooks/events
  plugins/ox-vibesec/hooks/hooks.json: event 'PostToolUseFailure' is not in /hooks/events
  fix: map the event in /hooks/events, or remove it from the manifest
FAIL copilot H6 one fixture per mapped event
  fixtures/post-tool-use.json: no fixture for 'post-tool-use'
  fixtures/user-prompt-submit.json: no fixture for 'user-prompt-submit'
  fix: capture one payload per mapped event (see fixtures/README.md)
SKIP copilot H7 generated manifests are current (no manifest generator --check yet, phase 2)
SKIP copilot H8 contract tests pass (no hook-contract-tests.py yet, phase 1)
FAIL copilot H9 smoke tests exist
  smoke/test_copilot_skills_load.py is missing
  smoke/test_copilot_codebase_memory_*.py is missing
  smoke/test_copilot_ox_vibesec_*.py is missing
  smoke/test_copilot_pstack_*.py is missing
  smoke/test_copilot_skills_*.py is missing
  smoke/test_copilot_agent_file.py is missing
  fix: copy harnesses/_template/smoke/test_ID_skills_load.py to harnesses/<id>/smoke/ and replace ID
SKIP copilot H10 smoke tests pass (needs the CLI and credentials; run the smoke task by hand)
FAIL copilot H11 README install row and CI smoke entry
  /ci: set smoke true and list the id in the CI matrix, or set smoke false and give a reason
  fix: add an install block to README.md and set /ci in harness.json
PASS devin H0 no placeholder left
FAIL devin H1 harness.json fields
  /ci: required field is missing
  fix: edit harness.json; see harnesses/codex/
PASS devin H2 GUIDE.md sections
PASS devin H3 sources have a location and a date
SKIP devin H4 generated tool tables list the harness (no tool-table generator yet, phase 4)
PASS devin H5 manifest events map to /hooks/events
FAIL devin H6 one fixture per mapped event
  fixtures/permission-request.json: no fixture for 'permission-request'
  fixtures/post-compact.json: no fixture for 'post-compact'
  fixtures/post-compaction.json: no fixture for 'post-compaction'
  fixtures/post-tool-use.json: no fixture for 'post-tool-use'
  fixtures/pre-compact.json: no fixture for 'pre-compact'
  fixtures/pre-tool-use.json: no fixture for 'pre-tool-use'
  fixtures/session-end.json: no fixture for 'session-end'
  fixtures/session-start.json: no fixture for 'session-start'
  fixtures/stop.json: no fixture for 'stop'
  fixtures/user-prompt-submit.json: no fixture for 'user-prompt-submit'
  fix: capture one payload per mapped event (see fixtures/README.md)
SKIP devin H7 generated manifests are current (no manifest generator --check yet, phase 2)
SKIP devin H8 contract tests pass (no hook-contract-tests.py yet, phase 1)
FAIL devin H9 smoke tests exist
  smoke/test_devin_skills_load.py is missing
  smoke/test_devin_ox_vibesec_*.py is missing
  smoke/test_devin_shunt_*.py is missing
  smoke/test_devin_steer_*.py is missing
  fix: copy harnesses/_template/smoke/test_ID_skills_load.py to harnesses/<id>/smoke/ and replace ID
SKIP devin H10 smoke tests pass (needs the CLI and credentials; run the smoke task by hand)
FAIL devin H11 README install row and CI smoke entry
  /ci: set smoke true and list the id in the CI matrix, or set smoke false and give a reason
  fix: add an install block to README.md and set /ci in harness.json
PASS pi H0 no placeholder left
FAIL pi H1 harness.json fields
  /ci: required field is missing
  fix: edit harness.json; see harnesses/codex/
PASS pi H2 GUIDE.md sections
PASS pi H3 sources have a location and a date
SKIP pi H4 generated tool tables list the harness (no tool-table generator yet, phase 4)
FAIL pi H9 smoke tests exist
  smoke/test_pi_skills_load.py is missing
  fix: copy harnesses/_template/smoke/test_ID_skills_load.py to harnesses/<id>/smoke/ and replace ID
SKIP pi H10 smoke tests pass (needs the CLI and credentials; run the smoke task by hand)
FAIL pi H11 README install row and CI smoke entry
  /ci: set smoke true and list the id in the CI matrix, or set smoke false and give a reason
  fix: add an install block to README.md and set /ci in harness.json
PASS skills-sh H0 no placeholder left
FAIL skills-sh H1 harness.json fields
  /ci: required field is missing
  fix: edit harness.json; see harnesses/codex/
PASS skills-sh H2 GUIDE.md sections
PASS skills-sh H3 sources have a location and a date
SKIP skills-sh H4 generated tool tables list the harness (no tool-table generator yet, phase 4)
FAIL skills-sh H9 smoke tests exist
  smoke/test_skills_sh_skills_load.py is missing
  fix: copy harnesses/_template/smoke/test_ID_skills_load.py to harnesses/<id>/smoke/ and replace ID
SKIP skills-sh H10 smoke tests pass (needs the CLI and credentials; run the smoke task by hand)
FAIL skills-sh H11 README install row and CI smoke entry
  /ci: set smoke true and list the id in the CI matrix, or set smoke false and give a reason
  fix: add an install block to README.md and set /ci in harness.json
0 of 6 harnesses pass. Failed: claude, codex, copilot, devin, pi, skills-sh.
```
