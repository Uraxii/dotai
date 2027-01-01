import { fileURLToPath } from 'node:url';
import { guidedFiles, loadRules } from '../guidance-files.mjs';
import { checkFiles } from '../checkers.mjs';
import { correctNow, forgetAfterCompaction, giveOnce } from '../give-guidance.mjs';

export const profiles = ['standard', 'strict'];

const HEADER = 'Python rules of this project.';
const DIRECTORY = fileURLToPath(new URL('../guidance/example-file-rules', import.meta.url));
const STATE = 'example-file-rules';

export function run(event) {
  if (event.type === 'session-start') return forgetAfterCompaction(event, STATE);
  const files = guidedFiles(event, loadRules(DIRECTORY));
  const { hits, failures } = checkFiles(files, event.type === 'post-tool' ? event.tool.fileChanges : []);
  const correction = correctNow(HEADER, hits, () => giveOnce(event, STATE, '', failures));
  const warnRules = files.flatMap((file) => file.rules).filter(({ severity }) => severity === 'warn');
  return correction ?? giveOnce(event, STATE, HEADER, [...failures, ...warnRules]);
}
