import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { claudeCall, PASS, runHook, temporaryDirectory } from './hook-process.mjs';

const isInstalled = (program) => spawnSync(program, ['--version']).status === 0;
const requires = (...programs) => {
  const missing = programs.filter((program) => !isInstalled(program));
  return { skip: missing.length ? `${missing.join(', ')} not installed` : false };
};
const python = requires('python3');
const ruff = requires('python3', 'ruff');
const eslint = requires('eslint');

const TWO_FORS = 'pages = [page for part in parts for page in part]\n';
const NO_VAR_CONFIG = "export default [{ rules: { 'no-var': 'error' } }];\n";

/** A project directory with its own session state. Each call is one hook process, and gives its output. */
function startProject(t, files = {}) {
  const directory = temporaryDirectory(t);
  const state = temporaryDirectory(t);
  const path = (name) => join(directory, name);
  const writeFile = (name, content) => {
    mkdirSync(dirname(path(name)), { recursive: true });
    writeFileSync(path(name), content);
  };
  mkdirSync(path('.git'));
  for (const [name, content] of Object.entries(files)) writeFile(name, content);

  const start = (event, input, { harness = 'claude', env } = {}) => runHook(harness, { session_id: 's1', sessionId: 's1', cwd: directory, ...input }, {
    hookId: 'edit:code-quality',
    event,
    env: { TMPDIR: state, TEMP: state, TMP: state, PATH: process.env.PATH, ...env },
  });
  const call = (event, input, options) => {
    const { stdout, stderr, exitCode } = start(event, input, options);
    assert.deepEqual({ stderr, exitCode }, { stderr: '', exitCode: 0 });
    const output = JSON.parse(stdout || '{}').hookSpecificOutput ?? {};
    return { deny: output.permissionDecisionReason ?? '', context: output.additionalContext ?? '' };
  };
  const toolCall = (toolName, name, args) => {
    const { tool_name, tool_input } = claudeCall(toolName, { file_path: path(name), ...args });
    return { tool_name, tool_input };
  };
  return {
    path,
    writeFile,
    start,
    call,
    write: (name, content, options) => call('pre-tool', toolCall('Write', name, { content }), options),
    edit: (name, args) => call('pre-tool', toolCall('Edit', name, args)),
    patch: (...lines) => call('pre-tool', { tool_name: 'apply_patch', tool_input: { command: ['*** Begin Patch', ...lines, '*** End Patch', ''].join('\n') } }, { harness: 'codex' }),
    afterWrite: (name, options) => call('post-tool', toolCall('Write', name, { content: '' }), options),
    afterRead: (name, input) => call('post-tool', { ...toolCall('Read', name, {}), ...input }),
    prompt: (prompt) => call('prompt', { prompt }),
    sessionStart: (source) => call('session-start', { source }),
  };
}

/** A PATH that has only these programs, each with the given shell script. */
function pathWith(t, scripts) {
  const directory = temporaryDirectory(t);
  for (const [name, script] of Object.entries(scripts)) {
    writeFileSync(join(directory, name), `#!/bin/sh\n${script}\n`);
    chmodSync(join(directory, name), 0o755);
  }
  return { env: { PATH: directory } };
}

const realProgram = (name) => `exec '${spawnSync('sh', ['-c', `command -v ${name}`], { encoding: 'utf8' }).stdout.trim()}' "$@"`;

const DENY_CASES = [
  ['py.comprehension.one-for', 'app.py', TWO_FORS, 'pages = [page for page in parts]\n', python],
  ['py.error.bare-except', 'app.py', 'try:\n    x = 1\nexcept:\n    x = 2\n', 'try:\n    x = 1\nexcept ValueError:\n    x = 2\n', ruff],
  ['py.function.mutable-default', 'app.py', 'def f(x=[]) -> None:\n    x.append(1)\n', 'def f(x=None) -> None:\n    x.append(1)\n', ruff],
  ['py.import.no-star', 'app.py', 'from os import *\n', 'from os import path\n', ruff],
  ['ts.binding.no-var', 'app.js', 'var x = 1;\n', 'const x = 1;\n', eslint],
];
for (const [ruleId, name, badText, goodText, options] of DENY_CASES) {
  test(`${ruleId} denies a bad text and passes a good text`, options, (t) => {
    const project = startProject(t, { 'eslint.config.mjs': NO_VAR_CONFIG });
    assert.match(project.write(name, badText).deny, new RegExp(`\\n\\n\\[${ruleId.replaceAll('.', '\\.')}\\] block at ${name}:\\d\\n`));
    assert.equal(project.write(name, goodText).deny, '');
  });
}

