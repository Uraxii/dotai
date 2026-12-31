// Keeps a JSON value for one hook in one session, in the temporary directory of the system.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

export const stateDirectory = join(tmpdir(), 'nikki-stack');
const statePath = (sessionId, name) => join(stateDirectory, `${sessionId}-${name}.json`.replace(/[^\w.-]/g, '_'));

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
