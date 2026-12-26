// Reads the rule files in skills/principle-code-quality/guidelines and the language table.
import { readdirSync, readFileSync } from 'node:fs';
import { basename, extname } from 'node:path';

const RULE_DIRECTORY = new URL('../../skills/principle-code-quality/guidelines/', import.meta.url);
const EXTENSIONS_BY_LANGUAGE = JSON.parse(readFileSync(new URL('./languages.json', import.meta.url), 'utf8'));
const REQUIRED_KEYS = ['id', 'languages', 'scope', 'severity', 'enabled', 'detectors'];
const LIST_KEYS = ['keywords', 'paths', 'exclude'];
const ALLOWED_VALUES = {
  scope: ['global', 'contextual'],
  severity: ['block', 'warn'],
  enabled: ['true', 'false'],
};
const SHEBANG_LANGUAGES = { python: 'python', node: 'javascript' };

const commaList = (value = '') => value.split(',').map((item) => item.trim()).filter(Boolean);

function frontmatter(text) {
  const lines = text.split(/\r?\n/);
  const end = lines.indexOf('---', 1);
  if (lines[0] !== '---' || end === -1) throw new Error('no frontmatter');
  const keys = {};
  for (const line of lines.slice(1, end)) {
    const [, key, value] = /^([^:]*):?(.*)$/.exec(line);
    if (Object.hasOwn(keys, key)) throw new Error(`duplicate key ${key}`);
    if (![...REQUIRED_KEYS, ...LIST_KEYS].includes(key)) throw new Error(`unknown key ${key}`);
    keys[key] = value.trim();
  }
  return { keys, body: lines.slice(end + 1).join('\n').trim() };
}

function parseDetector(item) {
  const [, tool, code] = /^([^:]+):(.+)$/.exec(item) ?? [];
  if (!tool) throw new Error('bad value for detectors');
  return { tool, code };
}

/** Gives `{ id, languages, scope, severity, enabled, detectors, keywords, paths, exclude, body }`. */
export function parseRule(text) {
  const { keys, body } = frontmatter(text);
  for (const key of REQUIRED_KEYS) {
    if (!Object.hasOwn(keys, key)) throw new Error(`missing key ${key}`);
  }
  for (const [key, allowed] of Object.entries(ALLOWED_VALUES)) {
    if (!allowed.includes(keys[key])) throw new Error(`bad value for ${key}`);
  }
  if (!keys.id || !keys.languages || !body) throw new Error('empty id, languages, or body');
  return {
    id: keys.id,
    languages: commaList(keys.languages),
    scope: keys.scope,
    severity: keys.severity,
    enabled: keys.enabled === 'true',
    detectors: commaList(keys.detectors).map(parseDetector),
    keywords: commaList(keys.keywords),
    paths: commaList(keys.paths),
    exclude: commaList(keys.exclude),
    body,
  };
}

/** Gives the valid rules, and one notice for each file that is not valid. */
export function loadRules() {
  const rules = [];
  const notices = [];
  for (const name of readdirSync(RULE_DIRECTORY).filter((file) => file.endsWith('.md')).sort()) {
    try {
      rules.push(parseRule(readFileSync(new URL(name, RULE_DIRECTORY), 'utf8')));
    } catch (error) {
      notices.push(`Notice: skipped invalid guideline file ${name}: ${error.message}`);
    }
  }
  return { rules, notices };
}

/** An ambient rule has no other trigger, so the agent gets it with the first file of its language. */
export const isAmbient = ({ scope, detectors, keywords }) => scope === 'global' || !(detectors.length || keywords.length);

export const labelOf = ({ scope, severity }) => (scope === 'global' ? severity : 'warn');

function shebangLanguage(content) {
  const [first = '', ...others] = /^#!(.*)/.exec(content)?.[1].trim().split(/\s+/) ?? [];
  const program = first.endsWith('/env') ? others.find((word) => !word.startsWith('-')) ?? '' : first;
  return SHEBANG_LANGUAGES[basename(program).replace(/[\d.]+$/, '')] ?? null;
}

/** The language with the longest extension that the file name ends with. A name with no extension can have a `#!` line. */
export function languageOf(path, content = '') {
  const name = basename(path).toLowerCase();
  const [longest] = Object.entries(EXTENSIONS_BY_LANGUAGE)
    .flatMap(([language, extensions]) => extensions.map((extension) => ({ language, extension })))
    .filter(({ extension }) => name.endsWith(extension))
    .sort((a, b) => b.extension.length - a.extension.length);
  return longest?.language ?? (extname(name) ? null : shebangLanguage(content));
}

const escapeRegExp = (text) => text.replace(/[\\^$.*+?()[\]{}|]/g, '\\$&');

/** Tells if a keyword of the rule is a full word in the text. */
export function hasKeyword(rule, text) {
  return rule.keywords.some((keyword) => (
    new RegExp(`(?<![a-z0-9_])${escapeRegExp(keyword)}(?![a-z0-9_])`).test(text.toLowerCase())
  ));
}

/** Matches as Python fnmatch does for `*`, which also matches `/`. The glob can start at any directory. */
function globMatches(relativePath, glob) {
  return new RegExp(`^(.*/)?${glob.split('*').map(escapeRegExp).join('.*')}$`, 's').test(relativePath);
}

export function appliesToPath({ paths, exclude }, relativePath) {
  const matches = (glob) => globMatches(relativePath, glob);
  return (!paths.length || paths.some(matches)) && !exclude.some(matches);
}
