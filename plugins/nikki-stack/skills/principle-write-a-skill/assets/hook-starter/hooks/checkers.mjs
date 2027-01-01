// Runs the checkers that find a broken `block` rule in a written file.
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { delimiter, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { escapeControlCharacters } from './guidance-files.mjs';

const ESLINT_ERROR = 2;
const NOT_INSTALLED_STATUS = 127;
const CHECK_BUDGET_MS = 5000;
const MAX_FILES_NAMED = 10;
const TOO_SLOW = 'it took too long';
const NO_ESLINT_CONFIG = /ESLint couldn't find an? (eslint\.config|configuration)|No ESLint configuration found/;
const UNREAD_PART = 'it did not read all of this file';
// 1008: a shell that ShellCheck does not know. 1071: zsh. 1072 and 1073: the parser stopped.
const SHELLCHECK_UNREAD_CODES = [1008, 1071, 1072, 1073];
const PYTHON = process.platform === 'win32' ? 'python' : 'python3';
const LOCAL_PROGRAM_DIRECTORIES = ['node_modules/.bin', '.venv/bin', '.venv/Scripts'];

/** The environment that finds the programs of the project, nearest to the file first, before the ones on PATH. */
function projectEnvironment({ root, relativePath }) {
  const parents = relativePath.split('/').slice(0, -1);
  const directories = [...parents.keys(), parents.length].reverse().map((depth) => join(root, ...parents.slice(0, depth)));
  const local = directories.flatMap((directory) => LOCAL_PROGRAM_DIRECTORIES.map((name) => join(directory, name)));
  return { ...process.env, PATH: [...local, process.env.PATH].join(delimiter) };
}

/** A failure with `sessionNote`, the end of its ID, gives one note for all files. */
const notChecked = (reason, sessionNote) => Object.assign(new Error(reason), { reason, sessionNote });

function runProgram(program, args, file, deadline, goodStatuses = [0]) {
  if (Date.now() >= deadline) throw notChecked(TOO_SLOW);
  const { stdout, stderr, error, status } = spawnSync(program, args, {
    cwd: dirname(file.path),
    env: projectEnvironment(file),
    encoding: 'utf8',
    killSignal: 'SIGKILL',
    timeout: deadline - Date.now(),
  });
  if (error?.code === 'ENOENT') throw notChecked(`${program} not installed`, '');
  if (status === NOT_INSTALLED_STATUS) throw notChecked('not installed', '');
  if (error?.code === 'ETIMEDOUT') throw notChecked(TOO_SLOW);
  if (error) throw notChecked(error.code);
  if (!goodStatuses.includes(status)) throw Object.assign(notChecked(`exit code ${status}`), { stderr });
  return stdout;
}

const codesOf = (rule, checker) => rule.detectors
  .filter((detector) => detector.startsWith(`${checker}:`))
  .map((detector) => detector.slice(checker.length + 1));

/** A syntax error stops Ruff. Newer syntax than the project targets has the same code, but keeps its hits. */
function runRuff(codes, file, deadline, rules, noteFailure) {
  const script = fileURLToPath(new URL('./ruff_runner.py', import.meta.url));
  // The script prints one `PATH:LINE: CODE` line for each finding.
  const output = runProgram(PYTHON, ['-I', script, file.path, ...codes], file, deadline);
  const found = [...output.matchAll(/^.*?:(\d+): (\S+)/gm)].map(([, line, code]) => ({ line: Number(line), code }));
  if (found.some(({ code }) => code === 'invalid-syntax')) noteFailure(UNREAD_PART);
  return found;
}

/** ESLint finds the project config from the directory of the file. */
function runEslint(codes, file, deadline) {
  let output;
  try {
    output = runProgram('eslint', ['--format', 'json', file.path], file, deadline, [0, 1]);
  } catch (error) {
    if (NO_ESLINT_CONFIG.test(error.stderr)) throw notChecked('no ESLint configuration', '.no-configuration');
    throw error;
  }
  const messages = JSON.parse(output).flatMap((result) => result.messages);
  if (messages.some(({ fatal, message }) => fatal || /^File ignored because (no matching|outside)/.test(message))) {
    throw notChecked('it cannot read this file');
  }
  return messages.filter(({ severity }) => severity === ESLINT_ERROR).map(({ line, ruleId }) => ({ line, code: ruleId }));
}

function runShellcheck(codes, file, deadline) {
  // With no `#!` line, ShellCheck reads a zsh file as Bash.
  if (/\.zsh(-theme)?$/i.test(file.path)) throw notChecked('it cannot read this file');
  const { comments } = JSON.parse(runProgram('shellcheck', ['--format', 'json1', file.path], file, deadline, [0, 1]));
  if (comments.some(({ code }) => SHELLCHECK_UNREAD_CODES.includes(code))) throw notChecked('it cannot read this file');
  return comments.map(({ line, endLine, code }) => ({ line, endLine, code: `SC${code}` }));
}

/** The rule of the code `ID` is in `opengrep/ID.yaml`, next to the guidance file. */
const opengrepRuleFiles = (rule) => codesOf(rule, 'opengrep')
  .map((code) => join(rule.directory, 'opengrep', `${code}.yaml`));

function runOpengrep(codes, file, deadline, rules, noteFailure) {
  const configs = new Set(rules.flatMap(opengrepRuleFiles));
  if (![...configs].every((config) => existsSync(config))) throw notChecked('its rule file is missing');
  const args = ['scan', '--json', '--quiet', ...[...configs].flatMap((config) => ['--config', config]), file.path];
  const { results, errors } = JSON.parse(runProgram('opengrep', args, file, deadline));
  if (errors.some(({ level }) => level === 'error')) throw notChecked('a rule or the scan has an error');
  // A lower level, such as a partial parse, keeps its results.
  if (errors.length) noteFailure(UNREAD_PART);
  // Opengrep puts the directory of the rule file before the rule ID.
  const found = results.map(({ check_id: id, start, end }) => ({ line: start.line, endLine: end.line, code: id.split('.').pop() }));
  // A hit with a different ID leads to no guidance.
  if (found.some(({ code }) => !codes.includes(code))) noteFailure('a rule ID is not the name of its rule file');
  return found;
}

/** Tests the pattern of one guidance file on each line. */
function runTextPattern(codes, file, deadline, [{ pattern }]) {
  let expression;
  try {
    expression = new RegExp(pattern || '(');
  } catch {
    throw notChecked('its pattern is missing or not valid');
  }
  return readFileSync(file.path, 'utf8').split(/\r?\n/)
    .flatMap((text, index) => (expression.test(text) ? [{ line: index + 1, code: codes[0] }] : []));
}

const RUNNERS = {
  ruff: runRuff,
  eslint: runEslint,
  shellcheck: runShellcheck,
  opengrep: runOpengrep,
  text: runTextPattern,
};
export const LINTERS_BY_LANGUAGE = {
  python: ['ruff'],
  javascript: ['eslint'],
  typescript: ['eslint'],
};
export const CHECKERS_FOR_ALL_LANGUAGES = ['shellcheck', 'opengrep', 'text'];

/** Gives each checker run that the `block` rules of one file ask for. */
function checkerRuns(file) {
  const blockRules = file.rules.filter(({ severity }) => severity === 'block');
  return [...(LINTERS_BY_LANGUAGE[file.language] ?? []), ...CHECKERS_FOR_ALL_LANGUAGES].flatMap((checker) => {
    const rules = blockRules.filter((rule) => codesOf(rule, checker).length);
    // A text pattern, and a rule with no rule file, must not share a run.
    const isAlone = (rule) => checker === 'text'
      || (checker === 'opengrep' && !opengrepRuleFiles(rule).every((config) => existsSync(config)));
    const groups = [rules.filter((rule) => !isAlone(rule)), ...rules.filter(isAlone).map((rule) => [rule])];
    return groups.filter((group) => group.length).map((group) => ({ checker, rules: group }));
  });
}

/** True if the agent wrote one of the lines of the hit. An edit does not own the other lines of the file. */
function ownedByChanges(file, fileChanges) {
  const changes = fileChanges.filter(({ path }) => path === file.givenPath);
  if (changes.some(({ action, newText }) => action === 'write' || newText === null)) return () => true;
  const written = new Set(changes.flatMap(({ newText }) => newText.split('\n')).map((line) => line.trim()));
  const lines = readFileSync(file.path, 'utf8').split('\n');
  return ({ line, endLine = line }) => {
    const span = lines.slice(line - 1, endLine).map((text) => text.trim());
    // A blank line inside a longer hit does not show that the agent wrote the hit.
    return (span.length > 1 ? span.filter(Boolean) : span).some((text) => written.has(text));
  };
}

/** A note that names each file of a large patch does not fit in a message, and then it is not sent. */
function fileList(paths) {
  const unique = [...new Set(paths)];
  const others = unique.length - MAX_FILES_NAMED;
  const named = unique.slice(0, MAX_FILES_NAMED).join(', ');
  return others > 0 ? `${named} and ${others} more ${others === 1 ? 'file' : 'files'}` : named;
}

/** The ID of a note for a file has a hash of its text, so a new reason or a new list of rules shows again. */
function failureTexts(failed) {
  const keyOf = ({ checker, sessionNote, path }) => `check-failed.${checker}${sessionNote ?? `.${path}`}`;
  return [...Map.groupBy(failed, keyOf)].map(([key, group]) => {
    const listOf = (values) => [...new Set(values)].join(', ');
    const paths = fileList(group.map(({ path }) => path));
    const reasons = listOf(group.map(({ reason }) => reason));
    const ruleIds = listOf(group.flatMap(({ rules }) => rules.map((rule) => rule.id)));
    const body = `${group[0].checker} did not check ${paths} (${reasons}). Not checked: ${ruleIds}.`;
    const isForSession = group[0].sessionNote !== undefined;
    return { id: isForSession ? key : `${key}.${createHash('sha256').update(body).digest('hex').slice(0, 8)}`, body };
  });
}

/** Gives `{ hits: [{ rule, place }], failures: [{ id, body }] }` for the files that the changes wrote. */
export function checkFiles(files, fileChanges = []) {
  const deadline = Date.now() + CHECK_BUDGET_MS;
  const hits = [];
  const failed = [];
  for (const file of files) {
    if (!file.checked || !fileChanges.some(({ path }) => path === file.givenPath) || !existsSync(file.path)) continue;
    const path = escapeControlCharacters(file.relativePath);
    let isOwned;
    for (const { checker, rules } of checkerRuns(file)) {
      const noteFailure = (reason, sessionNote) => failed.push({ checker, rules, path, reason, sessionNote });
      try {
        const codes = [...new Set(rules.flatMap((rule) => codesOf(rule, checker)))];
        const found = RUNNERS[checker](codes, file, deadline, rules, noteFailure);
        if (!found.length) continue;
        isOwned ??= ownedByChanges(file, fileChanges);
        hits.push(...found.filter(isOwned).flatMap(({ line, code }) => rules
          .filter((rule) => codesOf(rule, checker).includes(code))
          .map((rule) => ({ rule, place: `${path}:${line}` }))));
      } catch (error) {
        const { reason = 'its output cannot be read', sessionNote } = error;
        noteFailure(reason, sessionNote);
      }
    }
  }
  return { hits, failures: failureTexts(failed) };
}
