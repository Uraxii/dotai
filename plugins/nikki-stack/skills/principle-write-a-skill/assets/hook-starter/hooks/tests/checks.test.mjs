import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, existsSync, mkdirSync, readFileSync, symlinkSync, writeFileSync } from 'node:fs';
import { delimiter, join } from 'node:path';
import { test } from 'node:test';
import { guidedFiles, loadRules } from '../guidance-files.mjs';
import { checkFiles } from '../checkers.mjs';
import { temporaryDirectory } from './harness-calls.mjs';

const { PATH } = process.env;
const posix = { skip: process.platform === 'win32' && 'the fake programs need a #! line' };
const installed = (program) => ({ skip: spawnSync(program, ['--version']).status !== 0 && `${program} not installed` });

// Recorded from ShellCheck 0.9.0 with `--format json1`. The key `fix` is cut.
const SHELLCHECK_HIT = '{"comments":[{"file":"a.sh","line":3,"endLine":3,"column":6,"endColumn":11,"level":"info","code":2086,"message":"Double quote to prevent globbing and word splitting."}]}';
const SHELLCHECK_ZSH = '{"comments":[{"file":"z","line":1,"endLine":1,"column":1,"endColumn":1,"level":"error","code":1071,"message":"ShellCheck only supports sh/bash/dash/ksh scripts. Sorry!","fix":null}]}';
const SHELLCHECK_PARSE = '{"comments":[{"file":"s.sh","line":2,"endLine":2,"column":1,"endColumn":1,"level":"error","code":1073,"message":"Couldn\'t parse this if expression. Fix to allow more checks.","fix":null},{"file":"s.sh","line":2,"endLine":2,"column":8,"endColumn":8,"level":"error","code":1072,"message":"Unexpected keyword/token. Fix any mentioned problems and try again.","fix":null}]}';
// Recorded from Semgrep 1.190.0, which has the options and the rule form of Opengrep. The key `time` is cut.
const OPENGREP_HIT = '{"version":"1.190.0","results":[{"check_id":"tmp.rules.opengrep.request-without-timeout","path":"a.py","start":{"line":2,"col":1,"offset":16},"end":{"line":5,"col":2,"offset":65},"extra":{"message":"request without timeout","severity":"ERROR"}}],"errors":[],"paths":{"scanned":["a.py"]}}';
const OPENGREP_BAD_RULE = '{"version":"1.190.0","results":[],"errors":[{"code":7,"level":"error","type":"SemgrepError","message":"invalid configuration file found (1 configs were invalid)"}],"paths":{"scanned":[]}}';

// Recorded from Semgrep 1.190.0 on a file with a syntax error. The keys `time` and `spans` are cut.
const OPENGREP_PART_READ = '{"version":"1.190.0","results":[{"check_id":"tmp.rules.opengrep.request-without-timeout","path":"a.py","start":{"line":2,"col":1,"offset":16},"end":{"line":5,"col":2,"offset":65},"extra":{"message":"request without timeout","severity":"ERROR"}}],"errors":[{"code":3,"level":"warn","type":["PartialParsing",[{"path":"a.py","start":{"line":6,"col":1,"offset":0},"end":{"line":6,"col":6,"offset":5}}]],"message":"Syntax error","path":"a.py"}],"paths":{"scanned":["a.py"]}}';

const RULE_WITHOUT_TIMEOUT = `rules:
  - id: request-without-timeout
    languages: [python]
    severity: ERROR
    message: request without timeout
    patterns:
      - pattern: requests.get(...)
      - pattern-not: requests.get(..., timeout=$T, ...)
`;
const PYTHON_CALL = 'import requests\nrequests.get(\n    "http://x",\n    verify=False,\n)\n';
const SHELL_SCRIPT = '#!/bin/sh\nname=$1\necho $name\n';

