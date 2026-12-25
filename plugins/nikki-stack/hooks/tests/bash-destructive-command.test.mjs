import assert from 'node:assert/strict';
import { test } from 'node:test';
import { claudeCall, claudeConfirm, hookRunner, PASS } from './hook-process.mjs';

const runCommand = (command) => hookRunner('bash:destructive-command')(claudeCall('Bash', { command }));

const FILES = 'permanently delete files and directories';
const UNCOMMITTED = 'discard changes that are not committed';
const REMOTE = 'overwrite the remote branch and remove commits of other people from it';
const confirmed = {
  'rm -rf build': `"rm -rf build" can ${FILES}.`,
  'cd app && sudo rm -r -f dist': `"rm -r -f dist" can ${FILES}.`,
  'git push --force origin feature': `"git push --force origin feature" can ${REMOTE}.`,
  'git push origin +main': `"git push origin +main" can ${REMOTE}.`,
  'git push --force-with-lease origin main': `"git push --force-with-lease origin main" can ${REMOTE}.`,
  'git -C app reset --hard HEAD~3': `"git -C app reset --hard HEAD~3" can ${UNCOMMITTED} and remove commits from the branch.`,
  'git checkout -- src': `"git checkout -- src" can ${UNCOMMITTED}.`,
  'git branch -D old': '"git branch -D old" can delete a branch and lose the commits that are only on it.',
  'bash -lc "git clean -fd"': '"git clean -fd" can permanently delete files that Git does not track.',
  'docker exec db psql -c "DROP TABLE users"': '"DROP TABLE" can permanently delete data from the database.',
  'Remove-Item -Recurse -Force build': `"Remove-Item -Recurse -Force build" can ${FILES}.`,
  'rm -rf build && git stash drop': `"rm -rf build" can ${FILES}. "git stash drop" can permanently delete stashed changes.`,
};
for (const [command, reason] of Object.entries(confirmed)) {
  test(`asks the user to confirm: ${command}`, () => {
    assert.deepEqual(runCommand(command), { ...PASS, stdout: claudeConfirm(reason) });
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
