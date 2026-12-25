import assert from 'node:assert/strict';
import { test } from 'node:test';
import { claudeCall, claudeDeny, hookRunner, PASS } from './hook-process.mjs';

const runCommand = (command) => hookRunner('bash:destructive-command')(claudeCall('Bash', { command }));

const denied = {
  'rm -rf build': 'rm -rf build',
  'cd app && sudo rm -r -f dist': 'rm -r -f dist',
  'git push --force origin feature': 'git push --force origin feature',
  'git push origin +main': 'git push origin +main',
  'git push --force-with-lease origin main': 'git push --force-with-lease origin main',
  'git -C app reset --hard HEAD~3': 'git -C app reset --hard HEAD~3',
  'git checkout -- src': 'git checkout -- src',
  'git branch -D old': 'git branch -D old',
  'bash -lc "git clean -fd"': 'git clean -fd',
  'docker exec db psql -c "DROP TABLE users"': 'DROP TABLE',
  'Remove-Item -Recurse -Force build': 'Remove-Item -Recurse -Force build',
};
for (const [command, shown] of Object.entries(denied)) {
  test(`denies: ${command}`, () => {
    assert.deepEqual(runCommand(command), {
      ...PASS,
      stdout: claudeDeny(`Blocked: "${shown}" can delete work permanently or rewrite history. Use a command that keeps the data. If this command is necessary, ask the user to run it.`),
    });
  });
}

const allowed = [
  'npm test # do not run git reset --hard',
  'rm notes.txt',
  'git push --force-with-lease origin feature',
  'git restore --staged a.txt',
  'git commit -m "explain why rm -rf was removed"',
  "cat > notes.txt <<'EOF'\ngit reset --hard\nEOF",
  'grep -rn "drop table" migrations/',
];
for (const command of allowed) {
  test(`passes: ${command}`, () => assert.deepEqual(runCommand(command), PASS));
}

const stateCommands = [
  'git add --force --all -- .ai/runs/r1 .ai/.handoffs/handoff_1.md',
  'git update-ref refs/heads/nikki-stack-state/r1 abc1234',
  'git push --quiet origin refs/heads/nikki-stack-state/r1',
  'git commit --quiet -m "state: save r1" -- .ai/runs/r1 .ai/.handoffs/handoff_1.md',
  'git fetch origin nikki-stack-state/r1',
  'git archive FETCH_HEAD .ai | tar -x',
  'git ls-files -z .ai/runs .ai/.handoffs | xargs -0 git rm --cached',
];
for (const command of stateCommands) {
  test(`passes the state command: ${command}`, () => assert.deepEqual(runCommand(command), PASS));
}
