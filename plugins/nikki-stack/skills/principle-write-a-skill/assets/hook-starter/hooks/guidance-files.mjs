// Reads guidance files and the language table, and selects the rules for each file of a tool call.
import { existsSync, readdirSync, readFileSync, realpathSync } from 'node:fs';
import { basename, dirname, extname, isAbsolute, join, relative, resolve } from 'node:path';
import { PLUGIN_NAME } from './plugin-name.mjs';

// The languages that `languages:` can name. Add a line for a different file type, or select it with `paths:`.
export const EXTENSIONS_BY_LANGUAGE = {
  python: ['.py', '.pyi', '.pyw'],
  javascript: ['.js', '.cjs', '.mjs', '.jsx'],
  typescript: ['.ts', '.cts', '.mts', '.tsx'],
};
const SHEBANG_LANGUAGES = { python: 'python', node: 'javascript' };

const EXCLUDED_PATH = /(^|\/)(\.git|node_modules|\.venv|venv|site-packages|__pycache__)\/|^(dist|build|vendor)\/|\.min\.js$/;

/** A path comes from an agent, so a message must not print its control characters. */
export const escapeControlCharacters = (text) => text
  .replace(/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]/gu, (character) => `\\u{${character.codePointAt(0).toString(16)}}`);

const commaList = (value = '') => value.split(',').map((item) => item.trim()).filter(Boolean);

/** Splits the frontmatter, which has one `key: value` on each line, from the body. */
export function parseRule(text) {
  const [, frontmatter, body] = /^---\r?\n(.*?)\r?\n---\r?\n(.*)$/s.exec(text) ?? [];
  if (frontmatter === undefined) throw new Error('it has no frontmatter');
  const metadata = Object.fromEntries(frontmatter.split(/\r?\n/).map((line) => {
    const [, key, value] = /^([^:]*):(.*)$/.exec(line) ?? [];
    if (key === undefined) throw new Error('a frontmatter line has no key');
    return [key, value.trim()];
  }));
  return { metadata, body: body.trim() };
}

const notice = (message) => console.error(escapeControlCharacters(`${PLUGIN_NAME}: ${message}`));

function readRule(directory, name) {
  try {
    const { metadata, body } = parseRule(readFileSync(join(directory, name), 'utf8'));
    if (!metadata.id || !['warn', 'block'].includes(metadata.severity)) throw new Error('it needs an id and a severity');
    if (!['true', 'false'].includes(metadata.enabled)) throw new Error('enabled is not true or false');
    return [{ metadata, body }];
  } catch (error) {
    notice(`the guidance file ${name} is ignored: ${error.code ?? error.message}`);
    return [];
  }
}

function ruleFileNames(directory) {
  try {
    return readdirSync(directory).filter((name) => name.endsWith('.md')).sort();
  } catch (error) {
    notice(`no guidance files in ${directory}: ${error.code}`);
    return [];
  }
}

/** Gives each enabled rule as `{ id, languages, severity, detectors, paths, exclude, pattern, directory, body }`. */
export function loadRules(directory) {
  return ruleFileNames(directory)
    .flatMap((name) => readRule(directory, name))
    .filter(({ metadata }) => metadata.enabled === 'true')
    .map(({ metadata, body }) => ({
      id: metadata.id,
      languages: commaList(metadata.languages),
      severity: metadata.severity,
      detectors: commaList(metadata.detectors),
      paths: commaList(metadata.paths),
      exclude: commaList(metadata.exclude),
      pattern: metadata.pattern,
      directory,
      body,
    }));
}

function readText(path) {
  try {
    return readFileSync(path, 'utf8');
  } catch {
    return '';
  }
}

function shebangLanguage(content) {
  const [first = '', ...others] = /^#!(.*)/.exec(content)?.[1].trim().split(/\s+/) ?? [];
  const program = first.endsWith('/env') ? others.find((word) => !word.startsWith('-')) ?? '' : first;
  return SHEBANG_LANGUAGES[basename(program).replace(/[\d.]+$/, '')] ?? null;
}

/** The language with the longest extension that the file name ends with. A name with no extension can have a `#!` line. */
export function languageOf(path) {
  const name = basename(path).toLowerCase();
  const [longest] = Object.entries(EXTENSIONS_BY_LANGUAGE)
    .flatMap(([language, extensions]) => extensions.map((extension) => ({ language, extension })))
    .filter(({ extension }) => name.endsWith(extension))
    .sort((a, b) => b.extension.length - a.extension.length);
  return longest?.language ?? (extname(name) ? null : shebangLanguage(readText(path)));
}

const escapeRegExp = (text) => text.replace(/[\\^$.*+?()[\]{}|]/g, '\\$&');

/** Matches as Python fnmatch does for `*`, which also matches `/`. The glob can start at any directory. */
function globMatches(relativePath, glob) {
  return new RegExp(`^(.*/)?${glob.split('*').map(escapeRegExp).join('.*')}$`, 's').test(relativePath);
}

export function appliesToPath({ paths, exclude }, relativePath) {
  const matches = (glob) => globMatches(relativePath, glob);
  return (!paths.length || paths.some(matches)) && !exclude.some(matches);
}

const realDirectory = (directory) => (existsSync(directory) ? realpathSync(directory) : directory);

function projectRootOf(cwd) {
  if (process.env.CLAUDE_PROJECT_DIR) return process.env.CLAUDE_PROJECT_DIR;
  for (let directory = cwd; ; directory = dirname(directory)) {
    if (existsSync(join(directory, '.git'))) return directory;
    if (directory === dirname(directory)) return cwd;
  }
}

// Ends a word in a shell command. `*` ends one too, so the glob `*.py` gives the name `.py`.
const WORD_END = /[\s'"`;|&()<>=,:{}[\]$*?]+/;

/** The words of a shell command that have an extension. It is a text search, not a shell parser. */
const fileNamesIn = (command) => command.split(WORD_END)
  .map((word) => word.replace(/\.+$/, ''))
  .filter((word) => /\.\w+$/.test(word));

function pathsOf({ kind, path, command, fileChanges = [] }, cwd) {
  if (kind === 'read') return [path];
  if (kind === 'shell') return [...new Set(fileNamesIn(command).map((name) => resolve(cwd, name)))];
  return [...new Set(fileChanges.filter(({ action }) => action !== 'delete').map((change) => change.path))];
}

function guidedFile(givenPath, root, rules) {
  const path = join(realDirectory(dirname(givenPath)), basename(givenPath));
  const fromRoot = relative(root, path).replaceAll('\\', '/');
  const inRoot = !isAbsolute(fromRoot) && !fromRoot.startsWith('../');
  // A file outside the project has its full path.
  const relativePath = inRoot ? fromRoot : path.replaceAll('\\', '/');
  // Rules are for each file. A checker starts programs, so it gets only a file of the project.
  const checked = inRoot && !EXCLUDED_PATH.test(relativePath);
  const language = languageOf(path);
  const fileRules = rules.filter((rule) => (
    (!rule.languages.length || rule.languages.includes(language)) && appliesToPath(rule, relativePath)
  ));
  return { givenPath, path, root, relativePath, checked, language, rules: fileRules };
}

/** Gives `{ givenPath, path, root, relativePath, checked, language, rules }` for each file that the call names. */
export function guidedFiles({ cwd, tool }, rules) {
  const root = realDirectory(projectRootOf(cwd));
  return pathsOf(tool, cwd).map((path) => guidedFile(path, root, rules));
}
