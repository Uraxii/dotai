import assert from 'node:assert/strict';
import { test } from 'node:test';
import { claudeCall, claudeContext, hookRunner, temporaryDirectory } from './hook-process.mjs';

test('warns when the same call comes 5 times, and not when the calls are different', (t) => {
  const run = hookRunner('tool:loop-and-scope', temporaryDirectory(t), 'post-tool');
  const grep = (pattern) => run(claudeCall('Grep', { pattern })).stdout;
  assert.deepEqual(['a', 'b', 'c', 'd', 'e'].map(grep), Array(5).fill(''));
  assert.deepEqual(Array(5).fill('same').map(grep), [
    '', '', '', '',
    claudeContext('PostToolUse', 'The last 5 tool calls were the same Grep call. If the work does not move forward, stop and use a different method.'),
  ]);
});

test('warns one time when the session changed more than 20 files', (t) => {
  const run = hookRunner('tool:loop-and-scope', temporaryDirectory(t), 'post-tool');
  const outputs = Array.from({ length: 22 }, (_, index) => run(claudeCall('Write', { file_path: `/work/${index}.js`, content: 'x' })).stdout);
  assert.deepEqual(outputs, [
    ...Array(20).fill(''),
    claudeContext('PostToolUse', 'This session changed 21 files. Make sure that each change is part of the task.'),
    '',
  ]);
});
