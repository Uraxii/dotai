import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { cpSync, mkdirSync, symlinkSync, writeFileSync } from 'node:fs';
import { dirname, join, relative } from 'node:path';
import { test } from 'node:test';
import { claudeCall, PLUGIN_ROOT, runHook, temporaryDirectory } from './hook-process.mjs';

const requires = (...programs) => {
  const missing = programs.filter((program) => spawnSync(program, ['--version']).status !== 0);
  return { skip: missing.length ? `${missing.join(', ')} not installed` : false };
};

/** A project with its own session state. `after` gives the text that the agent gets after a tool call on one file. */
function startProject(t, files, root = PLUGIN_ROOT) {
  const directory = temporaryDirectory(t);
  const state = temporaryDirectory(t);
  const writeFile = (name, content) => {
    mkdirSync(dirname(join(directory, name)), { recursive: true });
    writeFileSync(join(directory, name), content);
  };
  mkdirSync(join(directory, '.git'));
  for (const [name, content] of Object.entries(files)) writeFile(name, content);

  const start = (event, input, { env, harness = 'claude' } = {}) => {
    const { stdout, stderr, exitCode } = runHook(harness, { ...input, cwd: directory }, {
      hookId: 'edit:code-quality', event, root, env: { TMPDIR: state, TEMP: state, TMP: state, ...env },
    });
    assert.deepEqual({ stderr, exitCode }, { stderr: '', exitCode: 0 });
    const { decision, reason, hookSpecificOutput } = JSON.parse(stdout || '{}');
    return decision === 'block' ? reason : hookSpecificOutput?.additionalContext ?? '';
  };
  return {
    directory,
    writeFile,
    after: (toolName, name, { agent, env, newText = '' } = {}) => (
      start('post-tool', { ...claudeCall(toolName, { file_path: join(directory, name), content: '', new_string: newText }), agent_id: agent }, { env })
    ),
    afterPatch: (patch) => start('post-tool', claudeCall('apply_patch', { command: patch }), { harness: 'codex' }),
    sessionStart: (source) => start('session-start', { session_id: 's1', source }),
  };
}

const idsIn = (text) => [...text.matchAll(/^\[([\w.-]+)\]/gm)].map(([, id]) => id);
/** The broken rules in the text of a block, as ID and places. */
const brokenIn = (text) => [...text.matchAll(/^\[([\w.-]+)\] .*\nThe written code breaks this guideline\..* Places: (.*)$/gm)]
  .map(([, id, places]) => [id, places]);

const NO_DYNAMIC = '[cs.typing.no-dynamic] No `dynamic`. Ever.';
const NO_ENUM = '[ts.enum.no-enum] No `enum`. Use an `as const` object or a union of literal types.';

test('a read or an edit gives the guidelines of the language of the file', (t) => {
  const { after } = startProject(t, { 'A.cs': '', 'a.ts': '', 'bin/serve': '#!/usr/bin/env python3.12\n' });
  const csharp = after('Read', 'A.cs');
  const typescript = after('Edit', 'a.ts');
  assert.deepEqual([csharp.includes(NO_DYNAMIC), csharp.includes(NO_ENUM)], [true, false]);
  assert.deepEqual([typescript.includes(NO_DYNAMIC), typescript.includes(NO_ENUM)], [false, true]);
  assert.ok(after('Edit', 'bin/serve').includes('[py.path.pathlib] '));
});

test('each agent gets a guideline one time, and again after a compaction', (t) => {
  const { after, sessionStart } = startProject(t, { 'A.cs': '' });
  const count = (options) => after('Read', 'A.cs', options).split(NO_DYNAMIC).length - 1;
  assert.deepEqual([count(), count(), count({ agent: 'builder-1' }), count({ agent: 'builder-1' })], [1, 0, 1, 0]);
  sessionStart('resume');
  assert.equal(count(), 0);
  sessionStart('compact');
  assert.equal(count(), 1);
});

