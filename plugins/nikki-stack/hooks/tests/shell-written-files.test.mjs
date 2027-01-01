import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { once } from 'node:events';
import { chmodSync, existsSync, mkdirSync, readFileSync, rmSync, symlinkSync, utimesSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { setTimeout as sleep } from 'node:timers/promises';
import { loadRules } from '../code-quality/rule-files.mjs';
import { writtenSince } from '../code-quality/written-files.mjs';
import { childEnv, PLUGIN_ROOT, runHook, temporaryDirectory } from './hook-process.mjs';

const posix = { skip: process.platform === 'win32' && 'needs a POSIX shell' };

const CLEAN = 'func f():\n\tvar speed = 1\n';
const ADD_COMMENT = "sed -i 's/speed = 1/speed = 1 # fast/' player.gd";
// A script that writes a file that the command does not name.
const GENERATE = "printf 'func g():\\n\\t# made\\n\\tpass\\n' > made.gd\n";

function git(directory, ...args) {
  const { status, stderr, stdout } = spawnSync('git', ['-C', directory, '-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false', ...args], { encoding: 'utf8' });
  assert.equal(status, 0, stderr);
  return stdout;
}

function writeFiles(directory, files) {
  for (const [name, content] of Object.entries(files)) {
    mkdirSync(dirname(join(directory, name)), { recursive: true });
    writeFileSync(join(directory, name), content);
  }
}

/** A project with its own session state, in which `files` are committed. */
function startProject(t, files = { 'player.gd': CLEAN }, { repository = true } = {}) {
  const directory = temporaryDirectory(t);
  const state = temporaryDirectory(t);
  writeFiles(directory, files);
  if (repository) {
    git(directory, 'init', '-q');
    git(directory, 'add', '-A');
    git(directory, 'commit', '-q', '--allow-empty', '-m', 'start');
  }
  const send = (harness, input, event) => {
    const { stdout, stderr, exitCode } = runHook(harness, { cwd: directory, ...input }, {
      hookId: 'edit:code-quality', event, env: { TMPDIR: state, TEMP: state, TMP: state },
    });
    assert.deepEqual({ stderr, exitCode }, { stderr: '', exitCode: 0 });
    const output = JSON.parse(stdout || '{}');
    return output.additionalContext ?? output.hookSpecificOutput?.additionalContext ?? '';
  };
  const claude = (command, event = 'post-tool', { agent, response } = {}) => send('claude', {
    session_id: 's1', agent_id: agent, tool_name: 'Bash', tool_input: { command, description: 'x' }, tool_response: response,
  }, event);
  const execute = (command) => spawnSync('sh', ['-c', command], { cwd: directory, encoding: 'utf8' }).stdout;
  /** Runs the command between the two hooks, as a harness does. */
  const shell = async (command, options = {}) => {
    // The time of a file that was written before the call must be older than the start of the call.
    await sleep(50);
    assert.equal(claude(command, 'pre-tool', options), '');
    const stdout = execute(command);
    return claude(command, options.event, { ...options, response: { stdout, stderr: '' } });
  };
  return { directory, state, send, claude, execute, shell };
}

const brokenIn = (text) => [...text.matchAll(/Places: (\d+)\. (.+)$/gm)].map(([, count, places]) => `${count}. ${places}`);
const gotRules = (text) => assert.match(text, /^\[gd\./m);

test('`sed -i` that adds a body comment gives the line, as advice about uncommitted lines', posix, async (t) => {
  const text = await startProject(t).shell(ADD_COMMENT);
  assert.deepEqual(brokenIn(text), ['1. player.gd:2']);
  assert.ok(text.includes('These uncommitted lines break this guideline. Correct the ones that you wrote, and report the others.'), text);
});

test('a heredoc that writes a file gives its lines', posix, async (t) => {
  const text = await startProject(t).shell("cat > new.gd <<'EOF'\nfunc f():\n\t# c\n\tpass\nEOF");
  assert.deepEqual(brokenIn(text), ['1. new.gd:2']);
});

test('a script that writes a file it does not name gives the rules and the line', posix, async (t) => {
  const text = await startProject(t, { gen: GENERATE }).shell('sh gen');
  assert.deepEqual(brokenIn(text), ['1. made.gd:2']);
  gotRules(text);
});

test('a `git diff` after another agent wrote the file gives no hit', posix, async (t) => {
  const { shell, execute } = startProject(t);
  execute(ADD_COMMENT);
  const text = await shell('git diff', { agent: 'reviewer' });
  gotRules(text);
  assert.deepEqual(brokenIn(text), []);
});

test('an `ls` after an edit checks nothing again', posix, async (t) => {
  const { shell, send, directory } = startProject(t);
  const content = 'func f():\n\t# c\n\tpass\n';
  const path = join(directory, 'player.gd');
  writeFileSync(path, content);
  const edited = send('claude', { session_id: 's1', tool_name: 'Write', tool_input: { file_path: path, content } }, 'post-tool');
  assert.deepEqual(brokenIn(edited), ['1. player.gd:2']);
  assert.equal(await shell('ls'), '');
});

test('an old committed line gives no hit', posix, async (t) => {
  const { shell } = startProject(t, { 'player.gd': 'func f():\n\t# old\n\tvar speed = 1\n' });
  const text = await shell("sed -i 's/speed = 1/speed = 2/' player.gd");
  gotRules(text);
  assert.deepEqual(brokenIn(text), []);
  assert.deepEqual(brokenIn(await shell("printf '\\t# new\\n\\tpass\\n' >> player.gd")), ['1. player.gd:4']);
});

test('a file in a linked worktree of the project is found, and its old lines give no hit', posix, async (t) => {
  const { shell, directory } = startProject(t, { gen: GENERATE, 'player.gd': 'func f():\n\t# old\n\tvar speed = 1\n' });
  const worktree = join(temporaryDirectory(t), 'worktree');
  git(directory, 'worktree', 'add', '-q', worktree);
  const text = await shell(`cd ${worktree} && sh ${join(directory, 'gen')} && sed -i 's/speed = 1/speed = 2/' player.gd`);
  assert.deepEqual(brokenIn(text).map((places) => places.replace(/\/.*\//, '')), ['1. made.gd:2']);
});

test('with no Git repository, a written file that the command names gives all its lines', posix, async (t) => {
  const { shell } = startProject(t, { 'player.gd': CLEAN }, { repository: false });
  assert.deepEqual(brokenIn(await shell(ADD_COMMENT)), ['1. player.gd:2']);
});

test('a Git ignored file that the command names gives its lines', posix, async (t) => {
  const { shell } = startProject(t, { '.gitignore': '*.gen.gd\n' });
  assert.deepEqual(brokenIn(await shell("printf 'func f():\\n\\t# c\\n\\tpass\\n' > a.gen.gd")), ['1. a.gen.gd:2']);
});

test('the program in `core.fsmonitor` of the repository does not start', posix, async (t) => {
  const { shell, directory } = startProject(t, { gen: GENERATE });
  const marker = join(temporaryDirectory(t), 'started');
  const program = join(directory, '.git', 'monitor');
  writeFileSync(program, `#!/bin/sh\ntouch '${marker}'\n`);
  chmodSync(program, 0o755);
  git(directory, 'config', 'core.fsmonitor', program);
  assert.deepEqual(brokenIn(await shell('sh gen')), ['1. made.gd:2']);
  assert.equal(existsSync(marker), false);
});

test('Git does not look at a repository that is not part of the project', posix, async (t) => {
  const { shell, directory } = startProject(t, { gen: GENERATE });
  const other = startProject(t).directory;
  assert.equal(await shell(`cd ${other} && sh ${join(directory, 'gen')}`), '');
});

test('a failed command gets the rules and the hit', posix, async (t) => {
  const text = await startProject(t).shell(`${ADD_COMMENT}; false`, { event: 'post-tool-failure' });
  gotRules(text);
  assert.deepEqual(brokenIn(text), ['1. player.gd:2']);
});

test('with no record of the start, no file is checked, and the rules come', posix, (t) => {
  const { claude, execute } = startProject(t);
  execute(ADD_COMMENT);
  const text = claude(ADD_COMMENT);
  gotRules(text);
  assert.deepEqual(brokenIn(text), []);
});

test('parallel calls keep their own records, and a record is used one time', posix, async (t) => {
  const { claude, execute } = startProject(t);
  claude(ADD_COMMENT, 'pre-tool');
  execute(ADD_COMMENT);
  await sleep(50);
  claude('ls player.gd', 'pre-tool');
  assert.deepEqual(brokenIn(claude('ls player.gd')), []);
  assert.deepEqual(brokenIn(claude(ADD_COMMENT)), ['1. player.gd:2']);
  assert.deepEqual(brokenIn(claude(ADD_COMMENT)), []);
});

const INPUT = { command: ADD_COMMENT };
const snakeCase = (toolName, extra) => ({ session_id: 's1', tool_name: toolName, tool_input: INPUT, ...extra });
const copilot = (extra) => ({ sessionId: 's1', toolName: 'bash', toolArgs: JSON.stringify(INPUT), ...extra });
// The input of each harness before a shell call, and after one that works or fails.
const HARNESS_CALLS = {
  'claude works': ['claude', snakeCase('Bash'), snakeCase('Bash', { tool_response: { stdout: '' } })],
  'claude fails': ['claude', snakeCase('Bash'), snakeCase('Bash', { error: 'Exit code 1' }), 'post-tool-failure'],
  'codex works': ['codex', snakeCase('Bash'), snakeCase('Bash', { tool_response: '' })],
  'copilot works': ['copilot', copilot(), copilot({ toolResult: { textResultForLlm: '' } })],
  'copilot fails': ['copilot', copilot(), copilot({ error: 'exit 1' }), 'post-tool-failure'],
  'devin works': ['devin', snakeCase('exec'), snakeCase('exec', { tool_response: { success: true } })],
  'devin fails': ['devin', snakeCase('exec'), snakeCase('exec', { tool_response: { success: false, output: 'exit 1' } })],
};
for (const [name, [harness, before, after, event = 'post-tool']] of Object.entries(HARNESS_CALLS)) {
  test(`${name}: the record of the start is found after the call`, posix, (t) => {
    const { send, execute } = startProject(t);
    assert.equal(send(harness, before, 'pre-tool'), '');
    execute(ADD_COMMENT);
    assert.deepEqual(brokenIn(send(harness, after, event)), ['1. player.gd:2']);
  });
}

test('before a tool, the hook says nothing when it cannot keep the record', (t) => {
  const file = join(temporaryDirectory(t), 'not-a-directory');
  writeFileSync(file, '');
  const result = runHook('claude', { session_id: 's1', tool_name: 'Bash', tool_input: INPUT }, {
    hookId: 'edit:code-quality', event: 'pre-tool', env: { TMPDIR: file, TEMP: file, TMP: file },
  });
  assert.deepEqual(result, { stdout: '', stderr: '', exitCode: 0 });
});

test('a file time that is a little or a whole second early still counts', () => {
  assert.deepEqual([
    writtenSince(999_995.5, 1_000_000), // the coarse clock of a file system
    writtenSince(1_000_000, 1_000_700), // a file system that keeps whole seconds
    writtenSince(999_900.5, 1_000_000),
    writtenSince(999_000, 1_000_700),
  ], [true, true, false, false]);
});

const COMMENTED = 'func f():\n\t# old\n\tvar speed = 1\n';
const SCRIPT = '#!/usr/bin/env python3\nprint(1)\n';

/** A project with code files that a command can reach in many ways. Each call gets its own agent. */
function startTree(t, options) {
  const project = startProject(t, {
    '.gitignore': 'gen/\n', 'player.gd': CLEAN, 'src/enemy.gd': CLEAN, 'gen/made.gd': CLEAN, 'bin/run': SCRIPT,
  }, options);
  symlinkSync('player.gd', join(project.directory, 'shortcut'));
  let agents = 0;
  return { ...project, call: (command) => project.shell(command, { agent: `a${agents += 1}` }) };
}

const READS = {
  gd: [
    'cat src/*', 'head -5 src/en*', 'cat player.g?', 'cat player.g[d]', 'cat s*/*', 'cat "play""er.g""d"', 'cat player.g\\d',
    'find src -type f | xargs cat', 'find src -type f -exec cat {} +', 'grep -rh speed src', 'rg --no-filename speed src',
    'cat shortcut', 'cat src/{enemy,zz}*', 'grep -h -d recurse speed src', 'ls src | while read f; do cat "src/$f"; done',
    'cd src; for f in $(ls); do cat "$f"; done',
  ],
  py: ['cat bin/*', 'cat "$PWD/bin/run"', 'cat "${PWD}/bin/run"', 'cat $(pwd)/bin/run', 'cat ~+/bin/run'],
};
for (const [language, commands] of Object.entries(READS)) {
  test(`a command that reaches a ${language} file without its name gives the rules`, posix, async (t) => {
    const { call } = startTree(t);
    const missed = [];
    for (const command of commands) {
      if (!new RegExp(`^\\[${language}\\.`, 'm').test(await call(command))) missed.push(command);
    }
    assert.deepEqual(missed, []);
  });
}

const ADD = 's/speed = 1/speed = 1 # c/';
const PATCH = '--- a/player.gd\n+++ b/player.gd\n@@ -1,2 +1,2 @@\n func f():\n-\tvar speed = 1\n+\tvar speed = 1 # c\n';
const WRITES = {
  [`sed -i '${ADD}' src/*`]: ['1. src/enemy.gd:2'],
  [`find src -type f | xargs sed -i '${ADD}'`]: ['1. src/enemy.gd:2'],
  [`sed -i '${ADD}' gen/*`]: ['1. gen/made.gd:2'],
  "printf '\\t# c\\n\\tpass\\n' >> shortcut": ['1. player.gd:3'],
  'patch -p1 < change.diff': ['1. player.gd:2'],
};
for (const repository of [true, false]) {
  for (const [command, places] of Object.entries(WRITES)) {
    test(`${repository ? 'Git' : 'no Git'}: \`${command}\` gives the line that it wrote`, posix, async (t) => {
      const { directory, shell } = startTree(t, { repository });
      writeFiles(directory, { 'change.diff': PATCH });
      assert.deepEqual(brokenIn(await shell(command)), places);
    });
  }
}

test('`ls`, `npm test`, and a plain listing give nothing', posix, async (t) => {
  const { call } = startTree(t);
  assert.deepEqual([await call('ls'), await call('ls src'), await call('npm test || true')], ['', '', '']);
});

test('a walk skips `node_modules` and `.git`, and stops at its depth', posix, async (t) => {
  const deep = `${'d/'.repeat(12)}deep.cs`;
  const { shell } = startProject(t, { 'player.gd': CLEAN, 'node_modules/a/a.ts': '', [deep]: '' });
  const text = await shell('find . -type f | xargs cat');
  gotRules(text);
  assert.doesNotMatch(text, /^\[(ts|cs)\./m);
});

/** Starts the hook after a read, without a wait for it, as two tool calls at the same time do. */
function readInParallel({ directory, state }, name) {
  const child = spawn(process.execPath, [join(PLUGIN_ROOT, 'hooks', 'run-hook.mjs'), 'claude', 'post-tool', 'edit:code-quality'], {
    env: childEnv({ TMPDIR: state, TEMP: state, TMP: state }),
  });
  let stdout = '';
  child.stdout.setEncoding('utf8').on('data', (chunk) => { stdout += chunk; });
  child.stdin.end(JSON.stringify({ session_id: 's1', cwd: directory, tool_name: 'Read', tool_input: { file_path: join(directory, name) } }));
  return once(child, 'close').then(() => JSON.parse(stdout || '{}').hookSpecificOutput?.additionalContext ?? '');
}

const idsIn = (text) => [...text.matchAll(/^\[([\w.-]+)\]/gm)].map(([, id]) => id);

test('parallel hooks of one agent send each rule one time, and no language is lost', async (t) => {
  const names = ['a.gd', 'a.gd', 'a.py', 'a.ts', 'A.cs'];
  const due = loadRules().filter(({ languages }) => ['gdscript', 'python', 'typescript', 'csharp'].some((language) => languages.includes(language)));
  for (let trial = 0; trial < 3; trial += 1) {
    const project = startProject(t, Object.fromEntries(names.map((name) => [name, ''])));
    const got = (await Promise.all(names.map((name) => readInParallel(project, name)))).flatMap(idsIn);
    for (let text = 'first'; text;) {
      text = project.claude('true');
      got.push(...idsIn(text));
    }
    assert.deepEqual(got.toSorted(), due.map(({ id }) => id).toSorted());
  }
});

test('a lock of a dead process is removed, and a lock that stays held does not stop the rules', (t) => {
  const { claude, state } = startProject(t);
  const lock = join(state, 'nikki-stack', 's1-guidelines-main.json.lock');
  mkdirSync(dirname(lock), { recursive: true });
  writeFileSync(lock, '');
  utimesSync(lock, 0, 0);
  gotRules(claude('cat player.gd'));
  assert.equal(existsSync(lock), false);
  assert.equal(claude('cat player.gd'), '');
  writeFileSync(lock, '');
  const ahead = new Date(Date.now() + 60_000);
  utimesSync(lock, ahead, ahead);
  gotRules(claude('cat player.gd'));
});

/** Gives the advice after a file tool. */
function afterTool(project, tool, input) {
  return project.send('claude', { session_id: 's1', tool_name: tool, tool_input: input }, 'post-tool');
}

for (const repository of [true, false]) {
  test(`${repository ? 'Git' : 'no Git'}: an Edit that repeats an old comment gives no hit`, (t) => {
    const project = startProject(t, { 'player.gd': COMMENTED }, { repository });
    const path = join(project.directory, 'player.gd');
    const edit = (oldText, newText) => {
      writeFileSync(path, readFileSync(path, 'utf8').replace(oldText, newText));
      return brokenIn(afterTool(project, 'Edit', { file_path: path, old_string: oldText, new_string: newText }));
    };
    assert.deepEqual(edit('\t# old\n\tvar speed = 1', '\t# old\n\tvar speed = 2'), []);
    assert.deepEqual(edit('var speed = 2', 'var speed = 2 # new'), ['1. player.gd:3']);
  });
}

// The input of each harness for an edit of a part of a file.
const PARTIAL_EDITS = {
  claude: (path, [oldText, newText]) => ({
    session_id: 's1', tool_name: 'Edit', tool_input: { file_path: path, old_string: oldText, new_string: newText },
  }),
  copilot: (path, [oldText, newText]) => ({
    sessionId: 's1', toolName: 'edit', toolArgs: { path, old_str: oldText, new_str: newText },
  }),
  devin: (path, [oldText, newText]) => ({
    session_id: 's1', tool_name: 'edit', tool_input: { file_path: path, old_string: oldText, new_string: newText },
    tool_response: { success: true },
  }),
};
const GD_BODIES = 'func f():\n\tvar speed = 1\n\nfunc g():\n\t# old\n\tvar b = 1 # n\n';
const PY_DEFAULTS = 'def f(items=None) -> list:\n    return items\n\n\ndef old(items=[]) -> list:\n    return items\n';

for (const [harness, input] of Object.entries(PARTIAL_EDITS)) {
  test(`${harness}: an edit of a part of a line gives that line, and not a committed line with the same text`, (t) => {
    const project = startProject(t, { 'player.gd': GD_BODIES, 'a.py': PY_DEFAULTS });
    const edit = (name, oldText, newText) => {
      const path = join(project.directory, name);
      writeFileSync(path, readFileSync(path, 'utf8').replace(oldText, newText));
      return brokenIn(project.send(harness, input(path, [oldText, newText]), 'post-tool'));
    };
    assert.deepEqual(edit('player.gd', '= 1', '= 1 # n'), ['1. player.gd:2']);
    assert.deepEqual(edit('a.py', 'None)', '[])'), ['1. a.py:1']);
  });
}

const SPEEDS = 'func f():\n\tvar a = 1\n\tvar b = 2\n\tvar c = 1\n';

/** Writes `content`, as the edits left it, and gives the advice after the tool. */
function adviceAfterEdits(t, tool, editInput, content, { repository = true } = {}) {
  const project = startProject(t, { 'player.gd': SPEEDS }, { repository });
  const path = join(project.directory, 'player.gd');
  writeFileSync(path, content);
  return brokenIn(afterTool(project, tool, { file_path: path, ...editInput }));
}

test('an edit over parts of two lines gives both lines', (t) => {
  const editInput = { old_string: '1\n\tvar b = ', new_string: '1 # x\n\tvar b = 5 # ' };
  const content = 'func f():\n\tvar a = 1 # x\n\tvar b = 5 # 2\n\tvar c = 1\n';
  assert.deepEqual(adviceAfterEdits(t, 'Edit', editInput, content), ['2. player.gd:2, player.gd:3']);
});

test('an edit that only repeats a line gives no hit on it, also with no Git', (t) => {
  const editInput = { old_string: 'a = 1 # x\n\tvar b', new_string: 'a = 1 # x\n\tvar d' };
  const content = 'func f():\n\tvar a = 1 # x\n\tvar d = 2\n\tvar c = 1\n';
  assert.deepEqual(adviceAfterEdits(t, 'Edit', editInput, content, { repository: false }), []);
});

test('`replace_all` of a part of a line gives each changed line', (t) => {
  const editInput = { old_string: '= 1', new_string: '= 1 # n', replace_all: true };
  const content = SPEEDS.replaceAll('= 1', '= 1 # n');
  assert.deepEqual(adviceAfterEdits(t, 'Edit', editInput, content), ['2. player.gd:2, player.gd:4']);
});

test('each edit of a MultiEdit gives its line', (t) => {
  const edits = [{ old_string: '= 2', new_string: '= 2 # x' }, { old_string: 'c = 1', new_string: 'c = 1 # y' }];
  const content = 'func f():\n\tvar a = 1\n\tvar b = 2 # x\n\tvar c = 1 # y\n';
  assert.deepEqual(adviceAfterEdits(t, 'MultiEdit', { edits }, content), ['2. player.gd:3, player.gd:4']);
});

test('a MultiEdit that changes the text of its earlier edit gives the line', (t) => {
  const edits = [{ old_string: '= 2', new_string: '= 2 # x' }, { old_string: '# x', new_string: '# y' }];
  const content = SPEEDS.replace('= 2', '= 2 # y');
  assert.deepEqual(adviceAfterEdits(t, 'MultiEdit', { edits }, content), ['1. player.gd:3']);
});

test('an edit of a file with CRLF line ends gives the changed lines', (t) => {
  const editInput = { old_string: '1\n\tvar b', new_string: '1 # x\n\tvar b' };
  const content = SPEEDS.replace('= 1', '= 1 # x').replaceAll('\n', '\r\n');
  assert.deepEqual(adviceAfterEdits(t, 'Edit', editInput, content), ['1. player.gd:2']);
});

test('a Write that keeps a committed comment gives only the new one', (t) => {
  const project = startProject(t, { 'player.gd': COMMENTED });
  const path = join(project.directory, 'player.gd');
  const write = (content) => {
    writeFileSync(path, content);
    return afterTool(project, 'Write', { file_path: path, content });
  };
  assert.deepEqual(brokenIn(write(`${COMMENTED}\tpass\n`)), []);
  const text = write(`${COMMENTED}\tpass # new\n`);
  assert.deepEqual(brokenIn(text), ['1. player.gd:4']);
  assert.ok(text.includes('Correct the ones that you wrote, and report the others.'), text);
});

test('a one-line `get` or `set` with a comment gives a hit', (t) => {
  const project = startProject(t, {});
  const path = join(project.directory, 'a.gd');
  const content = 'var h: int:\n\tget: return h # a\n\tset(v): h = v # b\nvar d = {\n\tget: 1, # not a body\n}\n';
  writeFileSync(path, content);
  assert.deepEqual(brokenIn(afterTool(project, 'Write', { file_path: path, content })), ['2. a.gd:2, a.gd:3']);
});

const ACCESSORS = {
  'get() in a block': ['var h: int:\n\tget():\n\t\treturn h # c\n', '1. a.gd:3'],
  'get() on one line': ['var h: int:\n\tget(): return h # c\n', '1. a.gd:2'],
  'get() -> int': ['var h: int:\n\tget() -> int:\n\t\t# c\n\t\treturn h\n', '1. a.gd:3'],
  'get on the line of var': ['var h: int: get: return 1 # c\n', '1. a.gd:1'],
  'set on the line of var': ['var h := 0: set(v): h = v # c\n', '1. a.gd:1'],
  'a block below the line of var': ['@export var h: int = 0: get():\n\t\treturn h # c\n', '1. a.gd:2'],
};
for (const [name, [content, places]] of Object.entries(ACCESSORS)) {
  test(`an accessor with a comment gives a hit: ${name}`, (t) => {
    const project = startProject(t, {});
    const path = join(project.directory, 'a.gd');
    writeFileSync(path, content);
    assert.deepEqual(brokenIn(afterTool(project, 'Write', { file_path: path, content })), [places]);
  });
}

test('a dictionary or an enum with `get` and `set` keys is not an accessor', (t) => {
  const project = startProject(t, {});
  const path = join(project.directory, 'a.gd');
  const content = 'var d = {get(): 1} # a\nvar e = {\n\tget(): 1, # b\n}\nenum { get, set } # c\nvar f: D = {0: set, 1: get} # d\nfunc g():\n\tpass # found\n';
  writeFileSync(path, content);
  assert.deepEqual(brokenIn(afterTool(project, 'Write', { file_path: path, content })), ['1. a.gd:8']);
});

/** A repository in `directory/nested` with one committed file, whose config can then name programs. */
function nestedRepository(directory, attributesFile = '.gitattributes') {
  const nested = join(directory, 'nested');
  writeFiles(nested, { 'm.gd': CLEAN });
  git(nested, 'init', '-q');
  writeFiles(nested, { [attributesFile]: '*.gd filter=p\n' });
  git(nested, 'add', '-A');
  git(nested, 'commit', '-q', '-m', 'start');
  // Git reads the content again only for a file whose times differ from the index.
  utimesSync(join(nested, 'm.gd'), 0, 0);
  return nested;
}

const GIT_CALLS = { status: 'cd nested && ls', diff: `sed -i '${ADD}' nested/m.gd` };
const setCleanFilter = (nested, program) => git(nested, 'config', 'filter.p.clean', program);
const CONFIGS = {
  clean: setCleanFilter,
  process: (nested, program) => git(nested, 'config', 'filter.p.process', program),
  'included file': (nested, program) => {
    writeFiles(nested, { '.git/more': `[filter "p"]\n\tclean = "${program}"\n` });
    git(nested, 'config', 'include.path', 'more');
  },
  'info/attributes': setCleanFilter,
  'post-index-change hook': (nested, program) => {
    // Git writes the index, and so runs the hook, when only the times of a file differ.
    writeFiles(nested, { 'other.txt': 'x\n' });
    git(nested, 'add', '-A');
    git(nested, 'commit', '-q', '-m', 'other');
    utimesSync(join(nested, 'other.txt'), 0, 0);
    writeFiles(nested, { '.git/hooks/post-index-change': `#!/bin/sh\n${program}\n` });
    chmodSync(join(nested, '.git/hooks/post-index-change'), 0o755);
  },
  'filter name with `=`': (nested, program) => {
    writeFiles(nested, { '.git/info/attributes': '*.gd filter=a=b\n' });
    git(nested, 'config', 'filter.a=b.clean', program);
  },
};
for (const [call, command] of Object.entries(GIT_CALLS)) {
  for (const [name, configure] of Object.entries(CONFIGS)) {
    test(`\`git ${call}\` starts no program of a repository: ${name}`, posix, async (t) => {
      const { directory, shell } = startProject(t);
      const nested = nestedRepository(directory, name === 'info/attributes' ? '.git/info/attributes' : '.gitattributes');
      const marker = join(temporaryDirectory(t), 'started');
      configure(nested, `touch '${marker}'; cat`);
      const text = await shell(command);
      assert.equal(existsSync(marker), false);
      if (call === 'diff') assert.deepEqual(brokenIn(text), ['1. nested/m.gd:2']);
    });
  }

  test(`\`git ${call}\` starts no filter of a submodule`, posix, async (t) => {
    const { directory, shell } = startProject(t);
    const source = nestedRepository(temporaryDirectory(t));
    git(directory, '-c', 'protocol.file.allow=always', 'submodule', 'add', '-q', source, 'nested');
    git(directory, 'commit', '-q', '-m', 'sub');
    const marker = join(temporaryDirectory(t), 'started');
    setCleanFilter(join(directory, 'nested'), `touch '${marker}'; cat`);
    utimesSync(join(directory, 'nested', 'm.gd'), 0, 0);
    await shell(call === 'status' ? 'ls' : command);
    assert.equal(existsSync(marker), false);
  });
}

test('a partial clone fetches no missing object, so its ssh program does not start', posix, async (t) => {
  const { directory, shell } = startProject(t);
  const nested = nestedRepository(directory);
  const marker = join(temporaryDirectory(t), 'started');
  const blob = git(nested, 'rev-parse', 'HEAD:m.gd').trim();
  rmSync(join(nested, '.git', 'objects', blob.slice(0, 2), blob.slice(2)), { force: true });
  for (const [key, value] of [
    ['core.repositoryformatversion', '1'], ['extensions.partialClone', 'origin'], ['remote.origin.url', 'ssh://host/x'],
    ['remote.origin.promisor', 'true'], ['protocol.ssh.allow', 'always'], ['core.sshCommand', `touch '${marker}'; false`],
  ]) git(nested, 'config', key, value);
  await shell(GIT_CALLS.diff);
  assert.equal(existsSync(marker), false);
});
