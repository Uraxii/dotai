import { countReaching, entersTokenBand, readContextUsage } from '../context-size.mjs';

export const profiles = ['standard', 'strict'];

const STANDARD_START_TOKENS = 160_000;
const LARGE_WINDOW_START_TOKENS = 250_000;
const STEP_TOKENS = 60_000;
const EDIT_COUNT = { start: 50, step: 25 };

const suggestion = (size) => ({ context: `${size} At the next logical break in the work, suggest to the user to compact the context.` });

export function run({ sessionId, transcriptPath }) {
  const usage = readContextUsage(transcriptPath);
  if (!usage) {
    const count = countReaching(sessionId, 'compact-edits', EDIT_COUNT);
    return count && suggestion(`This session has ${count} edits.`);
  }
  const start = usage.isLargeWindow ? LARGE_WINDOW_START_TOKENS : STANDARD_START_TOKENS;
  if (!entersTokenBand(sessionId, 'compact-tokens', usage.tokens, { start, step: STEP_TOKENS })) return null;
  return suggestion(`The context has approximately ${Math.round(usage.tokens / 1000)}k tokens.`);
}
