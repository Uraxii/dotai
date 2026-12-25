import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { PLUGIN_ROOT, temporaryDirectory } from './hook-process.mjs';

const SCRIPT = join(PLUGIN_ROOT, 'skills', 'principle-pick-a-workflow', 'scripts', 'run-record.mjs');
const START = ['start', '--workflow', 'fix-defect', '--name', 'login-timeout', '--tier', 'small', '--reason', '1 function, no open choice'];
const PLAN = ['Intake', 'Ground, skip: the request names the file', 'Diagnose', 'Build', 'Verify', 'Commit'];

function project(t) {
  const root = temporaryDirectory(t);
  spawnSync('git', ['init', '--quiet', '--initial-branch=fix/login-timeout', root]);
  const command = (args, options) => spawnSync(process.execPath, [SCRIPT, ...args], { cwd: root, encoding: 'utf8', input: '', ...options });
  const ok = (...args) => {
    const { status, stdout, stderr } = command(args);
    assert.equal(status, 0, stderr);
    return stdout;
  };
  const runDirectory = () => join('.ai', 'runs', readFileSync(join(root, '.ai/runs/active'), 'utf8').trim());
  return { root, command, ok, runDirectory, read: (path) => readFileSync(join(root, path), 'utf8') };
}

test('start makes the run directory, its files, and the pointer', (t) => {
  const { root, ok, runDirectory, read } = project(t);
  const stdout = ok(...START, '--session', 's1', ...PLAN);
  const run = runDirectory();
  assert.match(run, /runs.\d{4}-\d\d-\d\d-\d{4}-fix-defect-login-timeout$/);
  assert.equal(stdout, `Run: ${run}\nRunning: Intake\n`);
  assert.deepEqual(JSON.parse(read(join(run, 'run.json'))), {
    workflow: 'fix-defect',
    tier: 'small',
    tierReason: '1 function, no open choice',
    sessionId: 's1',
    branch: 'fix/login-timeout',
    stateBranch: null,
    stages: [
      { name: 'Intake', state: 'running' },
      { name: 'Ground', state: 'skipped' },
      { name: 'Diagnose', state: 'pending' },
      { name: 'Build', state: 'pending' },
      { name: 'Verify', state: 'pending' },
      { name: 'Commit', state: 'pending' },
    ],
  });
  assert.equal(read(join(run, 'tasks.md')), '- [ ] Intake\n- [ ] Ground, `skip: the request names the file`\n- [ ] Diagnose\n- [ ] Build\n- [ ] Verify\n- [ ] Commit\n');
  assert.equal(read(join(run, 'stages.log')), '');
  assert.ok(existsSync(join(root, run)));
});

test('next closes stages, repeats the stages after a failure, and ends the run', (t) => {
  const { root, ok, runDirectory, read } = project(t);
  ok(...START, ...PLAN);
  const run = runDirectory();
  const stagePath = (name) => join(run, name);

  assert.equal(ok('next', 'Intake', 'the user confirmed the plan'), `Intake (1/6): the user confirmed the plan\nRunning: Diagnose, in ${stagePath('01-diagnose')}\n`);
  assert.ok(existsSync(join(root, stagePath('01-diagnose'))));
  ok('next', 'Diagnose', 'cause found');
  ok('next', 'Build', 'done');
  assert.equal(ok('next', 'Verify', '1 check fails', '--redo', 'Build'), `Verify (5/6): 1 check fails\nRunning: Build, in ${stagePath('04-build')}\n`);
  assert.equal(read(stagePath('tasks.md')), '- [x] Intake\n- [ ] Ground, `skip: the request names the file`\n- [x] Diagnose\n- [ ] Build\n- [ ] Verify\n- [ ] Commit\n');
  assert.deepEqual(JSON.parse(read(stagePath('run.json'))).stages.slice(3), [
    { name: 'Build', state: 'done', directory: '02-build' },
    { name: 'Verify', state: 'failed', directory: '03-verify' },
    { name: 'Build', state: 'running', directory: '04-build' },
    { name: 'Verify', state: 'pending' },
    { name: 'Commit', state: 'pending' },
  ]);
  ok('next', 'Build', 'corrected');
  ok('next', 'Verify', 'the change is only text', '--skip');
  assert.equal(ok('next', 'Commit', 'committed'), 'Commit (8/8): committed\nThe run is complete. No run is active.\n');

  assert.equal(read(stagePath('tasks.md')), '- [x] Intake\n- [ ] Ground, `skip: the request names the file`\n- [x] Diagnose\n- [x] Build\n- [ ] Verify, `skip: the change is only text`\n- [x] Commit\n');
  assert.deepEqual(read(stagePath('stages.log')).replace(/^\d\d:\d\d /gm, '').split('\n'), [
    'Intake (1/6): the user confirmed the plan',
    'Diagnose (3/6): cause found',
    'Build (4/6): done',
    'Verify (5/6): 1 check fails',
    'Build (6/8): corrected',
    'Verify (7/8): skipped. the change is only text',
    'Commit (8/8): committed',
    '',
  ]);
  assert.match(read(stagePath('stages.log')), /^\d\d:\d\d Intake/);
  assert.equal(existsSync(join(root, '.ai/runs/active')), false);
});

