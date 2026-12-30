import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdirSync, readdirSync, realpathSync, symlinkSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { claudeDeny, PASS, PLUGIN_ROOT, runHook, temporaryDirectory } from './hook-process.mjs';

const PRODUCT_ROLES = ['programmer', 'skill-writer'];
const READ_ONLY_ROLES = readdirSync(join(PLUGIN_ROOT, 'agent-roles'))
  .map((file) => file.replace(/\.md$/, ''))
  .filter((role) => !PRODUCT_ROLES.includes(role));

const git = (cwd, ...args) => execFileSync('git', ['-C', cwd, '-c', 'user.name=t', '-c', 'user.email=t@t', ...args]);

/** A main checkout with an active run, and a linked worktree of it. */
function project(t, { folders = ['01-reviewer', '05-reviewer', '10-reviewer', '02-programmer', '11-skill-writer'] } = {}) {
  const base = realpathSync(temporaryDirectory(t));
  const main = join(base, 'main');
  mkdirSync(main);
  git(main, 'init', '-q');
  git(main, 'commit', '-q', '--allow-empty', '-m', 'first');
  git(main, 'worktree', 'add', '-q', join(base, 'worktree'));
  const run = join(main, '.ai', 'runs', 'r1');
  for (const folder of folders) mkdirSync(join(run, folder), { recursive: true });
  mkdirSync(run, { recursive: true });
  writeFileSync(join(main, '.ai', 'runs', 'active'), 'r1\n');
  return { base, main, worktree: join(base, 'worktree'), run };
}

const call = (cwd, path, agent = {}) => ({
  session_id: 's1', cwd, tool_name: 'Write', tool_input: { file_path: path, content: 'x' }, ...agent,
});
const agentOf = (role) => ({ agent_id: 'a1', agent_type: `nikki-stack:${role}` });
const hook = (input, harness = 'claude', env) => runHook(harness, input, { hookId: 'pipeline:agent-folder', env });
const write = (cwd, role, path) => hook(call(cwd, path, agentOf(role)));

const blocked = (role, path, advice) => ({
  ...PASS, stdout: claudeDeny(`Blocked: the ${role} agent cannot edit "${path}". ${advice}`),
});
const onlyIn = (folder) => `Write only in "${folder}/".`;
const inRunsOnlyIn = (folder) => `In .ai/runs/, write only in "${folder}/".`;

test('a role that does not change product files writes only in a folder of its role', (t) => {
  const { main, worktree, run } = project(t, { folders: [] });
  assert.equal(READ_ONLY_ROLES.length, 7);
  for (const role of READ_ONLY_ROLES) {
    const own = join(run, `03-${role}`);
    mkdirSync(own);
    for (const cwd of [main, worktree]) {
      assert.deepEqual(write(cwd, role, join(own, 'out.md')), PASS);
      assert.deepEqual(write(cwd, role, join(own, 'sub', 'deep', 'out.md')), PASS);
      for (const path of [join(cwd, 'src.js'), join(run, 'plan.md'), join(run, '02-programmer', 'out.md')]) {
        assert.deepEqual(write(cwd, role, path), blocked(role, path, onlyIn(own)));
      }
    }
  }
});

test('a relative path, and a path that leaves the folder with "..", are compared as they resolve', (t) => {
  const { main, run } = project(t);
  assert.deepEqual(write(main, 'reviewer', '.ai/runs/r1/05-reviewer/out.md'), PASS);
  assert.deepEqual(
    write(main, 'reviewer', `${run}/05-reviewer/../../x`),
    blocked('reviewer', join(main, '.ai', 'runs', 'x'), onlyIn(join(run, '10-reviewer'))),
  );
});

