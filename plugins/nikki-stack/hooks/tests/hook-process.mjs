import { spawn, spawnSync } from 'node:child_process';
import { once } from 'node:events';
import { cpSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

export const PLUGIN_ROOT = fileURLToPath(new URL('../..', import.meta.url)).replace(/[/\\]$/, '');

// A hook writes its state and its log here, never in the temporary directory of the user or in a real run.
const SCRATCH = mkdtempSync(join(tmpdir(), 'nikki-stack-'));
process.on('exit', () => rmSync(SCRATCH, { recursive: true, force: true }));
export const childEnv = (env) => ({ PATH: process.env.PATH, TMPDIR: SCRATCH, TEMP: SCRATCH, TMP: SCRATCH, ...env });

export function outcome(result) {
  return { stdout: result.stdout, stderr: result.stderr, exitCode: result.status };
}

/** Starts run-hook.mjs as a harness does. */
export function runHook(harness, input, { env, event = 'pre-tool', hookId = 'bash:skip-git-hooks', root = PLUGIN_ROOT, cwd, timeout } = {}) {
  return outcome(spawnSync(process.execPath, [`${root}/hooks/run-hook.mjs`, harness, event, hookId], {
    input: typeof input === 'string' ? input : JSON.stringify(input),
    encoding: 'utf8',
    cwd: cwd ?? SCRATCH,
    timeout,
    env: childEnv(env),
  }));
}

function copyWithLogic(runFunction, profiles = ['standard']) {
  const root = mkdtempSync(join(tmpdir(), 'nikki-stack-'));
  cpSync(`${PLUGIN_ROOT}/hooks`, `${root}/hooks`, { recursive: true });
  writeFileSync(`${root}/hooks/logic/test-logic.mjs`, `export const profiles = ${JSON.stringify(profiles)};\nexport const run = ${runFunction};\n`);
  return root;
}

/** Runs the text of a `run` function as hook logic, in a copy of the plugin that has it as `test:logic`. */
export function runLogic(runFunction, harness, input, { profiles, ...options } = {}) {
  const root = copyWithLogic(runFunction, profiles);
  try {
    return runHook(harness, input, { ...options, root, hookId: 'test:logic' });
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
}

/** Does the same as `runLogic`, but the test can run several at a time, close an output, or keep stdin open. */
export async function startLogic(runFunction, harness, input, { closedOutputs = [], keepStdinOpen = false, timeout }) {
  const root = copyWithLogic(runFunction);
  try {
    const child = spawn(process.execPath, [`${root}/hooks/run-hook.mjs`, harness, 'pre-tool', 'test:logic'], {
      cwd: SCRATCH,
      env: childEnv(),
      timeout,
    });
    const result = { stdout: '', stderr: '' };
    for (const name of ['stdout', 'stderr']) {
      if (closedOutputs.includes(name)) child[name].destroy();
      else child[name].setEncoding('utf8').on('data', (chunk) => { result[name] += chunk; });
    }
    child.stdin.write(JSON.stringify(input));
    if (!keepStdinOpen) child.stdin.end();
    const [exitCode] = await once(child, 'close');
    return { ...result, exitCode };
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
}

/** A temporary directory that the test removes at its end. */
export function temporaryDirectory(t) {
  const directory = mkdtempSync(join(tmpdir(), 'nikki-stack-'));
  t.after(() => rmSync(directory, { recursive: true, force: true }));
  return directory;
}

export const claudeCall = (toolName, toolInput) => ({ session_id: 's1', cwd: '/work', tool_name: toolName, tool_input: toolInput });
export const claudeDeny = (reason) => `${JSON.stringify({ hookSpecificOutput: { hookEventName: 'PreToolUse', permissionDecision: 'deny', permissionDecisionReason: reason } })}\n`;
export const claudeConfirm = (reason) => claudeDeny(reason).replace('"deny"', '"ask"');
export const claudeContext = (eventName, text) => `${JSON.stringify({ hookSpecificOutput: { hookEventName: eventName, additionalContext: text } })}\n`;

/** Gives a function that starts one real hook. Its state is in `directory`, so a new directory is a new session. */
export const hookRunner = (hookId, directory, event = 'pre-tool') => (input, harness = 'claude') => runHook(harness, input, {
  hookId,
  event,
  env: directory && { TMPDIR: directory, TEMP: directory, TMP: directory },
});

export const PASS = { stdout: '', stderr: '', exitCode: 0 };
