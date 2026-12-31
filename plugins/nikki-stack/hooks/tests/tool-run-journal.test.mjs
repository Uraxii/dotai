import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chownSync, existsSync, mkdirSync, readFileSync, readdirSync, symlinkSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { hookRunner, PASS, temporaryDirectory } from './hook-process.mjs';

const RUN = '2026-12-25-1405-fix-defect-login-timeout';
const posixOnly = { skip: process.platform === 'win32' && 'needs links and FIFOs' };

function startRun(project, name = RUN) {
  const pipelines = join(project, '.ai', 'pipelines');
  const runDirectory = join(pipelines, name);
  mkdirSync(runDirectory, { recursive: true });
  writeFileSync(join(pipelines, 'active'), `${name}\n`);
  return runDirectory;
}

function lines(directory) {
  return readFileSync(join(directory, 'tools.jsonl'), 'utf8').trimEnd().split('\n').map((line) => {
    const { time, ...rest } = JSON.parse(line);
    assert.match(time, /^\d{4}-\d\d-\d\dT[\d:.]+Z$/);
    return rest;
  });
}

const call = (cwd, name, input, more) => ({ session_id: 's1', cwd, tool_name: name, tool_input: input, ...more });
const journal = (temporary, event = 'post-tool') => hookRunner('tool:run-journal', temporary, event);

/** The targets that the journal keeps for these calls of one harness. */
function targetsOf(t, calls, harness = 'claude', event = 'post-tool') {
  const directory = temporaryDirectory(t);
  for (const [name, input, more] of calls) {
    assert.deepEqual(journal(directory, event)(call(directory, name, input, more), harness), PASS);
  }
  return lines(join(directory, 'nikki-stack')).map(({ target }) => target);
}

test('writes one line for each tool call in the folder of the active run', (t) => {
  const project = temporaryDirectory(t);
  const temporary = temporaryDirectory(t);
  const runDirectory = startRun(project);
  const subfolder = join(project, 'src', 'deep');
  mkdirSync(subfolder, { recursive: true });

  assert.deepEqual(journal(temporary)(call(subfolder, 'Bash', { command: 'npm test\nnpm publish' })), PASS);
  assert.deepEqual(journal(temporary, 'post-tool-failure')(call(project, 'Write', { file_path: 'a.js', content: 'FILE TEXT' }, { agent_id: 'a1' })), PASS);

  assert.deepEqual(lines(runDirectory), [
    { session: 's1', agent: null, tool: 'Bash', target: 'npm test npm publish', result: 'ok' },
    { session: 's1', agent: 'a1', tool: 'Write', target: join(project, 'a.js'), result: 'failed' },
  ]);
  assert.deepEqual(Object.keys(JSON.parse(readFileSync(join(runDirectory, 'tools.jsonl'), 'utf8').split('\n')[0])),
    ['time', 'session', 'agent', 'tool', 'target', 'result']);
  assert.equal(existsSync(join(temporary, 'nikki-stack')), false);
});

test('reads the result and the agent of each harness', (t) => {
  const directory = temporaryDirectory(t);
  const devin = (success) => call(directory, 'exec', { command: 'ls' }, { tool_response: { success } });
  const copilot = { sessionId: 's1', cwd: directory, toolName: 'bash', toolArgs: { command: 'ls' } };
  journal(directory)(devin(true), 'devin');
  journal(directory)(devin(false), 'devin');
  journal(directory)(devin(undefined), 'devin');
  journal(directory)(copilot, 'copilot');
  journal(directory, 'post-tool-failure')(copilot, 'copilot');
  journal(directory)(call(directory, 'Bash', { command: 'ls' }, { agent_id: 'c1' }), 'codex');
  assert.deepEqual(lines(join(directory, 'nikki-stack')).map(({ agent, target, result }) => [agent, target, result]), [
    [null, 'ls', 'ok'], [null, 'ls', 'failed'], [null, 'ls', 'unknown'],
    [null, 'ls', 'ok'], [null, 'ls', 'failed'], ['c1', 'ls', 'unknown'],
  ]);
});

