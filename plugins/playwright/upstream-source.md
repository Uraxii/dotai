# Playwright skills source

Imported from Microsoft's `microsoft/playwright` repository on 2026-11-30.

- Source: https://github.com/microsoft/playwright/tree/f1b88380ff01eeb677a8779caacbdd274aae819b/packages/playwright-core/src/tools/skills
- Revision: `f1b88380ff01eeb677a8779caacbdd274aae819b`
- License: Apache-2.0, retained in [LICENSE.md](LICENSE.md).

Includes all three user-facing skills listed in upstream's `packages/playwright-core/src/tools/utils/installSkills.ts`:

- `playwright-cli`
- `playwright-component-testing`
- `playwright-trace`

The skill bodies, references, and templates are upstream's, unedited.
dotai adds `compatibility`, `license`, and `metadata` (`version`, `author`, `homepage`, `source`) to each `SKILL.md` frontmatter, narrows `playwright-cli`'s `allowed-tools` so `npx playwright test` is not preapproved on untrusted checkouts, and generates the harness manifests and READMEs.
