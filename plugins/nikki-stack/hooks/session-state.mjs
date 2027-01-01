// Keeps a JSON value for one hook in one session, in the temporary directory of the system.
import { mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

export const stateDirectory = join(tmpdir(), 'nikki-stack');
const statePath = (sessionId, name) => join(stateDirectory, `${sessionId}-${name}.json`.replace(/[^\w.-]/g, '_'));

const LOCK_WAIT_MS = 1000;
// Longer than a hook holds a lock, so only a process that died leaves a lock this old.
const STALE_LOCK_MS = 2000;
const LOCK_RETRY_MS = 5;

const sleep = (milliseconds) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, milliseconds);

function removeStaleLock(lock) {
  try {
    // shortcut: two waiters can both remove a stale lock, which at worst repeats a text one time.
    if (Date.now() - statSync(lock).mtimeMs > STALE_LOCK_MS) rmSync(lock, { force: true });
  } catch {
    // The holder removed it.
  }
}

/** Creates the lock file. Gives false when it cannot, or when another process holds it too long. */
function takeLock(lock) {
  try {
    mkdirSync(stateDirectory, { recursive: true });
  } catch {
    return false;
  }
  const end = Date.now() + LOCK_WAIT_MS;
  while (Date.now() < end) {
    try {
      writeFileSync(lock, '', { flag: 'wx' });
      return true;
    } catch (error) {
      if (error.code !== 'EEXIST') return false;
      removeStaleLock(lock);
      sleep(LOCK_RETRY_MS);
    }
  }
  return false;
}

/** Gives the result of `work(locked)`. With `locked`, no other process with this lock runs its work now. */
export function withStateLock(sessionId, name, work) {
  const lock = `${statePath(sessionId, name)}.lock`;
  const locked = takeLock(lock);
  try {
    return work(locked);
  } finally {
    if (locked) rmSync(lock, { force: true });
  }
}

export function readState(sessionId, name, initialValue) {
  try {
    return JSON.parse(readFileSync(statePath(sessionId, name), 'utf8'));
  } catch {
    return initialValue;
  }
}

export function writeState(sessionId, name, value) {
  mkdirSync(stateDirectory, { recursive: true });
  writeFileSync(statePath(sessionId, name), JSON.stringify(value));
}

/** Reads the value and removes it, so it is used one time. */
export function takeState(sessionId, name, initialValue) {
  const value = readState(sessionId, name, initialValue);
  rmSync(statePath(sessionId, name), { force: true });
  return value;
}
