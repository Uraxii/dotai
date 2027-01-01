import { spawnSync } from 'node:child_process';
import { existsSync, statSync } from 'node:fs';
import { delimiter, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { bodyCommentLines } from './gdscript-comments.mjs';
import { readText } from './rule-files.mjs';
import { userProgramOptions } from './user-programs.mjs';

const MAX_CHECKED_BYTES = 1024 * 1024;
const MAX_OUTPUT_BYTES = 32 * MAX_CHECKED_BYTES;
const PYTHON = process.platform === 'win32' ? 'python' : 'python3';
const LOCAL_PROGRAM_DIRECTORIES = ['node_modules/.bin', '.venv/bin', '.venv/Scripts'];
const ESLINT_CONFIG_NAMES = [
  ...['js', 'mjs', 'cjs', 'ts', 'mts', 'cts'].map((extension) => `eslint.config.${extension}`),
  ...['', '.js', '.cjs', '.yaml', '.yml', '.json'].map((extension) => `.eslintrc${extension}`),
];
const EXCLUDED_PATH = /(^|\/)(\.git|node_modules|\.venv|venv|site-packages|__pycache__)\/|^(dist|build|vendor)\/|\.min\.js$/;

function projectEnvironment({ root, relativePath }) {
  const parents = relativePath.split('/').slice(0, -1);
  const directories = [...parents.keys(), parents.length].reverse().map((depth) => join(root, ...parents.slice(0, depth)));
  const local = directories.flatMap((directory) => LOCAL_PROGRAM_DIRECTORIES.map((name) => join(directory, name)));
  return { ...process.env, PATH: [...local, process.env.PATH].join(delimiter) };
}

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

function runPython(script, codes, file, deadline) {
  const scriptPath = fileURLToPath(new URL(`python/${script}`, import.meta.url));
  const { status, stdout } = runProgram(PYTHON, ['-I', scriptPath, file.path, ...codes], file, deadline);
  if (status !== 0) return null;
  return [...stdout.matchAll(/^.*?:(\d+): (\S+)/gm)].map(([, line, code]) => ({ line, code }));
}

function runEslint(codes, file, deadline) {
  const { status, stdout } = runProgram('eslint', ['--format', 'json', file.path], file, deadline);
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
const STARTS_NO_PROGRAM = new Set(['gdscript_comments']);

function sizeOf(path) {
  try {
    return statSync(path).size;
  } catch {
    return null;
  }
}

function rulesByCode(linter, file) {
  const prefix = `${linter}:`;
  return new Map(file.rules.flatMap((rule) => rule.detectors
    .filter((detector) => detector.startsWith(prefix))
    .map((detector) => [detector.slice(prefix.length), rule])));
}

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
