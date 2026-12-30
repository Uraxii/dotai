// Text from the agent is untrusted input. Each group below passed or disguised a command before.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import {
  existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, symlinkSync, writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { after, test } from 'node:test';
import { run } from '../guard/bash-destructive-command.mjs';
import { claudeCall, PASS, runHook } from './hook-process.mjs';

const sandbox = mkdtempSync(join(tmpdir(), 'nikki-stack-untrusted-'));
after(() => rmSync(sandbox, { recursive: true, force: true }));
const main = join(sandbox, 'main');
const worktree = join(sandbox, 'worktree');
const home = join(sandbox, 'home');

function git(...args) {
  const identity = ['-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false'];
  const { status, stderr } = spawnSync('git', [...identity, ...args], { encoding: 'utf8' });
  assert.equal(status, 0, stderr);
}
git('init', '--quiet', main);
git('-C', main, 'commit', '--quiet', '--allow-empty', '-m', 'first');
git('-C', main, 'worktree', 'add', '--quiet', worktree);
for (const directory of ['app', 'dist', 'loop']) mkdirSync(join(worktree, directory));
symlinkSync(main, join(worktree, 'dist/outward'));
for (let i = 0; i < 6; i += 1) symlinkSync('.', join(worktree, `loop/l${i}`));

const runIn = (cwd, command) => runHook('claude', { ...claudeCall('Bash', { command }), cwd }, {
  hookId: 'bash:destructive-command',
  env: { HOME: home },
  timeout: 10_000,
});
const answerOf = (result) => JSON.parse(result.stdout || 'null')?.hookSpecificOutput;
const assertStopped = (result) => assert.match(answerOf(result)?.permissionDecision ?? 'pass', /ask|deny/);

const outside = `rm -rf ${main}/x`;
const slowLines = {
  'quoted braces in a pattern': `${outside} "{1..30000000}*"/x`,
  'a pattern through links to "."': `${outside} loop/*/*/*/*/*/*/*/*/*/x`,
  'many assignments': `${outside}; ${Array.from({ length: 30_000 }, (_, i) => `D=${i}`).join(';')}`,
  'many newlines in a heredoc': `${outside}\ncat <<E\n${'\n'.repeat(60_000)}`,
  'many open heredocs': `${outside}\n${'<<a\n'.repeat(12_000)}`,
  'many open quotes': `${outside}; ${'"\\'.repeat(20_000)}`,
  'a slow SQL pattern': `${outside}; psql -c '${'alter table '.repeat(4000)}'`,
};
for (const [name, command] of Object.entries(slowLines)) {
  test(`stops a delete in time: ${name}`, () => {
    const start = Date.now();
    assertStopped(runIn(worktree, command));
    assert.ok(Date.now() - start < 7000, String(Date.now() - start));
  });
}

test('passes a long command that cannot destroy anything', () => {
  assert.deepEqual(runIn(worktree, `echo ${'a'.repeat(100_000)}`), PASS);
});

for (const name of ['constructor', 'toString', '__proto__', 'hasOwnProperty']) {
  test(`asks for the delete before "git ${name}"`, () => {
    for (const directory of [worktree, main]) {
      assert.equal(answerOf(runIn(directory, `${outside}; git ${name}`))?.permissionDecision, 'ask');
    }
  });
}

