import assert from 'node:assert/strict';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { claudeCall, claudeContext, claudeDeny, hookRunner, PASS, temporaryDirectory } from './hook-process.mjs';

function projectWithRules(t, rules) {
  const project = temporaryDirectory(t);
  mkdirSync(join(project, '.claude'));
  for (const [name, text] of Object.entries(rules)) writeFileSync(join(project, '.claude', `hookify.${name}.local.md`), text);
  return project;
}

const RULES = {
  publish: '---\nname: block-publish\nenabled: true\nevent: bash\naction: block\npattern: npm\\s+publish\n---\n\nAsk the user before you publish.\n',
  debug: '---\nname: warn-debug\nenabled: true\nevent: file\npattern: console\\.log\\(\n---\n\nRemove debug output.\n',
  deploy: '---\nname: warn-deploy\nenabled: true\nevent: prompt\npattern: deploy\n---\n\nRead the deploy guide.\n',
  off: '---\nname: off\nenabled: false\nevent: all\naction: block\npattern: .\n---\n\nNot active.\n',
};

test('a block rule denies, a warn rule adds context, and other calls pass', (t) => {
  const cwd = projectWithRules(t, RULES);
  const run = (input, event) => hookRunner('any:user-rules', cwd, event)({ ...input, cwd });

  assert.equal(run(claudeCall('Bash', { command: 'npm publish' })).stdout, claudeDeny('[block-publish] Ask the user before you publish.'));
  assert.equal(run(claudeCall('Write', { file_path: 'a.js', content: 'console.log(1)' })).stdout, claudeContext('PreToolUse', '[warn-debug] Remove debug output.'));
  assert.equal(run({ prompt: 'Deploy it' }, 'prompt').stdout, claudeContext('UserPromptSubmit', '[warn-deploy] Read the deploy guide.'));
  assert.deepEqual(run(claudeCall('Bash', { command: 'npm test' })), PASS);
});

test('a project with no rule files passes', (t) => {
  const cwd = temporaryDirectory(t);
  assert.deepEqual(hookRunner('any:user-rules', cwd)({ ...claudeCall('Bash', { command: 'ls' }), cwd }), PASS);
});

test('a rule file that is not valid gives a notice, and the other rules still run', (t) => {
  const cwd = projectWithRules(t, { a: 'no header', publish: RULES.publish });
  const { stdout, stderr } = hookRunner('any:user-rules', cwd)({ ...claudeCall('Bash', { command: 'npm publish' }), cwd });
  assert.equal(stdout, claudeDeny('[block-publish] Ask the user before you publish.'));
  assert.equal(stderr, 'nikki-stack: the rule file hookify.a.local.md is ignored: it needs a pattern and a message\n');
});
