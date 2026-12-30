import { readFileSync } from 'node:fs';
import { readState, writeState } from '../session-state.mjs';

const STANDARD_WINDOW_TOKENS = 200_000;
const LARGE_WINDOW_MODEL = /\[1m\]|^claude-(opus|fable|mythos)-5/;

function usageInLine(line) {
  let entry;
  try {
    entry = JSON.parse(line);
  } catch {
    return null;
  }
  const claude = entry.message?.usage;
  if (claude && !entry.isSidechain) {
    const tokens = (claude.input_tokens ?? 0) + (claude.cache_read_input_tokens ?? 0) + (claude.cache_creation_input_tokens ?? 0);
    return { tokens, isLargeWindow: tokens > STANDARD_WINDOW_TOKENS || LARGE_WINDOW_MODEL.test(entry.message.model) };
  }
  const tokens = (entry.payload?.info?.last_token_usage ?? entry.payload?.usage)?.input_tokens;
  return tokens ? { tokens, isLargeWindow: tokens > STANDARD_WINDOW_TOKENS } : null;
}

/** Reads the size of the context from a Claude Code or Codex transcript. Gives null when there is none. */
export function readContextUsage(transcriptPath) {
  if (!transcriptPath) return null;
  let lines;
  try {
    lines = readFileSync(transcriptPath, 'utf8').split('\n');
  } catch {
    return null;
  }
  for (const line of lines.reverse()) {
    const usage = line.includes('usage') && usageInLine(line);
    if (usage) return usage;
  }
  return null;
}

/** True one time for `start` tokens and one time for each `step` after it. A smaller context starts this again. */
export function entersTokenBand(sessionId, name, tokens, { start, step }) {
  const band = tokens < start ? -1 : Math.floor((tokens - start) / step);
  const lastBand = readState(sessionId, name, -1);
  if (band !== lastBand) writeState(sessionId, name, band);
  return band > lastBand;
}

/** Adds one to a count. Gives the count at `start` and at each `step` after it, and null for the other calls. */
export function countReaching(sessionId, name, { start, step }) {
  const count = readState(sessionId, name, 0) + 1;
  writeState(sessionId, name, count);
  return count >= start && (count - start) % step === 0 ? count : null;
}
