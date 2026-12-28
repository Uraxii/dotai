import { existsSync } from 'node:fs';
import { basename } from 'node:path';

export const profiles = ['standard', 'strict'];

const PROTECTED_NAMES = [
  /^(eslint|prettier|stylelint|commitlint|oxlint)\.config\./i,
  /^\.(eslint|prettier|stylelint|markdownlint)(rc|ignore)(\.|$)/i,
  /^\.markdownlint(-cli2)?\.(jsonc?|ya?ml|[cm]js)$/i,
  /^\.?biome\.jsonc?$/i,
  /^\.?ruff\.toml$/i,
  /^\.shellcheckrc$/i,
];

export function run({ tool }) {
  const protectedFile = (tool.fileChanges ?? []).map(({ path }) => path)
    .find((path) => PROTECTED_NAMES.some((name) => name.test(basename(path))) && existsSync(path));
  if (!protectedFile) return null;
  return { deny: `Blocked: ${basename(protectedFile)} is a lint or format configuration. Correct the source code, and do not make the check weaker. If the configuration must change, ask the user to change it.` };
}
