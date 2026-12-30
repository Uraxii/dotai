import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, realpathSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, test } from 'node:test';
import { claudeCall, claudeConfirm, claudeDeny, hookRunner, PASS, runHook } from './hook-process.mjs';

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
for (const directory of ['packages/one', 'dist', 'deep/one', 'chain/b', 'app/[id]/pkg']) {
  mkdirSync(join(worktree, directory), { recursive: true });
}
writeFileSync(join(worktree, 'packages/README'), '');
symlinkSync(main, join(worktree, 'dist/outward'));
symlinkSync(main, join(worktree, 'deep/one/linked'));
symlinkSync('b', join(worktree, 'chain/a'));
symlinkSync(main, join(worktree, 'chain/b/out'));
symlinkSync(main, join(worktree, 'app/[id]/linked'));

function runIn(cwd, command, { tool = 'Bash', harness } = {}) {
  return runHook(harness ?? 'claude', { ...claudeCall(tool, { command }), cwd }, {
    hookId: 'bash:destructive-command',
    env: { HOME: join(sandbox, 'home') },
  });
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
  'rm -rf packages/*/dist',
  'rm -rf packages/*/*/dist',
  'rm -rf packages/**/dist',
  `rm -rf ${worktree}/packages/*/dist`,
  'rm -rf dist/*',
  'rm -rf dist && mv build dist',
  'npm run build && rm -rf public && mv dist public',
  'rm -rf node_modules/pkg && ln -s ../../pkg node_modules/pkg',
  'git mv build b2 && git commit --amend --no-edit',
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
  'rm -rf .GIT',
  'rm -rf .Git/',
  'rm -rf ..',
  'rm -rf ../main',
  `rm -rf dist ${main}`,
  'rm -rf outside/',
  'rm -rf outside/notes',
  'rm -rf outside/../notes',
  `git -C ${main} reset --hard`,
  `git --git-dir=${main}/.git reset --hard`,
  `git --work-tree ${main} checkout -- .`,
  'git switch --discard-changes main',
  'git branch -D old',
  'git stash drop',
  'git stash clear',
  'git reflog expire --all',
  'git update-ref -d refs/heads/old',
  'git push --force origin feature',
  'psql -c "DROP TABLE users"',
  'git reset --hard && git stash drop',
  'rm -rf */dist',
  'rm -rf */',
  'rm -rf **/dist',
  'rm -rf o?tside/notes',
  'rm -rf [o]utside/notes',
  `rm -rf ${worktree}/*/dist`,
  'rm -rf deep/*/*/dist',
  'rm -rf chain/a*/out/notes',
  'rm -rf packages/*/../../dist',
];
const assertAsks = (result) => assert.match(result.stdout, /"permissionDecision":"ask"/);
for (const command of stillAsked) {
  test(`asks in a linked worktree: ${command}`, () => assertAsks(runIn(worktree, command)));
}

const deniedInWorktree = [
  'cd app && npm test && cd .. && rm -rf dist',
  'cd app && cd .. && git reset --hard',
  'rm -rf $DIR',
  'git -C $DIR reset --hard',
  'cd app && cd .. && git -C app reset --hard',
  'ls | xargs rm -rf dist && git stash drop',
  'rm -rf $DIR && psql -c "DROP TABLE users"',
  'rm -rf .*',
  'rm -rf $BUILD_DIR',
  'rm -rf `pwd`',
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
  `GIT_DIR=${main}/.git git reset --hard`,
];
const assertDenies = (result) => assert.match(result.stdout, /"permissionDecision":"deny"/);
for (const command of deniedInWorktree) {
  test(`denies in a linked worktree: ${command}`, () => assertDenies(runIn(worktree, command)));
}

const clearPaths = [
  `cd app && npm test && cd .. && rm -rf ${worktree}/dist`,
  `cd ${main} && rm -rf ${worktree}/dist`,
  `cd $HOME && rm -rf ${worktree}/dist`,
  `git -C ${worktree} reset --hard`,
  `cd app && cd .. && git -C ${worktree}/app clean -fd`,
];
for (const command of clearPaths) {
  test(`passes a full path in a linked worktree: ${command}`, () => assert.deepEqual(runIn(worktree, command), PASS));
}

