import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { generateKeyPairSync } from 'node:crypto';
import { chownSync, cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { hookRunner, PASS, PLUGIN_ROOT, runHook, temporaryDirectory } from './hook-process.mjs';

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
    [null, 'ls', 'unknown'], [null, 'ls', 'failed'], ['c1', 'ls', 'unknown'],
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

/** Asserts the target of each command of a list of `[command, target]`. */
function assertTargets(t, cases) {
  const targets = targetsOf(t, cases.map(([command]) => ['Bash', { command }]));
  assert.deepEqual(targets, cases.map(([, target]) => target));
}

test('hides the value of a name that holds a secret', (t) => {
  assertTargets(t, [
    ['TOKEN=abc123 npm publish', 'TOKEN=[secret] npm publish'],
    ['PGPASSWORD=hunter2 psql', 'PGPASSWORD=[secret] psql'],
    ['PASSWD=hunter2 run', 'PASSWD=[secret] run'],
    ["DB_SECRET='two words' run", 'DB_SECRET=[secret] run'],
    ['export API_KEY: abc123', 'export API_KEY: [secret]'],
    ['{"password": "two words"}', '{"password": [secret]}'],
    ['mysql --password "two words" db', 'mysql --password [secret] db'],
    ['curl "https://h/x?token=abc123&a=1" -o f', 'curl "https://h/x?token=[secret]&a=1" -o f'],
  ]);
});

test('hides the Authorization and Cookie headers', (t) => {
  assertTargets(t, [
    ['curl -H "Authorization: Bearer abc.def" x', 'curl -H "Authorization: [secret]" x'],
    ["curl -H 'authorization:abc123' x", "curl -H 'authorization:[secret]' x"],
    ['curl -H "Cookie: a=1; session=abc123" x', 'curl -H "Cookie: [secret]" x'],
    ['{"Set-Cookie": "session=abc123"}', '{"Set-Cookie": "[secret]"}'],
  ]);
});

test('hides a password that a command takes as an option', (t) => {
  assertTargets(t, [
    ['curl -u me:hunter2 x', 'curl -u [secret] x'],
    ['curl -sSu me:hunter2 x', 'curl -sSu [secret] x'],
    ['curl --user=me:hunter2 x', 'curl --user=[secret] x'],
    ['curl https://h \\\n  -u "me:two words"', 'curl https://h -u [secret]'],
    ['mysql -u root -phunter2 db', 'mysql -u root -p[secret] db'],
    ['sshpass -p hunter2 ssh h', 'sshpass -p [secret] ssh h'],
    ['docker login -u me -p hunter2 r.example', 'docker login -u me -p [secret] r.example'],
    ['git push -u origin main', 'git push -u origin main'],
    ['mysql -P 3306 db', 'mysql -P 3306 db'],
  ]);
});

test('hides the full value after a quote before the name', (t) => {
  assertTargets(t, [
    ['docker run -e "DB_PASSWORD=two words;x" img', 'docker run -e "DB_PASSWORD=[secret]" img'],
    ["curl -d 'password=Xy7&kQ' h", "curl -d 'password=[secret]' h"],
  ]);
});

test('hides the value after a secret name with words before it and a space', (t) => {
  assertTargets(t, [
    ['az login --client-secret abc123 x', 'az login --client-secret [secret] x'],
    ['x --docker-password abc123', 'x --docker-password [secret]'],
    ['aws configure set aws_secret_access_key abc123', 'aws configure set aws_secret_access_key [secret]'],
  ]);
});

test('does not read an option of the next command', (t) => {
  assertTargets(t, [
    ['docker login ghcr.io -u me && docker run -p 80:80 x', 'docker login ghcr.io -u me && docker run -p 80:80 x'],
    ['curl https://h; id -u a:b', 'curl https://h; id -u a:b'],
    ['mysql db && mkdir -pv x', 'mysql db && mkdir -pv x'],
    ['curl "https://h/?a=1&b=2" -u me:hunter2', 'curl "https://h/?a=1&b=2" -u [secret]'],
    ["curl -H 'Accept: a;q=1' -u me:hunter2 h", "curl -H 'Accept: a;q=1' -u [secret] h"],
  ]);
});

// The tokens are joined at run time, so that secret scanning does not take them for real ones.
const JWT = ['eyJhbGciOiJIUzI1NiJ9', 'eyJzdWIiOiIxIn0', 'c2lnbmF0dXJl'].join('.');
const GOOGLE_KEY = ['AIza', 'SyD4f8Kq2Lm9Pz1Xc7Vb3Nh6Jg5Tr0Ws2Ye'].join('');
const GITHUB_TOKEN = ['ghp', '_', 'q7R2mX9kL4vB8nT1wZ6pC3sD5fG0hJ2aY4eU'].join('');

test('hides a token in a web address, a Google API key, and a JWT', (t) => {
  assertTargets(t, [
    ['git clone https://abc123@h/r', 'git clone https://[secret]@h/r'],
    ['git clone https://me:hunter2@h/r', 'git clone https://[secret]@h/r'],
    [`echo ${GOOGLE_KEY}`, 'echo [secret]'],
    [`echo ${JWT}`, 'echo [secret]'],
  ]);
});

test('hides a secret that only secretlint finds', (t) => {
  assertTargets(t, [[`echo ${GITHUB_TOKEN} x`, 'echo [secret] x']]);
});

test('hides a private key', (t) => {
  const { privateKey } = generateKeyPairSync('rsa', { modulusLength: 2048, privateKeyEncoding: { type: 'pkcs8', format: 'pem' }, publicKeyEncoding: { type: 'spki', format: 'pem' } });
  assertTargets(t, [[`echo "${privateKey.trim()}" > key`, 'echo "[secret]" > key']]);
});

test('hides all of AWS_SECRET_ACCESS_KEY, with no visible end', (t) => {
  const key = ['wJalrXUtnFEMI', 'K7MDENG', 'bPxRfiCYzQ8mT2vKsL'].join('/');
  assertTargets(t, [[`AWS_SECRET_ACCESS_KEY=${key} aws s3 ls`, '[secret] aws s3 ls']]);
});

test('secretlint-disable stops the rules of secretlint and our rules', (t) => {
  assertTargets(t, [
    [`echo ${GITHUB_TOKEN} # secretlint-disable-line`, `echo ${GITHUB_TOKEN} # secretlint-disable-line`],
    ['TOKEN=abc123 run # secretlint-disable-line', 'TOKEN=abc123 run # secretlint-disable-line'],
    ['# secretlint-disable\nTOKEN=abc123 run', '# secretlint-disable TOKEN=abc123 run'],
    ['TOKEN=abc123 run # secretlint-disable-line\nTOKEN=abc123', 'TOKEN=abc123 run # secretlint-disable-line TOKEN=[secret]'],
  ]);
});

const BUNDLE = join('hooks', 'secretlint', 'secretlint.bundle.mjs');

for (const [state, text] of [['is not there', null], ['is not valid', 'export const'], ['fails', 'export const recommended = {}; export const lintSource = () => Promise.reject(new Error("broken"));']]) {
  test(`writes no line and gives a notice when the secretlint bundle ${state}`, (t) => {
    const root = temporaryDirectory(t);
    cpSync(join(PLUGIN_ROOT, 'hooks'), join(root, 'hooks'), { recursive: true });
    if (text === null) rmSync(join(root, BUNDLE));
    else writeFileSync(join(root, BUNDLE), text);
    const options = { root, event: 'post-tool', hookId: 'tool:run-journal', env: { TMPDIR: root, TEMP: root, TMP: root } };

    const { stdout, stderr, exitCode } = runHook('claude', call(root, 'Bash', { command: 'TOKEN=abc123' }), options);

    assert.deepEqual({ stdout, exitCode }, { stdout: '', exitCode: 0 });
    assert.match(stderr, /^nikki-stack: hook tool:run-journal failed: .+/);
    assert.equal(existsSync(join(root, 'nikki-stack', 'tools.jsonl')), false);
  });
}

test('replaces the text of a heredoc or a here-string with a marker', (t) => {
  const commands = [
    'cat > f <<EOF\nFILE TEXT\nEOF\nls',
    "cat <<'END' > f\n  END\nFILE TEXT\nEND",
    'cat <<-EOF\n\tFILE TEXT\n\tEOF\nls',
    'git commit -m "$(cat <<"EOF"\nFILE TEXT\nEOF\n)"',
    'cat <<\\B\nFILE TEXT\nB\nls',
    'cat <<EOF\nFILE TEXT never closed',
    "$x = @'\nFILE TEXT\n'@\nls",
    '$x = @"\r\nFILE TEXT\r\n"@ | Out-File f\r\n',
    'cat <<< word; echo $((1<<2))\nls',
  ];
  assert.deepEqual(targetsOf(t, commands.map((command) => ['Bash', { command }])), [
    'cat > f <<EOF [file text] EOF ls',
    "cat <<'END' > f [file text] END",
    'cat <<-EOF [file text] EOF ls',
    'git commit -m "$(cat <<"EOF" [file text] EOF )"',
    'cat <<\\B [file text] B ls',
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
    'ssh h "cat <<-EOF\n\tFILE TEXT\n\tEOF"',
    'cat <<EOF\nEOFS FILE TEXT\nEOF\nls',
  ];
  assert.deepEqual(targetsOf(t, commands.map((command) => ['Bash', { command }])), [
    'ssh h "cat > app.conf <<EOF [file text] EOF" && ls',
    "docker exec x sh -c 'cat > /etc/f <<EOF [file text] EOF'",
    'git commit -m "$(cat <<\'EOF\' [file text] EOF)"',
    'ssh h "cat <<-EOF [file text] EOF"',
    'cat <<EOF [file text] EOF ls',
  ]);
});

test('drops the last word of a command that was cut, so no half URL stays', (t) => {
  const url = 'git clone https://me:hunter2';
  const command = `TOKEN=${'a'.repeat(10_000 - 'TOKEN= '.length - url.length)} ${url}@h/r`;
  assert.deepEqual(targetsOf(t, [['Bash', { command }]]), ['TOKEN=[secret] git clone ']);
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
  assert.deepEqual(targetsOf(t, [['Bash', { command }]]), ['cat <<EOF [file text] ']);
});

test('no pattern is slow on a hostile command', { timeout: 60_000 }, (t) => {
  const parts = ['token', '://a:', ' -u', 'curl ', 'mysql ', 'docker login ', 'sshpass ', 'authorization: ', 'cookie', '-eyJ', 'AIza', '"', "'", '\\',
    '<<A ', '<<A\n', 'secretlint-disable ', 'secretlint-disable-line\n', '-----BEGIN PRIVATE KEY-----', 'ghp_', 'xoxb-', 'postgres://', 'password='];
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
