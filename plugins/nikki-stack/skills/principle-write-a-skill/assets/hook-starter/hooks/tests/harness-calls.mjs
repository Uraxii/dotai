// Makes the input of a tool call as each harness sends it, and reads the output of a hook.
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

export const PLUGIN_ROOT = fileURLToPath(new URL('../..', import.meta.url)).replace(/[/\\]$/, '');

/** A temporary directory that the test removes at its end. */
export function temporaryDirectory(t) {
  const directory = mkdtempSync(join(tmpdir(), 'hook-test-'));
  t.after(() => rmSync(directory, { recursive: true, force: true }));
  return directory;
}

const patchOf = (path, content) => ['*** Begin Patch', `*** Add File: ${path}`, ...content.split('\n').map((line) => `+${line}`), '*** End Patch'].join('\n');
const claudeShell = ({ command }) => ['Bash', { command }];
const TOOL_CALLS = {
  claude: {
    shell: claudeShell,
    write: ({ path, content }) => ['Write', { file_path: path, content }],
    read: ({ path }) => ['Read', { file_path: path }],
  },
  codex: { shell: claudeShell, write: ({ path, content }) => ['apply_patch', { command: patchOf(path, content) }] },
  copilot: {
    shell: ({ command }) => ['bash', { command }],
    write: ({ path, content }) => ['create', { path, file_text: content }],
    read: ({ path }) => ['view', { path }],
  },
  devin: {
    shell: ({ command }) => ['exec', { command }],
    write: ({ path, content }) => ['write', { file_path: path, content }],
    read: ({ path }) => ['read', { file_path: path }],
  },
};

/** The hook input of a tool call. `kind` is `shell` with a `command`, `write` with `path` and `content`, or `read` with `path`. */
export function harnessCall(harness, { kind, sessionId = 's1', cwd = '/work', ...action }) {
  const makeCall = TOOL_CALLS[harness][kind];
  if (!makeCall) throw new Error(`${harness} has no ${kind} tool`);
  const [toolName, toolInput] = makeCall(action);
  return harness === 'copilot'
    ? { sessionId, cwd, toolName, toolArgs: toolInput }
    : { session_id: sessionId, cwd, tool_name: toolName, tool_input: toolInput };
}

/** Gives `{ decision, text }` of a hook output. The decision is `pass`, `deny`, `ask`, or `context`. */
export function readOutcome(stdout) {
  if (!stdout) return { decision: 'pass', text: '' };
  const output = JSON.parse(stdout);
  const result = output.hookSpecificOutput ?? output;
  const decision = result.permissionDecision ?? (result.decision === 'block' ? 'deny' : 'context');
  return { decision, text: result.permissionDecisionReason ?? result.reason ?? result.additionalContext };
}
