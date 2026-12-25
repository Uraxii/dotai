// The tools that find a broken rule in a file text, and how the hook starts them.
import { spawnSync } from 'node:child_process';
import { accessSync, constants, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, delimiter, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { isInside } from './project-files.mjs';

const RUN_LIMIT_MS = 1500;
const CONFIG_TRACE_LIMIT_MS = 4000;
const MAX_OUTPUT_BYTES = 64 * 1024 * 1024;
const ESLINT_ERROR = 2;

const PROGRAMS = {
  python: { names: ['python3', 'python'], version: /^Python 3/ },
  ruff: { names: ['ruff'], version: /^ruff \d/ },
  eslint: { names: ['eslint'], version: /^v\d/ },
};
const PROGRAM_DIRECTORIES = ['node_modules/.bin', '.venv/bin', '.venv/Scripts'];
const EXECUTABLE_SUFFIXES = process.platform === 'win32' ? ['.exe'] : [''];

const localFile = (name) => fileURLToPath(new URL(name, import.meta.url));

/** The directory of the file, then each parent, up to the root. */
function directoriesWithin(path, root) {
  const directories = [dirname(path)];
  while (directories.at(-1) !== root) directories.push(dirname(directories.at(-1)));
  return directories;
}

function isExecutable(path) {
  try {
    accessSync(path, constants.X_OK);
    return statSync(path).isFile();
  } catch {
    return false;
  }
}

/** The copy in the project that is nearest to the file, then the one on PATH. */
function locate(name, { path, root }) {
  return [
    ...directoriesWithin(path, root).flatMap((parent) => PROGRAM_DIRECTORIES.map((child) => join(parent, child))),
    ...(process.env.PATH ?? '').split(delimiter).filter(Boolean),
  ].flatMap((directory) => EXECUTABLE_SUFFIXES.map((suffix) => join(directory, `${name}${suffix}`))).find(isExecutable);
}

/** Gives stdout and the exit status, or null when the program did not end in time. */
function runProgram(executable, args, { input = '', cwd, env, timeout = RUN_LIMIT_MS } = {}) {
  const { error, status, stdout } = spawnSync(executable, args, {
    input, cwd, env, timeout, encoding: 'utf8', killSignal: 'SIGKILL', maxBuffer: MAX_OUTPUT_BYTES,
  });
  return error?.code === 'ETIMEDOUT' ? null : { status, stdout: stdout ?? '' };
}

const failed = (problem) => ({ findings: null, problem });
const TIMED_OUT = `timed out after ${RUN_LIMIT_MS / 1000} s`;
const NOT_UNDERSTOOD = failed('output was not understood');

/** Gives the path of a program that works, or the problem. `known` keeps the paths that worked before. */
function findProgram(program, target, known) {
  const { names, version } = PROGRAMS[program];
  let problem = `${program} is not installed`;
  for (const name of names) {
    const path = locate(name, target);
    if (!path) continue;
    if (known.includes(path)) return { path };
    const answer = runProgram(path, ['--version'], { cwd: target.root });
    if (answer && version.test(answer.stdout)) {
      known.push(path);
      return { path };
    }
    problem = `${program} ${answer ? 'is not the expected program' : TIMED_OUT}`;
  }
  return { problem };
}

function runCodeQuality({ path, content, codes, programs }) {
  const answer = runProgram(programs.python, ['-I', localFile('python/code_quality.py'), '--stdin', basename(path)], { input: content });
  if (!answer) return failed(TIMED_OUT);
  if (answer.status === 2) return failed(`could not parse ${basename(path)}`);
  if (![0, 1].includes(answer.status)) return NOT_UNDERSTOOD;
  const findings = [...answer.stdout.matchAll(/:(\d+): (CQ\d+) /g)]
    .map(([, line, code]) => ({ code, line: Number(line) }))
    .filter(({ code }) => codes.includes(code));
  return { findings, problem: '' };
}

function runRuffScript(command, python, request) {
  const answer = runProgram(python, ['-I', localFile('python/ruff_runner.py'), command], { input: JSON.stringify(request) });
  if (!answer) return failed(TIMED_OUT);
  return answer.status === 0 ? JSON.parse(answer.stdout) : NOT_UNDERSTOOD;
}

function runRuff({ path, root, content, codes, programs }) {
  return runRuffScript('check', programs.python, { ruff: programs.ruff, path, root, codes, content });
}

const FLAT_CONFIG = /^eslint\.config\.([cm]?[jt]s)$/;
// ESLint uses the first of these names that it finds in a directory.
const FLAT_CONFIG_ORDER = ['js', 'mjs', 'cjs', 'ts', 'mts', 'cts'];
const LEGACY_CONFIG = /^\.eslintrc(\.(js|cjs|json|ya?ml))?$/;

const readText = (path) => (existsSync(path) ? readFileSync(path, 'utf8') : '');
const hasPackageConfig = (text) => text.includes('"eslintConfig"');
const allowsFlatConfig = () => process.env.ESLINT_USE_FLAT_CONFIG !== 'false';

/**
 * The directory and the config mode that ESLint runs in, or null when the project has no config.
 * ESLint loads a flat config from its working directory. A legacy config cascades, so ESLint runs in the root.
 */
function eslintMode({ path, root }) {
  let hasLegacyConfig = false;
  for (const directory of directoriesWithin(path, root)) {
    const names = existsSync(directory) ? readdirSync(directory) : [];
    if (allowsFlatConfig() && names.some((name) => FLAT_CONFIG.test(name))) return { directory, isFlat: true };
    hasLegacyConfig ||= names.some((name) => LEGACY_CONFIG.test(name)
      || (name === 'package.json' && hasPackageConfig(readText(join(directory, name)))));
  }
  return hasLegacyConfig ? { directory: root, isFlat: false } : null;
}

const eslintEnvironment = ({ isFlat }) => (isFlat ? process.env : { ...process.env, ESLINT_USE_FLAT_CONFIG: 'false' });

function runEslint({ path, root, content, codes, programs }) {
  const mode = eslintMode({ path, root });
  if (!mode) return failed('has no project config');
  const answer = runProgram(programs.eslint, ['--stdin', '--stdin-filename', path, '-f', 'json'], {
    input: content, cwd: mode.directory, env: eslintEnvironment(mode),
  });
  if (!answer) return failed(TIMED_OUT);
  try {
    const [{ messages }] = JSON.parse(answer.stdout);
    if (messages.some(({ fatal }) => fatal)) return failed(`could not parse ${basename(path)}`);
    const findings = messages.filter(({ ruleId }) => codes.includes(ruleId))
      .map(({ ruleId, line, severity }) => ({ code: ruleId, line, isWarning: severity !== ESLINT_ERROR }));
    return { findings, problem: '' };
  } catch {
    return NOT_UNDERSTOOD;
  }
}

/**
 * The project files that ESLint reads or looks for to build its config, or null when they cannot be found.
 * eslint-loaded.cjs lists them while ESLint loads the config.
 */
function filesOfEslintConfig({ path, root, programs, deadline }, mode) {
  const timeout = Math.min(CONFIG_TRACE_LIMIT_MS, deadline - Date.now());
  if (timeout <= 0) return null;
  const workDirectory = mkdtempSync(join(tmpdir(), 'nikki-stack-eslint-'));
  const list = join(workDirectory, 'loaded');
  const recorder = JSON.stringify(localFile('eslint-loaded.cjs').replaceAll('\\', '/'));
  try {
    const answer = runProgram(programs.eslint, ['--print-config', mode.isFlat ? join(mode.directory, '_.js') : path], {
      cwd: mode.directory,
      timeout,
      env: {
        ...eslintEnvironment(mode),
        NODE_OPTIONS: `${process.env.NODE_OPTIONS ?? ''} --require ${recorder}`.trim(),
        NIKKI_STACK_ESLINT_LOADED: list,
      },
    });
    // A load that failed can stop before the config reads its files.
    if (answer?.status !== 0 || !existsSync(list)) return null;
    return configFilesInList(readFileSync(list, 'utf8'), { path, root }, mode);
  } finally {
    rmSync(workDirectory, { recursive: true, force: true });
  }
}

// In the list, `?` marks a file that ESLint only looked for, and `!` a file that Node loaded as a module.
function configFilesInList(list, { path, root }, { isFlat }) {
  const entries = list.split('\n').filter(Boolean).map((line) => {
    const [, mark, file] = /^([?!]?)(.*)$/.exec(line);
    return { mark, file };
  });
  const files = new Set(entries.filter(({ mark, file }) => (
    isInside(file, root)
    && !(mark === '?' && FLAT_CONFIG.test(basename(file)))
    // Legacy ESLint also reads the file that it checks.
    && (isFlat || file !== path || mark === '!')
  )).map(({ file }) => file));
  for (const file of [...files]) {
    const manifest = directoriesWithin(file, root).map((directory) => join(directory, 'package.json')).find(existsSync);
    if (manifest) files.add(manifest);
  }
  return files;
}

/** Tells if ESLint does not use this flat config, because a name that it prefers is in the same directory. */
function isOutranked(setting) {
  const rank = FLAT_CONFIG_ORDER.indexOf(FLAT_CONFIG.exec(basename(setting))[1]);
  return FLAT_CONFIG_ORDER.slice(0, rank).some((suffix) => existsSync(join(dirname(setting), `eslint.config.${suffix}`)));
}

const DATA_FILE = /\.(jsonc?|json5|ya?ml)$/;
const SCRIPT_FILE = /\.([cm]?[jt]s|[jt]sx)$/;
const MODULE_MAP_KEYS = /"(exports|imports|main)"/;

/** Tells if this change can change the ESLint result of the code file. `loadedFiles` starts the trace. */
function changesEslintResult({ path: setting, text }, { path: code, root }, mode, loadedFiles) {
  const name = basename(setting);
  const isFlatName = allowsFlatConfig() && FLAT_CONFIG.test(name);
  const isLegacyName = LEGACY_CONFIG.test(name)
    || (name === 'package.json' && (hasPackageConfig(text ?? '') || hasPackageConfig(readText(setting))));
  const isAbove = directoriesWithin(code, root).includes(dirname(setting));
  if (!mode) return (isFlatName || isLegacyName) && isAbove;

  const isShadowed = isFlatName && isOutranked(setting);
  if (mode.isFlat) {
    if (isFlatName && isAbove && isInside(setting, mode.directory) && !isShadowed) return true;
  } else if (((isLegacyName || isFlatName) && isAbove) || setting === join(root, '.eslintignore')) {
    return true;
  }

  const isCodeFile = setting === code;
  // A config can read a data file in ways that no trace sees.
  if (!isCodeFile && name !== 'package.json' && (DATA_FILE.test(name) || /^\..*ignore$/.test(name))) return true;

  const files = loadedFiles();
  if (!files) return !isCodeFile && !isShadowed && (DATA_FILE.test(name) || SCRIPT_FILE.test(name));
  if (files.has(setting)) return true;
  if (isShadowed || isCodeFile) return false;
  if (name === 'package.json') {
    // A new manifest, or one that maps the modules of its package, can change what the config loads.
    return [...files].some((file) => isInside(file, dirname(setting)))
      && (!existsSync(setting) || MODULE_MAP_KEYS.test(`${text ?? ''}${readText(setting)}`));
  }
  return directoriesWithin(setting, root).some((directory) => files.has(join(directory, '*')));
}

function eslintSettingsIn(changes, target) {
  const mode = eslintMode(target);
  let files;
  const loadedFiles = () => {
    if (files === undefined) files = filesOfEslintConfig(target, mode);
    return files;
  };
  return changes.filter((change) => changesEslintResult(change, target, mode, loadedFiles)).map(({ path }) => path);
}

function ruffSettingsIn(changes, { path, root, programs }) {
  const answer = runRuffScript('settings', programs.python, { path, root, changes });
  return Array.isArray(answer) ? answer : [];
}

/**
 * `programs` is what a tool needs. `run` finds the broken rules in a file text.
 * `settingsIn` gives the paths of the changes that can change the result of the tool.
 * A tool with no `run` is a name that rule files use. The hook does not start it.
 */
export const TOOLS = [
  { name: 'code_quality', languages: ['python'], programs: ['python'], run: runCodeQuality, settingsIn: () => [] },
  { name: 'ruff', languages: ['python'], programs: ['python', 'ruff'], run: runRuff, settingsIn: ruffSettingsIn },
  { name: 'eslint', languages: ['typescript', 'javascript'], programs: ['eslint'], run: runEslint, settingsIn: eslintSettingsIn },
  ...['mypy', 'pylint', 'complexipy', 'lizard', 'opengrep', 'semgrep', 'gdlint', 'godot', 'roslyn', 'stylecop', 'tsc']
    .map((name) => ({ name, languages: [] })),
];

function programsOf(tool, target, known) {
  const programs = {};
  for (const program of tool.programs) {
    const { path, problem } = findProgram(program, target, known);
    if (problem) return { problem };
    programs[program] = path;
  }
  return { programs };
}

/** Runs each tool that has a detector for this file, and gives `[{ tool, programs, findings, problem }]`. */
export function runTools(target, language, detectors, { deadline, knownPrograms }) {
  return TOOLS.filter((tool) => tool.run && tool.languages.includes(language)).flatMap((tool) => {
    const codes = detectors.filter((detector) => detector.tool === tool.name).map(({ code }) => code);
    if (!codes.length) return [];
    if (Date.now() >= deadline) return [{ tool, ...failed('the time limit of the hook was reached') }];
    const { programs, problem: missing } = programsOf(tool, target, knownPrograms);
    if (missing) return [{ tool, ...failed(missing) }];
    const { findings, problem } = tool.run({ ...target, codes, programs });
    return [{ tool, programs, findings, problem: problem && `${tool.name} ${problem}` }];
  });
}
