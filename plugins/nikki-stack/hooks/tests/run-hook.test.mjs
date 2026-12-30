import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { claudeConfirm, claudeDeny, outcome, PASS, PLUGIN_ROOT, runHook, runLogic, startLogic, temporaryDirectory } from './hook-process.mjs';

const shellCallInputs = {
  claude: (command) => ({
    session_id: 'dcabbbcd-8990-4b3c-90b8-e3ed5a3486fd',
    transcript_path: '/home/dev/.claude/projects/-work/dcabbbcd.jsonl',
    cwd: '/work',
    prompt_id: '26d00b00-db43-429d-ac40-68df196d6f14',
    permission_mode: 'default',
    model: 'claude-sonnet-4-5',
    context_window: { context_window_size: 200000 },
    hook_event_name: 'PreToolUse',
    tool_name: 'Bash',
    tool_input: { command, description: 'd' },
    tool_use_id: 'toolu_1',
  }),
  codex: (command) => ({
    session_id: '01a2ab8e-f14f-7122-9bc8-5f867fa13709',
    turn_id: '01a2ab8e-f161-7553-83d5-96ac789d9371',
    transcript_path: '/home/dev/.codex/sessions/rollout.jsonl',
    cwd: '/work',
    hook_event_name: 'PreToolUse',
    model: 'gpt-5.5',
    permission_mode: 'bypassPermissions',
    tool_name: 'Bash',
    tool_input: { command },
    tool_use_id: 'call_1',
  }),
  copilot: (command) => ({
    sessionId: 'ca8a383b-e34a-460b-90ee-d7cb33f90dbf',
    timestamp: 1798174600464,
    cwd: '/work',
    toolCallId: 'call_1',
    toolName: 'bash',
    toolArgs: { command, description: 'd' },
  }),
  devin: (command) => ({
    hook_event_name: 'PreToolUse',
    tool_name: 'exec',
    tool_input: { command, shell_id: 'main' },
    session_id: '3f8d1c2a',
    prompt_id: 'b71e9d40',
  }),
};

const REASON = 'Blocked: \\"git commit\\" must run the Git hooks. Remove the option that skips them, and correct the problem that a hook reports.';
const denyOutputs = {
  claude: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"${REASON}"}}\n`,
  codex: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"${REASON}"}}\n`,
  copilot: `{"permissionDecision":"deny","permissionDecisionReason":"${REASON}"}\n`,
  devin: `{"decision":"block","reason":"${REASON}"}\n`,
};

const DENIED_COMMAND = 'git commit --no-verify';
const HARD_RESET = '\\"git reset --hard\\" can discard changes that are not committed and remove commits from the branch.';
const HARD_RESET_DENY = `Blocked: ${HARD_RESET} Use a command that keeps the data. If this command is necessary, ask the user to run it.`;
const hardResetOutputs = {
  claude: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"${HARD_RESET}"}}\n`,
  codex: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"${HARD_RESET_DENY}"}}\n`,
  copilot: `{"permissionDecision":"ask","permissionDecisionReason":"${HARD_RESET}"}\n`,
  devin: `{"decision":"block","reason":"${HARD_RESET_DENY}"}\n`,
};

function wiredHooks(harness) {
  const wiring = JSON.parse(readFileSync(`${PLUGIN_ROOT}/hooks/${harness}-hooks.json`, 'utf8'));
  return harness === 'devin' ? wiring : wiring.hooks;
}

function wiredCommands(harness, hookId) {
  return Object.values(wiredHooks(harness)).flat()
    .flatMap((group) => group.hooks ?? [group])
    .map((hook) => hook.command ?? hook.bash)
    .filter((command) => command.includes(` ${hookId}`));
}

