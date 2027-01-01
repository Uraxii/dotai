import assert from 'node:assert/strict';
import { test } from 'node:test';
import { runLogic } from './hook-process.mjs';

const posixPaths = { skip: process.platform === 'win32' && 'POSIX paths' };

const PATCH = [
  '*** Begin Patch',
  '*** Add File: new.txt',
  '+hello',
  '+*** Delete File: only-text.txt',
  '*** Update File: existing.txt',
  '@@',
  ' *** Delete File: only-context.txt',
  '-original',
  '+changed',
  '*** Update File: old.txt',
  '*** Move to: moved.txt',
  '@@',
  '-a',
  '+b',
  '*** Delete File: /etc/gone.txt',
  '*** End Patch',
  '',
].join('\n');

const PATCH_CHANGES = [
  { action: 'write', path: '/work/new.txt', newText: 'hello\n*** Delete File: only-text.txt\n' },
  { action: 'edit', path: '/work/existing.txt', newText: 'changed\n' },
  { action: 'delete', path: '/work/old.txt', newText: '' },
  { action: 'edit', path: '/work/moved.txt', newText: 'b\n' },
  { action: 'delete', path: '/etc/gone.txt', newText: '' },
];

const snakeCaseCall = (name, args) => ({ session_id: 's1', cwd: '/work', tool_name: name, tool_input: args });
const copilotCall = (name, args) => ({ sessionId: 's1', cwd: '/work', toolName: name, toolArgs: args });
const write = [{ action: 'write', path: '/work/new.txt', newText: 'hello\n' }];
const edit = [{ action: 'edit', path: '/work/existing.txt', newText: 'changed', oldText: 'original', replaceAll: false }];

const shell = { kind: 'shell', command: 'npm test' };
const notebook = [{ action: 'edit', path: '/work/n.ipynb', newText: 'x = 1', oldText: null, replaceAll: false }];
const deletedCell = [{ action: 'edit', path: '/work/n.ipynb', newText: '', oldText: null, replaceAll: false }];
const unknownWrite = [{ action: 'write', path: '/work/new.txt', newText: null }];
const unknownEdit = [{ ...edit[0], newText: null }];
const NO_TEXT_NOTICE = 'nikki-stack: hook test:logic cannot read the new text of an edit\n';

