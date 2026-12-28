import assert from 'node:assert/strict';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { claudeCall, claudeContext, hookRunner, PASS, temporaryDirectory } from './hook-process.mjs';

const ADVICE = 'At the next logical break in the work, suggest to the user to compact the context.';
const EDIT = claudeCall('Edit', { file_path: '/work/a.js', new_string: 'x' });

test('suggests a compact one time when the context goes past 160k tokens', (t) => {
  const directory = temporaryDirectory(t);
  const transcript = join(directory, 'transcript.jsonl');
  const editAt = (tokens, model) => {
    writeFileSync(transcript, `${JSON.stringify({ message: { model, usage: { input_tokens: tokens } } })}\n`);
    return hookRunner('edit:compact-suggestion', directory)({ ...EDIT, transcript_path: transcript });
  };
  assert.deepEqual(editAt(150_000, 'claude-sonnet-4-5'), PASS);
  assert.deepEqual(editAt(170_000, 'claude-opus-5-6'), PASS);
  assert.deepEqual(editAt(170_000, 'claude-sonnet-4-5'), { ...PASS, stdout: claudeContext('PreToolUse', `The context has approximately 170k tokens. ${ADVICE}`) });
  assert.deepEqual(editAt(171_000, 'claude-sonnet-4-5'), PASS);
});

test('counts the edits when there is no transcript', (t) => {
  const run = hookRunner('edit:compact-suggestion', temporaryDirectory(t));
  const outputs = Array.from({ length: 51 }, () => run(EDIT).stdout);
  assert.deepEqual(outputs, [...Array(49).fill(''), claudeContext('PreToolUse', `This session has 50 edits. ${ADVICE}`), '']);
});