test('keeps a path or a short field as the target, never a prompt or file text', (t) => {
  assert.deepEqual(targetsOf(t, [
    ['Read', { file_path: '/w/a' }],
    ['MultiEdit', { file_path: '/w/b', edits: [{ old_string: 'OLD', new_string: 'NEW' }] }],
    ['NotebookEdit', { notebook_path: '/w/n.ipynb', new_source: 'TEXT' }],
    ['Grep', { pattern: 'needle', path: '/w' }],
    ['WebFetch', { url: 'https://example.com/x', prompt: 'PROMPT' }],
    ['WebSearch', { query: 'node streams' }],
    ['Skill', { skill: 'pipeline', args: 'ARGS' }],
    ['Agent', { description: 'DESCRIPTION', prompt: 'PROMPT', subagent_type: 'explorer' }],
    ['SendMessage', { to: 'x', message: 'MESSAGE' }],
    ['mcp__x__y', { path: 7, content: 'TEXT' }],
    ['Grep', { pattern: 'x'.repeat(1000) }],
  ]), ['/w/a', '/w/b', '/w/n.ipynb', 'needle', 'https://example.com/x', 'node streams', 'pipeline', 'explorer', null, null, 'x'.repeat(300)]);
});

test('keeps the paths of a patch, not its text', (t) => {
  const patch = '*** Begin Patch\n*** Add File: /w/a\n+TEXT\n*** Delete File: /w/b\n*** End Patch';
  assert.deepEqual(targetsOf(t, [['apply_patch', { command: patch }]], 'codex'), ['/w/a, /w/b']);
});

test('a failed Devin call keeps its command or its path, but no patch', (t) => {
  const failed = { tool_response: { success: false } };
  assert.deepEqual(targetsOf(t, [
    ['exec', { command: 'npm test' }, failed],
    ['edit', { file_path: '/w/a', old_string: 'OLD', new_string: 'NEW' }, failed],
    ['apply_patch', { command: '*** Begin Patch\n+TEXT\n*** End Patch' }, failed],
    ['apply_patch', { patch: '*** Begin Patch\n+TEXT\n*** End Patch' }, failed],
  ], 'devin'), ['npm test', '/w/a', null, null]);
});

const secretCommands = [
  ['TOKEN=abc123 npm publish', '[secret] npm publish'],
  ['export API_KEY: abc123', 'export [secret]'],
  ['curl -H "Authorization: Bearer abc.def" x', 'curl -H "[secret]" x'],
  ['curl -H "Authorization: token abc123" x', 'curl -H "[secret]" x'],
  ["curl -H 'authorization:abc123' x", "curl -H '[secret]' x"],
  ['echo Basic dXNlcjpwYXNz', 'echo [secret]'],
  ['curl "https://h/x?token=abc123" -o f', 'curl "https://h/x?[secret]" -o f'],
  ['git clone https://me:hunter2@h/r', 'git clone https://[secret]@h/r'],
  ['echo ghp_abcdefghij0123456789', 'echo [secret]'],
  ['curl -u me:hunter2 x', 'curl -u [secret] x'],
  ['curl -ume:hunter2 x', 'curl -u[secret] x'],
  ['curl -sSu me:hunter2 x', 'curl -sSu [secret] x'],
  ['curl --user me:hunter2 x', 'curl --user [secret] x'],
  ['curl --user=me:hunter2 x', 'curl --user=[secret] x'],
  ['curl -u "me:two words" x', 'curl -u [secret] x'],
  ["curl -u me:'two words' x", 'curl -u [secret] x'],
  ['curl -U me:hunter2 x', 'curl -U [secret] x'],
  ['git push -u origin main', 'git push -u origin main'],
  ['PASSWD=hunter2 run', '[secret] run'],
  ["PGPASSWORD='a b' psql", 'PG[secret] psql'],
  ["PGPASSWORD=$'a b' psql", 'PG[secret] psql'],
  ['docker run -e "DB_PASSWORD=two words" x', 'docker run -e "[secret]" x'],
  ['{"password": "two words"}', '{"[secret]'],
  ['mysql --password "two words" db', 'mysql --password [secret] db'],
  ["mysql --password 'two words' db", 'mysql --password [secret] db'],
  ['mysql --password="two words" db', 'mysql --[secret] db'],
  ['sh -c "x --password \\"two words\\""', 'sh -c "x --password [secret]'],
  ['x --token \\\n  "two words"', 'x --token [secret]'],
  ['x --api-key abc123', 'x --api-key [secret]'],
  ['x --password "never closed', 'x --password [secret]'],
];

test('hides each form of secret that it knows', (t) => {
  const targets = targetsOf(t, secretCommands.map(([command]) => ['Bash', { command }]));
  assert.deepEqual(targets, secretCommands.map(([, target]) => target));
});