const toolCases = [
  ['claude', snakeCaseCall('Bash', { command: 'npm test' }), shell],
  ['claude', snakeCaseCall('PowerShell', { command: 'npm test' }), shell],
  ['claude', snakeCaseCall('Write', { file_path: '/work/new.txt', content: 'hello\n' }), { kind: 'edit', fileChanges: write }],
  ['claude', snakeCaseCall('Write', { file_path: '/work/new.txt', content: '' }), { kind: 'edit', fileChanges: [{ ...write[0], newText: '' }] }],
  ['claude', snakeCaseCall('Write', { file_path: '/work/new.txt' }), { kind: 'edit', fileChanges: unknownWrite }, NO_TEXT_NOTICE],
  ['claude', snakeCaseCall('Edit', { file_path: '/work/existing.txt', old_string: 'original', new_string: 'changed' }), { kind: 'edit', fileChanges: edit }],
  ['claude', snakeCaseCall('Edit', { file_path: '/work/existing.txt', old_string: 'original' }), { kind: 'edit', fileChanges: unknownEdit }, NO_TEXT_NOTICE],
  ['claude', snakeCaseCall('Edit', { file_path: '/work/existing.txt', old_string: 'original', new_string: 'changed', replace_all: true }), { kind: 'edit', fileChanges: [{ ...edit[0], replaceAll: true }] }],
  ['claude', snakeCaseCall('MultiEdit', { file_path: '/work/existing.txt', edits: [{ old_string: 'original', new_string: 'changed' }, { old_string: 'a', new_string: 'b' }] }), { kind: 'edit', fileChanges: [edit[0], { ...edit[0], newText: 'b', oldText: 'a' }] }],
  ['claude', snakeCaseCall('MultiEdit', { file_path: '/work/existing.txt', edits: [{ old_string: 'original', new_string: 'changed' }, { old_string: 'a' }] }), { kind: 'edit', fileChanges: [edit[0], { ...unknownEdit[0], oldText: 'a' }] }, NO_TEXT_NOTICE],
  ['claude', snakeCaseCall('NotebookEdit', { notebook_path: '/work/n.ipynb', new_source: 'x = 1' }), { kind: 'edit', fileChanges: notebook }],
  ['claude', snakeCaseCall('NotebookEdit', { notebook_path: '/work/n.ipynb', edit_mode: 'delete' }), { kind: 'edit', fileChanges: deletedCell }],
  ['claude', snakeCaseCall('Read', { file_path: '/work/existing.txt' }), { kind: 'read', path: '/work/existing.txt' }],
  ['claude', snakeCaseCall('constructor', {}), { kind: 'other' }],
  ['codex', snakeCaseCall('Bash', { command: 'npm test' }), shell],
  ['codex', snakeCaseCall('apply_patch', { command: PATCH }), { kind: 'edit', fileChanges: PATCH_CHANGES }],
  ['codex', snakeCaseCall('apply_patch', { command: PATCH.replaceAll('\n', '\r\n') }), { kind: 'edit', fileChanges: PATCH_CHANGES }],
  ['codex', snakeCaseCall('apply_patch', { command: '*** Begin Patch\n  *** Add File: new.txt  \n+hello\n*** End Patch' }), { kind: 'edit', fileChanges: write }],
  ['codex', snakeCaseCall('apply_patch', { command: '*** Begin Patch\n+stray\n*** Update File: my file.txt\n@@\n+a\n*** Delete File: b.txt \n*** End Patch' }), { kind: 'edit', fileChanges: [{ action: 'edit', path: '/work/my file.txt', newText: 'a\n' }, { action: 'delete', path: '/work/b.txt', newText: '' }] }],
  ['codex', snakeCaseCall('apply_patch', { command: '*** Begin Patch\n*** Update File: a.py\n@@ def f():\n\n-x\n*** End of File\n*** End Patch\n' }), { kind: 'edit', fileChanges: [{ action: 'edit', path: '/work/a.py', newText: '' }] }],
  ['copilot', copilotCall('bash', { command: 'npm test' }), shell],
  ['copilot', copilotCall('powershell', { command: 'npm test' }), shell],
  ['copilot', copilotCall('create', { path: 'new.txt', file_text: 'hello\n' }), { kind: 'edit', fileChanges: write }],
  ['copilot', copilotCall('create', { path: 'new.txt' }), { kind: 'edit', fileChanges: unknownWrite }, NO_TEXT_NOTICE],
  ['copilot', copilotCall('edit', { path: 'existing.txt', old_str: 'original', new_str: 'changed' }), { kind: 'edit', fileChanges: edit }],
  ['copilot', copilotCall('apply_patch', PATCH), { kind: 'edit', fileChanges: PATCH_CHANGES }],
  ['copilot', copilotCall('view', { path: 'existing.txt' }), { kind: 'read', path: '/work/existing.txt' }],
  ['copilot', copilotCall('str_replace_editor', { command: 'view', path: 'existing.txt' }), { kind: 'read', path: '/work/existing.txt' }],
  ['copilot', copilotCall('str_replace_editor', { command: 'create', path: 'new.txt', file_text: 'hello\n' }), { kind: 'edit', fileChanges: write }],
  ['copilot', copilotCall('str_replace_editor', { command: 'str_replace', path: 'existing.txt', old_str: 'original', new_str: 'changed' }), { kind: 'edit', fileChanges: edit }],
  ['copilot', copilotCall('str_replace_editor', { command: 'insert', path: 'existing.txt', insert_line: 1, new_str: 'changed' }), { kind: 'edit', fileChanges: [{ ...edit[0], oldText: null }] }],
  ['devin', snakeCaseCall('exec', { command: 'npm test' }), shell],
  ['devin', snakeCaseCall('shell_command', { command: 'npm test' }), shell],
  ['devin', snakeCaseCall('write', { file_path: 'new.txt', content: 'hello\n' }), { kind: 'edit', fileChanges: write }],
  ['devin', snakeCaseCall('write', { file_path: 'new.txt', text: 'hello\n' }), { kind: 'edit', fileChanges: unknownWrite }, NO_TEXT_NOTICE],
  ['devin', snakeCaseCall('edit', { path: 'existing.txt', old_string: 'original', new_string: 'changed' }), { kind: 'edit', fileChanges: edit }],
  ['devin', snakeCaseCall('edit', { path: 'new.txt', content: 'hello\n' }), { kind: 'edit', fileChanges: write }],
  ['devin', snakeCaseCall('edit', { path: 'new.txt', content: '' }), { kind: 'edit', fileChanges: [{ ...write[0], newText: '' }] }],
  ['devin', snakeCaseCall('notebook_edit', { notebook_path: 'n.ipynb', new_source: 'x = 1' }), { kind: 'edit', fileChanges: notebook }],
  ['devin', snakeCaseCall('notebook_edit', { path: 'n.ipynb', edit_mode: 'delete' }), { kind: 'edit', fileChanges: deletedCell }],
  ['devin', snakeCaseCall('apply_patch', { patch: PATCH }), { kind: 'edit', fileChanges: PATCH_CHANGES }],
  ['devin', snakeCaseCall('apply_patch', { timeout: 5, reason: 'fix', patch: PATCH }), { kind: 'edit', fileChanges: PATCH_CHANGES }],
  ['devin', snakeCaseCall('read', { file_path: 'existing.txt', path: '/work' }), { kind: 'read', path: '/work/existing.txt' }],
  ['devin', snakeCaseCall('read', { path: 'existing.txt' }), { kind: 'read', path: '/work/existing.txt' }],
];