test('a deny has the header, the announcement, the place, and the rule', python, (t) => {
  assert.equal(startProject(t).write('app.py', TWO_FORS, pathWith(t, { python3: realProgram('python3') })).deny, [
    'Blocked: this edit adds code that breaks a block guideline. Fix it, then retry the edit.\nProject standards, configs and lints override these defaults.',
    'Start your next message to the user with this line exactly as written, on its own first line and with nothing appended to it, so the developer can see which nikki-stack code-quality guidelines were issued. This printed line is all they need about guidelines, so there\'s no need to add, anywhere in your reply, which ones applied: nikki-stack code quality: py.comprehension.one-for guideline provided',
    '[py.comprehension.one-for] block at app.py:1\nOne `for` per comprehension. Use a loop or `itertools.chain.from_iterable`.\nChange each line above to follow this guideline, and do not repeat this problem in later edits.',
    'Notice: ruff is not installed, so ruff did not check app.py.',
  ].join('\n\n'));
});

for (const [harness, input, output] of [
  ['claude', (path) => ({ tool_name: 'Write', tool_input: { file_path: path, content: TWO_FORS } }), (o) => o.hookSpecificOutput.permissionDecision === 'deny' && o.hookSpecificOutput.permissionDecisionReason],
  ['codex', () => ({ tool_name: 'apply_patch', tool_input: { command: `*** Begin Patch\n*** Add File: app.py\n+${TWO_FORS}*** End Patch\n` } }), (o) => o.hookSpecificOutput.permissionDecision === 'deny' && o.hookSpecificOutput.permissionDecisionReason],
  ['copilot', () => ({ toolName: 'create', toolArgs: { path: 'app.py', file_text: TWO_FORS } }), (o) => o.permissionDecision === 'deny' && o.permissionDecisionReason],
  ['devin', () => ({ tool_name: 'write', tool_input: { file_path: 'app.py', content: TWO_FORS } }), (o) => o.decision === 'block' && o.reason],
]) {
  test(`${harness}: denies a pending write`, python, (t) => {
    const project = startProject(t);
    const { stdout } = project.start('pre-tool', input(project.path('app.py')), { harness });
    assert.match(output(JSON.parse(stdout)), /\[py\.comprehension\.one-for\] block at app\.py:1/);
  });
}

test('the first file of a language gives its global rules one time, for each agent and after a compaction', (t) => {
  const project = startProject(t, { 'main.gd': '' });
  const first = project.afterRead('main.gd').context;
  assert.match(first, /^Code-quality guidelines \(nikki-stack\):\n/);
  assert.match(first, /applied: nikki-stack code quality: all\.comment\.no-commented-out-code, .+ guidelines provided\n\n/);
  assert.match(first, /\n\n\[gd\.null\.truthiness\] warn\n/);
  assert.equal(project.afterRead('main.gd').context, '');
  assert.match(project.afterRead('main.gd', { agent_id: 'a1' }).context, /\[gd\.null\.truthiness\] warn\n/);
  assert.match(project.sessionStart('compact').context, /\[gd\.null\.truthiness\] warn\n/);
  assert.equal(project.sessionStart('startup').context, '');
  assert.equal(project.sessionStart('clear').context, '');
  assert.match(project.afterRead('main.gd').context, /\[gd\.null\.truthiness\] warn\n/);
});

