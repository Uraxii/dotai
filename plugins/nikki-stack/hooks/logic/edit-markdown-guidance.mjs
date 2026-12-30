import { createHash } from 'node:crypto';
import { readState, writeState } from '../session-state.mjs';

export const profiles = ['standard', 'strict'];

// Files that a workflow tells the agent to write.
const EXCLUDED_PATHS = [
  /\/\.ai\/pipelines\/[^/]+\/(request|decisions|tasks)\.md$/,
  /\/\.ai\/pipelines\/[^/]+\/[^/]+\/output-[^/]+\.md$/,
  /\/\.ai\/\.handoffs\/handoff_[^/]+\.md$/,
];

const GUIDANCE = `This Markdown write is stopped one time. Check these points, then try again.
1. Is a file necessary? If the text matters only for this task, keep it in the conversation.
2. Is this user feedback? Feedback applies to the task that it was given for. Do not write it to a file.
3. Do not write rules. Write what the user said, in the user's words, and the task that it applied to. Do not make it more general.
4. If you think a lasting rule is necessary, do not write it. Tell the user in chat, suggest an AGENTS.md entry, and name the mistake that it prevents.
A later agent reads this file as fact. If the write is still correct, do it again and it will pass.`;

function needsGuidance({ action, path }) {
  const slashPath = path.replaceAll('\\', '/');
  return action !== 'delete' && /\.(md|markdown)$/i.test(slashPath) && !EXCLUDED_PATHS.some((excluded) => excluded.test(slashPath));
}

// One state for each file, so that two writes at the same time do not lose a record.
const stateName = (path) => `markdown-${createHash('sha256').update(path).digest('hex').slice(0, 16)}`;

export function run({ sessionId, tool }) {
  const newStates = (tool.fileChanges ?? []).filter(needsGuidance)
    .map(({ path }) => stateName(path))
    .filter((name) => !readState(sessionId, name, false));
  if (!newStates.length) return null;
  // If this fails, the runner gives a notice and the write passes.
  for (const name of newStates) writeState(sessionId, name, true);
  return { deny: GUIDANCE };
}
