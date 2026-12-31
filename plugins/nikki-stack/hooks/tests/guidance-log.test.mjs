import assert from 'node:assert/strict';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { claudeDeny, hookRunner, PASS, runHook, runLogic, temporaryDirectory } from './hook-process.mjs';

const input = (harness, cwd) => (harness === 'copilot'
  ? { sessionId: 's1', cwd, toolName: 'bash', toolArgs: { command: 'SECRET COMMAND' } }
  : { session_id: 's1', agent_id: 'a1', cwd, tool_name: harness === 'devin' ? 'exec' : 'Bash', tool_input: { command: 'SECRET COMMAND' } });

/** The `blocked` values of the lines that one hook result gives. */
function blockedOf(t, harness, runFunction, event = 'pre-tool') {
  const directory = temporaryDirectory(t);
  const env = { TMPDIR: directory, TEMP: directory, TMP: directory };
  const { stderr, exitCode } = runLogic(runFunction, harness, input(harness, directory), { event, env });
  assert.deepEqual({ stderr, exitCode }, { stderr: '', exitCode: 0 });
  const log = join(directory, 'nikki-stack', 'tools.jsonl');
  if (!existsSync(log)) return [];
  return readFileSync(log, 'utf8').trimEnd().split('\n').map((line) => {
    const { time, blocked, ...rest } = JSON.parse(line);
    assert.deepEqual(rest, { session: 's1', agent: harness === 'copilot' ? null : 'a1', hook: 'test:logic' });
    assert.deepEqual(Object.keys(JSON.parse(line)), ['time', 'session', 'agent', 'hook', 'blocked']);
    return blocked;
  });
}

const cases = [
  ['a deny before the tool', "() => ({ deny: 'R' })", 'pre-tool', { claude: [true], codex: [true], copilot: [true], devin: [true] }],
  ['a deny after the tool', "() => ({ deny: 'R' })", 'post-tool', { claude: [false], codex: [false], copilot: [false], devin: [false] }],
  ['a question to the user', "() => ({ confirm: 'R' })", 'pre-tool', { claude: [], codex: [true], copilot: [], devin: [true] }],
  ['context before the tool', "() => ({ context: 'T' })", 'pre-tool', { claude: [false], codex: [false], copilot: [false], devin: [false] }],
  ['context at the start', "() => ({ context: 'T' })", 'session-start', { claude: [false], codex: [false], copilot: [false], devin: [false] }],
  ['no text', '() => null', 'pre-tool', { claude: [], codex: [], copilot: [], devin: [] }],
];
for (const [name, runFunction, event, expected] of cases) {
  test(`${name} gets the line of each harness`, (t) => {
    const actual = Object.fromEntries(Object.keys(expected).map((harness) => [harness, blockedOf(t, harness, runFunction, event)]));
    assert.deepEqual(actual, expected);
  });
}

test('a log that cannot be written does not change the deny', (t) => {
  const directory = temporaryDirectory(t);
  writeFileSync(join(directory, 'nikki-stack'), '');
  const deny = hookRunner('bash:skip-git-hooks', directory);
  const { stdout, stderr, exitCode } = deny({ session_id: 's1', cwd: directory, tool_name: 'Bash', tool_input: { command: 'git commit --no-verify' } });
  const reason = 'Blocked: "git commit" must run the Git hooks. Remove the option that skips them, and correct the problem that a hook reports.';
  assert.deepEqual({ stdout, exitCode }, { stdout: claudeDeny(reason), exitCode: PASS.exitCode });
  assert.match(stderr, /^nikki-stack: hook bash:skip-git-hooks cannot write the log: .+\n$/);
});

test('the switch of the run journal turns off the guidance lines, and not the deny', (t) => {
  const directory = temporaryDirectory(t);
  const env = { TMPDIR: directory, TEMP: directory, TMP: directory, NIKKI_STACK_DISABLED_HOOKS: 'tool:run-journal' };
  const input = { session_id: 's1', cwd: directory, tool_name: 'Bash', tool_input: { command: 'git commit --no-verify' } };
  const reason = 'Blocked: "git commit" must run the Git hooks. Remove the option that skips them, and correct the problem that a hook reports.';
  assert.deepEqual(runHook('claude', input, { env }), { ...PASS, stdout: claudeDeny(reason) });
  assert.equal(existsSync(join(directory, 'nikki-stack', 'tools.jsonl')), false);
});

test('a hook profile does not turn off the guidance lines', (t) => {
  const directory = temporaryDirectory(t);
  const env = { TMPDIR: directory, TEMP: directory, TMP: directory, NIKKI_STACK_HOOK_PROFILE: 'minimal' };
  runLogic("() => ({ context: 'T' })", 'claude', input('claude', directory), { env, profiles: ['minimal'] });
  assert.equal(existsSync(join(directory, 'nikki-stack', 'tools.jsonl')), true);
});
