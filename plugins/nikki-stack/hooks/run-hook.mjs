// Usage: node run-hook.mjs HARNESS EVENT HOOK_ID, with the hook input of the harness on stdin.
import { text } from 'node:stream/consumers';
import { format } from 'node:util';
import { adapters } from './harness-adapters.mjs';
import { isHookOn, PROFILES } from './hook-switches.mjs';
import { writeLogLine } from './run-log.mjs';

// The wiring gives each hook 10 seconds. After that, the harness discards the output.
const TIME_LIMIT_MS = 8000;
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

// A question to the user gets no line. The tool did not run only for a block before it.
function logGuidance({ event, result, formatted }) {
  const decision = formatted.permissionDecision ?? formatted.hookSpecificOutput?.permissionDecision;
  // The switch of the tool log also turns off these lines. A profile does not.
  if (decision === 'ask' || !isHookOn('tool:run-journal', PROFILES, process.env)) return;
  const blocked = eventType === 'pre-tool' && Boolean(result.deny ?? result.confirm);
  try {
    writeLogLine(event, { hook: hookId, blocked });
  } catch (error) {
    notice(`cannot write the log: ${error.message}`);
  }
}

async function runHook() {
  const input = await text(process.stdin);
  const hook = await import(new URL(`./logic/${hookId.replace(':', '-')}.mjs`, import.meta.url));
  if (!isHookOn(hookId, hook.profiles, process.env)) return null;

  const adapter = adapters[harness];
  const event = adapter.readEvent(eventType, JSON.parse(input));
  if (event.tool?.fileChanges?.some(({ newText }) => newText === null)) {
    notice('cannot read the new text of an edit');
  }
  const result = await hook.run(event);
  if (result === null || result === undefined) return null;
  checkResult(result);
  return { event, result, formatted: adapter.formatResult(eventType, result) };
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

runHook().then((guidance) => {
  finished = true;
  // The hook logic can leave a timer or a socket open, which keeps Node running until the harness stops it.
  if (!guidance) return;
  // The log line comes after the result, so the log cannot change the result.
  writeStdout(`${JSON.stringify(guidance.formatted)}\n`, (error) => {
    if (!error) logGuidance(guidance);
    process.exit();
  });
}, (error) => {
  finished = true;
  reportFailure(error);
  process.exit();
});