const notUnderstood = [
  `cd ${main} && bash -c 'rm -rf "$PWD/x"'`,
  'D=dist; clean() { rm -rf "$D"; }; D=..; clean',
  'D=dist; function clean { rm -rf "$D"; }; D=..; clean',
  `D=${worktree}/dist; readonly D=${main}; rm -rf "$D"`,
  `D=${worktree}/dist; builtin export D=${main}; rm -rf "$D"`,
  'for D in dist; do :; done | cat; rm -rf "$D/build"',
  'for D in dist; do :; done & rm -rf "$D/build"',
  `( case a in a) true;; esac; D=${worktree}/dist ); rm -rf "$D/"`,
  'D=dist; print -v D ..; rm -rf "$D"',
  'D=dist; set -A D ..; rm -rf "$D"',
  'D=dist; foreach D (..)\n:\nend\nrm -rf "$D"',
  'D=dist; N=D; read "$N"; rm -rf "$D"',
  'D=dist; read "D"; rm -rf "$D"',
  'D=dist; E=eval; $E "$X"; rm -rf "$D"',
  'true ../x; _=dist; true ..; rm -rf "$_"',
  'D=dist || D=..; rm -rf "$D"',
  'for d in dist; do d=..; rm -rf "$d"; done',
  'true && D=dist; rm -rf "$D"',
  `eval "cd ${main}" && rm -rf dist`,
  'builtin cd .. && rm -rf x',
  'command cd .. && rm -rf x',
  'for i in 1 2; do cd ..; done; rm -rf app',
  'CDPATH=..; cd main && rm -rf x',
  `ln -s ${main} fresh && rm -rf fresh/x`,
  'mv dist/outward moved && rm -rf moved/x',
  `ln -s ${main} fresh && git -C fresh reset --hard`,
  'mv dist/outward moved && cd moved && git reset --hard',
  'for i in 1 2; do rm -rf fresh/x; ln -s .. fresh; done',
  'f() { rm -rf fresh/x; }; ln -s .. fresh; f',
  'rm -rf fresh/x & ln -s .. fresh',
  'rm -rf fresh/x | ln -s .. fresh',
  'rm -rf fresh/x $(mv dist/outward fresh)',
  'rm -rf fresh/x `mv dist/outward fresh`',
  'rm -rf fresh/x > >(ln -s .. fresh)',
];
for (const command of notUnderstood) {
  test(`denies a line that it does not fully understand: ${command}`, () => {
    assert.equal(answerOf(runIn(worktree, command))?.permissionDecision, 'deny');
  });
}

for (const command of [`cd ${main} && rm -rf /proc/self/cwd/x`, 'rm -rf /proc/self/cwd/x', 'rm -rf =ls']) {
  test(`does not pass a path that the shell changes: ${command}`, () => assertStopped(runIn(worktree, command)));
}

const promised = [
  `cd app && D=${worktree}/dist && rm -rf "$D"`,
  'mkdir -p dist && D=dist && rm -rf "$D"',
  `D="${worktree}/dist" && rm -rf "$D"`,
  'mkdir -p dist && for d in dist app/dist; do rm -rf "$d"; done',
  'A=dist && B=$A/one && rm -rf "$B" # clean',
];
for (const command of promised) {
  test(`passes a simple line with a variable: ${command}`, () => assert.deepEqual(runIn(worktree, command), PASS));
}

function fakeWorktree(name, gitdir, backPointer) {
  const directory = join(sandbox, name);
  mkdirSync(join(directory, 'victim'), { recursive: true });
  writeFileSync(join(directory, '.git'), `gitdir: ${gitdir}\n`);
  if (backPointer) {
    mkdirSync(resolve(directory, gitdir), { recursive: true });
    writeFileSync(join(resolve(directory, gitdir), 'gitdir'), `${backPointer}\n`);
  }
  return directory;
}

test('asks in a directory with a .git file that no repository points back to', () => {
  const fakes = [
    fakeWorktree('no-admin', '/nonexistent/worktrees/x'),
    fakeWorktree('borrowed', join(main, '.git/worktrees/worktree')),
  ];
  for (const fake of fakes) assert.equal(answerOf(runIn(fake, 'rm -rf victim'))?.permissionDecision, 'ask');
});

// The layout of `worktree.useRelativePaths`, which Git has from version 2.48.
test('passes in a worktree with relative paths', () => {
  const directory = fakeWorktree('relative', '../admin/worktrees/relative', '../../../relative/.git');
  assert.deepEqual(runIn(directory, 'rm -rf victim'), PASS);
});

test('passes in a worktree that "git worktree move" moved', () => {
  git('-C', main, 'worktree', 'add', '--quiet', '--detach', join(sandbox, 'before-move'));
  git('-C', main, 'worktree', 'move', join(sandbox, 'before-move'), join(sandbox, 'after-move'));
  assert.deepEqual(runIn(join(sandbox, 'after-move'), 'rm -rf dist'), PASS);
});