test('replaces the text of a heredoc or a here-string with a marker', (t) => {
  const commands = [
    'cat > f <<EOF\nFILE TEXT\nEOF\nls',
    "cat <<'END X' > f\n  END X\nFILE TEXT\nEND X",
    'cat <<-EOF\n\tFILE TEXT\n\tEOF\nls',
    'git commit -m "$(cat <<"EOF"\nFILE TEXT\nEOF\n)"',
    'a <<A <<\\B\nFILE TEXT\nA\nFILE TEXT\nB\nls',
    'cat <<EOF\nFILE TEXT never closed',
    "$x = @'\nFILE TEXT\n'@\nls",
    '$x = @"\r\nFILE TEXT\r\n"@ | Out-File f\r\n',
    'cat <<< word; echo $((1<<2))\nls',
  ];
  assert.deepEqual(targetsOf(t, commands.map((command) => ['Bash', { command }])), [
    'cat > f <<EOF [file text] EOF ls',
    "cat <<'END X' > f [file text] END X",
    'cat <<-EOF [file text] EOF ls',
    'git commit -m "$(cat <<"EOF" [file text] EOF )"',
    'a <<A <<\\B [file text] A [file text] B ls',
    'cat <<EOF FILE TEXT never closed',
    "$x = @' [file text] '@ ls",
    '$x = @" [file text] "@ | Out-File f ',
    'cat <<< word; echo $((1<<2)) ls',
  ]);
});

test('ends a heredoc at a line that also closes a quote or a substitution', (t) => {
  const commands = [
    'ssh h "cat > app.conf <<EOF\nFILE TEXT\nEOF" && ls',
    "docker exec x sh -c 'cat > /etc/f <<EOF\nFILE TEXT\nEOF'",
    'git commit -m "$(cat <<\'EOF\'\nFILE TEXT\nEOF)"',
    'ssh h "cat > f <<\\"EOF\\"\nFILE TEXT\nEOF\n"',
    "sh -c 'cat <<'\\''END X'\\'' > f\nFILE TEXT\nEND X'",
    'ssh h "cat <<-EOF\n\tFILE TEXT\n\tEOF"',
    'cat <<EOF\nEOFS FILE TEXT\nEOF\nls',
  ];
  assert.deepEqual(targetsOf(t, commands.map((command) => ['Bash', { command }])), [
    'ssh h "cat > app.conf <<EOF [file text] EOF" && ls',
    "docker exec x sh -c 'cat > /etc/f <<EOF [file text] EOF'",
    'git commit -m "$(cat <<\'EOF\' [file text] EOF)"',
    'ssh h "cat > f <<\\"EOF\\" [file text] EOF "',
    "sh -c 'cat <<'\\''END X'\\'' > f [file text] END X'",
    'ssh h "cat <<-EOF [file text] EOF"',
    'cat <<EOF [file text] EOF ls',
  ]);
});

test('hides a value of adjacent quoted and bare pieces', (t) => {
  const commands = [
    ["x --password 'it'\\''SEKRIT two'", 'x --password [secret]'],
    ['x --password ab\\"SEKRIT', 'x --password [secret]'],
    ['x --password a&SEKRIT', 'x --password [secret]'],
    ["TOKEN='it'\\''SEKRIT two'", '[secret]'],
    ['TOKEN="a"SEKRIT run', '[secret] run'],
    ['echo "token="SENTINEL99""', 'echo "[secret]'],
    ["curl -d 'password='SENTINEL99 http://x", "curl -d '[secret]"],
    ["authorization=ab'SEKRIT two' x", 'authorization=[secret] x'],
    ["echo Bearer ab'SEKRIT two' x", 'echo [secret] x'],
    ['curl -d "{\\"password\\":\\"FAKEPW\\"}"', 'curl -d "{\\"[secret]"'],
    ['curl -d "{\\"password\\": \\"two FAKEPW\\"}"', 'curl -d "{\\"[secret]"'],
    ['curl -H "X-Api-Key: SEKRIT two" x', 'curl -H "[secret]" x'],
    ['authorization: token: SEKRIT', 'authorization: [secret]'],
    ['curl -u https://me:pw&SEKRIT@h', 'curl -u [secret]@h'],
    ['echo Bearer https://me:pw&SEKRIT@h', 'echo [secret]@h'],
    // One pattern must not take the name that a different pattern needs.
    ['echo authorization: cmd --token SEKRIT', 'echo authorization: [secret] [secret]'],
    ['x --token: basic SEKRIT', 'x --[secret]'],
    ['token: "a"password: SEKRIT', '[secret]'],
    ['x --token Bearer a&SEKRIT', 'x --token [secret]'],
    ['x --token X-Api-Key: a&SEKRIT', 'x --token [secret]'],
    ["TOKEN='it'\\'' SEKRIT two'", '[secret]'],
    ['TOKEN=" SEKRIT two" run', '[secret] run'],
  ];
  assert.deepEqual(targetsOf(t, commands.map(([command]) => ['Bash', { command }])), commands.map(([, target]) => target));
});

