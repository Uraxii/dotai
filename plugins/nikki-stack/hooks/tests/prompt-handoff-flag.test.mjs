import assert from 'node:assert/strict';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { claudeContext, hookRunner, PASS, temporaryDirectory } from './hook-process.mjs';

const ADVICE = 'At the next natural stop, suggest to the user that you write a handoff and that the work continues in a new session. Do not start large new work. Do not rely on an automatic compact.';

const usageLines = {
  claude: (tokens) => ({ message: { usage: { input_tokens: 1000, cache_read_input_tokens: tokens - 1000 } } }),
  codex: (tokens) => ({ type: 'event_msg', payload: { type: 'token_count', info: { last_token_usage: { input_tokens: tokens, cached_input_tokens: 1000 } } } }),
};
for (const [harness, usageLine] of Object.entries(usageLines)) {
  test(`${harness}: warns past 200k tokens, and again after 50k more`, (t) => {
    const directory = temporaryDirectory(t);
    const transcript = join(directory, 'transcript.jsonl');
    const promptAt = (tokens) => {
      writeFileSync(transcript, `${JSON.stringify(usageLine(tokens))}\n{"type":"user"}\n`);
      return hookRunner('prompt:handoff-flag', directory, 'prompt')({ session_id: 's1', cwd: '/work', prompt: 'hi', transcript_path: transcript }, harness);
    };
    const warning = (size) => ({ ...PASS, stdout: claudeContext('UserPromptSubmit', `The context has approximately ${size} tokens, more than the 200k limit. ${ADVICE}`) });
    assert.deepEqual([199_000, 210_000, 220_000, 260_000].map(promptAt), [PASS, warning('210k'), PASS, warning('260k')]);
  });
}

test('copilot: warns after 200 tool calls', { timeout: 60_000 }, (t) => {
  const run = hookRunner('prompt:handoff-flag', temporaryDirectory(t), 'post-tool');
  const outputs = Array.from({ length: 201 }, () => run({ sessionId: 's1', cwd: '/work', toolName: 'view', toolArgs: { path: 'a' } }, 'copilot').stdout);
  assert.deepEqual(outputs, [...Array(199).fill(''), `${JSON.stringify({ additionalContext: `This session has 200 tool calls. ${ADVICE}` })}\n`, '']);
});
