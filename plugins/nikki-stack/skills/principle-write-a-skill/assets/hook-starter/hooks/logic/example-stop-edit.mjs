// Stops the first edit of a file that needs care. The `paths` of each guidance file select the files.
import { fileURLToPath } from 'node:url';
import { guidedFiles, loadRules } from '../guidance-files.mjs';
import { stopOnce } from '../give-guidance.mjs';

export const profiles = ['standard', 'strict'];

// CHANGE: the guidance folder and the state name, to the name of this hook.
const DIRECTORY = fileURLToPath(new URL('../guidance/example-stop-edit', import.meta.url));
const STATE = 'example-stop-edit';

export function run(event) {
  const files = guidedFiles(event, loadRules(DIRECTORY)).filter(({ rules }) => rules.length);
  return stopOnce(event, STATE, files.flatMap(({ rules }) => rules), files.map(({ path }) => path));
}