function normalEventOf(harness, input, options) {
  const { stdout, stderr, exitCode } = runLogic('(event) => ({ context: JSON.stringify(event) })', harness, input, options);
  const output = JSON.parse(stdout);
  return { event: JSON.parse(output.additionalContext ?? output.hookSpecificOutput.additionalContext), stderr, exitCode };
}

for (const [harness, input, tool, stderr = ''] of toolCases) {
  const name = input.tool_name ?? input.toolName;
  const args = input.tool_input ?? input.toolArgs;
  test(`${harness}: ${name} (${args.command?.split('\n')[0] ?? Object.keys(args)}) becomes the normal event`, posixPaths, () => {
    assert.deepEqual(normalEventOf(harness, input), {
      event: { type: 'pre-tool', sessionId: 's1', agentId: null, source: null, cwd: '/work', prompt: null, transcriptPath: null, tool: { ...tool, name }, toolInput: args, response: null, result: null },
      stderr,
      exitCode: 0,
    });
  });
}

const missingFields = [
  ['claude', { tool_name: 'Bash' }, 'command'],
  ['claude', snakeCaseCall('Bash', { command: 5 }), 'command'],
  ['claude', snakeCaseCall('Read', {}), 'file path'],
  ['claude', snakeCaseCall('Write', { content: 'hello' }), 'file path'],
  ['codex', snakeCaseCall('apply_patch', {}), 'patch'],
  ['copilot', copilotCall('apply_patch', {}), 'patch'],
  ['devin', snakeCaseCall('apply_patch', { patch: 'hello' }), 'patch'],
];
for (const [harness, input, field] of missingFields) {
  test(`${harness}: ${JSON.stringify(input)} passes with a notice that it has no ${field}`, () => {
    assert.deepEqual(runLogic("() => ({ deny: 'R' })", harness, input), {
      stdout: '',
      stderr: `nikki-stack: hook test:logic failed: the hook input has no ${field}\n`,
      exitCode: 0,
    });
  });
}

