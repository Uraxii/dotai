import assert from 'node:assert/strict';
import { cpSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { PLUGIN_ROOT, runHook, startRun, temporaryDirectory } from './hook-process.mjs';

/** Runs the hook in a copy of the plugin, so that the reply contract of the user has no effect on the test. */
function sessionText(t, project, { contract } = {}) {
  const root = temporaryDirectory(t);
  cpSync(`${PLUGIN_ROOT}/hooks`, `${root}/hooks`, { recursive: true });
  if (contract) writeFileSync(`${root}/reply-contract.md`, contract);
  const { stdout } = runHook('claude', { session_id: 's1', cwd: project }, { event: 'session-start', hookId: 'session:run-context', env: {}, root });
  const { hookEventName, additionalContext } = JSON.parse(stdout).hookSpecificOutput;
  assert.equal(hookEventName, 'SessionStart');
  return additionalContext;
}

test('gives only the session id when there is no run and no reply contract', (t) => {
  assert.equal(sessionText(t, temporaryDirectory(t)), 'The nikki-stack session id is s1.');
});

test('gives the active run and the reply contract', (t) => {
  const project = temporaryDirectory(t);
  const runDirectory = startRun(project, 'r1');
  const [id, run, contract] = sessionText(t, project, { contract: 'Give the result first.\n' }).split('\n\n');
  assert.equal(id, 'The nikki-stack session id is s1.');
  assert.ok(run.startsWith(`A nikki-stack run is not complete: ${runDirectory}. If the request continues it, read run.json and tasks.md there`), run);
  assert.equal(contract, 'Give the result first.');
});