for (const harness of ['claude', 'codex', 'copilot', 'devin']) {
  const denied = { stdout: denyOutputs[harness], stderr: '', exitCode: 0 };
  const deniedInput = shellCallInputs[harness](DENIED_COMMAND);

  test(`${harness}: denies in the form of the harness`, () => {
    assert.deepEqual(runHook(harness, deniedInput), denied);
  });

  test(`${harness}: passes a command that is permitted`, () => {
    assert.deepEqual(runHook(harness, shellCallInputs[harness]('npm test')), PASS);
  });

  test(`${harness}: is off when its ID is disabled`, () => {
    assert.deepEqual(runHook(harness, deniedInput, { env: { NIKKI_STACK_DISABLED_HOOKS: 'bash:other, Bash:Skip-Git-Hooks' } }), PASS);
  });

  test(`${harness}: passes with a notice when it cannot read the input`, () => {
    for (const input of ['', '{"tool_name":', 'null', '{}', shellCallInputs[harness](undefined)]) {
      const { stdout, stderr, exitCode } = runHook(harness, input);
      assert.deepEqual({ stdout, exitCode }, { stdout: '', exitCode: 0 });
      assert.match(stderr, /^nikki-stack: hook bash:skip-git-hooks failed: .+\n$/);
    }
  });

  test(`${harness}: the wired command of bash:destructive-command asks the user, or denies where a hook cannot ask`, { skip: process.platform === 'win32' && 'needs a POSIX shell' }, (t) => {
    const rootVariable = harness === 'claude' ? 'CLAUDE_PLUGIN_ROOT' : 'PLUGIN_ROOT';
    const outcomes = wiredCommands(harness, 'bash:destructive-command').map((command) => outcome(spawnSync('sh', ['-c', command], {
      input: JSON.stringify(shellCallInputs[harness]('git reset --hard')),
      // Some harness inputs name no directory, and in a linked worktree the command passes.
      cwd: temporaryDirectory(t),
      encoding: 'utf8',
      env: { PATH: process.env.PATH, [rootVariable]: PLUGIN_ROOT },
    })));
    assert.deepEqual(outcomes, [{ ...PASS, stdout: hardResetOutputs[harness] }]);
  });
}

test('copilot: reads toolArgs that are a JSON string', () => {
  const input = shellCallInputs.copilot(DENIED_COMMAND);
  assert.equal(runHook('copilot', { ...input, toolArgs: JSON.stringify(input.toolArgs) }).stdout, denyOutputs.copilot);
});

test('copilot: a computer with no Node does not deny the tool call', { skip: process.platform === 'win32' }, () => {
  const [command] = wiredCommands('copilot', 'bash:destructive-command');
  assert.equal(spawnSync('/bin/sh', ['-c', command], { env: { PATH: '/nonexistent' } }).status, 0);
});

test('an unknown hook ID passes with a notice', () => {
  const { stdout, stderr, exitCode } = runHook('claude', shellCallInputs.claude('ls'), { hookId: 'bash:no-such-hook' });
  assert.deepEqual({ stdout, exitCode }, { stdout: '', exitCode: 0 });
  assert.match(stderr, /^nikki-stack: hook bash:no-such-hook failed: /);
});

test('a deny on a prompt is an error, not an output', () => {
  assert.deepEqual(runLogic("() => ({ deny: 'R' })", 'claude', shellCallInputs.claude('ls'), { event: 'prompt' }), {
    stdout: '',
    stderr: 'nikki-stack: hook test:logic failed: a prompt hook cannot deny\n',
    exitCode: 0,
  });
});

test('a confirm request after the tool ran is an error, not an output', () => {
  assert.deepEqual(runLogic("() => ({ confirm: 'R' })", 'claude', shellCallInputs.claude('ls'), { event: 'post-tool' }), {
    stdout: '',
    stderr: 'nikki-stack: hook test:logic failed: a post-tool hook cannot confirm\n',
    exitCode: 0,
  });
});