test('devin: a failed edit becomes a tool of kind other', posixPaths, () => {
  const toolAfter = (success) => normalEventOf('devin', {
    ...snakeCaseCall('edit', { path: 'existing.txt', old_string: 'original', new_string: 'changed' }),
    tool_response: { success },
  }, { event: 'post-tool' }).event.tool;
  assert.deepEqual(toolAfter(false), { kind: 'other', name: 'edit' });
  assert.deepEqual(toolAfter(true), { kind: 'edit', fileChanges: edit, name: 'edit' });
});

test('the result of a tool call is what the harness tells', () => {
  const resultOf = (harness, event, response) => {
    const input = harness === 'copilot'
      ? copilotCall('bash', { command: 'ls' })
      : { ...snakeCaseCall(harness === 'devin' ? 'exec' : 'Bash', { command: 'ls' }), tool_response: response };
    return normalEventOf(harness, input, { event }).event.result;
  };
  assert.deepEqual([
    resultOf('claude', 'pre-tool'),
    resultOf('claude', 'post-tool'),
    resultOf('claude', 'post-tool-failure'),
    resultOf('copilot', 'post-tool'),
    resultOf('copilot', 'post-tool-failure'),
    resultOf('codex', 'post-tool', { success: false }),
    resultOf('devin', 'pre-tool'),
    resultOf('devin', 'post-tool', { success: true }),
    resultOf('devin', 'post-tool', { success: false }),
    resultOf('devin', 'post-tool', { success: 'true' }),
    resultOf('devin', 'post-tool'),
  ], [null, 'ok', 'failed', 'unknown', 'failed', 'unknown', null, 'ok', 'failed', 'unknown', 'unknown']);
});

test('the result of a Copilot shell call is the exit code in the last line of its text', () => {
  const resultOf = (textResultForLlm, toolName = 'bash', event = 'post-tool') => normalEventOf('copilot', {
    ...copilotCall(toolName, { command: 'ls', path: 'f' }),
    toolResult: { resultType: 'success', textResultForLlm },
  }, { event }).event.result;
  const exit = (code) => `<shellId: 0 completed with exit code ${code}>`;
  assert.deepEqual([
    resultOf(`\n${exit(0)}`),
    resultOf(`\n${exit(1)}`),
    resultOf(`bash: zz: command not found\n${exit(127)}`, 'powershell'),
    resultOf(`${exit(0)}\n${exit(1)}`),
    resultOf(`${exit(1)}\n${exit(0)}`),
    resultOf(`\r\n${exit(-1)}\r\n`),
    resultOf(`the text ${exit(1)} in a line`),
    resultOf('no exit line'),
    resultOf(undefined),
    resultOf(exit(1), 'view'),
    resultOf(exit(0), 'bash', 'post-tool-failure'),
  ], ['ok', 'failed', 'failed', 'failed', 'ok', 'failed', 'unknown', 'unknown', 'unknown', 'ok', 'failed']);
});

test('the response is each string of the output and the error of a call', () => {
  const responseOf = (harness, input) => normalEventOf(harness, input, { event: 'post-tool' }).event.response;
  const call = snakeCaseCall('Bash', { command: 'ls' });
  assert.deepEqual([
    responseOf('claude', { ...call, tool_response: { stdout: 'a', stderr: 'b', interrupted: false } }),
    responseOf('claude', { ...call, error: 'c' }),
    responseOf('codex', { ...call, tool_response: 'd' }),
    responseOf('devin', { ...snakeCaseCall('exec', { command: 'ls' }), tool_response: { success: true, output: 'e' } }),
    responseOf('copilot', { ...copilotCall('bash', { command: 'ls' }), toolResult: { textResultForLlm: 'f' } }),
  ], ['a\nb', 'c', 'd', 'e', 'f']);
});

