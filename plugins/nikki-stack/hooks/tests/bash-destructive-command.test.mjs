import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, test } from 'node:test';
import { claudeCall, claudeConfirm, hookRunner, PASS } from './hook-process.mjs';

const runCommand = (command) => hookRunner('bash:destructive-command')(claudeCall('Bash', { command }));

const FILES = 'permanently delete files and directories';
const UNCOMMITTED = 'discard changes that are not committed';
const REMOTE = 'overwrite the remote branch and remove commits of other people from it';
const confirmed = {
  'rm -rf build': `"rm -rf build" can ${FILES}.`,
  'cd app && sudo rm -r -f dist': `"rm -r -f dist" can ${FILES}.`,
  'git push --force origin feature': `"git push --force origin feature" can ${REMOTE}.`,
  'git push origin +main': `"git push origin +main" can ${REMOTE}.`,
  'git push --force-with-lease origin main': `"git push --force-with-lease origin main" can ${REMOTE}.`,
  'git -C app reset --hard HEAD~3': `"git -C app reset --hard HEAD~3" can ${UNCOMMITTED} and remove commits from the branch.`,
  'git checkout -- src': `"git checkout -- src" can ${UNCOMMITTED}.`,
  'git branch -D old': '"git branch -D old" can delete a branch and lose the commits that are only on it.',
  'bash -lc "git clean -fd"': '"git clean -fd" can permanently delete files that Git does not track.',
  'docker exec db psql -c "DROP TABLE users"': '"DROP TABLE" can permanently delete data from the database.',
  'Remove-Item -Recurse -Force build': `"Remove-Item -Recurse -Force build" can ${FILES}.`,
  'rm -rf build && git stash drop': `"rm -rf build" can ${FILES}. "git stash drop" can permanently delete stashed changes.`,
};
for (const [command, reason] of Object.entries(confirmed)) {
  test(`asks the user to confirm: ${command}`, () => {
    assert.deepEqual(runCommand(command), { ...PASS, stdout: claudeConfirm(reason) });
  });
}

const allowed = [
  'npm test # do not run git reset --hard',
  'rm notes.txt',
  'git push --force-with-lease origin feature',
  'git restore --staged a.txt',
  'git commit -m "explain why rm -rf was removed"',
  "cat > notes.txt <<'EOF'\ngit reset --hard\nEOF",
  'grep -rn "drop table" migrations/',
];
for (const command of allowed) {
  test(`passes: ${command}`, () => assert.deepEqual(runCommand(command), PASS));
}

const sandbox = mkdtempSync(join(tmpdir(), 'nikki-stack-worktree-'));
after(() => rmSync(sandbox, { recursive: true, force: true }));
const main = join(sandbox, 'main');
const worktree = join(sandbox, 'worktree');
const submodule = join(worktree, 'submodule');

function git(...args) {
  const identity = ['-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false'];
  const { status, stderr } = spawnSync('git', [...identity, ...args], { encoding: 'utf8' });
  assert.equal(status, 0, stderr);
}
git('init', '--quiet', main);
git('-C', main, 'commit', '--quiet', '--allow-empty', '-m', 'first');
git('-C', main, 'worktree', 'add', '--quiet', worktree);
mkdirSync(join(worktree, 'app'));
mkdirSync(submodule);
writeFileSync(join(submodule, '.git'), 'gitdir: ../../main/.git/worktrees/worktree/modules/submodule\n');
symlinkSync(main, join(worktree, 'outside'));

function runIn(cwd, command, { tool = 'Bash', harness } = {}) {
  return hookRunner('bash:destructive-command')({ ...claudeCall(tool, { command }), cwd }, harness);
}

const allowedInWorktree = [
  'git reset --hard HEAD~1',
  'git checkout -- .',
  'git restore .',
  'git clean -fd',
  'git rm -r app',
  'git commit --amend --no-edit',
  'rm -rf dist',
  'rm -r -f app/dist build',
  `rm -rf ${worktree}/dist`,
  'rm -rf outside',
  'rm -rf dist 2>/dev/null',
  'rm -rf dist > /dev/null 2>&1',
  'cd app && rm -rf dist',
  'cd app && rm -rf dist && git reset --hard',
  'bash -c "cd app && rm -rf dist"',
];
for (const command of allowedInWorktree) {
  test(`passes in a linked worktree: ${command}`, () => assert.deepEqual(runIn(worktree, command), PASS));
}

test('passes in a subdirectory of a linked worktree', () => {
  assert.deepEqual(runIn(join(worktree, 'app'), 'rm -rf ../build'), PASS);
});

test('passes in a linked worktree where the harness cannot ask', () => {
  assert.deepEqual(runIn(worktree, 'git reset --hard', { harness: 'codex' }), PASS);
});

const stillAsked = [
  'rm -rf .',
  `rm -rf ${worktree}`,
  'rm -rf .git',
  'rm -rf .*',
  'rm -rf ..',
  'rm -rf ../main',
  `rm -rf dist ${main}`,
  'rm -rf outside/',
  'rm -rf outside/notes',
  'rm -rf outside/../notes',
  'rm -rf $BUILD_DIR',
  'rm -rf `pwd`',
  'rm -rf ~/notes',
  'rm -rf {dist,../main}',
  'ls | xargs rm -rf',
  'ls | xargs rm -rf 2>/dev/null',
  'ls | xargs rm -rf dist',
  `cd ${main} && git reset --hard`,
  `pushd ${main}; rm -rf dist`,
  `bash -c "cd ${main} && rm -rf dist"`,
  '(cd app); rm -rf ../dist',
  'cd app && rm -rf ../build',
  'cd && rm -rf dist',
  'cd - && rm -rf dist',
  'cd $HOME && rm -rf dist',
  'cd /tm* && rm -rf dist',
  'cd submodule && git reset --hard',
  'cd outside && git clean -fd',
  `git -C ${main} reset --hard`,
  `git --git-dir=${main}/.git reset --hard`,
  `git --work-tree ${main} checkout -- .`,
  `GIT_DIR=${main}/.git git reset --hard`,
  'git switch --discard-changes main',
  'git branch -D old',
  'git stash drop',
  'git stash clear',
  'git reflog expire --all',
  'git update-ref -d refs/heads/old',
  'git push --force origin feature',
  'psql -c "DROP TABLE users"',
  'git reset --hard && git stash drop',
];
const assertAsks = (result) => assert.match(result.stdout, /"permissionDecision":"ask"/);
for (const command of stillAsked) {
  test(`asks in a linked worktree: ${command}`, () => assertAsks(runIn(worktree, command)));
}

test('asks for PowerShell Remove-Item in a linked worktree', () => {
  for (const command of ['Remove-Item -Recurse -Force dist', 'rm -Recurse -Force dist']) {
    assertAsks(runIn(worktree, command, { tool: 'PowerShell' }));
  }
});

for (const [place, directory] of [['the main checkout', main], ['a submodule', submodule], ['no repository', sandbox]]) {
  test(`asks in ${place}`, () => {
    assertAsks(runIn(directory, 'rm -rf dist'));
    assertAsks(runIn(directory, 'git reset --hard'));
  });
}