test('drops the last word of a command that was cut, so no half URL stays', (t) => {
  const url = 'git clone https://me:hunter2';
  const command = `TOKEN=${'a'.repeat(10_000 - 'TOKEN= '.length - url.length)} ${url}@h/r`;
  assert.deepEqual(targetsOf(t, [['Bash', { command }]]), ['[secret] git clone ']);
});

test('keeps the lines after a << that has no end line', (t) => {
  const commands = ['echo "<<x"\nls', 'echo $((x<<y))\nrm f', 'echo "<<x"; cat <<EOF\nFILE TEXT\nEOF'];
  assert.deepEqual(targetsOf(t, commands.map((command) => ['Bash', { command }])), [
    'echo "<<x" ls',
    'echo $((x<<y)) rm f',
    'echo "<<x"; cat <<EOF [file text] EOF',
  ]);
});

test('replaces the text of a heredoc that the cut left open', (t) => {
  const command = `cat <<EOF\n${'FILE TEXT\n'.repeat(2000)}EOF`;
  assert.deepEqual(targetsOf(t, [['Bash', { command }]]), ['cat <<EOF [file text]']);
});

test('reads a heredoc delimiter of punctuation', (t) => {
  const commands = ['cat <<! > f\nFILE TEXT\n!', 'cat <<%%\nFILE TEXT\n%%', 'cat <<-@end; ls\n\tFILE TEXT\n\t@end'];
  assert.deepEqual(targetsOf(t, commands.map((command) => ['Bash', { command }])), [
    'cat <<! > f [file text] !',
    'cat <<%% [file text] %%',
    'cat <<-@end; ls [file text] @end',
  ]);
});

test('no pattern is slow on a hostile command', { timeout: 60_000 }, (t) => {
  const parts = ['token', '://a:', '-u', ' -u', '"', '\\"', "a='", '<<A ', 'sk-', 'authorization: ', 'bearer ', '\\\n', '"token', '--password ',
    '"', "'", '\\', 'password', '"token=', "'a'", '<<A\n', '-u', '--user "', 'token: \\"', 'https://'];
  const directory = temporaryDirectory(t);
  for (const part of parts) {
    const started = Date.now();
    assert.deepEqual(journal(directory)(call(directory, 'Bash', { command: part.repeat(Math.ceil(10_000 / part.length)) })), PASS);
    assert.ok(Date.now() - started < 5000, part);
  }
  assert.equal(lines(join(directory, 'nikki-stack')).length, parts.length);
});

/** Runs one call in `project`, and tells if its line went to the run folder or to the temporary folder. */
function placeOf(t, project) {
  const temporary = temporaryDirectory(t);
  assert.deepEqual(journal(temporary)(call(project, 'Bash', { command: 'ls' })), PASS);
  return existsSync(join(temporary, 'nikki-stack', 'tools.jsonl')) ? 'temporary' : 'run';
}

test('with no active run, the line goes to the temporary folder', (t) => {
  const project = temporaryDirectory(t);
  assert.equal(placeOf(t, project), 'temporary');
  assert.equal(existsSync(join(project, '.ai')), false);
});

test('refuses a run name that points to a different folder or has a wrong form', (t) => {
  for (const name of ['..', '.', '../x', 'a/b', 'a/../..', 'A', 'a--b', '', 'a'.repeat(300), 'no-such-run']) {
    const project = temporaryDirectory(t);
    startRun(project);
    writeFileSync(join(project, '.ai', 'pipelines', 'active'), `${name}\n`);
    assert.equal(placeOf(t, project), 'temporary', name);
    assert.deepEqual(readdirSync(join(project, '.ai', 'pipelines')).sort(), [RUN, 'active']);
    assert.equal(existsSync(join(project, '.ai', 'tools.jsonl')), false);
  }
});

test('accepts a link above the checkout', posixOnly, (t) => {
  const real = temporaryDirectory(t);
  const runDirectory = startRun(real);
  const link = join(temporaryDirectory(t), 'checkout');
  symlinkSync(real, link);
  assert.equal(placeOf(t, link), 'run');
  assert.equal(lines(runDirectory).length, 1);
});