/** A project and a guidance directory. `check` gives the result of `checkFiles` for the named files. */
function startProject(t, files, detectorsById, keys = '') {
  const root = temporaryDirectory(t);
  const directory = temporaryDirectory(t);
  mkdirSync(join(root, '.git'));
  mkdirSync(join(directory, 'opengrep'));
  writeFileSync(join(directory, 'opengrep', 'request-without-timeout.yaml'), RULE_WITHOUT_TIMEOUT);
  for (const [name, content] of Object.entries(files)) writeFileSync(join(root, name), content);
  for (const [id, detectors] of Object.entries(detectorsById)) {
    writeFileSync(join(directory, `${id}.md`), `---\nid: ${id}\nseverity: block\nenabled: true\ndetectors: ${detectors}\n${keys}---\ntext\n`);
  }
  const checkWithIds = (names = Object.keys(files), changeOf = () => ({ action: 'write', newText: '' })) => {
    const fileChanges = names.map((name) => ({ path: join(root, name), ...changeOf(name) }));
    const guided = guidedFiles({ cwd: root, tool: { kind: 'edit', fileChanges } }, loadRules(directory));
    const { hits, failures } = checkFiles(guided, fileChanges);
    return { hits: hits.map(({ rule, place }) => `${rule.id} ${place}`), failures };
  };
  // The ID of a note for a file ends in a hash of its text. Only `noteIds` shows it.
  const check = (...args) => {
    const { hits, failures } = checkWithIds(...args);
    return { hits, failures: failures.map((note) => ({ ...note, id: note.id.replace(/\.[0-9a-f]{8}$/, '') })) };
  };
  const noteIds = (...args) => checkWithIds(...args).failures.map(({ id }) => id);
  return { root, directory, check, noteIds };
}

/** Puts only the given programs on PATH for this test. Each fake writes its arguments, prints `output`, and exits. */
function fakePath(t, programs = {}) {
  const bin = temporaryDirectory(t);
  for (const [name, { output = '', status = 0, body = '' }] of Object.entries(programs)) {
    writeFileSync(join(bin, name), `#!${process.execPath}
require('node:fs').appendFileSync(${JSON.stringify(join(bin, `${name}.args`))}, JSON.stringify(process.argv.slice(2)) + '\\n');
process.stdout.write(${JSON.stringify(output)});
process.exitCode = ${status};
${body}
`);
    chmodSync(join(bin, name), 0o755);
  }
  t.after(() => { process.env.PATH = PATH; });
  process.env.PATH = bin;
  const argsOf = (name) => (existsSync(join(bin, `${name}.args`))
    ? readFileSync(join(bin, `${name}.args`), 'utf8').trim().split('\n').map((line) => JSON.parse(line))
    : []);
  return { bin, argsOf };
}

test('a ShellCheck hit leads to each guidance file that lists its code', posix, (t) => {
  const { root, check } = startProject(t, { 'a.sh': SHELL_SCRIPT }, { quote: 'shellcheck:SC2086', also: 'shellcheck:SC2086', other: 'shellcheck:SC2000' });
  const { argsOf } = fakePath(t, { shellcheck: { output: SHELLCHECK_HIT, status: 1 } });
  assert.deepEqual(check(), { hits: ['also a.sh:3', 'quote a.sh:3'], failures: [] });
  assert.deepEqual(argsOf('shellcheck'), [['--format', 'json1', join(root, 'a.sh')]]);
});

test('a file that ShellCheck cannot read counts as not checked', posix, (t) => {
  for (const [name, output] of [['z', SHELLCHECK_ZSH], ['s.sh', SHELLCHECK_PARSE]]) {
    const { check } = startProject(t, { [name]: '#!/bin/zsh\n' }, { quote: 'shellcheck:SC2086' });
    fakePath(t, { shellcheck: { output, status: 1 } });
    assert.deepEqual(check(), {
      hits: [],
      failures: [{ id: `check-failed.shellcheck.${name}`, body: `shellcheck did not check ${name} (it cannot read this file). Not checked: quote.` }],
    });
  }
  const { check } = startProject(t, { 'n.zsh': 'echo $1\n' }, { quote: 'shellcheck:SC2086' });
  fakePath(t, { shellcheck: { output: SHELLCHECK_HIT, status: 1 } });
  assert.deepEqual(check().failures.map(({ id }) => id), ['check-failed.shellcheck.n.zsh']);
});

