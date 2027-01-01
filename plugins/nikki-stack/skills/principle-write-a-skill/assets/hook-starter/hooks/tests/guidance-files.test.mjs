import assert from 'node:assert/strict';
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { test } from 'node:test';
import { EXTENSIONS_BY_LANGUAGE, guidedFiles, languageOf, loadRules, parseRule } from '../guidance-files.mjs';
import { CHECKERS_FOR_ALL_LANGUAGES, LINTERS_BY_LANGUAGE } from '../checkers.mjs';
import { PLUGIN_NAME } from '../plugin-name.mjs';
import { PLUGIN_ROOT, temporaryDirectory } from './harness-calls.mjs';

const guidance = (id, lines) => `---\nid: ${id}\nseverity: block\nenabled: true\n${lines}\n---\nText of ${id}.\n`;

function directoryWith(t, files) {
  const directory = temporaryDirectory(t);
  for (const [name, content] of Object.entries(files)) writeFileSync(join(directory, name), content);
  return directory;
}

const notices = (t) => {
  const { mock } = t.mock.method(console, 'error', () => {});
  return () => mock.calls.map(({ arguments: [message] }) => message);
};

test('loads the guidance files of a directory with all keys', (t) => {
  const directory = directoryWith(t, {
    'a-pipe.md': guidance('a.pipe', 'detectors: text:pipe\npattern: a\\|b: c\npaths: *.py\nexclude: tests/*'),
  });
  assert.deepEqual(loadRules(directory), [{
    id: 'a.pipe', languages: [], severity: 'block', detectors: ['text:pipe'], paths: ['*.py'], exclude: ['tests/*'],
    pattern: 'a\\|b: c', directory, body: 'Text of a.pipe.',
  }]);
});

test('a broken file is skipped with a notice, and the other files still load', (t) => {
  const printed = notices(t);
  const directory = directoryWith(t, {
    'no-frontmatter.md': 'text\n',
    'bad-line.md': '---\nid bad\n---\ntext\n',
    'no-id.md': '---\nseverity: warn\nenabled: true\n---\ntext\n',
    'bad-severity.md': guidance('bad.severity', 'detectors:').replace('block', 'blokc'),
    'misspelled-enabled.md': guidance('misspelled.enabled', 'detectors:').replace('true', 'ture'),
    'capital-enabled.md': guidance('capital.enabled', 'detectors:').replace('true', 'True'),
    'off.md': guidance('off', 'detectors:').replace('true', 'false'),
    'good.md': guidance('good', 'detectors:'),
  });
  mkdirSync(join(directory, 'folder\x1b.md'));
  assert.deepEqual(loadRules(directory).map(({ id }) => id), ['good']);
  assert.ok(printed().every((message) => message.startsWith(`${PLUGIN_NAME}: `)));
  assert.deepEqual(printed().map((message) => /: the guidance file (\S+) is ignored: ./.exec(message)?.[1]), [
    'bad-line.md', 'bad-severity.md', 'capital-enabled.md', 'folder\\u{1b}.md', 'misspelled-enabled.md', 'no-frontmatter.md', 'no-id.md',
  ]);
});

test('a directory that is missing counts as no files, with a notice', (t) => {
  const printed = notices(t);
  const directory = join(temporaryDirectory(t), 'absent');
  assert.deepEqual(loadRules(directory), []);
  assert.equal(printed().length, 1);
  assert.ok(printed()[0].startsWith(`${PLUGIN_NAME}: no guidance files in `), printed()[0]);
  assert.match(printed()[0], /absent: ENOENT$/);
});

test('each changed or read file gets the rules of its languages and paths', (t) => {
  const root = temporaryDirectory(t);
  mkdirSync(join(root, '.git'));
  const rules = loadRules(directoryWith(t, {
    'all.md': guidance('all', 'detectors:'),
    'two.md': guidance('two', 'languages: python, javascript\ndetectors:'),
  }));
  const idsOf = (tool) => guidedFiles({ cwd: root, tool }, rules)
    .map(({ relativePath, language, rules: fileRules }) => [relativePath, language, fileRules.map(({ id }) => id)]);
  const change = (action, name) => ({ action, path: join(root, name), newText: '' });
  const notes = languageOf(join(root, 'notes.md'));

  assert.deepEqual(idsOf({ kind: 'edit', fileChanges: ['a.py', 'a.py', 'b.js', 'notes.md', 'vendor/c.py'].map((name) => change('edit', name)).concat(change('delete', 'd.py')) }), [
    ['a.py', 'python', ['all', 'two']],
    ['b.js', 'javascript', ['all', 'two']],
    ['notes.md', notes, ['all']],
    ['vendor/c.py', 'python', ['all', 'two']],
  ]);
  const outside = join(temporaryDirectory(t), 'e.py');
  assert.deepEqual(idsOf({ kind: 'read', path: outside }).map(([path]) => path.endsWith('/e.py') && path.startsWith('/')), [true]);
  // A shell command names its files in words, in a glob with an extension, and in a heredoc target.
  assert.deepEqual(
    idsOf({ kind: 'shell', command: "cat >f.py <<EOF\nEOF\ngrep x --include='*.js' . && git log --oneline" }).map(([path, language]) => [path, language]),
    [['f.py', 'python'], ['.js', 'javascript']],
  );
  assert.deepEqual(idsOf({ kind: 'read', path: join(root, 'a.py') }), [['a.py', 'python', ['all', 'two']]]);
});

