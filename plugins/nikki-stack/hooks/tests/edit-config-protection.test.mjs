import assert from 'node:assert/strict';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { claudeCall, claudeDeny, hookRunner, PASS, temporaryDirectory } from './hook-process.mjs';

test('denies an edit of a lint configuration that exists, and passes a new one and other files', (t) => {
  const project = temporaryDirectory(t);
  for (const name of ['eslint.config.mjs', 'package.json']) writeFileSync(join(project, name), '');
  const editFile = (name) => hookRunner('edit:config-protection')(claudeCall('Edit', { file_path: join(project, name), new_string: 'x' }));

  assert.deepEqual(editFile('eslint.config.mjs'), {
    ...PASS,
    stdout: claudeDeny('Blocked: eslint.config.mjs is a lint or format configuration. Correct the source code, and do not make the check weaker. If the configuration must change, ask the user to change it.'),
  });
  assert.deepEqual(editFile('.prettierrc'), PASS);
  assert.deepEqual(editFile('package.json'), PASS);
});
