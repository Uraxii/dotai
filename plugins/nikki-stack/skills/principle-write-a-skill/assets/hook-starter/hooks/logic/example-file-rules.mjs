// Gives the rules of a file type with its first file, also one that a shell command names, and a correction when a
// written file breaks a `block` rule.
import { fileURLToPath } from 'node:url';
import { guidedFiles, loadRules } from '../guidance-files.mjs';
import { checkFiles } from '../checkers.mjs';
import { correctNow, forgetAfterCompaction, giveOnce } from '../give-guidance.mjs';

export const profiles = ['standard', 'strict'];

// CHANGE: the header, and the guidance folder and the state name, to the name of this hook.
const HEADER = 'Python rules of this project.';
const DIRECTORY = fileURLToPath(new URL('../guidance/example-file-rules', import.meta.url));
const STATE = 'example-file-rules';

export function run(event) {
  if (event.type === 'session-start') return forgetAfterCompaction(event, STATE);
  const files = guidedFiles(event, loadRules(DIRECTORY));
  // Only a file tool that did not fail starts a checker. A shell command can bring a program or a config with it.
  const { hits, failures } = checkFiles(files, event.type === 'post-tool' ? event.tool.fileChanges : []);
  const correction = correctNow(HEADER, hits, () => giveOnce(event, STATE, '', failures));
  const warnRules = files.flatMap((file) => file.rules).filter(({ severity }) => severity === 'warn');
  return correction ?? giveOnce(event, STATE, HEADER, [...failures, ...warnRules]);
}
