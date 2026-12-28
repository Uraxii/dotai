// Gives the guidelines of a language with its first file, and blocks on each `block` rule that a written file breaks.
import { existsSync, readFileSync, realpathSync } from 'node:fs';
import { basename, dirname, isAbsolute, join, relative } from 'node:path';
import { appliesToPath, languageOf, loadRules } from '../code-quality/rule-files.mjs';
import { findBrokenRules } from '../code-quality/runners.mjs';
import { readState, writeState } from '../session-state.mjs';

export const profiles = ['standard', 'strict'];

const HEADER = 'Code-quality guidelines (nikki-stack). Project standards, configs and lints override these defaults.';
const MAX_LENGTH = 9000;
const MAX_PLACES_SHOWN = 10;
const LINT_BUDGET_MS = 5000;
const EXCLUDED_PATH = /(^|\/)(\.git|node_modules|\.venv|venv|site-packages|__pycache__)\/|^(dist|build|vendor)\/|\.min\.js$/;

const realDirectory = (directory) => (existsSync(directory) ? realpathSync(directory) : directory);

function projectRootOf(cwd) {
  if (process.env.CLAUDE_PROJECT_DIR) return process.env.CLAUDE_PROJECT_DIR;
  for (let directory = cwd; ; directory = dirname(directory)) {
    if (existsSync(join(directory, '.git'))) return directory;
    if (directory === dirname(directory)) return cwd;
  }
}

function pathsOf({ kind, path, fileChanges = [] }) {
  if (kind === 'read') return [path];
  return [...new Set(fileChanges.filter(({ action }) => action !== 'delete').map((change) => change.path))];
}

/** Gives `{ givenPath, path, root, relativePath, language, rules }`, or null for a file that gets no guidelines. */
function codeFile(givenPath, root, rules) {
  const path = join(realDirectory(dirname(givenPath)), basename(givenPath));
  const relativePath = relative(root, path).replaceAll('\\', '/');
  if (isAbsolute(relativePath) || relativePath.startsWith('../') || EXCLUDED_PATH.test(relativePath)) return null;
  const language = languageOf(path);
  const fileRules = rules.filter((rule) => rule.languages.includes(language) && appliesToPath(rule, relativePath));
  return { givenPath, path, root, relativePath, language, rules: fileRules };
}

/** Gives the hits on the lines that the agent wrote. An edit does not own the other lines of the file. */
function hitsOfChanges(file, fileChanges, deadline) {
  const hits = findBrokenRules(file, deadline);
  const changes = fileChanges.filter(({ path }) => path === file.givenPath);
  if (!hits.length || changes.some(({ action, newText }) => action === 'write' || newText === null)) return hits;
  const written = new Set(changes.flatMap(({ newText }) => newText.split('\n')).map((line) => line.trim()));
  const lines = readFileSync(file.path, 'utf8').split('\n');
  return hits.filter(({ line }) => written.has(lines[line - 1].trim()));
}

/** Gives one text for each `block` rule that the changes break. */
function brokenRuleTexts(files, fileChanges) {
  const deadline = Date.now() + LINT_BUDGET_MS;
  const hits = files.flatMap((file) => (
    hitsOfChanges(file, fileChanges, deadline).map(({ rule, line }) => ({ rule, place: `${file.relativePath}:${line}` }))
  ));
  return [...Map.groupBy(hits, ({ rule }) => rule)].map(([{ id, body }, ruleHits]) => {
    const places = [...new Set(ruleHits.map(({ place }) => place))];
    const shown = places.slice(0, MAX_PLACES_SHOWN).join(', ');
    return `[${id}] ${body}\nThe written code breaks this guideline. Correct it now, before other work. Places: ${places.length}. ${shown}`;
  });
}

export function run({ type, source, sessionId, agentId, cwd, tool }) {
  const stateName = `sent-guidelines-${agentId ?? 'main'}`;
  if (type === 'session-start') {
    // A compaction or a clear can drop the guidelines that the agent got.
    if (['compact', 'clear'].includes(source)) writeState(sessionId, stateName, []);
    return null;
  }
  const root = realDirectory(projectRootOf(cwd));
  const rules = loadRules();
  const files = pathsOf(tool).map((path) => codeFile(path, root, rules)).filter(Boolean);
  const brokenRules = tool.kind === 'edit' ? brokenRuleTexts(files, tool.fileChanges) : [];
  // The unsent guidelines come with the next read or edit that has no hit.
  if (brokenRules.length) return { deny: [HEADER, ...brokenRules].join('\n\n') };

  const sent = readState(sessionId, stateName, []);
  const unsent = new Set(files.flatMap((file) => file.rules).filter(({ id, severity }) => severity === 'warn' && !sent.includes(id)));
  const texts = [];
  let { length } = HEADER;
  for (const { id, body } of unsent) {
    const text = `[${id}] ${body}`;
    // A rule that does not fit comes with the next read or edit of its language.
    if (length + text.length + 2 > MAX_LENGTH) continue;
    length += text.length + 2;
    texts.push(text);
    sent.push(id);
  }
  if (!texts.length) return null;
  writeState(sessionId, stateName, sent);
  return { context: [HEADER, ...texts].join('\n\n') };
}
