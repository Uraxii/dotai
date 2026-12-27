import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test } from 'node:test';

const LINTER = join(import.meta.dirname, 'lint-skill-files.mjs');
const HEAD = '---\nname: demo\ndescription: "Use for a demo."\n---\n';

function lint(t, files, path = '.') {
  const root = mkdtempSync(join(tmpdir(), 'lint-skill-files-'));
  t.after(() => rmSync(root, { recursive: true }));
  for (const [name, text] of Object.entries(files)) {
    mkdirSync(dirname(join(root, name)), { recursive: true });
    writeFileSync(join(root, name), text);
  }
  const run = spawnSync('node', [LINTER, path], { cwd: root, encoding: 'utf8' });
  return { status: run.status, lines: run.stdout.trim().split('\n') };
}

test('good files of each type pass', (t) => {
  const body = 'Run `scripts/run.mjs`. Read [more](references/more.md#part).\n'
    + 'Not checked: `src/a.js`, `../<name>/SKILL.md`, [web](https://example.com).\n'
    + '```\n[example](none.md)\n```\n';
  const result = lint(t, {
    'skills/demo/SKILL.md': HEAD + body,
    'skills/demo/scripts/run.mjs': '',
    'skills/demo/references/more.md': 'Uses `scripts/run.mjs`.\n',
    'agents/demo.md': '---\nname: demo\ndescription: >-\n  Folded text.\n---\n',
    'agents/codex/demo.toml':
      'name = "demo"\ndescription = "Demo."\ndeveloper_instructions = \'\'\'\n# Demo\n\'\'\'\n',
  });
  assert.deepEqual(result, { status: 0, lines: ['4 files checked, 0 problems'] });
});

test('keys: a skill needs a description and the name of its directory', (t) => {
  const result = lint(t, { 'skills/demo/SKILL.md': '---\nname: other\ndescription:\n---\n' });
  assert.deepEqual(result, {
    status: 1,
    lines: [
      'skills/demo/SKILL.md:1: keys: description is missing or empty',
      'skills/demo/SKILL.md:1: keys: name is "other", but the directory is "demo"',
      '1 files checked, 2 problems',
    ],
  });
});

test('keys: an agent file needs its keys, in Markdown and in TOML', (t) => {
  const result = lint(t, {
    'agents/demo.md': '# No frontmatter\n',
    'agents/codex/demo.toml': 'name = "demo"\ndescription = "Demo."\n',
  });
  assert.equal(result.status, 1);
  assert.deepEqual(result.lines.sort(), [
    '2 files checked, 3 problems',
    'agents/codex/demo.toml:1: keys: developer_instructions is missing or empty',
    'agents/demo.md:1: keys: description is missing or empty',
    'agents/demo.md:1: keys: name is missing or empty',
  ]);
});

test('files: a named file that does not exist fails', (t) => {
  const result = lint(t, {
    'demo/SKILL.md': `${HEAD}Run \`scripts/none.mjs\`.\n`,
  }, 'demo/SKILL.md');
  assert.deepEqual(result, {
    status: 1,
    lines: [
      'demo/SKILL.md:5: files: scripts/none.mjs does not exist',
      '1 files checked, 1 problems',
    ],
  });
});

test('links: a link to a missing file fails, also in a plain workflow file', (t) => {
  const result = lint(t, {
    'workflows/workflow-demo.md': '# Demo\n\nRead [this](none.md#part).\n',
  });
  assert.deepEqual(result, {
    status: 1,
    lines: [
      'workflows/workflow-demo.md:3: links: none.md does not exist',
      '1 files checked, 1 problems',
    ],
  });
});

test('a run that checks nothing is not a pass', (t) => {
  assert.equal(lint(t, { 'notes.txt': '' }).status, 2);
  assert.equal(lint(t, {}, 'none').status, 2);
});
