import { appendFileSync } from 'node:fs';
import { join } from 'node:path';
import { activeRunDirectory } from '../active-run.mjs';

export const profiles = ['standard', 'strict'];

const MAX_TARGET_LENGTH = 300;
const SECRETS = [
  /\b(bearer|basic)\s+[\w.~+/=-]+/gi,
  /(token|secret|password|api[_-]?key)\w*["']?\s*[=:]\s*["']?[^\s"'&]+/gi,
  /--(token|secret|password|api-key)\s+\S+/gi,
  /(?<=:\/\/)[^\s/:@]+:[^\s@]+(?=@)/g,
  /\b(gh[a-z]_|github_pat_|sk-|xox[a-z]-|AKIA)[\w-]{10,}/g,
];

function cleanTarget({ tool, toolInput }) {
  const target = tool.command ?? tool.path ?? tool.fileChanges?.map(({ path }) => path).join(', ') ?? JSON.stringify(toolInput);
  return SECRETS.reduce((text, secret) => text.replace(secret, '[secret]'), target)
    .replace(/[\s\p{Cc}]+/gu, ' ')
    .slice(0, MAX_TARGET_LENGTH);
}

function resultState({ type, harness }) {
  if (type === 'post-tool-failure') return 'failed';
  // Codex does not tell a hook if the call failed.
  return harness === 'codex' ? 'unknown' : 'ok';
}

export function run(event) {
  const runDirectory = activeRunDirectory(event.cwd);
  if (!runDirectory) return null;
  const line = {
    time: new Date().toISOString(),
    session: event.sessionId,
    tool: event.tool.name,
    target: cleanTarget(event),
    result: resultState(event),
  };
  appendFileSync(join(runDirectory, 'tools.jsonl'), `${JSON.stringify(line)}\n`);
  return null;
}
