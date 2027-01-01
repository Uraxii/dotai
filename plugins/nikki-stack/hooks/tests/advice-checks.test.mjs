import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, cpSync, existsSync, mkdirSync, symlinkSync, writeFileSync } from 'node:fs';
import { delimiter, dirname, join } from 'node:path';
import { test } from 'node:test';
import { loadRules } from '../code-quality/rule-files.mjs';
import { claudeCall, PLUGIN_ROOT, runHook, temporaryDirectory } from './hook-process.mjs';

const skip = process.platform === 'win32' && 'needs shell scripts';
const needsRuff = { skip: spawnSync('ruff', ['--version']).status !== 0 && 'ruff not installed' };
const PYTHON = spawnSync('python3', ['-c', 'import sys; print(sys.executable)'], { encoding: 'utf8' }).stdout.trim();
const OVER_1_MB = 1024 * 1024 + 1;

const ruffFinds = (...findings) => `printf '%s' '${JSON.stringify(findings.map(([code, row]) => ({ code, location: { row } })))}'`;
const eslintFinds = (...messages) => `printf '%s' '${JSON.stringify([{ messages }])}'`;

/** A project with its own session state. Its PATH has Python and the given false programs, and no real linter. */
function startProject(t, files, programs = {}, root = PLUGIN_ROOT) {
  const directory = temporaryDirectory(t);
  const state = temporaryDirectory(t);
  const bin = temporaryDirectory(t);
  mkdirSync(join(directory, '.git'));
  for (const [name, content] of Object.entries(files)) {
    mkdirSync(dirname(join(directory, name)), { recursive: true });
    writeFileSync(join(directory, name), content);
  }
  if (PYTHON) symlinkSync(PYTHON, join(bin, 'python3'));
  for (const [name, script] of Object.entries(programs)) {
    writeFileSync(join(bin, name), `#!/bin/sh\n${script}\n`);
    chmodSync(join(bin, name), 0o755);
  }
  const start = (event, input, path = bin) => {
    const { stdout, stderr, exitCode } = runHook('claude', { ...input, cwd: directory }, {
      hookId: 'edit:code-quality', event, root, env: { TMPDIR: state, TEMP: state, TMP: state, PATH: path },
    });
    assert.deepEqual({ stderr, exitCode }, { stderr: '', exitCode: 0 });
    return JSON.parse(stdout || '{}').hookSpecificOutput?.additionalContext ?? '';
  };
  const call = (tool, input, { agent, event = 'post-tool', path } = {}) => (
    start(event, { ...claudeCall(tool, input), agent_id: agent }, path)
  );
  return {
    directory,
    call,
    write: (name, options) => call('Write', { file_path: join(directory, name), content: '' }, options),
    compact: () => start('session-start', { session_id: 's1', source: 'compact' }),
    withRealLinters: () => `${bin}${delimiter}${process.env.PATH}`,
  };
}

