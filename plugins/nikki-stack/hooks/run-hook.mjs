// Usage: node run-hook.mjs HARNESS EVENT HOOK_ID, with the hook input of the harness on stdin.
import { existsSync, readdirSync } from 'node:fs';
import { text } from 'node:stream/consumers';
import { format } from 'node:util';
import { Worker } from 'node:worker_threads';
import { adapters } from './harness-adapters.mjs';
import { isHookOn } from './hook-switches.mjs';

// The wiring gives each hook 10 seconds. After that, the harness discards the output.
const TIME_LIMIT_MS = 8000;
// For a check with a failure result. Less than the limit above, so that the result can still be written.
const CHECK_TIME_LIMIT_MS = 4000;
const DECISION_EVENTS = { deny: ['pre-tool', 'post-tool'], confirm: ['pre-tool'] };

const [harness, eventType, hookId] = process.argv.slice(2);

const writeStdout = process.stdout.write.bind(process.stdout);
// The harness reads all of stdout as the result, so text from the hook logic goes to stderr.
process.stdout.write = process.stderr.write.bind(process.stderr);

const notice = (message) => process.stderr.write(`nikki-stack: hook ${hookId} ${message}\n`);
const reportFailure = (error) => notice(format('failed: %s', error?.message ?? error));

function checkResult(result) {
  const field = ['deny', 'confirm'].find((name) => Object.hasOwn(result, name)) ?? 'context';
  if (typeof result[field] !== 'string' || !result[field].trim()) {
    throw new Error('its result has no text in "deny", "confirm", or "context"');
  }
  if (field !== 'context' && !DECISION_EVENTS[field].includes(eventType)) {
    throw new Error(`a ${eventType} hook cannot ${field}`);
  }
}

/** Runs the check in a thread, which can be stopped while it runs synchronous code. */
function runInThread(url, event) {
  return new Promise((resolve, reject) => {
    const thread = new Worker(new URL('./check-thread.mjs', import.meta.url), {
      workerData: { url: url.href, event },
      stdout: true,
    });
    thread.stdout.pipe(process.stderr);
    const timer = setTimeout(() => {
      reject(new Error('the check took too long'));
      thread.terminate();
    }, CHECK_TIME_LIMIT_MS);
    thread.once('message', resolve).once('error', reject).once('exit', () => {
      clearTimeout(timer);
      reject(new Error('the check stopped with no result'));
    });
  });
}

/**
 * A logic file can export `onFailure(event)`: the result for a check that fails or takes too long,
 * or null if a failure can pass. It must take linear time, because nothing can stop it.
 */
async function resultOf(hook, url, event) {
  const fallback = hook.onFailure?.(event);
  if (!fallback) {
    const result = await hook.run(event);
    if (result !== null && result !== undefined) checkResult(result);
    return result;
  }
  try {
    const result = await runInThread(url, event);
    if (result !== null && result !== undefined) checkResult(result);
    return result;
  } catch (error) {
    reportFailure(error);
    return fallback;
  }
}

/** The logic file of a hook is in the folder of its group. */
function logicUrl() {
  const file = `${hookId.replace(':', '-')}.mjs`;
  const hooksUrl = new URL('./', import.meta.url);
  const group = readdirSync(hooksUrl).find((name) => existsSync(new URL(`${name}/${file}`, hooksUrl)));
  return new URL(`${group ?? '.'}/${file}`, hooksUrl);
}

async function runHook() {
  const input = await text(process.stdin);
  const url = logicUrl();
  const hook = await import(url);
  if (!isHookOn(hookId, hook.profiles, process.env)) return null;

  const adapter = adapters[harness];
  const event = adapter.readEvent(eventType, JSON.parse(input));
  if (event.tool?.fileChanges?.some(({ newText }) => newText === null)) {
    notice('cannot read the new text of an edit');
  }
  const result = await resultOf(hook, url, event);
  if (result === null || result === undefined) return null;
  return `${JSON.stringify(adapter.formatResult(eventType, result))}\n`;
}

let finished = false;
process.stderr.on('error', () => {});
process.on('uncaughtException', reportFailure);
process.on('exit', () => {
  if (!finished) notice('failed: the hook logic did not finish');
  // Copilot denies the tool call for each exit code that is not 0.
  process.exitCode = 0;
});
setTimeout(() => {
  finished = false;
  process.exit();
}, TIME_LIMIT_MS).unref();

runHook().then((output) => {
  finished = true;
  // The hook logic can leave a timer or a socket open, which keeps Node running until the harness stops it.
  if (output) writeStdout(output, () => process.exit());
}, (error) => {
  finished = true;
  reportFailure(error);
  process.exit();
});