test('the guidelines that do not fit in one message come with the next one', (t) => {
  const { afterPatch } = startProject(t, {});
  const patch = '*** Begin Patch\n*** Add File: a.gd\n+\n*** Add File: a.ts\n+\n*** Add File: A.cs\n+\n*** End Patch';
  const [first, second, third] = [afterPatch(patch), afterPatch(patch), afterPatch(patch)];
  assert.ok(first.length <= 9000);
  assert.deepEqual([first, second].map((text) => [text.includes(NO_ENUM), text.includes(NO_DYNAMIC)]), [[true, false], [false, true]]);
  assert.equal(third, '');
});

const SHELL_FILES = [
  { prefix: 'bash', count: 40, extensions: ['a.sh', 'a.bash', 'a.tmux'], dotfiles: ['.bashrc', '.bash_profile', '.bash_aliases', '.profile'], programs: ['sh', 'bash', 'dash', 'ksh'] },
  { prefix: 'zsh', count: 40, extensions: ['a.zsh', 'a.zsh-theme'], dotfiles: ['.zshrc', '.zshenv', '.zprofile'], programs: ['zsh'] },
  { prefix: 'ps', count: 38, extensions: ['a.ps1', 'a.psm1', 'a.psd1'], dotfiles: [], programs: ['pwsh', 'powershell'] },
  { prefix: 'fish', count: 25, extensions: ['a.fish'], dotfiles: [], programs: ['fish'] },
  { prefix: 'xonsh', count: 17, extensions: ['a.xsh'], dotfiles: ['.xonshrc'], programs: ['xonsh'] },
];

for (const { prefix, count, extensions, dotfiles, programs } of SHELL_FILES) {
  test(`a ${prefix} file gets all its shell rules in one message, one time, and no other rules`, (t) => {
    const scripts = Object.fromEntries(programs.map((program) => [`bin/run-${program}`, `#!/usr/bin/env ${program}\n`]));
    const names = [...extensions, ...dotfiles, ...Object.keys(scripts)];
    const { after } = startProject(t, { ...Object.fromEntries([...extensions, ...dotfiles].map((name) => [name, ''])), ...scripts });
    for (const name of names) {
      const text = after('Read', name, { agent: name.replaceAll(/\W/g, '-') });
      const prefixes = idsIn(text).map((id) => id.split('.')[0]);
      assert.deepEqual([name, prefixes.length, [...new Set(prefixes)]], [name, count, [prefix]]);
      assert.ok(text.length <= 9000, `${name}: ${text.length} characters`);
      assert.equal(after('Read', name, { agent: name.replaceAll(/\W/g, '-') }), '', name);
    }
  });
}

test('the extension of a file wins over its `#!` line', (t) => {
  const { after } = startProject(t, { 'a.sh': '#!/usr/bin/env zsh\n' });
  assert.deepEqual([...new Set(idsIn(after('Read', 'a.sh')).map((id) => id.split('.')[0]))], ['bash']);
});

test('a rule does not apply to a file that its metadata excludes', (t) => {
  const { after } = startProject(t, { 'tests/a.py': '', 'a.py': '' });
  assert.ok(!after('Read', 'tests/a.py').includes('[py.logging.no-print]'));
  assert.ok(after('Read', 'a.py').includes('[py.logging.no-print]'));
});

test('gives nothing for a file with no language, in a dependency, or out of the project', (t) => {
  const { after } = startProject(t, { 'notes.md': '# Notes\n', 'node_modules/a/a.js': '' });
  assert.deepEqual(['notes.md', 'node_modules/a/a.js', '../a.py'].map((name) => after('Write', name)), ['', '', '']);
});

test('a new language needs only a rule file', (t) => {
  const root = temporaryDirectory(t);
  const guidelines = 'skills/principle-code-quality/guidelines';
  for (const part of ['hooks', guidelines]) cpSync(join(PLUGIN_ROOT, part), join(root, part), { recursive: true });
  const { after } = startProject(t, { 'main.go': 'package main\n' }, root);
  assert.equal(after('Read', 'main.go'), '');
  writeFileSync(join(root, guidelines, 'go-error-check.md'), `---
id: go.error.check
languages: go
scope: global
severity: warn
enabled: true
detectors:
---
Check each \`err\` value.
`);
  assert.deepEqual(after('Read', 'main.go').split('\n\n').slice(1), ['[go.error.check] Check each `err` value.']);
});