const SHELL_HOOKS = ['bash:destructive-command', 'bash:skip-git-hooks', 'any:user-rules'];
const EDIT_HOOKS = ['edit:config-protection', 'edit:markdown-guidance', 'edit:compact-suggestion', 'any:user-rules'];
const AFTER_TOOL = ['post-tool', '', 'tool:loop-and-scope'];
const USER_RULES = ['prompt', '', 'any:user-rules'];
const CODE_QUALITY = {
  sessionStart: ['session-start', '', 'edit:code-quality'],
  afterTool: (tools) => ['post-tool', tools, 'edit:code-quality'],
};
const wiredHookTable = {
  claude: ['Bash|PowerShell', 'Write|Edit|MultiEdit|NotebookEdit', [AFTER_TOOL, CODE_QUALITY.afterTool('Read|Write|Edit|MultiEdit|NotebookEdit'), USER_RULES, CODE_QUALITY.sessionStart]],
  codex: ['^Bash$', '^apply_patch$', [AFTER_TOOL, CODE_QUALITY.afterTool('^apply_patch$'), USER_RULES, CODE_QUALITY.sessionStart]],
  copilot: ['bash|powershell', 'create|edit|str_replace_editor|apply_patch', [AFTER_TOOL, CODE_QUALITY.afterTool('view|create|edit|str_replace_editor|apply_patch'), USER_RULES, CODE_QUALITY.sessionStart]],
  devin: ['^(exec|shell_command)$', '^(write|edit|notebook_edit|apply_patch)$', [AFTER_TOOL, CODE_QUALITY.afterTool('^(read|write|edit|notebook_edit|apply_patch)$'), USER_RULES, CODE_QUALITY.sessionStart]],
};
for (const [harness, [shellTools, editTools, otherEvents]] of Object.entries(wiredHookTable)) {
  test(`${harness}: each hook is wired to its event and its tools`, () => {
    const wired = Object.values(wiredHooks(harness)).flat().flatMap((group) => (group.hooks ?? [group]).map((hook) => {
      const [, event, hookId] = / (\S+) (\w+:[\w-]+)/.exec(hook.command ?? hook.bash);
      return [event, group.matcher ?? '', hookId];
    }));
    assert.deepEqual(wired, [
      ...SHELL_HOOKS.map((hookId) => ['pre-tool', shellTools, hookId]),
      // Devin gives no role, so the hook has no effect there.
      ...(harness === 'devin' ? [] : [['pre-tool', editTools, 'pipeline:agent-folder']]),
      ...EDIT_HOOKS.map((hookId) => ['pre-tool', editTools, hookId]),
      ...otherEvents,
    ]);
  });
}

test('copilot: the Windows command starts the same hook, and a failed runner does not deny the tool call', () => {
  for (const { bash, powershell } of Object.values(wiredHooks('copilot')).flat()) {
    const [, hookArguments] = /run-hook\.mjs" (.+) \|\| exit 0$/.exec(bash);
    assert.equal(powershell, `& node "$env:PLUGIN_ROOT\\hooks\\run-hook.mjs" ${hookArguments}; exit 0`);
  }
});

const NO_RESULT_TEXT = 'its result has no text in "deny", "confirm", or "context"';
const failedLogic = [
  ["() => ({ deny: '' })", NO_RESULT_TEXT],
  ["() => ({ deny: ' ' })", NO_RESULT_TEXT],
  ['() => ({ deny: undefined })', NO_RESULT_TEXT],
  ["() => ({ deny: undefined, context: 'T' })", NO_RESULT_TEXT],
  ['() => ({ deny: true })', NO_RESULT_TEXT],
  ["() => ({ confirm: '' })", NO_RESULT_TEXT],
  ["() => ({ denied: 'R' })", NO_RESULT_TEXT],
  ["() => ({ context: '' })", NO_RESULT_TEXT],
  ['() => false', NO_RESULT_TEXT],
  ['() => { throw null; }', 'null'],
  ["() => { setTimeout(() => { throw new Error('late'); }); }", 'late'],
  ["() => { setTimeout(() => { throw Symbol('x'); }); }", 'Symbol(x)'],
  ['() => { setTimeout(() => { throw Object.create(null); }); }', '[Object: null prototype] {}'],
  ['() => new Promise(() => {})', 'the hook logic did not finish'],
  ['() => process.exit(2)', 'the hook logic did not finish'],
  ['() => process.exit(0)', 'the hook logic did not finish'],
];
for (const [runFunction, message] of failedLogic) {
  test(`hook logic ${runFunction} passes with a notice`, () => {
    assert.deepEqual(runLogic(runFunction, 'copilot', shellCallInputs.copilot('ls')), {
      stdout: '',
      stderr: `nikki-stack: hook test:logic failed: ${message}\n`,
      exitCode: 0,
    });
  });
}