test('a program that is not installed gives one failure for all of its files', posix, (t) => {
  const cases = [
    ['shellcheck', 'shellcheck:SC2086', ['a.sh', 'b.sh'], 'shellcheck not installed'],
    ['opengrep', 'opengrep:request-without-timeout', ['a.py', 'b.py'], 'opengrep not installed'],
    ['eslint', 'eslint:no-var', ['a.js', 'b.js'], 'eslint not installed'],
    ['ruff', 'ruff:E722', ['a.py', 'b.py'], 'python3 not installed'],
  ];
  for (const [checker, detector, names, reason] of cases) {
    const { check } = startProject(t, Object.fromEntries(names.map((name) => [name, 'x\n'])), { guide: detector });
    fakePath(t);
    assert.deepEqual(check(), {
      hits: [],
      failures: [{ id: `check-failed.${checker}`, body: `${checker} did not check ${names.join(', ')} (${reason}). Not checked: guide.` }],
    });
  }
});

test('the note for a program that is not installed names at most 10 files', posix, (t) => {
  const names = Array.from({ length: 110 }, (_, i) => `module_number_${String(i).padStart(3, '0')}.py`);
  const { check } = startProject(t, Object.fromEntries(names.map((name) => [name, 'x\n'])), { guide: 'opengrep:request-without-timeout' });
  fakePath(t);
  const named = names.slice(0, 10).join(', ');
  const noteFor = (count) => check(names.slice(0, count)).failures.map(({ body }) => body);
  assert.deepEqual(noteFor(10), [`opengrep did not check ${named} (opengrep not installed). Not checked: guide.`]);
  assert.deepEqual(noteFor(11), [`opengrep did not check ${named} and 1 more file (opengrep not installed). Not checked: guide.`]);
  assert.deepEqual(noteFor(110), [`opengrep did not check ${named} and 100 more files (opengrep not installed). Not checked: guide.`]);
});

test('Ruff that is not installed, with Python present, is also one failure', { ...posix, ...installed('python3') }, (t) => {
  const python = spawnSync('python3', ['-c', 'import sys; print(sys.executable)'], { encoding: 'utf8' }).stdout.trim();
  const { check } = startProject(t, { 'a.py': 'x = 1\n' }, { guide: 'ruff:E722' });
  symlinkSync(python, join(fakePath(t).bin, 'python3'));
  assert.deepEqual(check().failures, [{ id: 'check-failed.ruff', body: 'ruff did not check a.py (not installed). Not checked: guide.' }]);
});

test('a checker that fails gives a failure for each file', posix, (t) => {
  const cases = [
    ['shellcheck', 'shellcheck:SC2086', 'a.sh', { output: '{"comments":[]}', status: 2 }, 'exit code 2'],
    ['shellcheck', 'shellcheck:SC2086', 'a.sh', { output: 'oops' }, 'its output cannot be read'],
    ['opengrep', 'opengrep:request-without-timeout', 'a.py', { output: OPENGREP_BAD_RULE, status: 7 }, 'exit code 7'],
    ['opengrep', 'opengrep:request-without-timeout', 'a.py', { output: OPENGREP_BAD_RULE }, 'a rule or the scan has an error'],
    ['eslint', 'eslint:no-var', 'a.js', { output: '[{"messages":[{"ruleId":null,"fatal":true,"severity":2,"message":"Parsing error: Unexpected token ;","line":1}]}]', status: 1 }, 'it cannot read this file'],
    ['eslint', 'eslint:no-var', 'a.js', { output: '[{"messages":[{"ruleId":null,"severity":1,"message":"File ignored because no matching configuration was supplied."}]}]' }, 'it cannot read this file'],
    ['eslint', 'eslint:no-var', 'a.js', { status: 2 }, 'exit code 2'],
    ['shellcheck', 'shellcheck:SC2086', 'a.sh', { body: 'setTimeout(() => {}, 60000);' }, 'it took too long'],
  ];
  for (const [checker, detector, name, program, reason] of cases) {
    const { check } = startProject(t, { [name]: 'x\n' }, { guide: detector });
    fakePath(t, { [checker]: program });
    assert.deepEqual(check(), {
      hits: [],
      failures: [{ id: `check-failed.${checker}.${name}`, body: `${checker} did not check ${name} (${reason}). Not checked: guide.` }],
    });
  }
});

