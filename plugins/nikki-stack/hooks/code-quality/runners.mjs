// Runs the detectors that find a broken rule in a written file.
import { spawnSync } from 'node:child_process';
import { existsSync, statSync } from 'node:fs';
import { delimiter, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { bodyCommentLines } from './gdscript-comments.mjs';
import { readText } from './rule-files.mjs';
import { userProgramOptions } from './user-programs.mjs';

const MAX_CHECKED_BYTES = 1024 * 1024;
// The JSON of ESLint has the source of the file and each hit, so it is much longer than the file.
const MAX_OUTPUT_BYTES = 32 * MAX_CHECKED_BYTES;
const PYTHON = process.platform === 'win32' ? 'python' : 'python3';
const LOCAL_PROGRAM_DIRECTORIES = ['node_modules/.bin', '.venv/bin', '.venv/Scripts'];
const ESLINT_CONFIG_NAMES = [
  ...['js', 'mjs', 'cjs', 'ts', 'mts', 'cts'].map((extension) => `eslint.config.${extension}`),
  ...['', '.js', '.cjs', '.yaml', '.yml', '.json'].map((extension) => `.eslintrc${extension}`),
];
// Files that are not of the project's own code. A dependency can ship its own linter program there.
const EXCLUDED_PATH = /(^|\/)(\.git|node_modules|\.venv|venv|site-packages|__pycache__)\/|^(dist|build|vendor)\/|\.min\.js$/;

/** The environment that finds the programs of the project, nearest to the file first, before the ones on PATH. */
function projectEnvironment({ root, relativePath }) {
  const parents = relativePath.split('/').slice(0, -1);
  const directories = [...parents.keys(), parents.length].reverse().map((depth) => join(root, ...parents.slice(0, depth)));
  const local = directories.flatMap((directory) => LOCAL_PROGRAM_DIRECTORIES.map((name) => join(directory, name)));
  return { ...process.env, PATH: [...local, process.env.PATH].join(delimiter) };
}

/** Only after an edit with a file tool can a program of the project start. */
function runProgram(program, args, file, deadline) {
  const programOptions = file.byFileTool
    ? { cwd: dirname(file.path), env: projectEnvironment(file) }
    : userProgramOptions(file.root);
  return spawnSync(program, args, {
    ...programOptions,
    encoding: 'utf8',
    maxBuffer: MAX_OUTPUT_BYTES,
    killSignal: 'SIGKILL',
    timeout: Math.max(deadline - Date.now(), 1),
  });
}

/** Runs a script that prints one `PATH:LINE: CODE` line for each finding. Gives null when it did not run. */
function runPython(script, codes, file, deadline) {
  const scriptPath = fileURLToPath(new URL(`python/${script}`, import.meta.url));
  const { status, stdout } = runProgram(PYTHON, ['-I', scriptPath, file.path, ...codes], file, deadline);
  if (status !== 0) return null;
  return [...stdout.matchAll(/^.*?:(\d+): (\S+)/gm)].map(([, line, code]) => ({ line, code }));
}

/** A hit has each level that the project gives its rule. Gives null when ESLint did not check the file. */
function runEslint(codes, file, deadline) {
  const { status, stdout } = runProgram('eslint', ['--format', 'json', file.path], file, deadline);
  // 1 says that ESLint found errors.
  if (status !== 0 && status !== 1) return null;
  try {
    const messages = JSON.parse(stdout).flatMap((result) => result.messages);
    if (messages.some(({ fatal }) => fatal)) return null;
    return messages.map(({ line, ruleId }) => ({ line, code: ruleId }));
  } catch {
    return null;
  }
}

function namesEslint(packageFile) {
  try {
    const { dependencies, devDependencies, eslintConfig } = JSON.parse(readText(packageFile));
    return Boolean(dependencies?.eslint ?? devDependencies?.eslint ?? eslintConfig);
  } catch {
    return false;
  }
}

/** An ESLint config, or `eslint` in a package.json, from the file up to the top of its repository. */
function usesEslint({ path }) {
  for (let directory = dirname(path); ; directory = dirname(directory)) {
    if (ESLINT_CONFIG_NAMES.some((name) => existsSync(join(directory, name)))) return true;
    if (namesEslint(join(directory, 'package.json'))) return true;
    if (existsSync(join(directory, '.git')) || directory === dirname(directory)) return false;
  }
}

const RUNNERS = {
  code_quality: (...args) => runPython('code_quality.py', ...args),
  ruff: (...args) => runPython('ruff_runner.py', ...args),
  eslint: runEslint,
  gdscript_comments: (codes, file) => bodyCommentLines(readText(file.path)).map((line) => ({ line, code: 'body-comment' })),
};
export const LINTERS_BY_LANGUAGE = {
  python: ['code_quality', 'ruff'],
  javascript: ['eslint'],
  typescript: ['eslint'],
  gdscript: ['gdscript_comments'],
};
// A linter starts a program, which can be one of the project. So it checks only a file in the root that
// is not in an excluded folder.
const STARTS_NO_PROGRAM = new Set(['gdscript_comments']);

/** The size of the file in bytes, or null when there is no file to check. */
function sizeOf(path) {
  try {
    return statSync(path).size;
  } catch {
    return null;
  }
}

/** The rules of the file that the linter can check, by their code in that linter. */
function rulesByCode(linter, file) {
  const prefix = `${linter}:`;
  return new Map(file.rules.flatMap((rule) => rule.detectors
    .filter((detector) => detector.startsWith(prefix))
    .map((detector) => [detector.slice(prefix.length), rule])));
}

/** Whether the linter has a rule to check in this file, and can start for it. */
function isDue(linter, file) {
  if (!STARTS_NO_PROGRAM.has(linter) && (!file.inRoot || EXCLUDED_PATH.test(file.relativePath))) return false;
  return rulesByCode(linter, file).size > 0 && (linter !== 'eslint' || usesEslint(file));
}

/**
 * Gives `hits`, as `{ rule, line, tool }`, and `missed`, as `{ tool, file, tooLarge, configIsCode }` for each
 * check that did not run.
 */
export function findBrokenRules(file, deadline) {
  const result = { hits: [], missed: [] };
  const size = sizeOf(file.path);
  if (size === null) return result;
  const tooLarge = size > MAX_CHECKED_BYTES;
  for (const linter of (LINTERS_BY_LANGUAGE[file.language] ?? []).filter((name) => isDue(name, file))) {
    const ruleByCode = rulesByCode(linter, file);
    // The config of ESLint is code of the project.
    const configIsCode = linter === 'eslint' && !file.byFileTool;
    const findings = configIsCode || tooLarge || Date.now() >= deadline
      ? null
      : RUNNERS[linter]([...ruleByCode.keys()], file, deadline);
    if (!findings) result.missed.push({ tool: linter, file, tooLarge, configIsCode });
    for (const { code, line } of findings ?? []) {
      if (ruleByCode.has(code)) result.hits.push({ rule: ruleByCode.get(code), line, tool: linter });
    }
  }
  return result;
}
