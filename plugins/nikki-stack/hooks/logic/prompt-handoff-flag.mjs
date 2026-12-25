import { countReaching, entersTokenBand, readContextUsage } from '../context-size.mjs';

export const profiles = ['standard', 'strict'];

const TOKENS = { start: 200_000, step: 50_000 };
const TOOL_CALLS = { start: 200, step: 50 };

const flag = (size) => ({
  context: `${size} At the next natural stop, suggest to the user that you write a handoff and that the work continues in a new session. Do not start large new work. Do not rely on an automatic compact.`,
});

export function run({ type, sessionId, transcriptPath }) {
  // Copilot and Devin give no token count, so there the hook runs after each tool call and counts them.
  if (type === 'post-tool') {
    const count = countReaching(sessionId, 'handoff-tool-calls', TOOL_CALLS);
    return count && flag(`This session has ${count} tool calls.`);
  }
  const usage = readContextUsage(transcriptPath);
  if (!usage || !entersTokenBand(sessionId, 'handoff-tokens', usage.tokens, TOKENS)) return null;
  return flag(`The context has approximately ${Math.round(usage.tokens / 1000)}k tokens, more than the 200k limit.`);
}