for (const part of ['.ai', '.ai/pipelines', '.ai/pipelines/active', `.ai/pipelines/${RUN}`, `.ai/pipelines/${RUN}/tools.jsonl`]) {
  test(`does not write through a link at ${part}`, posixOnly, (t) => {
    const project = temporaryDirectory(t);
    const outside = temporaryDirectory(t);
    startRun(outside);
    writeFileSync(join(outside, '.ai', 'pipelines', RUN, 'tools.jsonl'), 'KEEP\n');
    const parent = join(project, part, '..');
    mkdirSync(parent, { recursive: true });
    if (part.endsWith('active') || part.endsWith('jsonl')) mkdirSync(join(project, '.ai', 'pipelines', RUN), { recursive: true });
    if (part.endsWith('jsonl')) writeFileSync(join(project, '.ai', 'pipelines', 'active'), RUN);
    if (part.endsWith(RUN)) writeFileSync(join(project, '.ai', 'pipelines', 'active'), RUN);
    symlinkSync(join(outside, part), join(project, part));

    assert.equal(placeOf(t, project), 'temporary');
    assert.equal(readFileSync(join(outside, '.ai', 'pipelines', RUN, 'tools.jsonl'), 'utf8'), 'KEEP\n');
  });
}

for (const part of ['active', `${RUN}/tools.jsonl`]) {
  test(`a FIFO as ${part.split('/').at(-1)} does not block`, posixOnly, (t) => {
    const project = temporaryDirectory(t);
    const path = join(startRun(project), '..', part);
    spawnSync('rm', [path]);
    assert.equal(spawnSync('mkfifo', [path]).status, 0);
    assert.equal(placeOf(t, project), 'temporary');
  });
}

const notRoot = { skip: process.getuid?.() !== 0 && 'only root can give a file to a different user' };
const OTHER_USER = 65534;

for (const part of ['.ai', '.ai/pipelines', '.ai/pipelines/active', `.ai/pipelines/${RUN}`, `.ai/pipelines/${RUN}/tools.jsonl`]) {
  test(`does not use a run when a different user owns ${part}`, notRoot, (t) => {
    const project = temporaryDirectory(t);
    const log = join(startRun(project), 'tools.jsonl');
    writeFileSync(log, 'KEEP\n');
    chownSync(join(project, part), OTHER_USER, OTHER_USER);
    assert.equal(placeOf(t, project), 'temporary');
    assert.equal(readFileSync(log, 'utf8'), 'KEEP\n');
  });
}

test('does not write to a temporary log of a different user', notRoot, (t) => {
  const temporary = temporaryDirectory(t);
  const log = join(temporary, 'nikki-stack', 'tools.jsonl');
  mkdirSync(join(temporary, 'nikki-stack'));
  writeFileSync(log, 'KEEP\n');
  chownSync(log, OTHER_USER, OTHER_USER);
  const { stderr, exitCode } = journal(temporary)(call(temporary, 'Bash', { command: 'ls' }));
  assert.equal(exitCode, 0);
  assert.match(stderr, /is not a file of this user\n$/);
  assert.equal(readFileSync(log, 'utf8'), 'KEEP\n');
});

const cannotWrite = {
  'its folder is a file': (temporary) => writeFileSync(join(temporary, 'nikki-stack'), ''),
  'its folder is a link': (temporary, outside) => symlinkSync(outside, join(temporary, 'nikki-stack')),
  'it is a link': (temporary, outside) => {
    mkdirSync(join(temporary, 'nikki-stack'));
    symlinkSync(join(outside, 'f'), join(temporary, 'nikki-stack', 'tools.jsonl'));
  },
  'it is a folder': (temporary) => mkdirSync(join(temporary, 'nikki-stack', 'tools.jsonl'), { recursive: true }),
};
for (const [reason, block] of Object.entries(cannotWrite)) {
  test(`a log that cannot be written because ${reason} gives a notice only`, posixOnly, (t) => {
    const temporary = temporaryDirectory(t);
    const outside = temporaryDirectory(t);
    block(temporary, outside);
    const { stdout, stderr, exitCode } = journal(temporary)(call(temporary, 'Bash', { command: 'ls' }));
    assert.deepEqual({ stdout, exitCode }, { stdout: '', exitCode: 0 });
    assert.match(stderr, /^nikki-stack: hook tool:run-journal failed: .+\n$/);
    assert.deepEqual(readdirSync(outside), []);
  });
}
