import assert from 'node:assert/strict';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { claudeCall, hookRunner, PASS, temporaryDirectory } from './hook-process.mjs';

const write = (path) => claudeCall('Write', { file_path: path, content: 'x' });

test('denies the first write of each Markdown file with the guidance, and passes the second', (t) => {
  const run = hookRunner('edit:markdown-guidance', temporaryDirectory(t));
  const first = JSON.parse(run(write('/work/README.md')).stdout).hookSpecificOutput;
  assert.equal(first.permissionDecision, 'deny');
  assert.match(first.permissionDecisionReason, /^This Markdown write is stopped one time\. Check these points, then try again\.\n1\. Is a file necessary\?/);
  assert.deepEqual(run(write('/work/README.md')), PASS);
  assert.match(run(write('/work/.ai/notes.md')).stdout, /"deny"/);
});

test('passes a file that is not Markdown and the files that a workflow writes', (t) => {
  const run = hookRunner('edit:markdown-guidance', temporaryDirectory(t));
  for (const path of [
    '/work/a.txt',
    '/work/.ai/pipelines/r1/request.md',
    '/work/.ai/pipelines/r1/decisions.md',
    '/work/.ai/pipelines/r1/tasks.md',
    '/work/.ai/pipelines/r1/01-explorer/output-explorer.md',
    '/work/.ai/pipelines/r1/05-programmer/output-programmer.md',
    '/work/.ai/.handoffs/handoff_1.md',
  ]) assert.deepEqual(run(write(path)), PASS);
});

test('passes when the state write fails', (t) => {
  const directory = temporaryDirectory(t);
  writeFileSync(join(directory, 'nikki-stack'), 'a file where the state directory must be');
  assert.equal(hookRunner('edit:markdown-guidance', directory)(write('/work/README.md')).stdout, '');
});
