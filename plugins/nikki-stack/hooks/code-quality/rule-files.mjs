// Reads the rule files in skills/principle-code-quality/guidelines and the language table.
import { readdirSync, readFileSync } from 'node:fs';
import { basename, extname } from 'node:path';

const RULE_DIRECTORY = new URL('../../skills/principle-code-quality/guidelines/', import.meta.url);
const EXTENSIONS_BY_LANGUAGE = JSON.parse(readFileSync(new URL('./languages.json', import.meta.url), 'utf8'));
const SHEBANG_LANGUAGES = { python: 'python', node: 'javascript', sh: 'bash', bash: 'bash', dash: 'bash', ksh: 'bash', zsh: 'zsh', pwsh: 'powershell', powershell: 'powershell', fish: 'fish', xonsh: 'xonsh' };

const commaList = (value = '') => value.split(',').map((item) => item.trim()).filter(Boolean);

/** Splits the frontmatter, which has one `key: value` on each line, from the body. */
export function parseRule(text) {
  const [, frontmatter, body] = /^---\r?\n(.*?)\r?\n---\r?\n(.*)$/s.exec(text);
  const metadata = Object.fromEntries(frontmatter.split(/\r?\n/).map((line) => {
    const [, key, value] = /^([^:]*):(.*)$/.exec(line);
    return [key, value.trim()];
  }));
  return { metadata, body: body.trim() };
}

/** Gives each enabled rule as `{ id, languages, severity, detectors, paths, exclude, body }`. */
export function loadRules() {
  return readdirSync(RULE_DIRECTORY).filter((name) => name.endsWith('.md')).sort()
    .map((name) => parseRule(readFileSync(new URL(name, RULE_DIRECTORY), 'utf8')))
    .filter(({ metadata }) => metadata.enabled === 'true')
    .map(({ metadata, body }) => ({
      id: metadata.id,
      languages: commaList(metadata.languages),
      severity: metadata.severity,
      detectors: commaList(metadata.detectors),
      paths: commaList(metadata.paths),
      exclude: commaList(metadata.exclude),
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