const askedForFullPath = [
  `cd app && rm -rf ${main}`,
  `cd app && cd .. && rm -rf ${main}/dist`,
  `cd app && cd .. && git -C ${main} reset --hard`,
  `git -C ${submodule} reset --hard`,
  `git -C ${worktree}/outside reset --hard`,
  `git -C ${worktree} -C ${main} reset --hard`,
  `git -C ${worktree} -c core.bare=false reset --hard`,
  `git -C ${worktree} stash drop`,
  'git -C app reset --hard',
];
for (const command of askedForFullPath) {
  test(`asks in a linked worktree: ${command}`, () => assertAsks(runIn(worktree, command)));
}

for (const command of ['cd app && npm test && cd .. && rm -rf dist', 'rm -rf $DIR', 'cd app && cd .. && git reset --hard']) {
  test(`asks in the main checkout: ${command}`, () => assertAsks(runIn(main, command)));
}

const followed = [
  'OUT=dist; rm -rf "$OUT"',
  'OUT=dist; rm -rf ${OUT}',
  'export OUT=dist && rm -rf "$OUT"',
  'A=packages; B="$A/one"; rm -rf "$B"',
  'for d in dist app/dist; do rm -rf "$d"; done',
  'OUT=dist; rm -rf "${OUT:?}"',
  'rm -rf "$PWD/dist"',
  'D=app; cd "$D" && rm -rf dist',
  `D=${worktree}; git -C "$D" reset --hard`,
  'git -C "$PWD" clean -fd',
  "rm -rf '$OUT'",
  'set -euo pipefail\nOUT=dist\nrm -rf "$OUT"/*',
  'OUT=dist; OUT=../main rm -rf "$OUT"',
];
for (const command of followed) {
  test(`follows a variable in a linked worktree: ${command}`, () => assert.deepEqual(runIn(worktree, command), PASS));
}

const followedOutside = [
  'OUT=; rm -rf "$OUT"',
  'OUT=; rm -rf "$OUT/"',
  'OUT=../main; rm -rf "$OUT"',
  'OUT=dist; OUT=../main; rm -rf "$OUT"',
  'D=../main; E=$D; rm -rf $E',
  'for d in dist ../main; do rm -rf "$d"; done',
  'OUT=dist; rm -rf "$OUT/../.."',
  'rm -rf ~/notes',
  'rm -rf ~',
  'rm -rf "$HOME/notes"',
  `D=${main}; git -C "$D" reset --hard`,
  `for D in ${worktree} ${main}; do git -C "$D" reset --hard; done`,
];
for (const command of followedOutside) {
  test(`asks for the value of a variable: ${command}`, () => assertAsks(runIn(worktree, command)));
}

const notFollowed = [
  'rm -rf "$DIR/"',
  'OUT=dist rm -rf "$OUT"',
  'rm -rf "$OUT"; OUT=dist',
  'OUT=$(pwd); rm -rf "$OUT"',
  'OUT=`pwd`; rm -rf "$OUT"',
  'OUT=dist; read OUT; rm -rf "$OUT"',
  'OUT=dist; eval "$X"; rm -rf "$OUT"',
  'OUT=dist; source env.sh; rm -rf "$OUT"',
  'OUT=dist; unset OUT; rm -rf "$OUT/"',
  'rm -rf "$1"',
  'A=(dist); rm -rf "${A[0]}"',
  'OUT=dist; rm -rf "${OUT%/*}"',
  'OUT=dist; rm -rf $OUT:h',
  'if true; then OUT=dist; fi; rm -rf "$OUT"',
  '(OUT=dist); rm -rf "$OUT"',
  'OUT=dist | cat; rm -rf "$OUT"',
  'false && OUT=dist; rm -rf "$OUT"',
  'OUT=dist; for i in 1 2; do rm -rf "$OUT"; OUT=/etc; done',
  'OUT="a b"; rm -rf $OUT',
  'OUT="*"; rm -rf $OUT',
  'cd app && rm -rf "$PWD/dist"',
  'OUT=dist; rm -rf "${OUT:-build}"',
  'OUT=dist; rm -rf "${OUT:-../main}"',
  'set OUT dist; rm -rf $OUT',
  '$OUT = "dist"; rm -rf $OUT',
  `export OUT=dist; bash -c 'rm -rf "$OUT"'`,
  'bash -c "OUT=dist; rm -rf $OUT/"',
];
for (const command of notFollowed) {
  test(`denies a value that is not known: ${command}`, () => assertDenies(runIn(worktree, command)));
}

