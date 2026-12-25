import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';
import { languageOf, loadRules, parseRule } from '../code-quality/rule-files.mjs';
import { TOOLS } from '../code-quality/runners.mjs';
import { PLUGIN_ROOT } from './hook-process.mjs';

const MAX_BODY_LINES = 4;
const LANGUAGES = JSON.parse(readFileSync(`${PLUGIN_ROOT}/hooks/code-quality/languages.json`, 'utf8'));
const RULE_FILES = readdirSync(`${PLUGIN_ROOT}/skills/principle-code-quality/guidelines`).sort();
const { rules, notices } = loadRules();

const RULE = `---
id: py.import.no-star
languages: python, typescript
scope: contextual
severity: block
enabled: true
detectors: ruff:F403, eslint:@scope/a:b
exclude: tests/*
---
Import names explicitly.
`;

const repeated = (items) => items.filter((item, index) => items.indexOf(item) !== index);

test('each rule file parses, and its name is its ID', () => {
  assert.deepEqual(notices, []);
  assert.deepEqual(rules.map(({ id }) => `${id.replaceAll('.', '-')}.md`), RULE_FILES);
  assert.equal(rules.length, 94);
});

test('no ID, detector, or file extension occurs two times', () => {
  assert.deepEqual(repeated(rules.map(({ id }) => id)), []);
  assert.deepEqual(repeated(rules.flatMap(({ detectors }) => detectors.map(({ tool, code }) => `${tool}:${code}`))), []);
  assert.deepEqual(repeated(Object.values(LANGUAGES).flat()), []);
});

test('each rule names known tools and languages, and has a trigger', () => {
  const tools = TOOLS.map(({ name }) => name);
  const problems = rules.flatMap((rule) => [
    ...rule.detectors.filter(({ tool }) => !tools.includes(tool)).map(({ tool }) => `unknown tool ${tool}`),
    ...rule.languages.filter((language) => !Object.hasOwn(LANGUAGES, language)).map((language) => `unknown language ${language}`),
    ...(rule.scope === 'contextual' && !rule.detectors.length && !rule.keywords.length ? ['no trigger'] : []),
    ...(rule.scope === 'contextual' && rule.severity === 'block' && !rule.detectors.length ? ['a block rule with no detector'] : []),
    ...(rule.keywords.some((keyword) => keyword !== keyword.toLowerCase()) ? ['a keyword that is not lowercase'] : []),
    ...(rule.body.split('\n').length > MAX_BODY_LINES ? ['a long body'] : []),
  ].map((problem) => `${rule.id}: ${problem}`));
  assert.deepEqual(problems, []);
});

test('reads the fields of a rule file', () => {
  assert.deepEqual(parseRule(RULE), {
    id: 'py.import.no-star',
    languages: ['python', 'typescript'],
    scope: 'contextual',
    severity: 'block',
    enabled: true,
    detectors: [{ tool: 'ruff', code: 'F403' }, { tool: 'eslint', code: '@scope/a:b' }],
    keywords: [],
    paths: [],
    exclude: ['tests/*'],
    body: 'Import names explicitly.',
  });
});

for (const [before, after, message] of [
  ['severity: block\n', '', 'missing key severity'],
  ['enabled:', 'events:', 'unknown key events'],
  ['exclude:', 'scope:', 'duplicate key scope'],
  ['severity: block', 'severity: error', 'bad value for severity'],
  ['ruff:F403', 'ruff', 'bad value for detectors'],
  ['Import names explicitly.', '', 'empty id, languages, or body'],
  ['---\n', '', 'no frontmatter'],
]) {
  test(`a rule file with "${after.trim()}" for "${before.trim()}" is not valid: ${message}`, () => {
    assert.throws(() => parseRule(RULE.replace(before, after)), { message });
  });
}

test('finds the language of a file from its longest extension, or from its first line', () => {
  assert.deepEqual([
    languageOf('/work/x.cs.pp'),
    languageOf('foo.rs.in'),
    languageOf('X.PY'),
    languageOf('notes.md'),
    languageOf('bin/pages', '#!/usr/bin/env -S python3.12 -I\nx = 1\n'),
    languageOf('bin/serve', '#!/usr/local/bin/node\n'),
    languageOf('bin/serve', 'x = 1\n'),
  ], ['csharp', 'rust', 'python', null, 'python', 'javascript', null]);
});