const idsIn = (text) => [...text.matchAll(/^\[([\w.-]+)\]/gm)].map(([, id]) => id);
const brokenIn = (text) => [...text.matchAll(/^\[([\w.-]+)\] .*(?:\n(?!\[).*)*?\nThese uncommitted lines break this guideline\..* Places: (.*)$/gm)]
  .map(([, id, places]) => [id, places]);
const notesIn = (text) => [...text.matchAll(/^Not checked: (\w+) .*? (python|javascript|typescript|gdscript) /gm)]
  .map(([, tool, language]) => `${tool} ${language}`);

const ESLINT_CONFIG = { 'eslint.config.mjs': 'export default [];\n' };

test('a `warn` rule of Ruff is checked', { skip }, (t) => {
  const { write } = startProject(t, { 'a.py': 'print(1)\n' }, { ruff: ruffFinds(['T201', 1]) });
  assert.deepEqual(brokenIn(write('a.py')), [['py.logging.no-print', '1. a.py:1']]);
});

test('a `warn` rule that the project sets to `warn` in ESLint is a hit', { skip }, (t) => {
  const { write } = startProject(t, { ...ESLINT_CONFIG, 'a.js': 'console.log(1);\n' }, {
    eslint: eslintFinds({ ruleId: 'no-console', severity: 1, line: 1 }),
  });
  assert.deepEqual(brokenIn(write('a.js')), [['ts.logging.no-console', '1. a.js:1']]);
});

test('a rule with `exclude` is not a hit in an excluded file', { skip }, (t) => {
  const { write } = startProject(t, { 'tests/a.py': 'print(1)\n' }, { ruff: ruffFinds(['T201', 1]) });
  assert.deepEqual(brokenIn(write('tests/a.py')), []);
});

test('a code that the project ignores gives no hit, and a short ignore does not hide another linter', needsRuff, (t) => {
  const { write, withRealLinters } = startProject(t, {
    'ruff.toml': "[lint]\nignore = ['E', 'T201']\nper-file-ignores = { 'a.py' = ['B006'] }\n",
    'a.py': 'def f(items=[]):\n    # x = 1\n    print(items)\n',
  });
  const ids = brokenIn(write('a.py', { path: withRealLinters() })).map(([id]) => id);
  assert.ok(ids.includes('all.comment.no-commented-out-code'), `${ids}`);
  assert.deepEqual(ids.filter((id) => ['py.logging.no-print', 'py.function.mutable-default'].includes(id)), []);
});

test('a code that Ruff does not know, or that needs preview, does not stop the other codes', needsRuff, (t) => {
  const root = temporaryDirectory(t);
  const guidelines = 'skills/principle-code-quality/guidelines';
  for (const part of ['hooks', guidelines]) cpSync(join(PLUGIN_ROOT, part), join(root, part), { recursive: true });
  writeFileSync(join(root, guidelines, 'py-zzz.md'), '---\nid: py.zzz\nlanguages: python\nseverity: warn\nenabled: true\ndetectors: ruff:ZZZ999, ruff:PLR1702\n---\nNo.\n');
  const { write, withRealLinters } = startProject(t, { 'a.py': 'print(1)\n' }, {}, root);
  const text = write('a.py', { path: withRealLinters() });
  assert.deepEqual([brokenIn(text), notesIn(text)], [[['py.logging.no-print', '1. a.py:1']], []]);
});

test('a missing program gives one note for each agent, and again after a compaction', { skip }, (t) => {
  const { write, compact } = startProject(t, { 'a.py': 'x = 1\n' });
  const notes = (options) => notesIn(write('a.py', options));
  assert.deepEqual([notes(), notes(), notes({ agent: 'b' })], [['ruff python'], [], ['ruff python']]);
  compact();
  assert.deepEqual(notes(), ['ruff python']);
});

test('a program that fails gives a note', { skip }, (t) => {
  const { write } = startProject(t, { ...ESLINT_CONFIG, 'a.py': 'x = (\n', 'a.ts': '' }, { ruff: 'exit 2', eslint: 'exit 2' });
  assert.deepEqual(notesIn(write('a.py')), ['code_quality python', 'ruff python']);
  assert.deepEqual(notesIn(write('a.ts')), ['eslint typescript']);
});

test('a parse error in ESLint gives a note', { skip }, (t) => {
  const { write } = startProject(t, { ...ESLINT_CONFIG, 'a.js': 'x(\n' }, {
    eslint: `${eslintFinds({ ruleId: null, fatal: true, severity: 2, line: 1 })}; exit 1`,
  });
  assert.deepEqual(notesIn(write('a.js')), ['eslint javascript']);
});

test('ESLint that has no time left gives a note', { skip, timeout: 30_000 }, (t) => {
  const { write } = startProject(t, { ...ESLINT_CONFIG, 'a.js': '' }, { eslint: 'exec /bin/sleep 8' });
  assert.deepEqual(notesIn(write('a.js')), ['eslint javascript']);
});

test('ESLint gives no note and does not start when nothing shows that the project uses it', { skip }, (t) => {
  const { write, directory } = startProject(t, { 'a.js': '', 'package.json': '{"devDependencies":{"prettier":"3"}}' }, {
    eslint: ': > started',
  });
  assert.deepEqual([notesIn(write('a.js')), existsSync(join(directory, 'started'))], [[], false]);
});

const ESLINT_EVIDENCE = {
  'eslint.config.js': '',
  '.eslintrc.json': '{}',
  'package.json': '{"devDependencies":{"eslint":"9"}}',
};
for (const [name, content] of Object.entries(ESLINT_EVIDENCE)) {
  test(`a project with ${name} and no ESLint program gets a note`, { skip }, (t) => {
    const { write } = startProject(t, { [name]: content, 'web/a.js': '' });
    assert.deepEqual(notesIn(write('web/a.js')), ['eslint javascript']);
  });
}

test('with no rule to check, a missing program gives no note', { skip }, (t) => {
  const { write } = startProject(t, { 'a.sh': 'echo\n', 'A.cs': '' });
  assert.deepEqual([notesIn(write('a.sh')), notesIn(write('A.cs'))], [[], []]);
});

test('no check reads a file over 1 MB, and the agent gets a note and the rules', { skip }, (t) => {
  const padding = `${'#'.repeat(OVER_1_MB)}\n`;
  const { write, directory } = startProject(t, {
    'a.gd': `func f():\n\t# comment\n\tpass\n${padding}`,
    'a.py': padding,
  }, { ruff: ': > started' });
  const gdscript = write('a.gd');
  assert.deepEqual([brokenIn(gdscript), notesIn(gdscript), idsIn(gdscript).length > 0], [[], ['gdscript_comments gdscript'], true]);
  assert.deepEqual(notesIn(write('a.py')), ['code_quality python', 'ruff python']);
  assert.equal(existsSync(join(directory, 'started')), false);
  assert.deepEqual(notesIn(write('a.py')), []);
});

test('a long list of hits stays below 9000 characters, and each rule still comes', { skip }, (t) => {
  const detectorCodes = (rule) => rule.detectors.filter((detector) => detector.startsWith('ruff:')).map((detector) => detector.slice(5));
  const python = loadRules().filter((rule) => rule.languages.includes('python'));
  const codes = python.flatMap(detectorCodes);
  const lines = Array.from({ length: 12 }, (_, index) => index + 1);
  const name = `${'long_directory_name/'.repeat(4)}a.py`;
  const { write, call } = startProject(t, { [name]: 'x = 1\n'.repeat(lines.length) }, {
    ruff: ruffFinds(...codes.flatMap((code) => lines.map((line) => [code, line]))),
  });
  const texts = [write(name), ...Array.from({ length: 5 }, () => call('TodoWrite', { todos: [] }))];
  assert.deepEqual(texts.filter((text) => text.length >= 9000), []);
  const delivered = new Set(texts.flatMap(idsIn));
  assert.deepEqual(python.filter(({ id }) => !delivered.has(id)), []);
  assert.ok(python.filter((rule) => detectorCodes(rule).length).every(({ id }) => texts[0].includes(id)), 'each broken rule is named');
});
