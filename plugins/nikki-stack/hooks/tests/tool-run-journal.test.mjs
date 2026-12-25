import assert from 'node:assert/strict';
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { hookRunner, PASS, startRun, temporaryDirectory } from './hook-process.mjs';

const RUN = '2026-12-25-1405-fix-defect-login-timeout';

function journal(runDirectory) {
  return readFileSync(join(runDirectory, 'tools.jsonl'), 'utf8').trimEnd().split('\n').map((line) => {
    const { time, ...rest } = JSON.parse(line);
    assert.match(time, /^\d{4}-\d\d-\d\dT[\d:.]+Z$/);
    return rest;
  });
}

test('writes one line for each tool call in the directory of the active run', (t) => {
  const project = temporaryDirectory(t);
  const runDirectory = startRun(project, RUN);
  const call = (cwd, name, input) => ({ session_id: 's1', cwd, tool_name: name, tool_input: input });
  const succeeded = hookRunner('tool:run-journal', project, 'post-tool');
  const failed = hookRunner('tool:run-journal', project, 'post-tool-failure');
  const subdirectory = join(project, 'src');
  mkdirSync(subdirectory);

  assert.deepEqual(succeeded(call(subdirectory, 'Bash', { command: 'npm test\nTOKEN=abc123 npm publish' })), PASS);
  assert.deepEqual(failed(call(project, 'Write', { file_path: '/work/a.js', content: 'x' })), PASS);
  assert.deepEqual(succeeded(call(project, 'Grep', { pattern: 'x'.repeat(1000) })), PASS);

  assert.deepEqual(journal(runDirectory), [
    { session: 's1', tool: 'Bash', target: 'npm test [secret] npm publish', result: 'ok' },
    { session: 's1', tool: 'Write', target: '/work/a.js', result: 'failed' },
    { session: 's1', tool: 'Grep', target: `{"pattern":"${'x'.repeat(288)}`, result: 'ok' },
  ]);
});

test('reads the result state of each harness', (t) => {
  const project = temporaryDirectory(t);
  const runDirectory = startRun(project, RUN);
  const run = hookRunner('tool:run-journal', project, 'post-tool');
  const devinCall = (success) => ({ session_id: 's1', cwd: project, tool_name: 'exec', tool_input: { command: 'ls' }, tool_response: { success } });
  run(devinCall(true), 'devin');
  run(devinCall(false), 'devin');
  run({ sessionId: 's1', cwd: project, toolName: 'bash', toolArgs: { command: 'ls' } }, 'copilot');
  run({ session_id: 's1', cwd: project, tool_name: 'Bash', tool_input: { command: 'ls' } }, 'codex');
  assert.deepEqual(journal(runDirectory).map(({ result }) => result), ['ok', 'failed', 'ok', 'unknown']);
});

test('does nothing when no run is active', (t) => {
  const project = temporaryDirectory(t);
  const run = hookRunner('tool:run-journal', project, 'post-tool');
  assert.deepEqual(run({ session_id: 's1', cwd: project, tool_name: 'Bash', tool_input: { command: 'ls' } }), PASS);
  assert.equal(existsSync(join(project, '.ai')), false);
});