test('rules that do not fit in one message come with the next one', ruff, (t) => {
  const manyHits = 'from os import *\nimport sys\ndef f(x=[]):\n    try:\n        print("%s" % 5)\n        assert x == 77\n    except:\n        y = [g(h(a)) for b in x for a in b]\n';
  const project = startProject(t, { 'a.py': manyHits, 'b.ts': '', 'c.cs': '', 'd.gd': '' });
  const command = `*** Begin Patch\n${['a.py', 'b.ts', 'c.cs', 'd.gd'].map((name) => `*** Add File: ${name}\n+x\n`).join('')}*** End Patch\n`;
  const first = project.call('post-tool', { tool_name: 'apply_patch', tool_input: { command } }, { harness: 'codex' }).context;
  const second = project.prompt('continue').context;
  const idsIn = (text) => [...text.matchAll(/^\[([\w.-]+)\] (?:warn|block)( at .*)?$/gm)].map(([, id]) => id);
  assert.ok(first.length <= 9000 && first.length > 8500, `length ${first.length}`);
  assert.ok(first.includes(`code quality: ${idsIn(first).join(', ')} guidelines provided`));
  assert.match(first, /\[py\.import\.no-star\] warn at a\.py:1\n/);
  assert.ok(!idsIn(first).includes('ts.typing.strengthen-where-partial'));
  assert.match(second, /\[ts\.typing\.strengthen-where-partial\] warn\n/);
  assert.deepEqual(idsIn(second).filter((id) => idsIn(first).includes(id)), []);
  assert.equal(project.prompt('continue').context, '');
});

test('a prompt gives the rules of a file type that it names, and of a keyword', (t) => {
  const named = startProject(t).prompt('Flatten the lists in src/parser.py.').context;
  assert.match(named, /\[py\.comprehension\.one-for\] warn\nOne `for`/);
  assert.match(named, /\[py\.data\.dataclass-over-dict\] warn\n/);
  assert.equal(startProject(t).prompt('flatten the pancake').context, '');
});

test('after a write, the broken rules come as warnings, and again only for a new hit', python, (t) => {
  const nested = 'x = [f(g(a)) for a in b]\n';
  const project = startProject(t, { 'app.py': nested });
  assert.match(project.afterWrite('app.py').context, /\[py\.comprehension\.no-nested-call\] warn at app\.py:1\n/);
  assert.equal(project.afterWrite('app.py').context, '');
  project.write('app.py', nested + nested);
  project.writeFile('app.py', nested + nested);
  assert.match(project.afterWrite('app.py').context, /\[py\.comprehension\.no-nested-call\] warn at app\.py:1, app\.py:2\n/);
  for (let count = 0; count < 20; count += 1) project.prompt('continue');
  assert.match(project.afterWrite('app.py').context, /\[py\.comprehension\.no-nested-call\] warn at app\.py:1, app\.py:2\n/);
});

test('an edit is checked with the full new text, and an old hit does not deny', python, (t) => {
  const project = startProject(t, { 'app.py': `import os\n${TWO_FORS}` });
  assert.equal(project.edit('app.py', { old_string: 'import os', new_string: 'import sys' }).deny, '');
  assert.match(project.edit('app.py', { old_string: 'import os\n', new_string: `import os\n${TWO_FORS.replace('pages', 'more')}` }).deny, /block at app\.py:2\n/);
  const { deny, context } = project.edit('app.py', { old_string: 'absent', new_string: TWO_FORS });
  assert.equal(deny, '');
  assert.match(context, /Notice: did not check app\.py: could not build the text this edit leaves, so the hook checks it after the write\./);
});

test('replace_all and CRLF files are applied as the edit tool does', python, (t) => {
  const project = startProject(t, { 'all.py': 'x = 1\nx = 1\n', 'crlf.py': 'a = 1\r\nb = 2\r\n' });
  const comprehension = 'x = [a for b in c for a in b]';
  assert.match(project.edit('all.py', { old_string: 'x = 1', new_string: comprehension, replace_all: true }).deny, /block at all\.py:1, all\.py:2\n/);
  assert.match(project.edit('all.py', { old_string: 'x = 1', new_string: comprehension }).context, /could not build the text/);
  assert.match(project.edit('crlf.py', { old_string: 'a = 1\nb = 2', new_string: `a = 1\n${comprehension}` }).deny, /block at crlf\.py:2\n/);
});