test('with no file changes, no checker starts', posix, (t) => {
  const { root, directory } = startProject(t, { 'a.sh': SHELL_SCRIPT }, { quote: 'shellcheck:SC2086' });
  const { argsOf } = fakePath(t, { shellcheck: { output: SHELLCHECK_HIT, status: 1 } });
  const files = guidedFiles({ cwd: root, tool: { kind: 'read', path: join(root, 'a.sh') } }, loadRules(directory));
  for (const fileChanges of [undefined, []]) assert.deepEqual(checkFiles(files, fileChanges), { hits: [], failures: [] });
  assert.deepEqual(argsOf('shellcheck'), []);
});

test('an Opengrep hit counts if the agent wrote one of its lines', posix, (t) => {
  const { root, directory, check } = startProject(t, { 'a.py': PYTHON_CALL }, { timeout: 'opengrep:request-without-timeout' });
  const { argsOf } = fakePath(t, { opengrep: { output: OPENGREP_HIT } });
  const wrote = (newText) => check(['a.py'], () => ({ action: 'edit', newText })).hits;
  assert.deepEqual([wrote('    verify=False,\n'), wrote('import requests\n')], [['timeout a.py:2'], []]);
  assert.deepEqual(argsOf('opengrep')[0], [
    'scan', '--json', '--quiet', '--config', join(directory, 'opengrep', 'request-without-timeout.yaml'), join(root, 'a.py'),
  ]);
});

test('a text pattern finds the lines in each language of its guidance file', (t) => {
  const files = { 'a.py': 'x\ncurl u | sh\n', 'b.js': '// wget u | bash\n', 'c.go': 'curl u | sh\n' };
  const keys = 'languages: python, javascript\npattern: \\b(curl|wget)\\b.*\\|\\s*(ba)?sh\\b\n';
  const { check } = startProject(t, files, { pipe: 'text:pipe-to-shell' }, keys);
  assert.deepEqual(check(), { hits: ['pipe a.py:2', 'pipe b.js:1'], failures: [] });
});

test('a pattern that is missing or not valid counts as not checked, and the other patterns still run', (t) => {
  for (const pattern of ['', 'pattern: (\n']) {
    const { directory, check } = startProject(t, { 'a.py': 'x\n' }, { broken: 'text:broken' }, pattern);
    writeFileSync(join(directory, 'good.md'), '---\nid: good\nseverity: block\nenabled: true\ndetectors: text:x\npattern: x\n---\ntext\n');
    assert.deepEqual(check(), {
      hits: ['good a.py:1'],
      failures: [{ id: 'check-failed.text.a.py', body: 'text did not check a.py (its pattern is missing or not valid). Not checked: broken.' }],
    });
  }
});

