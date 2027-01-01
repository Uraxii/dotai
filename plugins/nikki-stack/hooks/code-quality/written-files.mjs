// Finds the files that a shell command wrote, and the lines of them that are not committed.
import { spawnSync } from 'node:child_process';
import { realpathSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { isInside, userProgramOptions } from './user-programs.mjs';

const MAX_REPOSITORIES = 3;
const MAX_GIT_OUTPUT_BYTES = 16 * 1024 * 1024;
// A file system takes its times from a coarser clock, which can be some milliseconds behind.
const CLOCK_LAG_MS = 20;
// A repository can name programs for Git to start. These turn off the monitor, the hooks, and the pager.
const SAFE_GIT = [
  '--no-pager', '--no-optional-locks', '--literal-pathspecs',
  '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=/dev/null', '-c', 'status.submoduleSummary=false',
];
// A partial clone can start a transport program to fetch a missing object, so no protocol is permitted.
const NO_FETCH = { GIT_ALLOW_PROTOCOL: '', GIT_NO_LAZY_FETCH: '1' };
const FILTER_KEY = /^filter\.(.*)\.[^.]*$/s;
// `-c` ends a name at `=`, and U+FFFD stands for bytes that cannot be given back to Git.
const UNSAFE_IN_NAME = /[=\n\uFFFD]/;
// A hook that the config names does not come from `core.hooksPath`.
const CONFIGURED_HOOK_KEY = /^hook\..+\.command$/s;
const FILTER_OFF = ['clean=', 'smudge=', 'process=', 'required=false'];
const HUNK_HEADER = /^@@ [^+]*\+(\d+)(?:,(\d+))? @@/gm;

/** A change time with no part of a second is from a file system that can keep only whole seconds. */
export function writtenSince(changedMs, startedMs) {
  return changedMs >= (changedMs % 1000 ? startedMs - CLOCK_LAG_MS : startedMs - (startedMs % 1000));
}

/** The output of Git, or null when it fails or the time is over. */
function git(root, directory, args, deadline, options = []) {
  const { status, error, stdout } = spawnSync('git', [...SAFE_GIT, ...options, '-C', directory, ...args], {
    ...userProgramOptions(root, NO_FETCH),
    encoding: 'utf8',
    killSignal: 'SIGKILL',
    timeout: Math.max(deadline - Date.now(), 1),
    maxBuffer: MAX_GIT_OUTPUT_BYTES,
  });
  return status === 0 && !error ? stdout : null;
}

/**
 * The options that turn off each filter that the config of a repository names, or null when one cannot
 * be turned off. A filter name is data of the repository: it goes to Git as one argument, with no shell.
 */
function filterOptions(root, repository, deadline) {
  const output = git(root, repository, ['config', '--list', '--name-only', '-z'], deadline);
  if (output === null) return null;
  const keys = output.split('\0');
  const names = [...new Set(keys.flatMap((key) => FILTER_KEY.exec(key)?.slice(1) ?? []))];
  if (names.some((name) => UNSAFE_IN_NAME.test(name)) || keys.some((key) => CONFIGURED_HOOK_KEY.test(key))) return null;
  return names.flatMap((name) => FILTER_OFF.flatMap((setting) => ['-c', `filter.${name}.${setting}`]));
}

/**
 * The top folder of the repository of a directory, but only for a repository of the project: its Git
 * folder is in the project, as for a worktree, or the project is in it. Others can have any config.
 */
function topOf(directory, root, deadline) {
  const output = git(root, directory, ['rev-parse', '--show-toplevel', '--git-common-dir'], deadline);
  if (output === null) return null;
  const [top, commonDirectory] = output.split('\n');
  try {
    const isOfProject = isInside(root, realpathSync(resolve(directory, commonDirectory))) || isInside(realpathSync(top), root);
    return isOfProject ? realpathSync(top) : null;
  } catch {
    return null;
  }
}

/** A repository of the project as `{ top, run }`, where `run` starts Git with no program of the repository. */
function repositoryOf(directory, root, deadline) {
  const top = topOf(directory, root, deadline);
  const options = top && filterOptions(root, top, deadline);
  return options ? { top, run: (args) => git(root, top, args, deadline, options) } : null;
}

/** The files that Git reports as changed, in the repositories of the directories. */
function changedInRepositories(directories, root, deadline) {
  const repositories = new Map();
  for (const directory of directories) {
    if (repositories.size === MAX_REPOSITORIES || Date.now() >= deadline) break;
    const repository = repositoryOf(directory, root, deadline);
    if (repository) repositories.set(repository.top, repository);
  }
  const status = ['status', '--porcelain', '-z', '-uall', '--no-renames', '--ignore-submodules=all'];
  return [...repositories.values()].flatMap(({ top, run }) => (run(status) ?? '')
    .split('\0').filter(Boolean).map((entry) => join(top, entry.slice('XY '.length))));
}

function isWrittenFile(path, since) {
  try {
    const stats = statSync(path);
    return stats.isFile() && writtenSince(stats.ctimeMs, since);
  } catch {
    return false;
  }
}

/** Of the named paths and the files that Git reports, gives the files that changed at or after `since`. */
export function writtenFiles({ paths, directories, root, since, deadline }) {
  const candidates = new Set([...paths, ...changedInRepositories(directories, root, deadline)]);
  return [...candidates].filter((path) => isWrittenFile(path, since));
}

/**
 * The numbers of the lines of a file that are not committed. Null means all lines: the file is not
 * tracked, or it has no usable repository. When the time is over, no line is known.
 */
export function changedLines(path, root, deadline) {
  const unknown = () => (Date.now() < deadline ? null : new Set());
  const repository = repositoryOf(dirname(path), root, deadline);
  if (!repository?.run(['ls-files', '--', path])) return unknown();
  const diff = repository.run(['diff', '-U0', '--no-color', '--no-ext-diff', '--no-textconv', '--ignore-submodules=all', 'HEAD', '--', path]);
  if (diff === null) return unknown();
  return new Set([...diff.matchAll(HUNK_HEADER)].flatMap(([, start, count = '1']) => (
    Array.from({ length: Number(count) }, (line, index) => Number(start) + index)
  )));
}
