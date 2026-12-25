import { spawn, spawnSync } from 'node:child_process';
import { once } from 'node:events';
import { cpSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

export const PLUGIN_ROOT = fileURLToPath(new URL('../..', import.meta.url)).replace(/[/\\]$/, '');
export const TEST_PROFILE = { NIKKI_STACK_HOOK_PROFILE: 'test' };

export function outcome(result) {
  return { stdout: result.stdout, stderr: result.stderr, exitCode: result.status };
}

/** Starts run-hook.mjs as a harness does. */
export function runHook(harness, input, { env = TEST_PROFILE, event = 'pre-tool', hookId = 'test:deny-marker', root = PLUGIN_ROOT, cwd, timeout } = {}) {
  return outcome(spawnSync(process.execPath, [`${root}/hooks/run-hook.mjs`, harness, event, hookId], {
    input: typeof input === 'string' ? input : JSON.stringify(input),
    encoding: 'utf8',
    cwd,
    timeout,
    env: { PATH: process.env.PATH, ...env },
  }));
}

function copyWithLogic(runFunction, profiles = ['test']) {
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
      env: { PATH: process.env.PATH, ...TEST_PROFILE },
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

/** Makes a run directory in `project`, with the pointer that makes the run active. */
export function startRun(project, name) {
  const runDirectory = join(project, '.ai', 'runs', name);
  mkdirSync(runDirectory, { recursive: true });
  writeFileSync(join(project, '.ai', 'runs', 'active'), `${name}\n`);
  return runDirectory;
}

export const claudeCall = (toolName, toolInput) => ({ session_id: 's1', cwd: '/work', tool_name: toolName, tool_input: toolInput });
export const claudeDeny = (reason) => `${JSON.stringify({ hookSpecificOutput: { hookEventName: 'PreToolUse', permissionDecision: 'deny', permissionDecisionReason: reason } })}\n`;
export const claudeConfirm = (reason) => claudeDeny(reason).replace('"deny"', '"ask"');
export const claudeContext = (eventName, text) => `${JSON.stringify({ hookSpecificOutput: { hookEventName: eventName, additionalContext: text } })}\n`;

/** Gives a function that starts one real hook. Its state is in `directory`, so a new directory is a new session. */
export const hookRunner = (hookId, directory, event = 'pre-tool') => (input, harness = 'claude') => runHook(harness, input, {
  hookId,
  event,
  env: { TMPDIR: directory, TEMP: directory, TMP: directory },
});

export const PASS = { stdout: '', stderr: '', exitCode: 0 };
