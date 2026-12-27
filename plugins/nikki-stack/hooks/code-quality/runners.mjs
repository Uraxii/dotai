// Runs the linters that find a broken `block` rule in a written file.
import { spawnSync } from 'node:child_process';
import { delimiter, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ESLINT_ERROR = 2;
const PYTHON = process.platform === 'win32' ? 'python' : 'python3';
const LOCAL_PROGRAM_DIRECTORIES = ['node_modules/.bin', '.venv/bin', '.venv/Scripts'];

/** The environment that finds the programs of the project, nearest to the file first, before the ones on PATH. */
function projectEnvironment({ root, relativePath }) {
  const parents = relativePath.split('/').slice(0, -1);
  const directories = [...parents.keys(), parents.length].reverse().map((depth) => join(root, ...parents.slice(0, depth)));
  const local = directories.flatMap((directory) => LOCAL_PROGRAM_DIRECTORIES.map((name) => join(directory, name)));
  return { ...process.env, PATH: [...local, process.env.PATH].join(delimiter) };
}

function runProgram(program, args, file, deadline) {
  const { stdout } = spawnSync(program, args, {
    cwd: dirname(file.path),
    env: projectEnvironment(file),
    encoding: 'utf8',
    killSignal: 'SIGKILL',
    timeout: Math.max(deadline - Date.now(), 1),
  });
  return stdout ?? '';
}

/** Runs a script that prints one `PATH:LINE: CODE` line for each finding. */
function runPython(script, codes, file, deadline) {
  const scriptPath = fileURLToPath(new URL(`python/${script}`, import.meta.url));
  const output = runProgram(PYTHON, ['-I', scriptPath, file.path, ...codes], file, deadline);
  return [...output.matchAll(/^.*?:(\d+): (\S+)/gm)].map(([, line, code]) => ({ line, code }));
}

/** ESLint finds the project config from the directory of the file. With no config, its output is empty. */
function runEslint(codes, file, deadline) {
  const output = runProgram('eslint', ['--format', 'json', file.path], file, deadline);
  try {
    return JSON.parse(output).flatMap(({ messages }) => messages)
      .filter(({ severity }) => severity === ESLINT_ERROR)
      .map(({ line, ruleId }) => ({ line, code: ruleId }));
  } catch {
    return [];
  }
}

const RUNNERS = {
  code_quality: (...args) => runPython('code_quality.py', ...args),
  ruff: (...args) => runPython('ruff_runner.py', ...args),
  eslint: runEslint,
};
export const LINTERS_BY_LANGUAGE = {
  python: ['code_quality', 'ruff'],
  javascript: ['eslint'],
  typescript: ['eslint'],
};

/** Gives `{ rule, line }` for each hit. A linter that is missing or that fails gives no hit. */
export function findBrokenRules(file, deadline) {
  const blockRules = file.rules.filter(({ severity }) => severity === 'block');
  return (LINTERS_BY_LANGUAGE[file.language] ?? []).flatMap((linter) => {
    const prefix = `${linter}:`;
    const ruleByCode = new Map(blockRules.flatMap((rule) => rule.detectors
      .filter((detector) => detector.startsWith(prefix))
      .map((detector) => [detector.slice(prefix.length), rule])));
    if (!ruleByCode.size) return [];
    return RUNNERS[linter]([...ruleByCode.keys()], file, deadline)
      .filter(({ code }) => ruleByCode.has(code))
      .map(({ code, line }) => ({ rule: ruleByCode.get(code), line }));
  });
}
