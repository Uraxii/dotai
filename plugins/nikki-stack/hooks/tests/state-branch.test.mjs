import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { claudeCall, hookRunner, PASS, PLUGIN_ROOT, startRun, temporaryDirectory } from './hook-process.mjs';

const SCRIPT = join(PLUGIN_ROOT, 'skills', 'principle-pick-a-workflow', 'scripts', 'state-branch.mjs');
const RUN = '2026-12-25-1405-fix-defect-login-timeout';
const RUN_JSON = `.ai/runs/${RUN}/run.json`;
const OUTPUT = `.ai/runs/${RUN}/01-ground/output-explorer.md`;
const HANDOFF = '.ai/.handoffs/handoff_1_login_timeout.md';
const files = { [RUN_JSON]: '{"workflow":"fix-defect"}\n', [OUTPUT]: '# Ground\n', [HANDOFF]: '# Handoff\n' };

const identity = Object.fromEntries(['AUTHOR', 'COMMITTER'].flatMap((role) => [[`GIT_${role}_NAME`, 'T'], [`GIT_${role}_EMAIL`, 't@example.com']]));
const env = { ...process.env, ...identity, GIT_CONFIG_GLOBAL: '/dev/null', GIT_CONFIG_NOSYSTEM: '1' };

function command(cwd, program, args, extraEnv = {}) {
  const { status, stdout, stderr } = spawnSync(program, args, { cwd, env: { ...env, ...extraEnv }, encoding: 'utf8' });
  assert.equal(status, 0, stderr);
  return stdout.trim();
}
const git = (cwd, ...args) => command(cwd, 'git', args);
const state = (cwd, ...args) => command(cwd, process.execPath, [SCRIPT, ...args]);
const stateAt = (time, cwd, ...args) => command(cwd, process.execPath, [SCRIPT, ...args], { GIT_AUTHOR_DATE: `2026-12-25T${time}Z` });
const readFiles = (cwd) => Object.fromEntries(Object.keys(files).map((path) => [path, readFileSync(join(cwd, path), 'utf8')]));

/** A clone with one commit, a run directory that Git ignores, and a bare repository as its remote. */
function projectWithRun(t) {
  const root = temporaryDirectory(t);
  const remote = join(root, 'remote.git');
  const project = join(root, 'project');
  git(root, 'init', '--quiet', '--bare', '--initial-branch=develop', remote);
  git(root, 'clone', '--quiet', remote, project);
  git(project, 'switch', '--quiet', '-c', 'develop');
  writeFileSync(join(project, '.gitignore'), '.ai/\n');
  writeFileSync(join(project, 'app.js'), 'one\n');
  git(project, 'add', '.');
  git(project, 'commit', '--quiet', '-m', 'feat: start');
  git(project, 'push', '--quiet', 'origin', 'develop');

  startRun(project, RUN);
  mkdirSync(join(project, '.ai/.handoffs'));
  mkdirSync(join(project, `.ai/runs/${RUN}/01-ground`));
  for (const [path, text] of Object.entries(files)) writeFileSync(join(project, path), text);
  return { root, remote, project };
}

test('saves to the state branch, and a second clone restores the same files', (t) => {
  const { root, remote, project } = projectWithRun(t);
  writeFileSync(join(project, 'app.js'), 'staged\n');
  git(project, 'add', 'app.js');
  const before = [git(project, 'rev-parse', 'HEAD'), git(project, 'status', '--porcelain')];

  state(project, 'save', RUN, HANDOFF);
  assert.deepEqual([git(project, 'rev-parse', 'HEAD'), git(project, 'status', '--porcelain')], before);
  assert.deepEqual(git(remote, 'ls-tree', '-r', '--name-only', `nikki-stack-state/${RUN}`).split('\n').sort(), Object.keys(files).sort());

  const second = join(root, 'second');
  git(root, 'clone', '--quiet', remote, second);
  state(second, 'restore', RUN);
  assert.deepEqual(readFiles(second), files);

  writeFileSync(join(second, RUN_JSON), '{"workflow":"changed"}\n');
  state(second, 'save', RUN);
  state(project, 'restore', RUN);
  assert.deepEqual(readFiles(project), { ...files, [RUN_JSON]: '{"workflow":"changed"}\n' });
});