test('a programmer and a skill writer change product files, and only their own folder in .ai/runs', (t) => {
  const { main, worktree, run } = project(t);
  for (const [role, folder] of [['programmer', '02-programmer'], ['skill-writer', '11-skill-writer']]) {
    const own = join(run, folder);
    for (const cwd of [main, worktree]) {
      assert.deepEqual(write(cwd, role, join(cwd, 'src.js')), PASS);
      assert.deepEqual(write(cwd, role, join(cwd, '.ai', 'notes.md')), PASS);
      assert.deepEqual(write(cwd, role, join(own, 'out.md')), PASS);
      for (const path of [join(run, 'plan.md'), join(main, '.ai', 'runs', 'active'), join(run, '05-reviewer', 'out.md')]) {
        assert.deepEqual(write(cwd, role, path), blocked(role, path, inRunsOnlyIn(own)));
      }
    }
  }
});

/** An active run r2 with its folders in the linked worktree. */
function worktreeRun(worktree, folders) {
  const run = join(worktree, '.ai', 'runs', 'r2');
  for (const folder of folders) mkdirSync(join(run, folder), { recursive: true });
  writeFileSync(join(worktree, '.ai', 'runs', 'active'), 'r2\n');
  return run;
}

test('a run in the linked worktree of the session has the same rule', (t) => {
  const { main, worktree } = project(t, { folders: [] });
  const run = worktreeRun(worktree, ['01-reviewer', '02-programmer']);
  const own = join(run, '01-reviewer');
  assert.deepEqual(write(worktree, 'reviewer', join(own, 'out.md')), PASS);
  for (const path of [join(worktree, 'src.js'), join(run, 'plan.md'), join(main, 'src.js')]) {
    assert.deepEqual(write(worktree, 'reviewer', path), blocked('reviewer', path, onlyIn(own)));
  }
  const mine = join(run, '02-programmer');
  assert.deepEqual(write(worktree, 'programmer', join(mine, 'out.md')), PASS);
  assert.deepEqual(write(worktree, 'programmer', join(worktree, 'src.js')), PASS);
  for (const path of [join(run, 'plan.md'), join(own, 'out.md'), join(main, '.ai', 'runs', 'active')]) {
    assert.deepEqual(write(worktree, 'programmer', path), blocked('programmer', path, inRunsOnlyIn(mine)));
  }
});

test('with a run in both checkouts, both take the report and the message names the one of cwd', (t) => {
  const { main, worktree, run } = project(t);
  const inWorktree = worktreeRun(worktree, ['01-reviewer']);
  for (const own of [join(run, '10-reviewer'), join(inWorktree, '01-reviewer')]) {
    assert.deepEqual(write(worktree, 'reviewer', join(own, 'out.md')), PASS);
  }
  const path = join(main, 'src.js');
  assert.deepEqual(write(worktree, 'reviewer', path), blocked('reviewer', path, onlyIn(join(inWorktree, '01-reviewer'))));
  assert.deepEqual(write(main, 'reviewer', path), blocked('reviewer', path, onlyIn(join(run, '10-reviewer'))));
});

test('the run directory is compared after its links are followed', { skip: process.platform === 'win32' && 'symlinks' }, (t) => {
  const { base, main, worktree, run } = project(t);
  symlinkSync(main, join(base, 'link'));
  const linked = join(base, 'link', '.ai', 'runs', 'r1');
  assert.deepEqual(write(worktree, 'reviewer', join(linked, '05-reviewer', 'out.md')), PASS);
  assert.deepEqual(
    write(worktree, 'programmer', join(linked, 'plan.md')),
    blocked('programmer', join(linked, 'plan.md'), inRunsOnlyIn(join(run, '02-programmer'))),
  );
});

test('with no active run or no folder for the role, the message gives the form and says to report it', (t) => {
  const { main, run } = project(t, { folders: ['02-programmer'] });
  const form = `${join(main, '.ai', 'runs')}/<run>/<number>-reviewer/`;
  const advice = `Your folder has the form "${form}", and the hook finds none in an active run. Report this, and do not write in a different place.`;
  const path = join(run, 'plan.md');
  assert.deepEqual(write(main, 'reviewer', path), blocked('reviewer', path, advice));
  writeFileSync(join(main, '.ai', 'runs', 'active'), 'gone\n');
  assert.deepEqual(write(main, 'reviewer', path), blocked('reviewer', path, advice));
});

