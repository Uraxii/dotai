// Writes tool calls and guidance to tools.jsonl of the active run, or of the temporary directory when no run is usable.
import { closeSync, constants, fstatSync, lstatSync, mkdirSync, openSync, readSync, writeSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { stateDirectory } from './session-state.mjs';

const LOG_NAME = 'tools.jsonl';
// The form that make-run-directories.mjs accepts, so a name cannot point to a different folder.
const RUN_NAME = /^[a-z0-9]+(-[a-z0-9]+)*$/;
const MAX_NAME_FILE_BYTES = 256;

// Windows has no O_NOFOLLOW or O_NONBLOCK. A FIFO or a link must not block or redirect an open.
const { O_APPEND, O_CREAT, O_NOFOLLOW = 0, O_NONBLOCK = 0, O_RDONLY, O_WRONLY } = constants;

function statOf(path) {
  try {
    return lstatSync(path);
  } catch {
    return null;
  }
}

// A different user can make these first in a shared directory, to collect the log.
const isOwn = (stats) => !process.getuid || stats.uid === process.getuid();

function ownStatOf(path) {
  const stats = statOf(path);
  return stats && isOwn(stats) ? stats : null;
}

function readRunName(path) {
  const file = openSync(path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
  try {
    const bytes = Buffer.alloc(MAX_NAME_FILE_BYTES);
    const length = readSync(file, bytes);
    return length < MAX_NAME_FILE_BYTES ? bytes.toString('utf8', 0, length).trim() : '';
  } finally {
    closeSync(file);
  }
}

function usableRunDirectory(pipelines) {
  const active = join(pipelines, 'active');
  if (![dirname(pipelines), pipelines].every((path) => ownStatOf(path)?.isDirectory()) || !ownStatOf(active)?.isFile()) return null;
  const name = readRunName(active);
  if (!RUN_NAME.test(name)) return null;
  const run = join(pipelines, name);
  const log = statOf(join(run, LOG_NAME));
  return ownStatOf(run)?.isDirectory() && (!log || (log.isFile() && isOwn(log))) ? run : null;
}

function activeRunDirectory(cwd) {
  for (let directory = cwd; ; directory = dirname(directory)) {
    const pipelines = join(directory, '.ai', 'pipelines');
    if (statOf(join(pipelines, 'active'))) return usableRunDirectory(pipelines);
    if (directory === dirname(directory)) return null;
  }
}

function temporaryLogDirectory() {
  mkdirSync(stateDirectory, { recursive: true, mode: 0o700 });
  const stats = lstatSync(stateDirectory);
  if (!stats.isDirectory() || !isOwn(stats)) {
    throw new Error(`${stateDirectory} is not a directory of this user`);
  }
  return stateDirectory;
}

function append(path, text) {
  if (statOf(path)?.isSymbolicLink()) throw new Error(`${path} is a link`);
  const file = openSync(path, O_WRONLY | O_APPEND | O_CREAT | O_NOFOLLOW | O_NONBLOCK, 0o600);
  try {
    const stats = fstatSync(file);
    if (!stats.isFile() || !isOwn(stats)) throw new Error(`${path} is not a file of this user`);
    writeSync(file, text);
  } finally {
    closeSync(file);
  }
}

export function writeLogLine({ cwd, sessionId, agentId }, fields) {
  const line = { time: new Date().toISOString(), session: sessionId, agent: agentId, ...fields };
  const directory = activeRunDirectory(cwd) ?? temporaryLogDirectory();
  append(join(directory, LOG_NAME), `${JSON.stringify(line)}\n`);
}