test('a failed push gives a state: commit, which can be removed and restored', (t) => {
  const { root, project } = projectWithRun(t);
  git(project, 'remote', 'set-url', 'origin', join(root, 'missing.git'));
  writeFileSync(join(project, 'app.js'), 'staged\n');
  git(project, 'add', 'app.js');
  const committedFiles = () => git(project, 'ls-tree', '-r', '--name-only', 'HEAD', '.ai').split('\n').filter(Boolean).sort();

  assert.match(state(project, 'save', RUN, HANDOFF), /^The push of nikki-stack-state\/\S+ failed\. Saved as the commit \w+ on the current branch\. It is not pushed\.$/);
  assert.equal(git(project, 'log', '-1', '--format=%s'), `state: save ${RUN}`);
  assert.deepEqual(committedFiles(), Object.keys(files).sort());
  assert.equal(git(project, 'diff', '--cached', '--name-only'), 'app.js');

  git(project, 'commit', '--quiet', '-m', 'feat: change');
  state(project, 'remove-state-commit');
  assert.deepEqual(committedFiles(), []);
  assert.deepEqual(readFiles(project), files);

  const second = join(root, 'second');
  git(root, 'clone', '--quiet', project, second);
  git(second, 'remote', 'set-url', 'origin', join(root, 'missing.git'));
  state(second, 'restore', RUN);
  assert.deepEqual(readFiles(second), files);
});

test('a restore from a state: commit does not change the files of another run', (t) => {
  const { root, project } = projectWithRun(t);
  git(project, 'remote', 'set-url', 'origin', join(root, 'missing.git'));
  const otherHandoff = '.ai/.handoffs/handoff_2_other.md';
  const otherFiles = ['.ai/runs/other/run.json', otherHandoff];
  mkdirSync(join(project, '.ai/runs/other'));
  for (const path of otherFiles) writeFileSync(join(project, path), 'old\n');
  state(project, 'save', 'other', otherHandoff);
  state(project, 'save', RUN, HANDOFF);
  writeFileSync(join(project, OUTPUT), '# Ground 2\n');
  state(project, 'save', RUN);

  for (const path of otherFiles) writeFileSync(join(project, path), 'new\n');
  for (const path of Object.keys(files)) rmSync(join(project, path));
  state(project, 'restore', RUN);
  assert.deepEqual(readFiles(project), { ...files, [OUTPUT]: '# Ground 2\n' });
  for (const path of otherFiles) assert.equal(readFileSync(join(project, path), 'utf8'), 'new\n');
});

test('restores the newest save, from the state branch or from a state: commit on any branch', (t) => {
  const { root, remote, project } = projectWithRun(t);
  const save = (time, text, run = RUN) => {
    writeFileSync(join(project, `.ai/runs/${run}/run.json`), text);
    stateAt(time, project, 'save', run);
  };
  const restored = (name) => {
    const clone = join(root, name);
    git(root, 'clone', '--quiet', remote, clone);
    state(clone, 'restore', RUN);
    return readFileSync(join(clone, RUN_JSON), 'utf8');
  };
  git(project, 'switch', '--quiet', '-c', 'fix/login');
  save('10:00:00', 'first, pushed\n');

  git(project, 'remote', 'set-url', '--push', 'origin', join(root, 'missing.git'));
  save('11:00:00', 'second, not pushed\n');
  mkdirSync(join(project, `.ai/runs/${RUN}-2`));
  save('12:00:00', 'a run with a longer name\n', `${RUN}-2`);
  git(project, 'remote', 'set-url', '--push', 'origin', remote);
  git(project, 'push', '--quiet', 'origin', 'fix/login');
  assert.equal(restored('after-the-failed-push'), 'second, not pushed\n');

  save('13:00:00', 'third, pushed\n');
  assert.equal(restored('after-the-next-push'), 'third, pushed\n');
});