test('a prompt event has no tool', posixPaths, () => {
  assert.deepEqual(normalEventOf('claude', { session_id: 's1', agent_id: 'a1', transcript_path: '/t.jsonl', cwd: '/work', prompt: 'hi' }, { event: 'prompt' }).event, {
    type: 'prompt',
    sessionId: 's1',
    agentId: 'a1',
    source: null,
    cwd: '/work',
    prompt: 'hi',
    transcriptPath: '/t.jsonl',
    tool: null,
    toolInput: null,
    response: null,
    result: null,
  });
});

test('an input with no session ID gives null', () => {
  assert.equal(normalEventOf('claude', { cwd: '/work' }, { event: 'prompt' }).event.sessionId, null);
});

test('a session start names its source', () => {
  const sourceOf = (harness, input) => normalEventOf(harness, input, { event: 'session-start' }).event.source;
  assert.deepEqual([
    sourceOf('claude', { source: 'compact' }),
    sourceOf('codex', { source: 'clear' }),
    sourceOf('copilot', { source: 'resume' }),
    sourceOf('devin', { source: 'startup' }),
  ], ['compact', 'clear', 'resume', 'startup']);
});

test('cwd is always an absolute path', posixPaths, () => {
  const cwdOf = (harness, input, options) => normalEventOf(harness, input, { event: 'prompt', cwd: '/usr', ...options }).event.cwd;
  const devinProject = { env: { DEVIN_PROJECT_DIR: '/project' } };
  assert.deepEqual([
    cwdOf('claude', {}),
    cwdOf('claude', { cwd: null }),
    cwdOf('copilot', { cwd: '' }),
    cwdOf('codex', { cwd: 'rel' }),
    cwdOf('devin', {}),
    cwdOf('devin', { cwd: '' }, devinProject),
    cwdOf('devin', { cwd: '/work' }, devinProject),
    cwdOf('devin', { cwd: '/work', tool_input: { workdir: 'sub' } }),
  ], ['/usr', '/usr', '/usr', '/usr/rel', '/usr', '/project', '/work', '/work/sub']);
});

const nativeEventNames = {
  'session-start': 'SessionStart',
  prompt: 'UserPromptSubmit',
  'pre-tool': 'PreToolUse',
  'post-tool': 'PostToolUse',
  'post-tool-failure': 'PostToolUseFailure',
};
for (const [event, nativeName] of Object.entries(nativeEventNames)) {
  test(`added context for ${event} has the form of each harness`, () => {
    const nested = `{"hookSpecificOutput":{"hookEventName":"${nativeName}","additionalContext":"T"}}\n`;
    const outputs = ['claude', 'codex', 'copilot', 'devin'].map((harness) => {
      const input = harness === 'copilot' ? copilotCall('view', { path: 'f' }) : snakeCaseCall('unknown', {});
      return runLogic("() => ({ context: 'T' })", harness, input, { event }).stdout;
    });
    assert.deepEqual(outputs, [nested, nested, '{"additionalContext":"T"}\n', nested]);
  });
}

for (const [harness, stdout] of [
  ['claude', '{"decision":"block","reason":"R"}\n'],
  ['codex', '{"decision":"block","reason":"R"}\n'],
  ['copilot', '{"additionalContext":"R"}\n'],
  ['devin', '{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"R"}}\n'],
]) {
  test(`${harness}: a deny after the tool ran is a block, or context where the harness has no block`, () => {
    const input = harness === 'copilot' ? copilotCall('view', { path: 'f' }) : snakeCaseCall('unknown', {});
    assert.deepEqual(runLogic("() => ({ deny: 'R' })", harness, input, { event: 'post-tool' }), { stdout, stderr: '', exitCode: 0 });
  });
}