test('a patch with two files is checked before and after the write', python, (t) => {
  const project = startProject(t, { 'old.py': 'def f():\n    x = 1\n\ndef g():\n    x = 1\n' });
  const { deny } = project.patch('*** Add File: new.py', '+x = 1', '*** Update File: old.py', '@@ def g():', '-    x = 1', '+    x = [a for b in c for a in b]');
  assert.match(deny, /\[py\.comprehension\.one-for\] block at old\.py:5\n/);

  const patch = '*** Begin Patch\n*** Add File: new.py\n+x\n*** Update File: old.py\n@@\n+x\n*** End Patch\n';
  const { context } = startProject(t, { 'new.py': TWO_FORS, 'old.py': TWO_FORS }).call('post-tool', { tool_name: 'apply_patch', tool_input: { command: patch } }, { harness: 'codex' });
  assert.match(context, /\[py\.comprehension\.one-for\] warn at new\.py:1, old\.py:1\n/);
});

test('a patch that does not match the file is not checked before the write', python, (t) => {
  const { deny, context } = startProject(t, { 'old.py': 'x = 1\n' }).patch('*** Update File: old.py', '@@', '-y = 1', `+${TWO_FORS.trim()}`);
  assert.equal(deny, '');
  assert.match(context, /Notice: did not check old\.py: could not build the text/);
});

test('a patch that also changes the lint settings gives no deny', ruff, (t) => {
  const project = startProject(t, { 'ruff.toml': 'line-length = 80\n', 'notes.txt': 'a\n' });
  const star = ['*** Add File: app.py', '+from os import *'];
  assert.match(project.patch('*** Update File: notes.txt', '@@', '-a', '+b', ...star).deny, /\[py\.import\.no-star\] block/);
  const { deny, context } = project.patch('*** Update File: ruff.toml', '@@', '-line-length = 80', '+line-length = 100', ...star);
  assert.equal(deny, '');
  assert.match(context, /Notice: this edit also changes ruff\.toml, so ruff findings in app\.py are warnings until it is written\./);
});

test('a patch that also changes a module of the ESLint config gives no deny', eslint, (t) => {
  const project = startProject(t, {
    'eslint.config.mjs': "import rules from './rules.mjs';\nexport default [{ rules }];\n",
    'rules.mjs': "export default { 'no-var': 'error' };\n",
    'other.mjs': 'export default 1;\n',
  });
  const badFile = ['*** Add File: app.js', '+var x = 1;'];
  assert.match(project.patch('*** Update File: other.mjs', '@@', '-export default 1;', '+export default 2;', ...badFile).deny, /\[ts\.binding\.no-var\] block/);
  const { deny, context } = project.patch('*** Update File: rules.mjs', '@@', "-export default { 'no-var': 'error' };", '+export default {};', ...badFile);
  assert.equal(deny, '');
  assert.match(context, /Notice: this edit also changes rules\.mjs, so eslint findings in app\.js are warnings until it is written\./);
});

test('the lint settings of the project win', { skip: ruff.skip || eslint.skip }, (t) => {
  const project = startProject(t, {
    'base.toml': '[lint]\nignore = ["F403"]\n',
    'ruff.toml': 'extend = "base.toml"\n',
    'eslint.config.mjs': NO_VAR_CONFIG.replace('error', 'warn'),
  });
  assert.equal(project.write('app.py', 'from os import *\n').deny, '');
  assert.match(project.write('app.py', 'def f(x=[]): pass\n').deny, /\[py\.function\.mutable-default\] block/);
  assert.equal(project.write('app.js', 'var x = 1;\n').deny, '');
  project.writeFile('app.js', 'var x = 1;\n');
  assert.match(project.afterWrite('app.js').context, /\[ts\.binding\.no-var\] warn at app\.js:1\n/);
});

test('a file that git ignores is not checked with Ruff', ruff, (t) => {
  const project = startProject(t, { '.gitignore': 'made/\n' });
  spawnSync('git', ['init', '--quiet', project.path('.')]);
  const { deny, context } = project.write('made/app.py', 'from os import *\n');
  assert.equal(deny, '');
  assert.match(context, /Notice: ruff skips this file, as git ignores it, so ruff did not check made\/app\.py\./);
});