test('with no Git checkout, the run directory is in cwd', (t) => {
  const directory = realpathSync(temporaryDirectory(t));
  mkdirSync(join(directory, '.ai', 'runs', 'r1', '01-critic'), { recursive: true });
  writeFileSync(join(directory, '.ai', 'runs', 'active'), 'r1');
  assert.deepEqual(write(directory, 'critic', join(directory, '.ai', 'runs', 'r1', '01-critic', 'out.md')), PASS);
});

test('shows special characters of a path as text', (t) => {
  const { main, run } = project(t);
  const result = write(main, 'reviewer', join(main, 'a\n\u202Eb'));
  assert.deepEqual(result, blocked('reviewer', join(main, 'a<U+000A><U+202E>b'), onlyIn(join(run, '10-reviewer'))));
});

test('does nothing for the main agent, an agent that is not ours, and a harness with no role', (t) => {
  const { main } = project(t);
  const path = join(main, 'src.js');
  const agents = [
    {},
    { agent_type: 'nikki-stack:reviewer' },
    { agent_id: 'a1' },
    { agent_id: 'a1', agent_type: 'reviewer' },
    { agent_id: 'a1', agent_type: 'other:reviewer' },
    { agent_id: 'a1', agent_type: 'general-purpose' },
    { agent_id: 'a1', agent_type: 'nikki-stack:zakia' },
  ];
  for (const agent of agents) assert.deepEqual(hook(call(main, path, agent)), PASS, JSON.stringify(agent));
  const devin = { session_id: 's1', cwd: main, tool_name: 'write', tool_input: { file_path: path, content: 'x' }, ...agentOf('reviewer') };
  assert.deepEqual(hook(devin, 'devin'), PASS);
});

const patchOf = (...paths) => `*** Begin Patch\n${paths.map((path) => `*** Add File: ${path}\n+x\n`).join('')}*** End Patch\n`;
const codexCall = (cwd, type, ...paths) => ({
  session_id: 's1', cwd, agent_id: 'a1', agent_type: type, tool_name: 'apply_patch', tool_input: { command: patchOf(...paths) },
});
const copilotCall = (cwd, type, path) => ({
  sessionId: 's1', cwd, agentId: 'a1', agentType: type, toolName: 'create', toolArgs: { path, file_text: 'x' },
});

test('Codex denies a patch if one of its files is not allowed', (t) => {
  const { main, run } = project(t);
  const own = join(run, '10-reviewer');
  const allowed = join(own, 'a.md');
  assert.deepEqual(hook(codexCall(main, 'reviewer', allowed, join(own, 'b.md')), 'codex'), PASS);
  const other = join(main, 'src.js');
  assert.deepEqual(hook(codexCall(main, 'reviewer', allowed, other), 'codex'), blocked('reviewer', other, onlyIn(own)));
  // Codex has a built-in agent with this name.
  assert.deepEqual(hook(codexCall(main, 'explorer', other), 'codex'), PASS);
});

test('Copilot gives the role with no prefix or with the prefix of the plugin', (t) => {
  const { main, run } = project(t);
  const path = join(main, 'src.js');
  const denied = `${JSON.stringify({ permissionDecision: 'deny', permissionDecisionReason: `Blocked: the reviewer agent cannot edit "${path}". ${onlyIn(join(run, '10-reviewer'))}` })}\n`;
  for (const type of ['reviewer', 'nikki-stack:reviewer']) {
    assert.deepEqual(hook(copilotCall(main, type, path), 'copilot'), { ...PASS, stdout: denied });
  }
  assert.deepEqual(hook(copilotCall(main, 'other:reviewer', path), 'copilot'), PASS);
});

test('the switch turns the hook off', (t) => {
  const { main } = project(t);
  const input = call(main, join(main, 'src.js'), agentOf('reviewer'));
  assert.deepEqual(hook(input, 'claude', { NIKKI_STACK_DISABLED_HOOKS: 'pipeline:agent-folder' }), PASS);
});