test('gives an example that passes for a worktree path with spaces', () => {
  const spaced = join(sandbox, 'work tree');
  git('-C', main, 'worktree', 'add', '--quiet', '--detach', spaced);
  const reason = JSON.parse(runIn(spaced, 'rm -rf $DIR').stdout).hookSpecificOutput.permissionDecisionReason;
  const [, example] = reason.match(/for example: (rm -rf "[^"]+")/);
  assert.deepEqual(runIn(spaced, example), PASS);
});

test('gives a variable example that passes', () => {
  const reason = JSON.parse(runIn(worktree, 'rm -rf $DIR').stdout).hookSpecificOutput.permissionDecisionReason;
  const [, example] = reason.match(/for example: (D="[^"]+" && rm -rf "\$D")/);
  assert.deepEqual(runIn(worktree, example), PASS);
});

test('follows no variable in the main checkout', () => assertAsks(runIn(main, 'OUT=dist; rm -rf "$OUT"')));

const root = realpathSync(worktree);
const blocked = (command, advice) => `Blocked: the hook cannot tell which files "${command}" deletes, `
  + `and no part of the command line ran. Your worktree is ${root}. ${advice}`;
const rmAdvice = `Write the full path, for example: rm -rf "${root}/dist". A variable also works in a line of `
  + 'simple commands joined with ";", "&&", or a new line, when the line uses its name only to set and to read it, '
  + `for example: D="${root}/dist" && rm -rf "$D". Do not use a relative path after "cd", braces, or a pattern that starts `
  + 'with "."; name each file.';
const gitAdvice = `Name the directory that you mean, for example: git -C "${root}" reset --hard`;
const HIDDEN_ADVICE = 'Name each target directly, with no "xargs", "GIT_DIR=", or "GIT_WORK_TREE=" in the line.';

// Each pair is a blocked line, and the same line written as the guidance says.
const retries = [
  ['cd app && npm test && cd .. && rm -rf dist', `cd app && npm test && cd .. && rm -rf ${root}/dist`, 'rm -rf dist', rmAdvice],
  ['rm -rf $DIR', `rm -rf ${root}/dist`, 'rm -rf $DIR', rmAdvice],
  ['rm -rf ~/dist {a,b}', `rm -rf ${root}/dist ${root}/a ${root}/b`, 'rm -rf ~/dist {a,b}', rmAdvice],
  ['rm -rf .*', `rm -rf ${root}/.cache`, 'rm -rf .*', rmAdvice],
  ['cd app && cd .. && git reset --hard', `cd app && cd .. && git -C ${root} reset --hard`, 'git reset --hard', gitAdvice],
  ['ls | xargs rm -rf', `ls && rm -rf ${root}/dist`, 'rm -rf', `${rmAdvice} ${HIDDEN_ADVICE}`],
  [`GIT_DIR=${main}/.git git reset --hard`, `git -C ${root} reset --hard`, 'git reset --hard', `${gitAdvice} ${HIDDEN_ADVICE}`],
];
for (const [line, retry, command, advice] of retries) {
  test(`gives guidance that passes on the retry: ${line}`, () => {
    assert.deepEqual(runIn(worktree, line), { ...PASS, stdout: claudeDeny(blocked(command, advice)) });
    assert.deepEqual(runIn(worktree, retry), PASS);
  });
}

const moveAdvice = 'Run the delete and "ln" or "mv" in separate command lines, and keep their order.';

test('tells the agent to keep the order of a move and a delete', () => {
  assert.deepEqual(runIn(worktree, 'mv build fresh && rm -rf fresh/x'),
    { ...PASS, stdout: claudeDeny(blocked('rm -rf fresh/x', moveAdvice)) });
});

test('quotes only the delete that follows the move', () => {
  assert.deepEqual(runIn(worktree, 'rm -rf a && mv b a && rm -rf a/x'),
    { ...PASS, stdout: claudeDeny(blocked('rm -rf a/x', moveAdvice)) });
});

test('gives both advices for an unknown path after a move', () => {
  assert.deepEqual(runIn(worktree, 'mv a b && rm -rf $DIR'),
    { ...PASS, stdout: claudeDeny(blocked('rm -rf $DIR', `${rmAdvice} ${moveAdvice}`)) });
});

test('gives Codex and Devin the same guidance as a deny', () => {
  const reason = blocked('rm -rf $DIR', rmAdvice);
  const codex = runIn(worktree, 'rm -rf $DIR', { harness: 'codex' });
  assert.deepEqual(codex, { ...PASS, stdout: claudeDeny(reason) });
  const devin = runIn(worktree, 'rm -rf $DIR', { tool: 'exec', harness: 'devin' });
  assert.deepEqual(devin, { ...PASS, stdout: `${JSON.stringify({ decision: 'block', reason })}\n` });
});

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

test('reads glob characters in the working directory as plain text', () => {
  assertAsks(runIn(join(worktree, 'app/[id]'), 'rm -rf */dist'));
});

const findPasses = [
  "find dist -name '*.map' -delete",
  'find dist -delete',
  'find -H dist -delete',
  'find -O3 -D exec dist app -delete',
  "find . -name '*.pyc' -delete",
  "find -name '*.pyc' -delete",
  'find . -type d -name __pycache__ -exec rm -rf {} +',
  `find ${worktree} -type d -empty -delete`,
  "find . -name '*.orig' -exec /bin/rm {} \\;",
  'D=dist; find "$D" -delete',
  'for d in dist app; do find "$d" -delete; done',
  'find outside -delete',
  'find dist -exec rm -f {} \';\'',
  `find ${main} -name x`,
  `find ${main} -exec grep -l foo {} \\;`,
  `find ${main} -name '-delete'`,
  `find -L ${main} -exec grep -l rm {} +`,
];
for (const command of findPasses) {
  test(`passes a find in a linked worktree: ${command}`, () => assert.deepEqual(runIn(worktree, command), PASS));
}

const findAsked = [
  `find ${main} -name x -delete`,
  `find dist ${main} -delete`,
  `find ${main} -exec rm {} \\;`,
  `find ${main} -execdir rm -f {} ';'`,
  `find ${main} -exec sudo /bin/rm {} +`,
  `find -P -O3 -D exec ${main} -delete`,
  'find .. -name x -delete',
  'find outside/ -name x -delete',
  'find -H outside -name x -delete',
  'find -L . -name x -delete',
  'find dist -follow -delete',
  'find . -delete',
  'find -delete',
  'find . -type f -delete',
  'find . -mindepth 1 -delete',
  "find . ! -name '.git' -delete",
  "find . -not -path './.git/*' -delete",
  'find . -delete -name x',
  'find . -name .git -prune -o -exec rm -rf {} +',
  'find .git -name x -delete',
  `find dist -exec rm {} \\; ; rm -rf ${main}/x`,
  `find dist -exec rm {} ';' ; rm -rf ${main}/x`,
];
for (const command of findAsked) {
  test(`asks for a find in a linked worktree: ${command}`, () => assertAsks(runIn(worktree, command)));
}

const findDenied = [
  'find $UNKNOWN -delete',
  'find "$UNKNOWN" -exec rm -rf {} +',
  `cd ${main} && find . -name x -exec rm -rf {} +`,
  'mv build fresh && find fresh -delete',
];
for (const command of findDenied) {
  test(`denies a find in a linked worktree: ${command}`, () => assertDenies(runIn(worktree, command)));
}

for (const [place, directory] of [['the main checkout', main], ['no repository', sandbox]]) {
  test(`asks for a find that deletes in ${place}`, () => {
    assert.deepEqual(runIn(directory, 'find dist -name x -delete'),
      { ...PASS, stdout: claudeConfirm(`"find dist -name x -delete" can ${FILES}.`) });
  });
}

const findAdvice = `Write the full path, for example: find "${root}/dist" -name "*.log" -delete. A variable also works `
  + 'in a line of simple commands joined with ";", "&&", or a new line, when the line uses its name only to set and '
  + `to read it, for example: D="${root}/dist" && find "$D" -name "*.log" -delete. Do not use a relative start path `
  + 'after "cd", or a start path with braces or a pattern that starts with ".".';

test('gives find guidance with examples that pass', () => {
  const result = runIn(worktree, 'find $DIR -delete');
  assert.deepEqual(result, { ...PASS, stdout: claudeDeny(blocked('find $DIR -delete', findAdvice)) });
  assert.deepEqual(runIn(worktree, `find "${root}/dist" -name "*.log" -delete`), PASS);
  assert.deepEqual(runIn(worktree, `D="${root}/dist" && find "$D" -name "*.log" -delete`), PASS);
});

test('gives both path advices for an unclear rm and find', () => {
  assert.deepEqual(runIn(worktree, 'rm -rf $A; find $B -delete'), {
    ...PASS,
    stdout: claudeDeny(blocked('rm -rf $A" and "find $B -delete', `${rmAdvice} ${findAdvice}`)),
  });
});

// A command goes on after an unquoted `$(...)`, so a word that decides can come after it.
const afterSubstitution = [
  'find $(go env GOCACHE) -type f -delete',
  "find $(npm root -g) -maxdepth 1 -name 'x*' -exec rm -rf {} +",
  "find $(python3 -c 'import site; print(site.getsitepackages()[0])') -name '*.pyc' -delete",
  "find $(pwd)/.. -name '*.log' -delete",
  `find $(dirname ${worktree}) -name node_modules -type d -prune -exec rm -rf {} +`,
  'find $(dirname $(pwd)) -delete',
  'git -C $(pwd) reset --hard',
  'git -C $(pwd)/app clean -fd',
  'rm $(cat list) -rf',
  'rm -rf $(cat list) && echo done',
];
for (const command of afterSubstitution) {
  test(`reads past a substitution: ${command}`, () => {
    assertDenies(runIn(worktree, command));
    assertAsks(runIn(main, command));
  });
}

const askedAfterSubstitution = [
  `find ${main} -user $(whoami) -delete`,
  `find ${main} -name x -mtime +$((7*2)) -delete`,
  `find $(rm -rf ${main}/x) -name y`,
  'git push origin $(git branch --show-current) --force',
];
for (const command of askedAfterSubstitution) {
  test(`asks after a substitution: ${command}`, () => assertAsks(runIn(worktree, command)));
}

// The words after the substitution must not take away what the words before it show.
test('still asks in the main checkout for a restore before a substitution', () => {
  assertAsks(runIn(main, 'git restore $(cat list) --staged'));
});

for (const command of ['find $(npm root -g) -name x', `echo $(find ${main} -name x)`]) {
  test(`passes a find that deletes nothing: ${command}`, () => assert.deepEqual(runIn(worktree, command), PASS));
}

test('shows a substitution in the guidance for find', () => {
  assert.deepEqual(runIn(worktree, 'find $(go env GOCACHE) -delete'),
    { ...PASS, stdout: claudeDeny(blocked('find $(...) -delete', findAdvice)) });
});

test('does not let a skipped Git hook pass after a substitution', () => {
  const result = hookRunner('bash:skip-git-hooks')(claudeCall('Bash', { command: 'git commit -m $(cat msg) --no-verify' }));
  assert.match(result.stdout, /"permissionDecision":"deny"/);
});

for (const tests of ['-type d -name node_modules', '-name node_modules -type d', '-name node_modules']) {
  const command = `find . ${tests} -prune -exec rm -rf {} +`;
  test(`passes a find that prunes what it deletes: ${command}`, () => assert.deepEqual(runIn(worktree, command), PASS));
}

for (const command of [
  'find . -name node_modules -prune -o -type f -delete',
  'find . \\( -name node_modules -prune \\) -o -delete',
  'find . -name node_modules -prune -exec true \\; -o -delete',
]) {
  test(`asks for a find that deletes what it did not prune: ${command}`, () => assertAsks(runIn(worktree, command)));
}

test('decides about a long line with many substitutions', () => {
  for (const command of [
    `find ${'$('.repeat(20_000)}x${')'.repeat(20_000)} -delete`,
    `find ${'$(a) '.repeat(9_000)}-delete`,
    `${'find $(a) -delete; '.repeat(2_500)}`,
  ]) assert.match(runIn(main, command).stdout, /"permissionDecision":"ask"/, command.slice(0, 40));
});