const REQUIRED_KEYS = ['id', 'severity', 'enabled', 'detectors'];
const OPTIONAL_KEYS = ['languages', 'paths', 'exclude', 'pattern'];
const MAX_BODY_LENGTH = 8000;
/** Each guidance file of the hooks, with the logic file of its folder. */
const guidanceFiles = () => readdirSync(`${PLUGIN_ROOT}/hooks/guidance`)
  .flatMap((hook) => readdirSync(`${PLUGIN_ROOT}/hooks/guidance/${hook}`)
    .filter((name) => name.endsWith('.md'))
    .map((name) => ({ hook, hooks: `${PLUGIN_ROOT}/hooks`, name, directory: `${PLUGIN_ROOT}/hooks/guidance/${hook}` })));

function canCheck({ hook, hooks, directory }, { languages = '', pattern }, detector) {
  const [checker, code] = detector.split(':');
  if (checker === 'command') return readFileSync(`${hooks}/logic/${hook}.mjs`, 'utf8').includes(`'${code}'`);
  if (checker === 'opengrep') return existsSync(`${directory}/opengrep/${code}.yaml`);
  if (checker === 'text') return Boolean(pattern);
  return CHECKERS_FOR_ALL_LANGUAGES.includes(checker)
    || languages.split(',').some((language) => LINTERS_BY_LANGUAGE[language.trim()]?.includes(checker));
}

function problemsOf(file) {
  const { metadata, body } = parseRule(readFileSync(`${file.directory}/${file.name}`, 'utf8'));
  const keys = Object.keys(metadata);
  const detectors = (metadata.detectors ?? '').split(',').map((item) => item.trim()).filter(Boolean);
  const languages = (metadata.languages ?? '').split(',').map((item) => item.trim()).filter(Boolean);
  if (metadata.pattern) new RegExp(metadata.pattern);
  // The hook looks for the quotes too, so the pattern finds nothing.
  const isQuoted = /^(["']).*\1$/.test(metadata.pattern ?? '');
  return [
    ...(`${metadata.id?.replaceAll('.', '-')}.md` === file.name ? [] : ['the ID is not the file name']),
    ...REQUIRED_KEYS.filter((key) => !keys.includes(key)).map((key) => `no ${key}`),
    ...keys.filter((key) => ![...REQUIRED_KEYS, ...OPTIONAL_KEYS].includes(key)).map((key) => `unknown key ${key}`),
    ...(['block', 'warn'].includes(metadata.severity) ? [] : ['bad severity']),
    ...(['true', 'false'].includes(metadata.enabled) ? [] : ['bad enabled']),
    ...(body && body.length < MAX_BODY_LENGTH ? [] : ['no text, or too much']),
    ...(body.includes('CHANGE') ? ['a note for the author is in the text'] : []),
    ...languages.filter((language) => !Object.hasOwn(EXTENSIONS_BY_LANGUAGE, language)).map((language) => `unknown language ${language}`),
    ...(detectors.some((detector) => detector.startsWith('text:')) === Boolean(metadata.pattern) ? [] : ['`pattern` and `text:` go together']),
    ...(isQuoted ? ['the pattern is in quotes'] : []),
    ...(metadata.severity !== 'block' || (detectors.length && detectors.every((detector) => canCheck(file, metadata, detector)))
      ? [] : ['no checker can run']),
  ].map((problem) => `${file.name}: ${problem}`);
}

test('each guidance file has the same keys, and a block file can be checked', () => {
  const files = guidanceFiles();
  assert.ok(files.length > 0, 'no guidance file');
  assert.deepEqual(files.flatMap(problemsOf), []);
});

test('a quoted pattern and an unknown checker are reported', (t) => {
  const directory = directoryWith(t, {
    'quoted.md': guidance('quoted', 'detectors: text:x\npattern: "breakpoint"'),
    'mixed.md': guidance('mixed', 'detectors: text:x, rufff:E722\npattern: x'),
    'empty.md': guidance('empty', 'detectors:'),
  });
  const problems = ['quoted.md', 'mixed.md', 'empty.md'].flatMap((name) => problemsOf({ name, directory }));
  assert.deepEqual(problems, ['quoted.md: the pattern is in quotes', 'mixed.md: no checker can run', 'empty.md: no checker can run']);
});

test('each guidance ID is unique in the plugin', () => {
  const ids = guidanceFiles().map(({ directory, name }) => parseRule(readFileSync(`${directory}/${name}`, 'utf8')).metadata.id);
  assert.deepEqual(ids.filter((id, index) => ids.indexOf(id) !== index), []);
});