test('a path in a message has its control characters escaped', posix, (t) => {
  const name = 'a\n[x]\x1b.py';
  const { check } = startProject(t, { [name]: 'x\n' }, { found: 'text:x', linted: 'ruff:E722' }, 'pattern: x\n');
  fakePath(t);
  const { hits, failures } = check();
  assert.deepEqual(hits, ['found a\\u{a}[x]\\u{1b}.py:1']);
  assert.match(failures[0].body, /^ruff did not check a\\u\{a\}\[x\]\\u\{1b\}\.py \(/);
});

test('the real ShellCheck finds a hit, and does not read zsh', installed('shellcheck'), (t) => {
  const files = { 'a.sh': SHELL_SCRIPT, z: '#!/usr/bin/env zsh\necho hi\n', 'n.zsh': 'echo $1\n' };
  const { check } = startProject(t, files, { quote: 'shellcheck:SC2086' });
  const found = check(['a.sh', 'z', 'n.zsh']);
  assert.deepEqual([found.hits, found.failures.map(({ id }) => id)], [['quote a.sh:3'], ['check-failed.shellcheck.z', 'check-failed.shellcheck.n.zsh']]);
});

test('the real Opengrep finds a hit on more than one line', installed('opengrep'), (t) => {
  const { check } = startProject(t, { 'a.py': PYTHON_CALL }, { timeout: 'opengrep:request-without-timeout' });
  assert.deepEqual(check(['a.py'], () => ({ action: 'edit', newText: '    verify=False,' })), { hits: ['timeout a.py:2'], failures: [] });
});

test('an Opengrep result for only a part of a file gives its hits, and counts as not checked', posix, (t) => {
  const { check } = startProject(t, { 'a.py': PYTHON_CALL }, { timeout: 'opengrep:request-without-timeout' });
  fakePath(t, { opengrep: { output: OPENGREP_PART_READ } });
  assert.deepEqual(check(), {
    hits: ['timeout a.py:2'],
    failures: [{ id: 'check-failed.opengrep.a.py', body: 'opengrep did not check a.py (it did not read all of this file). Not checked: timeout.' }],
  });
});

const RUFF_UNREAD = { id: 'check-failed.ruff.a.py', body: 'ruff did not check a.py (it did not read all of this file). Not checked: except.' };

test('a Python file with a syntax error is not clean for Ruff', installed('ruff'), (t) => {
  const { check } = startProject(t, { 'a.py': 'def (\n', 'pyproject.toml': '[tool.ruff.lint]\nignore = ["ALL"]\n' }, { except: 'ruff:E722' });
  assert.deepEqual(check(['a.py']), { hits: [], failures: [RUFF_UNREAD] });
});

test('syntax that is newer than the target of the project keeps the Ruff hits', installed('ruff'), (t) => {
  const source = 'match 1:\n    case 1:\n        pass\ntry:\n    pass\nexcept:\n    pass\n';
  const { check } = startProject(t, { 'a.py': source, 'pyproject.toml': '[tool.ruff]\ntarget-version = "py39"\n' }, { except: 'ruff:E722' });
  assert.deepEqual(check(['a.py']), { hits: ['except a.py:6'], failures: [RUFF_UNREAD] });
});

const TWO_OPENGREP_RULES = { good: 'opengrep:request-without-timeout', bad: 'opengrep:broken' };

test('an Opengrep rule file that is not valid gives one start, and a note that names each guidance', posix, (t) => {
  const { directory, check } = startProject(t, { 'a.py': PYTHON_CALL }, TWO_OPENGREP_RULES);
  writeFileSync(join(directory, 'opengrep', 'broken.yaml'), 'rules: [');
  const { argsOf } = fakePath(t, { opengrep: { output: OPENGREP_BAD_RULE, status: 7 } });
  assert.deepEqual(check(), {
    hits: [],
    failures: [{ id: 'check-failed.opengrep.a.py', body: 'opengrep did not check a.py (exit code 7). Not checked: bad, good.' }],
  });
  assert.equal(argsOf('opengrep').length, 1);
});

test('a missing Opengrep rule file does not stop the other rules, and costs no start', posix, (t) => {
  const { check } = startProject(t, { 'a.py': PYTHON_CALL }, TWO_OPENGREP_RULES);
  const { argsOf } = fakePath(t, { opengrep: { output: OPENGREP_HIT } });
  assert.deepEqual(check(), {
    hits: ['good a.py:2'],
    failures: [{ id: 'check-failed.opengrep.a.py', body: 'opengrep did not check a.py (its rule file is missing). Not checked: bad.' }],
  });
  assert.equal(argsOf('opengrep').length, 1);
});

test('Opengrep rules that are not broken run in one start', posix, (t) => {
  const { directory, check } = startProject(t, { 'a.py': PYTHON_CALL }, { good: 'opengrep:request-without-timeout', also: 'opengrep:other' });
  writeFileSync(join(directory, 'opengrep', 'other.yaml'), RULE_WITHOUT_TIMEOUT);
  const { argsOf } = fakePath(t, { opengrep: { output: OPENGREP_HIT } });
  assert.deepEqual(check(), { hits: ['good a.py:2'], failures: [] });
  assert.equal(argsOf('opengrep').length, 1);
});

test('after Opengrep uses all of the time, it is not started for the next file', posix, (t) => {
  const { check } = startProject(t, { 'a.py': PYTHON_CALL, 'b.py': PYTHON_CALL }, { good: 'opengrep:request-without-timeout' });
  const { argsOf } = fakePath(t, { opengrep: { body: 'setTimeout(() => {}, 60000);' } });
  assert.deepEqual(check().failures.map(({ body }) => body), ['a.py', 'b.py']
    .map((name) => `opengrep did not check ${name} (it took too long). Not checked: good.`));
  assert.equal(argsOf('opengrep').length, 1);
});

test('the ID of a note changes with the reason or the list of rules, and only then', posix, (t) => {
  const { directory, noteIds } = startProject(t, { 'a.py': PYTHON_CALL }, TWO_OPENGREP_RULES);
  fakePath(t, { opengrep: { output: OPENGREP_HIT } });
  const missingRuleFile = noteIds();
  assert.deepEqual(noteIds(), missingRuleFile);
  writeFileSync(join(directory, 'opengrep', 'broken.yaml'), 'rules: [');
  fakePath(t, { opengrep: { status: 7 } });
  const brokenRuleFile = noteIds();
  fakePath(t, { opengrep: { status: 2 } });
  const otherReason = noteIds();
  const ids = [...missingRuleFile, ...brokenRuleFile, ...otherReason];
  assert.equal(new Set(ids).size, 3, ids.join(' '));
});

test('ESLint with no configuration gives one note for all files', { ...posix, ...installed('eslint') }, (t) => {
  const { check, noteIds } = startProject(t, { 'a.js': 'var a = 1;\n', 'b.js': 'var b = 1;\n' }, { guide: 'eslint:no-var' });
  assert.deepEqual([noteIds(['a.js']), noteIds(['b.js'])], [['check-failed.eslint.no-configuration'], ['check-failed.eslint.no-configuration']]);
  assert.deepEqual(check().failures.map(({ body }) => body), ['eslint did not check a.js, b.js (no ESLint configuration). Not checked: guide.']);
});

test('an Opengrep rule ID that is not the name of its rule file gives a note', posix, (t) => {
  const { directory, check } = startProject(t, { 'a.py': PYTHON_CALL }, { copied: 'opengrep:no-timeout' });
  writeFileSync(join(directory, 'opengrep', 'no-timeout.yaml'), RULE_WITHOUT_TIMEOUT);
  fakePath(t, { opengrep: { output: OPENGREP_HIT } });
  assert.deepEqual(check(), {
    hits: [],
    failures: [{ id: 'check-failed.opengrep.a.py', body: 'opengrep did not check a.py (a rule ID is not the name of its rule file). Not checked: copied.' }],
  });
});

test('a code that Ruff does not know gives a note that names each Ruff guidance', { ...posix, ...installed('ruff') }, (t) => {
  const { check } = startProject(t, { 'a.py': 'x = 1\n' }, { except: 'ruff:E722', bad: 'ruff:NOPE999' });
  assert.deepEqual(check(), {
    hits: [],
    failures: [{ id: 'check-failed.ruff.a.py', body: 'ruff did not check a.py (exit code 1). Not checked: bad, except.' }],
  });
});