const DENY = '{"decision":"block","reason":"R"}\n';
const DENIED = { stdout: DENY, stderr: '', exitCode: 0 };
const LS = shellCallInputs.devin('ls');

const denyWithWorkLeft = {
  'a timer': '() => { setInterval(() => {}, 1000); return { deny: "R" }; }',
  'a socket': "async () => { (await import('node:net')).createServer().listen(0); return { deny: 'R' }; }",
  'a child process': "async () => { (await import('node:child_process')).spawn(process.execPath, ['-e', 'setTimeout(() => {}, 9000)']); return { deny: 'R' }; }",
  'a late failure': "() => { setTimeout(() => { throw new Error('late'); }); return { deny: 'R' }; }",
};
for (const [work, runFunction] of Object.entries(denyWithWorkLeft)) {
  test(`a deny arrives at once when the hook logic leaves ${work}`, () => {
    assert.deepEqual(runLogic(runFunction, 'devin', LS, { timeout: 5000 }), DENIED);
  });
}

test('a long deny arrives in full', () => {
  const { stdout } = runLogic("() => ({ deny: 'R'.repeat(900_000) })", 'devin', LS);
  assert.equal(JSON.parse(stdout).reason.length, 900_000);
});

test('an early failure in a timer does not lose a deny', () => {
  const runFunction = "async () => { setTimeout(() => { throw new Error('early'); }); await new Promise((r) => setTimeout(r, 50)); return { deny: 'R' }; }";
  assert.deepEqual(runLogic(runFunction, 'devin', LS), { ...DENIED, stderr: 'nikki-stack: hook test:logic failed: early\n' });
});

test('text that the hook logic writes to stdout goes to stderr', () => {
  const runFunction = "(console.log('load'), () => { console.log('log'); process.stdout.write('write\\n'); return { deny: 'R' }; })";
  assert.deepEqual(runLogic(runFunction, 'devin', LS), { ...DENIED, stderr: 'load\nlog\nwrite\n' });
});

test('a closed output does not keep the process running or lose a deny', async () => {
  const start = (runFunction, input, closedOutputs) => startLogic(runFunction, 'devin', input, { closedOutputs, timeout: 5000 });
  const writeWithNoText = { tool_name: 'write', tool_input: { path: 'f' } };
  const lateFailure = "() => { setTimeout(() => { throw new Error('late'); }); }";
  assert.deepEqual(await Promise.all([
    start("() => ({ deny: 'R' })", writeWithNoText, ['stderr']),
    start("() => ({ deny: 'R' })", LS, ['stdout']),
    start("() => ({ deny: 'R' })", writeWithNoText, ['stdout', 'stderr']),
    start(lateFailure, LS, ['stderr']),
    start(lateFailure, LS, ['stdout', 'stderr']),
  ]), [DENIED, PASS, PASS, PASS, PASS]);
});

test('a hook that does not end passes with a notice before the wired timeout', async () => {
  const wiredSeconds = ['claude', 'codex', 'copilot', 'devin'].flatMap((harness) => Object.values(wiredHooks(harness)).flat())
    .flatMap((group) => group.hooks ?? [group])
    .map((hook) => hook.timeout ?? hook.timeoutSec);
  const timeout = Math.min(...wiredSeconds) * 1000;
  const start = (runFunction, options) => startLogic(runFunction, 'devin', LS, { ...options, timeout });
  const notFinished = { stdout: '', stderr: 'nikki-stack: hook test:logic failed: the hook logic did not finish\n', exitCode: 0 };
  assert.deepEqual(await Promise.all([
    start('() => new Promise(() => { setInterval(() => {}, 1000); })'),
    start('() => { setInterval(() => {}, 1000); }'),
    start('() => null', { keepStdinOpen: true }),
  ]), [notFinished, notFinished, notFinished]);
});

