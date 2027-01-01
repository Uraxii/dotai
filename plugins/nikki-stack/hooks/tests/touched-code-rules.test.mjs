import assert from 'node:assert/strict';
import { chmodSync, cpSync, existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { loadRules } from '../code-quality/rule-files.mjs';
import { PLUGIN_ROOT, runHook, temporaryDirectory } from './hook-process.mjs';

/** A project with its own session state. `send` runs the hook, and gives the text that the agent gets. */
function startProject(t, files = {}, root = PLUGIN_ROOT) {
  const directory = temporaryDirectory(t);
  const state = temporaryDirectory(t);
  mkdirSync(join(directory, '.git'));
  for (const [name, content] of Object.entries(files)) {
    mkdirSync(dirname(join(directory, name)), { recursive: true });
    writeFileSync(join(directory, name), content);
  }
  const send = (harness, input, event = 'post-tool') => {
    const { stdout, stderr, exitCode } = runHook(harness, { cwd: directory, ...input }, {
      hookId: 'edit:code-quality', event, root, env: { TMPDIR: state, TEMP: state, TMP: state },
    });
    assert.deepEqual({ stderr, exitCode }, { stderr: '', exitCode: 0 });
    const output = JSON.parse(stdout || '{}');
    return output.additionalContext ?? output.hookSpecificOutput?.additionalContext ?? '';
  };
  const call = (toolName, toolInput, { agent, response, event } = {}) => send('claude', {
    session_id: 's1', agent_id: agent, tool_name: toolName, tool_input: toolInput, tool_response: response,
  }, event);
  const shell = (command, options) => call('Bash', { command, description: 'x' }, options);
  return { directory, send, call, shell, sessionStart: (source) => send('claude', { session_id: 's1', source }, 'session-start') };
}

const idsIn = (text) => [...text.matchAll(/^\[([\w.-]+)\]/gm)].map(([, id]) => id);
const idsOf = (...languages) => loadRules().filter((rule) => languages.some((language) => rule.languages.includes(language)))
  .map(({ id }) => id).toSorted();
const GD_RULES = idsOf('gdscript');
const gotGd = (text) => assert.deepEqual(idsIn(text).toSorted(), GD_RULES);

const BASH_INPUT = { command: "sed -i 's/speed = 1/speed = 2/' player.gd" };
const EXIT_0 = '\n<shellId: 0 completed with exit code 0>';
const EXIT_1 = '\n<shellId: 0 completed with exit code 1>';
// The input of each harness for a shell call that works, and for one that fails.
const SHELL_CALLS = {
  claude: {
    ok: [{ session_id: 's1', hook_event_name: 'PostToolUse', tool_name: 'Bash', tool_input: BASH_INPUT, tool_response: { stdout: '', stderr: '', interrupted: false } }],
    failed: [{ session_id: 's1', hook_event_name: 'PostToolUseFailure', tool_name: 'Bash', tool_input: BASH_INPUT, error: 'Exit code 1' }, 'post-tool-failure'],
  },
  codex: {
    ok: [{ session_id: 's1', hook_event_name: 'PostToolUse', tool_name: 'Bash', tool_input: BASH_INPUT, tool_response: '' }],
  },
  copilot: {
    ok: [{ sessionId: 's1', toolName: 'bash', toolArgs: JSON.stringify(BASH_INPUT), toolResult: { resultType: 'success', textResultForLlm: EXIT_0 } }],
    failed: [{ sessionId: 's1', toolName: 'bash', toolArgs: JSON.stringify(BASH_INPUT), error: EXIT_1 }, 'post-tool-failure'],
  },
  devin: {
    ok: [{ session_id: 's1', tool_name: 'exec', tool_input: BASH_INPUT, tool_response: { success: true, output: '' } }],
    failed: [{ session_id: 's1', tool_name: 'exec', tool_input: BASH_INPUT, tool_response: { success: false, output: 'exit 1' } }],
  },
};
for (const [harness, calls] of Object.entries(SHELL_CALLS)) {
  for (const [outcome, [input, event]] of Object.entries(calls)) {
    test(`${harness}: a shell \`sed -i\` on a .gd file that ${outcome === 'ok' ? 'works' : 'fails'} gives the GDScript rules`, (t) => {
      const { send } = startProject(t);
      gotGd(send(harness, input, event));
    });
  }
}

const NAMED_IN_COMMAND = [
  'cat player.gd',
  'cat > player.gd <<\'EOF\'\nextends Node\nEOF',
  'ls *.gd',
  'grep -r --include=*.gd speed .',
  'f=player.gd; sed -i s/1/2/ "$f"',
  'cd src && sed -i s/1/2/ player.gd',
  'python3 -c "open(\'player.gd\', \'w\')"',
  'wc -l src/*.{gd,md}',
  'printf "a\\nplayer.gd" | xargs cat',
  'cat /tmp/x.gd',
  'cat ../a.gd',
  'cat node_modules/a/a.gd',
  'git -C ../a-worktree show HEAD:player.gd',
];
for (const command of NAMED_IN_COMMAND) {
  test(`the command ${JSON.stringify(command)} gives the GDScript rules`, (t) => {
    gotGd(startProject(t).shell(command));
  });
}

test('the location of a file of a file tool does not matter', (t) => {
  const { directory, call } = startProject(t);
  const outside = join(dirname(directory), 'a-worktree', 'a.py');
  for (const [agent, path] of [join(directory, '..', 'a.py'), join(directory, 'node_modules', 'a', 'a.js'), '/tmp/x.gd', outside].entries()) {
    assert.ok(idsIn(call('Read', { file_path: path }, { agent: `agent-${agent}` })).length > 0, path);
  }
});

test('a script with a `#!` line gives the rules of its language, also after `cd`', (t) => {
  const { shell } = startProject(t, { 'bin/serve': '#!/usr/bin/env python3\n' });
  assert.deepEqual(idsIn(shell('cd bin && ./serve', { agent: 'a' })).toSorted(), idsOf('python'));
  assert.deepEqual(idsIn(shell('bin/serve --port 1', { agent: 'b' })).toSorted(), idsOf('python'));
  assert.deepEqual(idsIn(shell('printf \'#!/bin/bash\\necho\\n\' > run', { agent: 'c' })).toSorted(), idsOf('bash'));
});

test('a command that names a FIFO or a device does not stop the hook', { skip: process.platform === 'win32' && 'no devices' }, (t) => {
  const { shell } = startProject(t);
  gotGd(shell('cat /dev/zero /dev/stdin player.gd'));
});

test('a result of `git diff` or `grep -rn` gives the rules of the files that it names', (t) => {
  const { shell } = startProject(t);
  const diff = 'diff --git a/src/a.gd b/src/a.gd\n--- a/src/a.gd\n+++ b/src/a.gd\n@@ -1 +1 @@\n';
  gotGd(shell('git diff', { agent: 'a', response: { stdout: diff, stderr: '' } }));
  gotGd(shell('grep -rn speed .', { agent: 'b', response: { stdout: 'src/a.gd:3:var speed = 1\n', stderr: '' } }));
});

test('a tool with no adapter gives the rules of a path, a glob, or a command in its input', (t) => {
  const { call, send } = startProject(t);
  gotGd(call('Grep', { pattern: 'speed', glob: '*.gd' }, { agent: 'a' }));
  gotGd(call('mcp__files__open', { path: 'my game/player.gd' }, { agent: 'b' }));
  gotGd(call('mcp__files__open_all', { files: ['notes.md', 'player.gd'] }, { agent: 'c' }));
  gotGd(send('codex', { session_id: 's2', tool_name: 'exec_command', tool_input: { command: ['bash', '-lc', 'cat player.gd'] } }));
  const patch = '*** Begin Patch\n*** Update File: player.gd\n+x\n*** End Patch';
  gotGd(send('devin', { session_id: 's3', tool_name: 'apply_patch', tool_input: { patch }, tool_response: { success: false } }));
});

test('a prompt for a subagent that names a file, and a Markdown file, give nothing', (t) => {
  const { call, shell } = startProject(t, { 'notes.md': '# Notes\n' });
  assert.deepEqual([
    call('Task', { description: 'Fix player.gd', prompt: 'Read player.gd and correct it', subagent_type: 'programmer' }),
    call('Task', { prompt: 'Correct these:\nplayer.gd\n' }),
    call('Read', { file_path: 'notes.md' }),
    shell('cat notes.md', { response: { stdout: '# Notes\nplayer.gd\n', stderr: '' } }),
  ], ['', '', '', '']);
});

test('each agent gets the rules one time, and again after a compaction or a clear', (t) => {
  const { shell, sessionStart } = startProject(t);
  const count = (agent) => idsIn(shell('cat a.gd', { agent })).length;
  assert.deepEqual([count(), count(), count('builder'), count('builder')], [GD_RULES.length, 0, GD_RULES.length, 0]);
  for (const [source, again] of [['resume', 0], ['compact', GD_RULES.length], ['clear', GD_RULES.length]]) {
    sessionStart(source);
    assert.equal(count(), again, source);
  }
});

test('the rules that do not fit come after the next call of any tool, also one with no code', (t) => {
  const { shell, call } = startProject(t);
  const first = shell('cat a.gd b.ts C.cs');
  const second = call('TodoWrite', { todos: [] });
  assert.ok(first.length <= 9000 && second.length <= 9000);
  assert.deepEqual([...idsIn(first), ...idsIn(second)].toSorted(), idsOf('gdscript', 'typescript', 'csharp'));
  assert.ok(idsIn(second).length > 0);
  assert.equal(shell('ls'), '');
});

test('with no session ID, each touch sends the rules', (t) => {
  const { send } = startProject(t);
  const input = { tool_name: 'Bash', tool_input: { command: 'cat a.gd' } };
  gotGd(send('claude', input));
  gotGd(send('claude', input));
});

test('a rule for only some files says so, because the touched path is not always known', (t) => {
  const { shell } = startProject(t);
  const text = shell('cat tests/a.py');
  assert.match(text, /\[py\.logging\.no-print\] .*(?:\n(?!\[).*)*?\nNot for: tests\/\*, /);
});

test('a rule with `paths` is sent and says which files it is for', (t) => {
  const root = temporaryDirectory(t);
  const guidelines = 'skills/principle-code-quality/guidelines';
  for (const part of ['hooks', guidelines]) cpSync(join(PLUGIN_ROOT, part), join(root, part), { recursive: true });
  writeFileSync(join(root, guidelines, 'go-error-check.md'), `---
id: go.error.check
languages: go
severity: warn
enabled: true
detectors:
paths: cmd/*
---
Check each \`err\` value.
`);
  const { shell } = startProject(t, {}, root);
  assert.ok(shell('cat main.go').endsWith('[go.error.check] Check each `err` value.\nOnly for: cmd/*'));
});

const GD_COMMENT = 'func f():\n\t# comment\n\tpass\n';

test('a broken rule and the rules come in one message, the broken rule first, for a file in each location', (t) => {
  const { call } = startProject(t);
  const path = join(temporaryDirectory(t), 'x.gd');
  writeFileSync(path, GD_COMMENT);
  const text = call('Write', { file_path: path, content: GD_COMMENT });
  assert.ok(text.indexOf('Places: 1. ') > 0 && text.indexOf('Places: 1. ') < text.indexOf(`[${GD_RULES[0]}]`), text);
  assert.ok(text.includes(`x.gd:2`));
  assert.deepEqual([...new Set(idsIn(text))].toSorted(), GD_RULES);
});

test('a failed edit gives the rules and no hit', (t) => {
  const { call, directory } = startProject(t, { 'a.gd': GD_COMMENT });
  const text = call('Edit', { file_path: join(directory, 'a.gd'), old_string: 'x', new_string: '# comment' }, { event: 'post-tool-failure' });
  gotGd(text);
  assert.ok(!text.includes('Places:'));
});

test('a linter starts only for a file in the project', { skip: process.platform === 'win32' && 'needs a shell script' }, (t) => {
  const { call, directory } = startProject(t);
  const eslintCalls = (folder) => {
    const program = join(folder, 'node_modules', '.bin', 'eslint');
    mkdirSync(dirname(program), { recursive: true });
    writeFileSync(program, `#!/bin/sh\ntouch '${join(folder, 'started')}'\n`);
    chmodSync(program, 0o755);
    writeFileSync(join(folder, 'eslint.config.mjs'), '');
    writeFileSync(join(folder, 'a.js'), 'var x = 1;\n');
    call('Write', { file_path: join(folder, 'a.js'), content: 'var x = 1;\n' }, { agent: 'a' });
    return existsSync(join(folder, 'started'));
  };
  assert.deepEqual([eslintCalls(temporaryDirectory(t)), eslintCalls(directory)], [false, true]);
});

test('a linter does not start for a file in an excluded folder of the project', { skip: process.platform === 'win32' && 'needs a shell script' }, (t) => {
  const { call, shell, directory } = startProject(t);
  const marker = join(directory, 'started');
  writeFileSync(join(directory, 'eslint.config.mjs'), '');
  const program = join(directory, 'node_modules', 'x', 'node_modules', '.bin', 'eslint');
  mkdirSync(dirname(program), { recursive: true });
  writeFileSync(program, `#!/bin/sh\ntouch '${marker}'\n`);
  chmodSync(program, 0o755);
  const path = join(directory, 'node_modules', 'x', 'a.js');
  call('Write', { file_path: path, content: 'var x = 1;\n' });
  writeFileSync(path, 'var x = 1;\n');
  call('Write', { file_path: path, content: 'var x = 1;\n' }, { agent: 'a' });
  assert.equal(existsSync(marker), false);
  shell(`echo > ${path}`, { agent: 'b', event: 'pre-tool' });
  writeFileSync(path, 'var x = 1;\n');
  shell(`echo > ${path}`, { agent: 'b' });
  assert.equal(existsSync(marker), false);
});
