---
name: add-harness
description: Add a new agent harness to dotai (a CLI or app that loads dotai skills or hooks) and finish when the harness checker exits 0. Use for "add support for a harness", "support harness X", "new harness", or "port dotai to X".
---

# Add a harness

A harness is one agent CLI or app that loads dotai plugins. Each harness has one folder, `harnesses/<id>/`. The folder holds the profile (`harness.json`, data that tools read), the guide (`GUIDE.md`, prose for people and agents), fixtures, and smoke tests.

The checker is the definition of done. Run it early and often:

```sh
python3 scripts/check-harness.py <id>
```

Each `FAIL` line names the item and has a `fix:` line under it. `SKIP` lines are checks that do not exist yet. They do not block exit 0.

## Words used here

| Word | Meaning |
|---|---|
| `<id>` | Folder name under `harnesses/`. Lowercase letters, digits and hyphens. Example: `skills-sh`. |
| tier | What the harness can load. `skills`: `SKILL.md` folders only. `hooks`: skills and plugin hooks. `agents`: hooks and agent files. `extension`: its own extension API. |
| source | Where a fact comes from: a doc URL, a file path in a package, or a live run you did. Every fact in `harness.json` needs one. |
| marker | The text `TODO(add-harness)`. The template has markers. The checker fails while one marker is left. |

## Steps

Do the steps in order. Each step ends at its check.

1. **Pick the id and the tier.** Read the harness docs. Choose the lowest tier that is true. If the harness cannot do something that its tier needs, ask the user if a lower tier is acceptable.
   Check: you can write the tier and one source for it.

2. **Copy the template.**

   ```sh
   cp -r harnesses/_template harnesses/<id>
   mv harnesses/<id>/smoke/test_ID_skills_load.py harnesses/<id>/smoke/test_<id_with_underscores>_skills_load.py
   ```

   Check: `python3 scripts/check-harness.py <id>` prints `FAIL <id> H0` with a list of markers. This is the work list.

3. **Fill `harness.json`.** Replace each marker with a fact from a source. Rules:
   - Use only keys that `VOCABULARY` lists in the profile checker (repository root, file `check-harness-profiles.py` in the scripts folder). For the shape of a full profile, read `harnesses/codex/harness.json` (tier `hooks`) or `harnesses/skills-sh/harness.json` (tier `skills`).
   - Add each source to `/sources/refs` with `url`, `path` or `run`, and `checked` or `date` as `YYYY-MM-DD`.
   - Point every fact at its source in `/sources/fields` (key: JSON pointer, value: list of ref ids).
   - If you cannot confirm a fact, set it to `null` or your best value and add its pointer to `/sources/unverified`. Do not write the string `"unverified"` as a value.
   - Set `/ci`. Use `{"smoke": true}` only if you also add the id to the `harness:` matrix in `.github/workflows/ci.yml`. Otherwise use `{"smoke": false, "reason": "<why CI cannot run it>"}`.

   Check: `python3 ./scripts/check-harness-profiles.py` prints `... harness profiles pass.`, and `H1` and `H3` show `PASS`.

4. **Write `GUIDE.md`.** Keep the nine `##` sections in their order. Replace each marker with facts. Tag each fact with a source id from the Sources table, as `[D1]`. For tier `skills`, the Hooks section says "Not supported." with a source.
   Check: `H2` shows `PASS` and `GUIDE.md` has no marker.

5. **Capture fixtures (tier `hooks` and up only).** For each key in `/hooks/events`, put one real stdin payload in `fixtures/<event>.json`. Capture it from a live run. Ask the user for credentials if the run needs them. Write the run in `fixtures/README.md`. For tier `skills`, follow the first line of `fixtures/README.md`.
   Check: `H5` and `H6` show `PASS` (tier `hooks` and up), and `fixtures/README.md` has no marker.

6. **Finish the smoke test.** In `smoke/test_<id_with_underscores>_skills_load.py`, delete the marker line. The test reads `harness.json`, so it needs no other edit. If the CLI is installed, run it:

   ```sh
   python3 -m unittest discover -s harnesses/<id>/smoke -v
   ```

   Check: `H9` shows `PASS`, and the test passes or skips with "is not on PATH".

7. **Add the install command to `README.md`.** In the Install section, add a short block with the harness name and the exact `/install` command string from `harness.json`.
   Check: `H11` shows `PASS`.

8. **Run the checker until it exits 0.**

   ```sh
   python3 scripts/check-harness.py <id>; echo "exit=$?"
   ```

   Fix each `FAIL` by its `fix:` line, then run it again.
   Check: the last line is `1 of 1 harnesses pass.` and `exit=0`.

## When something blocks you

| Problem | Action |
|---|---|
| A hook blocks an edit to a Markdown file (`GUIDE.md`, `README.md`) | Stop and ask the user to allow the edit. Do not go around the hook. |
| The harness needs an account or a key for a live run | Ask the user. Keep credentials outside the repository. |
| A fact has no source | Use `null` or your best value and list the pointer in `/sources/unverified`. Say so in `GUIDE.md`, section Quirks. |
| A `FAIL` line is wrong for this harness | Stop and tell the user. The checker uses only `harness.json` fields, so a wrong `FAIL` is a checker bug or a missing profile field. |

## Done

`python3 scripts/check-harness.py <id>` exits 0. Report to the user: the tier, each pointer in `/sources/unverified`, and each `SKIP` line.
