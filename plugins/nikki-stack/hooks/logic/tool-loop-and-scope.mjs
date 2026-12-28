import { createHash } from 'node:crypto';
import { readState, writeState } from '../session-state.mjs';

export const profiles = ['standard', 'strict'];

const LOOP_CALLS = 5;
const MAX_FILES = 20;

export function run({ sessionId, tool, toolInput }) {
  const { lastCall, repeats, files } = readState(sessionId, 'loop-and-scope', { lastCall: null, repeats: 0, files: [] });
  const call = createHash('sha256').update(JSON.stringify([tool.name, toolInput])).digest('hex');
  const newRepeats = call === lastCall ? repeats + 1 : 1;
  const allFiles = [...new Set([...files, ...(tool.fileChanges ?? []).map(({ path }) => path)])];
  writeState(sessionId, 'loop-and-scope', { lastCall: call, repeats: newRepeats, files: allFiles });

  const warnings = [];
  if (newRepeats % LOOP_CALLS === 0) {
    warnings.push(`The last ${newRepeats} tool calls were the same ${tool.name} call. If the work does not move forward, stop and use a different method.`);
  }
  if (files.length <= MAX_FILES && allFiles.length > MAX_FILES) {
    warnings.push(`This session changed ${allFiles.length} files. Make sure that each change is part of the task.`);
  }
  return warnings.length ? { context: warnings.join('\n') } : null;
}
