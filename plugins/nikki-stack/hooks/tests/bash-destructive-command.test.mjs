import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { claudeCall, claudeConfirm, hookRunner, PASS, PLUGIN_ROOT } from './hook-process.mjs';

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

test('passes the commands that save and restore a run, as the skill gives them', () => {
  const skill = readFileSync(`${PLUGIN_ROOT}/skills/principle-pick-a-workflow/SKILL.md`, 'utf8');
  const commands = [...skill.matchAll(/^```bash\n(.*?)^```$/gms)]
    .map(([, command]) => command.replaceAll('<name>', 'r1').replace('<handoff file>', '.ai/.handoffs/handoff_1.md'));
  assert.deepEqual(commands.map((command) => /git (push|archive)/.exec(command)?.[1]), ['push', 'archive']);
  for (const command of commands) assert.deepEqual(runCommand(command), PASS);
});
