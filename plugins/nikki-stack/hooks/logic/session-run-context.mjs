import { existsSync, readFileSync } from 'node:fs';
import { activeRunDirectory } from '../active-run.mjs';

export const profiles = ['minimal', 'standard', 'strict'];

// The user writes this file. Until then, no contract is added.
const REPLY_CONTRACT = new URL('../../reply-contract.md', import.meta.url);

export function run({ sessionId, cwd }) {
  const runDirectory = activeRunDirectory(cwd);
  const parts = [
    sessionId && `The nikki-stack session id is ${sessionId}.`,
    runDirectory && `A nikki-stack run is not complete: ${runDirectory}. If the request continues it, read run.json and tasks.md there, and go on at the first stage that is not done. If the request is different work, start a new run.`,
    existsSync(REPLY_CONTRACT) && readFileSync(REPLY_CONTRACT, 'utf8').trim(),
  ].filter(Boolean);
  return parts.length ? { context: parts.join('\n\n') } : null;
}