test('a dot in the name of a run does not match the save of another run', (t) => {
  const { root, project } = projectWithRun(t);
  for (const [time, run] of [['10:00:00', 'x-v1.2'], ['11:00:00', 'x-v1-2']]) {
    mkdirSync(join(project, '.ai/runs', run));
    writeFileSync(join(project, '.ai/runs', run, 'run.json'), `${run}\n`);
    stateAt(time, project, 'save', run);
    git(project, 'remote', 'set-url', '--push', 'origin', join(root, 'missing.git'));
  }
  rmSync(join(project, '.ai/runs'), { recursive: true });
  writeFileSync(join(project, 'app.js'), 'not committed\n');
  state(project, 'restore', 'x-v1.2');
  assert.equal(readFileSync(join(project, '.ai/runs/x-v1.2/run.json'), 'utf8'), 'x-v1.2\n');
  assert.equal(readFileSync(join(project, 'app.js'), 'utf8'), 'not committed\n');
});

test('a restore fails when the newest save does not have the run directory', (t) => {
  const { project } = projectWithRun(t);
  stateAt('10:00:00', project, 'save', RUN);
  rmSync(join(project, `.ai/runs/${RUN}`), { recursive: true });
  stateAt('11:00:00', project, 'save', RUN);
  const { status, stdout, stderr } = spawnSync(process.execPath, [SCRIPT, 'restore', RUN], { cwd: project, env, encoding: 'utf8' });
  assert.deepEqual([status, stdout], [1, '']);
  assert.match(stderr, /pathspec '\.ai\/runs\/\S+' did not match any files/);
});

test('restores signed saves when log.showSignature is on', (t) => {
  const { root, project } = projectWithRun(t);
  const signer = join(root, 'gpg');
  writeFileSync(signer, `#!/bin/sh
case "$*" in
  *--verify*) echo 'gpg: Signature made Fri Dec 25 10:00:00 2026 UTC' >&2 ;;
  *) cat > /dev/null; echo '-----BEGIN PGP SIGNATURE-----'; echo '[GNUPG:] SIG_CREATED ' >&2 ;;
esac
`);
  chmodSync(signer, 0o755);
  for (const [name, value] of [['gpg.program', signer], ['commit.gpgSign', 'true'], ['log.showSignature', 'true']]) git(project, 'config', name, value);
  git(project, 'remote', 'set-url', 'origin', join(root, 'missing.git'));
  state(project, 'save', RUN, HANDOFF);
  assert.match(git(project, 'log', '-1'), /gpg: Signature made/);

  rmSync(join(project, '.ai'), { recursive: true });
  state(project, 'restore', RUN);
  assert.deepEqual(readFiles(project), files);
});

test('restores the handoff of the first save when log.showRoot is off', (t) => {
  const { project } = projectWithRun(t);
  state(project, 'save', RUN, HANDOFF);
  rmSync(join(project, '.ai'), { recursive: true });
  git(project, 'config', 'log.showRoot', 'false');
  state(project, 'restore', RUN);
  assert.deepEqual(readFiles(project), files);
});

test('restores each handoff when the push of a save failed, for any name of the work branch', (t) => {
  for (const branch of ['fix/x', 'refactor/x']) {
    const { root, remote, project } = projectWithRun(t);
    git(project, 'switch', '--quiet', '-c', branch);
    const secondHandoff = '.ai/.handoffs/handoff_2_login_timeout.md';
    writeFileSync(join(project, secondHandoff), '# Handoff 2\n');
    stateAt('10:00:00', project, 'save', RUN, HANDOFF);
    git(project, 'remote', 'set-url', '--push', 'origin', join(root, 'missing.git'));
    stateAt('11:00:00', project, 'save', RUN, secondHandoff);
    writeFileSync(join(project, OUTPUT), '# Ground 2\n');
    stateAt('12:00:00', project, 'save', RUN);
    git(project, 'push', '--quiet', remote, branch);

    const second = join(root, 'second');
    git(root, 'clone', '--quiet', remote, second);
    rmSync(join(project, '.ai'), { recursive: true });
    for (const clone of [project, second]) {
      state(clone, 'restore', RUN);
      assert.deepEqual(readFiles(clone), { ...files, [OUTPUT]: '# Ground 2\n' });
      assert.equal(readFileSync(join(clone, secondHandoff), 'utf8'), '# Handoff 2\n');
    }
  }
});

test('the commands that start the script pass bash:destructive-command', () => {
  for (const args of [`save ${RUN} ${HANDOFF}`, `restore ${RUN}`, 'remove-state-commit']) {
    assert.deepEqual(hookRunner('bash:destructive-command')(claudeCall('Bash', { command: `node "${SCRIPT}" ${args}` })), PASS);
  }
});
