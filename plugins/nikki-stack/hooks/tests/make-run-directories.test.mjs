import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { devNull } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { PLUGIN_ROOT, temporaryDirectory } from './hook-process.mjs';

const SCRIPT = join(PLUGIN_ROOT, 'skills', 'pipeline', 'scripts', 'make-run-directories.mjs');
const env = {
  ...process.env,
  GIT_CONFIG_GLOBAL: devNull,
  GIT_CONFIG_NOSYSTEM: '1',
  GIT_AUTHOR_NAME: 't',
  GIT_AUTHOR_EMAIL: 't@example.com',
  GIT_COMMITTER_NAME: 't',
  GIT_COMMITTER_EMAIL: 't@example.com',
};

const git = (cwd, ...args) => execFileSync('git', args, { cwd, env, encoding: 'utf8', stdio: 'pipe' }).trim();
const script = (cwd, ...args) => spawnSync(process.execPath, [SCRIPT, ...args], { cwd, env, encoding: 'utf8' });

function repository(t) {
  const root = realpathSync(temporaryDirectory(t));
  git(root, 'init', '--initial-branch=main');
  git(root, 'commit', '--allow-empty', '-m', 'start');
  return root;
}

/** Asserts success with one line, and gives that line. */
function path(result) {
  assert.equal(result.stderr, '');
  assert.equal(result.status, 0);
  assert.match(result.stdout, /^[^\n]+\n$/);
  return result.stdout.trimEnd();
}

function assertFails(result, message) {
  assert.equal(result.status, 1);
  assert.equal(result.stdout, '');
  assert.match(result.stderr, message);
}

const active = (root) => readFileSync(join(root, '.ai', 'pipelines', 'active'), 'utf8').trim();
const startRun = (root) => path(script(root, 'run', 'fix-defect', 'login-timeout'));

test('run makes the run directory, prints its path, and writes its name to active', (t) => {
  const root = repository(t);
  const directory = startRun(root);
  assert.match(active(root), /^\d{4}-\d\d-\d\d-\d{4}-fix-defect-login-timeout$/);
  assert.equal(directory, join(root, '.ai', 'pipelines', active(root)));
  assert.ok(existsSync(directory));
});

test('a second run fails, names the active run, and changes nothing', (t) => {
  const root = repository(t);
  startRun(root);
  const name = active(root);
  assertFails(script(root, 'run', 'investigate', 'other'), new RegExp(`A run is active: ${name}\\..*active`));
  assert.equal(active(root), name);
  assert.deepEqual(readdirSync(join(root, '.ai', 'pipelines')).sort(), [name, 'active']);
});

test('wrong or missing arguments fail and make nothing', (t) => {
  const root = repository(t);
  for (const args of [['run', 'fix-defect', '../x'], ['run', 'Fix', 'x'], ['run', 'fix-defect', 'a b']]) {
    assertFails(script(root, ...args), /is not a correct name/);
  }
  for (const args of [[], ['run', 'fix-defect'], ['list'], ['agent'], ['agent', 'a', 'b'], ['worktree'], ['toString']]) {
    assertFails(script(root, ...args), /Usage:/);
  }
  assert.equal(existsSync(join(root, '.ai')), false);
});

test('agent and worktree fail with no active run, or with a wrong text in active', (t) => {
  const root = repository(t);
  assertFails(script(root, 'agent', 'explorer'), /No run is active/);
  assertFails(script(root, 'worktree', 'topic', 'main'), /No run is active/);
  mkdirSync(join(root, '.ai', 'pipelines'), { recursive: true });
  writeFileSync(join(root, '.ai', 'pipelines', 'active'), '../../x\n');
  assertFails(script(root, 'agent', 'explorer'), /is not a correct name/);
  assertFails(script(root, 'worktree', 'topic', 'main'), /is not a correct name/);
  assert.deepEqual(readdirSync(join(root, '.ai')), ['pipelines']);
  assert.equal(existsSync(join(root, 'x')), false);
});

test('agent numbers the home directories after the highest number', (t) => {
  const root = repository(t);
  const run = startRun(root);
  mkdirSync(join(run, 'prototype'));
  assert.equal(path(script(root, 'agent', 'explorer')), join(run, '01-explorer'));
  assert.equal(path(script(root, 'agent', 'security-reviewer')), join(run, '02-security-reviewer'));
  mkdirSync(join(run, '09-x'));
  assert.equal(path(script(root, 'agent', 'programmer')), join(run, '10-programmer'));
  assertFails(script(root, 'agent', '../x'), /is not a correct name/);
});

test('a subfolder and the worktree of the run use the outer checkout', (t) => {
  const root = repository(t);
  const run = startRun(root);
  mkdirSync(join(root, 'sub'));
  assert.equal(path(script(join(root, 'sub'), 'agent', 'explorer')), join(run, '01-explorer'));
  const worktree = path(script(root, 'worktree', 'topic', 'main'));
  assert.equal(path(script(worktree, 'agent', 'programmer')), join(run, '02-programmer'));
});

test('a different linked worktree uses its own .ai directory', (t) => {
  const root = repository(t);
  const linked = join(realpathSync(temporaryDirectory(t)), 'linked');
  git(root, 'worktree', 'add', '-b', 'side', linked);
  assert.ok(startRun(linked).startsWith(join(linked, '.ai', 'pipelines')));
});

test('worktree makes a new branch from the base, with no upstream', (t) => {
  const root = repository(t);
  git(root, 'update-ref', 'refs/remotes/origin/main', 'main');
  git(root, 'config', 'remote.origin.url', root);
  git(root, 'config', 'remote.origin.fetch', '+refs/heads/*:refs/remotes/origin/*');
  startRun(root);
  const worktree = path(script(root, 'worktree', 'claude/topic', 'origin/main'));
  assert.equal(worktree, join(root, '.ai', 'worktrees', active(root)));
  assert.equal(git(worktree, 'branch', '--show-current'), 'claude/topic');
  assert.throws(() => git(worktree, 'rev-parse', '--abbrev-ref', 'claude/topic@{upstream}'), /no upstream/);
});

test('worktree uses a branch that exists, and shows the message of Git for one in use', (t) => {
  const root = repository(t);
  git(root, 'branch', 'topic');
  startRun(root);
  assertFails(script(root, 'worktree', 'main'), /fatal: 'main' is already (used by worktree|checked out) at/);
  assert.equal(git(path(script(root, 'worktree', 'topic')), 'branch', '--show-current'), 'topic');
});

test('a branch or a base cannot act as an option or as a shell command', (t) => {
  const root = repository(t);
  startRun(root);
  for (const args of [['--force'], ['-f', 'main'], ['-'], ['topic', '--force'], ['topic', '-']]) {
    assertFails(script(root, 'worktree', ...args), /must not start with "-"/);
  }
  assertFails(script(root, 'worktree', 'topic', '$(touch x)'), /fatal: invalid reference/);
  assertFails(script(root, 'worktree', '$(touch x)', 'main'), /fatal: .*not a valid branch name/);
  assert.equal(existsSync(join(root, 'x')), false);
  assert.equal(existsSync(join(root, '.ai', 'worktrees')), false);
  assert.equal(git(root, 'branch', '--list', 'topic'), '');
});