test('gives no output for a file with no rules, in an excluded directory, or outside the project', (t) => {
  const project = startProject(t);
  for (const name of ['notes.md', 'main.go', 'node_modules/pkg/app.py', 'build/app.py', 'lib/app.min.js', '../outside.py']) {
    const input = { tool_name: 'Write', tool_input: { file_path: project.path(name), content: TWO_FORS } };
    assert.deepEqual(project.start('pre-tool', input), PASS, name);
  }
});

test('a file with no extension has the language of its first line', python, (t) => {
  assert.match(startProject(t).write('bin/pages', `#!/usr/bin/env python3\n${TWO_FORS}`).deny, /block at bin\/pages:2\n/);
});

test('a missing Python gives one notice and no deny', (t) => {
  const project = startProject(t);
  const nothing = pathWith(t, {});
  const { deny, context } = project.write('app.py', TWO_FORS, nothing);
  assert.equal(deny, '');
  assert.deepEqual(context.match(/^Notice: .*$/gm), ['Notice: python is not installed, so code_quality and ruff did not check app.py.']);
  assert.equal(project.write('other.py', TWO_FORS, nothing).context, '');
});

test('a missing Ruff gives one notice, and the other Python rules still work', python, (t) => {
  const project = startProject(t);
  const noRuff = pathWith(t, { python3: 'exit 1', python: realProgram('python3') });
  const { deny, context } = project.write('app.py', 'from os import *\n', noRuff);
  assert.equal(deny, '');
  assert.deepEqual(context.match(/^Notice: .*$/gm), ['Notice: ruff is not installed, so ruff did not check app.py.']);
  assert.match(project.write('app.py', TWO_FORS, noRuff).deny, /\[py\.comprehension\.one-for\] block/);
});

test('names the reason when a tool gives no result', python, (t) => {
  const noticeFor = (name, content, options) => startProject(t).write(name, content, options).context.match(/^Notice: .*$/gm);
  const python3 = realProgram('python3');
  assert.deepEqual(noticeFor('app.py', 'x = 1\n', pathWith(t, { python3, ruff: 'echo Usage: sg' })), ['Notice: ruff is not the expected program, so ruff did not check app.py.']);
  assert.deepEqual(noticeFor('app.py', 'x = 1\n', pathWith(t, { python3, ruff: 'exec /bin/sleep 5' })), ['Notice: ruff timed out after 1.5 s, so ruff did not check app.py.']);
  assert.deepEqual(noticeFor('app.py', 'def (\n', pathWith(t, { python3 }))[0], 'Notice: code_quality could not parse app.py, so code_quality did not check app.py.');
  assert.deepEqual(noticeFor('app.js', 'x\n', pathWith(t, { eslint: 'echo v10.0.0' })), ['Notice: eslint has no project config, so eslint did not check app.js.']);
});

test('a text that cannot be read or parsed gives a warning and no deny', python, (t) => {
  const project = startProject(t, { 'bytes.py': Buffer.from('x = 1\n\xff\n', 'latin1'), 'broken.py': 'def f(\n' });
  assert.match(project.afterWrite('bytes.py').context, /Notice: did not check bytes\.py: it is not UTF-8 text\./);
  const overBytes = project.write('bytes.py', TWO_FORS);
  assert.equal(overBytes.deny, '');
  assert.match(overBytes.context, /Notice: could not read the current bytes\.py: it is not UTF-8 text, so its findings are warnings\./);
  const overBroken = project.write('broken.py', TWO_FORS);
  assert.equal(overBroken.deny, '');
  assert.match(overBroken.context, /Notice: code_quality could not check the current broken\.py, so its findings in this edit are warnings\./);
});

test('a copy of the tool in the project is used before the one on PATH', python, (t) => {
  const project = startProject(t);
  mkdirSync(project.path('packages/api/.venv/bin'), { recursive: true });
  const localRuff = project.path('packages/api/.venv/bin/ruff');
  writeFileSync(localRuff, `#!/bin/sh
[ "$1" = --version ] && echo ruff 1.0.0 && exit
cat >/dev/null
echo '[{"code":"F403","location":{"row":1}}]'
`);
  chmodSync(localRuff, 0o755);
  assert.match(project.write('packages/api/app.py', 'x = 1\n').deny, /\[py\.import\.no-star\] block at packages\/api\/app\.py:1\n/);
  assert.equal(project.write('app.py', 'x = 1\n').deny, '');
});