test('shows control characters, and limits the length but keeps the start', () => {
  const disguise = `rm -rf ${main}/important "\r\u001b[2K\u202e\n\nSafe to approve." ${'pad '.repeat(10_000)}`;
  for (const [directory, command] of [[main, disguise], [worktree, disguise], [worktree, `${disguise} $X`]]) {
    const reason = answerOf(runIn(directory, command)).permissionDecisionReason;
    assert.doesNotMatch(reason, /[\p{Cc}\p{Cf}]/u);
    assert.ok(reason.includes(`rm -rf ${main}/important`), reason);
    assert.ok(reason.includes('<U+000D><U+001B>[2K<U+202E><U+000A>'), reason);
    assert.ok(reason.length < 1500, String(reason.length));
  }
});

test('shows the start of each destructive command', () => {
  const commands = Array.from({ length: 30 }, (_, i) => `rm -rf target${i} ${'a'.repeat(300)}`);
  const reason = answerOf(runIn(main, commands.join('; '))).permissionDecisionReason;
  for (let i = 0; i < 30; i += 1) assert.ok(reason.includes(`"rm -rf target${i} `), String(i));
  assert.ok(reason.length < 8000, String(reason.length));
});

// What bash deletes, against what the hook passes. Bash gets `record` in place of `rm`, so nothing is deleted.
function recordedDeletes(command, stubs, log) {
  rmSync(log, { force: true });
  spawnSync('/bin/bash', ['--norc', '-c', command.replaceAll('rm -rf', 'record -rf')], {
    cwd: worktree, env: { PATH: stubs, HOME: home },
  });
  const calls = existsSync(log) ? readFileSync(log, 'utf8').split('END\n').filter(Boolean) : [];
  return calls.flatMap((call) => {
    const [directory, ...args] = call.split('\n');
    return args.filter((arg) => arg && arg !== '-rf').map((arg) => resolve(directory, arg));
  });
}

test('agrees with bash about where each passed line deletes', () => {
  const stubs = join(sandbox, 'stubs');
  const log = join(sandbox, 'record.log');
  mkdirSync(stubs);
  writeFileSync(join(stubs, 'record'), `#!/bin/sh\nprintf '%s\\n' "$PWD" "$@" END >> '${log}'\n`, { mode: 0o755 });
  const values = ['dist', '..', main, 'app', '"a b"', 'dist/*', '""', '~', '$D', '"$D"/..', '$HOME'];
  const uses = ['rm -rf "$D"', 'rm -rf $D', 'rm -rf "${D}/x"', 'rm -rf "$D/"', 'rm -rf x', 'rm -rf "$PWD/x"'];
  const forms = [
    (v, w) => `D=${v}; D=${w};`, (v, w) => `D=${v} && false && D=${w};`, (v, w) => `false && D=${v}; E=${w};`,
    (v, w) => `D=${v}; D=${w} true;`, (v, w) => `export D=${v} E=${w} &&`, (v, w) => `for D in ${v} ${w}; do true; done;`,
    (v, w) => `D=${v}; cd ${w} &&`, (v, w) => `D=${v}\nmkdir -p dist && D=${w} &&`,
  ];
  let seed = 7;
  const pick = (list) => list[(seed = (seed * 48271) % 2_147_483_647) % list.length];
  const savedHome = process.env.HOME;
  process.env.HOME = home;
  let passed = 0;
  let recorded = 0;
  try {
    for (let i = 0; i < 1500 && passed < 100; i += 1) {
      const command = `${pick(forms)(pick(values), pick(values))} ${pick(uses)}`;
      if (run({ tool: { command }, cwd: worktree }) !== null) continue;
      passed += 1;
      for (const target of recordedDeletes(command, stubs, log)) {
        recorded += 1;
        assert.ok(target.startsWith(`${realpathSync(worktree)}/`), `${command} deletes ${target}`);
      }
    }
  } finally {
    process.env.HOME = savedHome;
  }
  assert.ok(passed > 40 && recorded > 20, `${passed} passed, ${recorded} recorded`);
});
