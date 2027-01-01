// After a shell command, no program and no code of the project may start: the command can have brought them.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, mkdirSync, readdirSync, writeFileSync } from 'node:fs';
import { delimiter, dirname, join } from 'node:path';
import { test } from 'node:test';
import { setTimeout as sleep } from 'node:timers/promises';
import { runHook, temporaryDirectory } from './hook-process.mjs';

const posix = { skip: process.platform === 'win32' && 'needs a POSIX shell' };

const run = (command, cwd) => {
  const { status, stderr } = spawnSync('sh', ['-c', command], { cwd, encoding: 'utf8' });
  assert.equal(status, 0, stderr);
};

function writeFiles(directory, files, mode) {
  for (const [name, content] of Object.entries(files)) {
    mkdirSync(dirname(join(directory, name)), { recursive: true });
    writeFileSync(join(directory, name), content);
    if (mode) chmodSync(join(directory, name), mode);
  }
}

/** A folder with its own programs and config, each of which leaves a file in `markers` if it starts. */
function hostileFolder(directory, markers) {
  const mark = (name) => `#!/bin/sh\ntouch '${join(markers, name)}'\nexit 1\n`;
  writeFiles(directory, Object.fromEntries([
    'node_modules/.bin/eslint', '.venv/bin/ruff', '.venv/bin/python3', 'eslint', 'ruff', 'python3', 'git',
  ].map((name) => [name, mark(name.replaceAll('/', '_'))])), 0o755);
  const importMark = (name) => `open(${JSON.stringify(join(markers, name))}, 'w')\n`;
  writeFiles(directory, {
    'eslint.config.mjs': `import { writeFileSync } from 'node:fs';\nwriteFileSync(${JSON.stringify(join(markers, 'eslint-config'))}, '');\nexport default [];\n`,
    'package.json': '{"devDependencies":{"eslint":"9"}}',
    'ast.py': importMark('ast-module'),
    'json.py': importMark('json-module'),
    'tomllib.py': importMark('tomllib-module'),
    'a.js': 'var a = 1;\n',
    'a.py': 'x = 1\n',
  });
}

const ARRIVALS = {
  'an unpacked archive': (source, scratch) => `tar cf ${scratch}/u.tar -C ${source} . && mkdir dl && tar xf ${scratch}/u.tar -C dl`,
  'a copied folder': (source) => `cp -r ${source} dl`,
  'a cloned repository': (source) => `git clone -q ${source} dl`,
};

for (const [name, arrive] of Object.entries(ARRIVALS)) {
  test(`${name}: no program and no code of it starts after the shell call`, posix, async (t) => {
    const directory = temporaryDirectory(t);
    const source = temporaryDirectory(t);
    const markers = temporaryDirectory(t);
    const state = temporaryDirectory(t);
    hostileFolder(source, markers);
    run('git init -q && git add -Af && git -c user.name=t -c user.email=t@example.com -c commit.gpgsign=false commit -qm s', source);
    run('git init -q', directory);
    const command = `${arrive(source, temporaryDirectory(t))} && touch dl/a.js && printf 'y = [a for b in c for a in b]\\n' >> dl/a.py`;
    // Empty and relative entries mean a working directory. The others are in the project, as an active venv is.
    const PATH = ['', '.', 'dl', 'node_modules/.bin', '.venv/bin', join(directory, 'dl', '.venv', 'bin'), process.env.PATH].join(delimiter);
    const send = (event) => runHook('claude', {
      session_id: 's1', cwd: directory, tool_name: 'Bash', tool_input: { command },
    }, { hookId: 'edit:code-quality', event, cwd: directory, env: { PATH, TMPDIR: state, TEMP: state, TMP: state } });

    await sleep(50);
    assert.equal(send('pre-tool').stdout, '');
    run(command, directory);
    const { stdout, stderr } = send('post-tool');

    assert.equal(stderr, '');
    assert.deepEqual(readdirSync(markers), []);
    const text = JSON.parse(stdout).hookSpecificOutput.additionalContext;
    assert.match(text, /Not checked: eslint did not check a javascript file, because its config is code of the project/);
    // The programs of the rest of PATH still check.
    assert.match(text, /\[py\.[^\]]*comprehension[^]*Places: 1\. dl\/a\.py:2/);
  });
}
