import assert from 'node:assert/strict';
import { test } from 'node:test';
import { claudeCall, claudeDeny, hookRunner, PASS } from './hook-process.mjs';

const runCommand = (command) => hookRunner('bash:skip-git-hooks')(claudeCall('Bash', { command }));

const denied = [
  ['git add . && git commit --no-verify -m "x"', 'commit'],
  ['git commit -anm "x"', 'commit'],
  ['git push --no-verify', 'push'],
  ['git -c core.hooksPath=/dev/null commit -m "x"', 'commit'],
];
for (const [command, subcommand] of denied) {
  test(`denies: ${command}`, () => {
    assert.deepEqual(runCommand(command), {
      ...PASS,
      stdout: claudeDeny(`Blocked: "git ${subcommand}" must run the Git hooks. Remove the option that skips them, and correct the problem that a hook reports.`),
    });
  });
}

for (const command of ['git commit -m "remove --no-verify"', 'git push -u origin feature', 'git log -n 5']) {
  test(`passes: ${command}`, () => assert.deepEqual(runCommand(command), PASS));
}