test('a failure ends the process at once', () => {
  const runFunction = "() => { setInterval(() => {}, 1000); throw new Error('broken'); }";
  assert.deepEqual(runLogic(runFunction, 'devin', LS, { timeout: 5000 }), {
    stdout: '',
    stderr: 'nikki-stack: hook test:logic failed: broken\n',
    exitCode: 0,
  });
});

test('a hook runs only in its profiles, and an unknown profile is standard', () => {
  const outputs = [
    ['minimal', ['minimal']],
    [' Strict ', ['strict']],
    ['no-such-profile', ['standard']],
    ['no-such-profile', ['no-such-profile']],
    ['strict', ['minimal', 'standard']],
  ].map(([requested, profiles]) => runLogic("() => ({ deny: 'R' })", 'devin', LS, {
    profiles,
    env: { NIKKI_STACK_HOOK_PROFILE: requested },
  }).stdout);
  assert.deepEqual(outputs, [DENY, DENY, DENY, '', '']);
});

test('a patch that names no file passes with a notice', () => {
  const input = { tool_name: 'apply_patch', tool_input: { command: '*** Begin Patch\n*** End Patch' } };
  assert.deepEqual(runLogic("() => ({ deny: 'R' })", 'codex', input), {
    stdout: '',
    stderr: 'nikki-stack: hook test:logic failed: the patch names no file\n',
    exitCode: 0,
  });
});

for (const event of ['PreToolUse', 'pretool', 'constructor']) {
  test(`the unknown event name ${event} passes with a notice`, () => {
    assert.deepEqual(runHook('claude', shellCallInputs.claude(DENIED_COMMAND), { event }), {
      stdout: '',
      stderr: `nikki-stack: hook bash:skip-git-hooks failed: unknown event ${event}\n`,
      exitCode: 0,
    });
  });
}

// A logic file that declares `onFailure` gets that result when its check fails or takes too long.
const guarded = (check) => `${check};
export const onFailure = ({ tool }) => (tool.command.startsWith('delete') ? { confirm: 'The check failed.' } : null)`;
const failingChecks = {
  throws: `() => { throw new Error('boom'); }`,
  'never returns': '() => { for (;;); }',
  'runs a regular expression with no end': `() => /^(a+)+$/.test('${'a'.repeat(40)}!')`,
  'returns a result with no text': `() => ({ deny: '' })`,
  'ends the process': '() => process.exit(3)',
};
for (const [name, check] of Object.entries(failingChecks)) {
  test(`gives the declared result when the check ${name}`, () => {
    const result = runLogic(guarded(check), 'claude', shellCallInputs.claude('delete x'), { timeout: 9000 });
    assert.equal(result.stdout, claudeConfirm('The check failed.'));
    assert.match(result.stderr, /nikki-stack: hook test:logic failed: /);
    assert.equal(result.exitCode, 0);
  });
}

test('gives no result for a failed check of a command that the logic file does not name', () => {
  const result = runLogic(guarded(failingChecks.throws), 'claude', shellCallInputs.claude('ls'));
  assert.equal(result.stdout, '');
});

test('gives the result of a check that works, when the logic file declares a failure result', () => {
  const result = runLogic(guarded(`() => ({ deny: 'No.' })`), 'claude', shellCallInputs.claude('delete x'));
  assert.equal(result.stdout, claudeDeny('No.'));
});

test('each wired hook ID has a logic file', () => {
  const wiring = ['claude', 'codex', 'copilot', 'devin'].map((harness) => readFileSync(`${PLUGIN_ROOT}/hooks/${harness}-hooks.json`, 'utf8')).join('');
  const hookIds = new Set(wiring.match(/(?<= (?:pre-tool|post-tool|prompt|session-start) )[a-z]+:[a-z-]+/g));
  assert.equal(hookIds.size, 9);
  for (const hookId of hookIds) {
    assert.doesNotMatch(runHook('claude', '{}', { hookId }).stderr, /Cannot find module/, hookId);
  }
});