test('after a write, a broken Python block rule gives its text and the places', requires('python3', 'ruff'), (t) => {
  const { after, writeFile } = startProject(t, {
    'app.py': 'from os import *\n\n\ndef f(items=[]):\n    try:\n        return [x for y in items for x in y]\n    except:\n        return None\n',
  });
  const text = after('Write', 'app.py');
  assert.deepEqual(brokenIn(text), [
    ['py.comprehension.one-for', '1. app.py:6'],
    ['py.import.no-star', '1. app.py:1'],
    ['py.function.mutable-default', '1. app.py:4'],
    ['py.error.bare-except', '1. app.py:7'],
  ]);
  assert.ok(text.includes('[py.comprehension.one-for] One `for` per comprehension. Use a loop or `itertools.chain.from_iterable`.\n'));

  assert.equal(text.includes('[py.path.pathlib]'), false);

  assert.equal(brokenIn(after('Write', 'app.py')).length, 4);
  writeFile('app.py', 'x = 1\n');
  const corrected = after('Write', 'app.py');
  assert.deepEqual([brokenIn(corrected), corrected.includes('[py.path.pathlib]')], [[], true]);
});

test('Ruff obeys the ignore settings of the project, and does not change the project', requires('python3', 'ruff'), (t) => {
  const text = 'def f(items=[]):\n    try:\n        return 1\n    except:\n        return None\n';
  const { after } = startProject(t, {
    'base.toml': "[lint]\nignore = ['E722']\n",
    'pyproject.toml': "[tool.ruff]\nextend = 'base.toml'\nfix = true\nlint.select = ['F']\n",
    'a.py': text,
  });
  assert.deepEqual(brokenIn(after('Write', 'a.py')), [['py.function.mutable-default', '1. a.py:1']]);
});

test('after a write, a broken JavaScript block rule gives its text and the places', requires('eslint'), (t) => {
  const { after } = startProject(t, {
    'web/eslint.config.mjs': "export default [{ rules: { 'no-var': 'error' } }];\n",
    'web/src/a.js': 'var x = 1;\nvar y = 2;\n',
    'other/a.js': 'var x = 1;\n',
  });
  assert.deepEqual(brokenIn(after('Write', 'web/src/a.js')), [['ts.binding.no-var', '2. web/src/a.js:1, web/src/a.js:2']]);
  assert.deepEqual(brokenIn(after('Write', 'other/a.js')), [], 'no project config');
});

test('a missing linter gives the guidelines and no error', { skip: process.platform === 'win32' && 'needs a PATH with no programs' }, (t) => {
  const { after } = startProject(t, { 'a.py': 'def f(items=[]):\n    return items\n', 'a.js': 'var x = 1;\n' });
  for (const name of ['a.py', 'a.js']) {
    const text = after('Write', name, { env: { PATH: '/nonexistent' } });
    assert.deepEqual([brokenIn(text), idsIn(text).length > 0], [[], true]);
  }
});

test('an edit is blocked only for a hit on a line that it wrote', requires('python3', 'ruff'), (t) => {
  const { after } = startProject(t, {
    'leg.py': 'def old():\n    try:\n        return 1\n    except:\n        return 2\n\n\ndef new():\n    return 3\n',
  });
  const clean = after('Edit', 'leg.py', { newText: 'return 3' });
  assert.deepEqual([brokenIn(clean), clean.includes('[py.path.pathlib]')], [[], true]);
  assert.deepEqual(brokenIn(after('Edit', 'leg.py', { newText: 'except:\n        return 2' })), [['py.error.bare-except', '1. leg.py:4']]);
});

test('a path through a symlink to the project gets the guidelines and the block', { skip: requires('eslint').skip || (process.platform === 'win32' && 'needs symlinks') }, (t) => {
  const { after, directory } = startProject(t, {
    'eslint.config.mjs': "export default [{ files: ['**/*.ts'], rules: { 'no-var': 'error' } }];\n",
    'b.ts': 'var x = 1;\n',
  });
  const link = join(temporaryDirectory(t), 'link');
  symlinkSync(directory, link);
  const linkedFile = join(relative(directory, link), 'b.ts');
  assert.ok(after('Read', linkedFile).includes(NO_ENUM));
  assert.deepEqual(brokenIn(after('Write', linkedFile)), [['ts.binding.no-var', '1. b.ts:1']]);
});
