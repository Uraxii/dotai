import { fileURLToPath } from 'node:url';
import { guidedFiles, loadRules } from '../guidance-files.mjs';
import { stopOnce } from '../give-guidance.mjs';

export const profiles = ['standard', 'strict'];

const DIRECTORY = fileURLToPath(new URL('../guidance/example-stop-edit', import.meta.url));
const STATE = 'example-stop-edit';

export function run(event) {
  const files = guidedFiles(event, loadRules(DIRECTORY)).filter(({ rules }) => rules.length);
  return stopOnce(event, STATE, files.flatMap(({ rules }) => rules), files.map(({ path }) => path));
}
