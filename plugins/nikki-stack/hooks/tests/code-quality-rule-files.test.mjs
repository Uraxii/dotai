import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';
import { languageOf, loadRules, parseRule } from '../code-quality/rule-files.mjs';
import { LINTERS_BY_LANGUAGE } from '../code-quality/runners.mjs';
import { PLUGIN_ROOT } from './hook-process.mjs';

const GUIDELINES = `${PLUGIN_ROOT}/skills/principle-code-quality/guidelines`;
const LANGUAGES = JSON.parse(readFileSync(`${PLUGIN_ROOT}/hooks/code-quality/languages.json`, 'utf8'));
const REQUIRED_KEYS = ['id', 'languages', 'scope', 'severity', 'enabled', 'detectors'];
const OPTIONAL_KEYS = ['paths', 'exclude'];

test('each rule file has valid metadata and a text, and its name is its ID', () => {
  const problems = readdirSync(GUIDELINES).flatMap((name) => {
    const { metadata, body } = parseRule(readFileSync(`${GUIDELINES}/${name}`, 'utf8'));
    const keys = Object.keys(metadata);
    return [
      ...(`${metadata.id?.replaceAll('.', '-')}.md` === name ? [] : ['the ID is not the file name']),
      ...REQUIRED_KEYS.filter((key) => !keys.includes(key)).map((key) => `no ${key}`),
      ...keys.filter((key) => ![...REQUIRED_KEYS, ...OPTIONAL_KEYS].includes(key)).map((key) => `unknown key ${key}`),
      ...(['block', 'warn'].includes(metadata.severity) ? [] : ['bad severity']),
      ...(['true', 'false'].includes(metadata.enabled) ? [] : ['bad enabled']),
      ...(body ? [] : ['no text']),
    ].map((problem) => `${name}: ${problem}`);
  });
  assert.deepEqual(problems, []);
});

test('each rule names known languages, and the hook can run a detector of each block rule', () => {
  const problems = loadRules().flatMap(({ id, languages, severity, detectors }) => languages.filter((language) => (
    !Object.hasOwn(LANGUAGES, language)
    || (severity === 'block' && !detectors.some((detector) => LINTERS_BY_LANGUAGE[language]?.includes(detector.split(':')[0])))
  )).map((language) => `${id}: ${language}`));
  assert.deepEqual(problems, []);
});

test('finds the language of a file from its longest extension', () => {
  assert.deepEqual(['/work/x.cs.pp', 'foo.rs.in', 'X.PY', 'notes.md'].map(languageOf), ['csharp', 'rust', 'python', null]);
});
