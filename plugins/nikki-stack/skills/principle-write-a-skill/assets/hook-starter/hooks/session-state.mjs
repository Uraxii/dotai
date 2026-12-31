// Keeps a JSON value for one hook in one session, in the temporary directory of the system.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { PLUGIN_NAME } from './plugin-name.mjs';

const directory = join(tmpdir(), PLUGIN_NAME);
const statePath = (sessionId, name) => join(directory, `${sessionId}-${name}.json`.replace(/[^\w.-]/g, '_'));

export function readState(sessionId, name, initialValue) {
  try {
    return JSON.parse(readFileSync(statePath(sessionId, name), 'utf8'));
  } catch {
    return initialValue;
  }
}

export function writeState(sessionId, name, value) {
  mkdirSync(directory, { recursive: true });
  writeFileSync(statePath(sessionId, name), JSON.stringify(value));
}
