import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { join } from 'node:path';
import { test } from 'node:test';
import { PLUGIN_ROOT } from './hook-process.mjs';

const SCRIPT = join(PLUGIN_ROOT, 'skills', 'principle-pick-a-workflow', 'scripts', 'new-run-id.mjs');

test('prints the date, the time, the workflow, and the short name', () => {
  const { stdout } = spawnSync(process.execPath, [SCRIPT, 'fix-defect', 'login-timeout'], { encoding: 'utf8' });
  assert.match(stdout, /^\d{4}-\d\d-\d\d-\d{4}-fix-defect-login-timeout\n$/);
});