test('a plan with a stage two times checks each of its lines in order', (t) => {
  const { ok, runDirectory, read } = project(t);
  ok(...START, 'Build', 'Verify', 'Build', 'Verify');
  const tasks = () => read(join(runDirectory(), 'tasks.md'));
  ok('next', 'Build', 'first part done');
  ok('next', 'Verify', '1 check fails', '--redo', 'Build');
  assert.equal(tasks(), '- [ ] Build\n- [ ] Verify\n- [ ] Build\n- [ ] Verify\n');
  ok('next', 'Build', 'corrected');
  ok('next', 'Verify', 'pass');
  ok('next', 'Build', 'second part done');
  assert.equal(tasks(), '- [x] Build\n- [x] Verify\n- [x] Build\n- [ ] Verify\n');
});

test('next refuses a stage that is not running and changes nothing', (t) => {
  const { command, ok, runDirectory, read } = project(t);
  ok(...START, ...PLAN);
  const before = read(join(runDirectory(), 'run.json'));
  const { status, stderr } = command(['next', 'Build', 'done']);
  assert.deepEqual([status, stderr], [1, 'Build is not the running stage. Running: Intake.\n']);
  assert.equal(read(join(runDirectory(), 'run.json')), before);
});

test('save-output writes stdin unchanged, and a second return of the agent gets its own file', (t) => {
  const { command, ok, runDirectory, read } = project(t);
  ok(...START, 'Build');
  const output = "## Build: `a` $HOME 'b'\n\n- done\n";
  command(['save-output', 'builder'], { input: output });
  assert.equal(command(['save-output', 'builder'], { input: 'second' }).stdout, `Saved: ${join(runDirectory(), '01-build', 'output-builder-2.md')}\n`);
  assert.equal(read(join(runDirectory(), '01-build', 'output-builder.md')), output);
  assert.equal(read(join(runDirectory(), '01-build', 'output-builder-2.md')), 'second');
  assert.equal(command(['save-output', 'builder']).stderr, 'There is no text to save. Give it on stdin, or give --agent-id.\n');
});

test('save-output reads the last message of a Claude Code agent from its transcript', (t) => {
  const { root, command, ok, runDirectory, read } = project(t);
  const subagents = join(root, 'config', 'projects', '-work', 's1', 'subagents');
  mkdirSync(subagents, { recursive: true });
  const line = (type, content) => `${JSON.stringify({ type, message: { content } })}\n`;
  const shellCall = { type: 'tool_use', name: 'Bash', input: { command: 'ls' } };
  const toolResult = line('user', [{ type: 'tool_result', content: 'ok' }]);
  writeFileSync(join(subagents, 'agent-a1.jsonl'), [
    line('user', 'the brief'), line('assistant', [{ type: 'text', text: 'I look first.' }]), line('assistant', [shellCall]), toolResult,
    line('assistant', [{ type: 'text', text: '## Ground\n\n- `a.js:1`' }]),
  ].join(''));
  writeFileSync(join(subagents, 'agent-a2.jsonl'), [
    line('assistant', [{ type: 'text', text: 'I return now.' }]),
    line('assistant', [{ type: 'tool_use', name: 'SubagentHandback', input: { message: '## Review: no findings' } }]), toolResult,
  ].join(''));
  ok(...START, 'Ground');
  const env = { ...process.env, CLAUDE_CONFIG_DIR: join(root, 'config') };
  command(['save-output', 'explorer', '--agent-id', 'a1'], { env });
  command(['save-output', 'reviewer', '--agent-id', 'a2'], { env });
  assert.equal(read(join(runDirectory(), '01-ground', 'output-explorer.md')), '## Ground\n\n- `a.js:1`');
  assert.equal(read(join(runDirectory(), '01-ground', 'output-reviewer.md')), '## Review: no findings');
  assert.equal(command(['save-output', 'explorer', '--agent-id', 'a3'], { env }).stderr, 'No Claude Code transcript has the agent ID a3.\n');
});
