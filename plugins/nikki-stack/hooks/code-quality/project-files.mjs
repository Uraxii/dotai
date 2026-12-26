// The files that an event changes: where they are in the project, and their texts before and after the change.
import { existsSync, readFileSync, realpathSync } from 'node:fs';
import { dirname, isAbsolute, join, relative } from 'node:path';
import { applyHunks } from '../patch-file-changes.mjs';

export function isInside(path, directory) {
  const inner = relative(directory, path);
  return inner !== '' && !isAbsolute(inner) && !/^\.\.([/\\]|$)/.test(inner);
}

function nearestRepository(cwd) {
  for (let directory = cwd; ; directory = dirname(directory)) {
    if (existsSync(join(directory, '.git'))) return directory;
    if (directory === dirname(directory)) return cwd;
  }
}

/** The project of the event. `pathOf` gives a path below the real root, or null for a path outside the project. */
export function projectOf({ cwd }) {
  const namedRoot = process.env.CLAUDE_PROJECT_DIR || nearestRepository(cwd);
  const root = existsSync(namedRoot) ? realpathSync(namedRoot) : namedRoot;
  const pathOf = (path) => {
    if (isInside(path, namedRoot)) return join(root, relative(namedRoot, path));
    return isInside(path, root) ? path : null;
  };
  return { root, pathOf };
}

/** Gives the text, or why it is not known. A missing file has no text and no problem. */
export function readDisk(path) {
  if (!existsSync(path)) return { text: null, problem: '' };
  try {
    return { text: new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(readFileSync(path)), problem: '' };
  } catch (error) {
    return { text: null, problem: error instanceof TypeError ? 'it is not UTF-8 text' : `it could not be read (${error.code})` };
  }
}

/** Gives the text after one replacement, or null when the edit tool would refuse it. */
function applyReplacement(text, { oldText, newText, replaceAll }) {
  if (oldText === null || newText === null) return null;
  if (text === null) return oldText === '' ? newText : null;
  const usesCrlf = !text.includes(oldText) && text.includes('\r\n');
  const [oldPart, newPart] = [oldText, newText].map((part) => (usesCrlf ? part.replaceAll('\n', '\r\n') : part));
  const pieces = oldPart ? text.split(oldPart) : [];
  if (pieces.length < 2 || (pieces.length > 2 && !replaceAll)) return null;
  return pieces.join(newPart);
}

function textAfter(change, text) {
  if (change.action === 'write') return change.newText;
  if (change.hunks) return text === null ? null : applyHunks(text, change.hunks);
  return applyReplacement(text, change);
}

/**
 * Gives one `{ path, before, beforeProblem, after, problem }` for each file that the pending changes name.
 * `after` is null for a deleted file, and with a `problem` for a text that is not known.
 */
export function pendingFiles(changes) {
  const files = new Map();
  for (const change of changes) {
    if (!files.has(change.path)) {
      const { text, problem } = readDisk(change.path);
      files.set(change.path, { path: change.path, before: text, beforeProblem: problem, after: text, problem: '' });
    }
    const file = files.get(change.path);
    if (file.problem) continue;
    if (change.action === 'delete') {
      file.after = null;
      continue;
    }
    file.after = textAfter(change, file.after);
    if (file.after === null) file.problem = file.beforeProblem || 'could not build the text this edit leaves';
  }
  return [...files.values()];
}

/** Gives one `{ path, after, problem }` for each file, from the disk. */
export function writtenFiles(changes) {
  return [...new Set(changes.filter(({ action }) => action !== 'delete').map(({ path }) => path))].map((path) => {
    const { text, problem } = readDisk(path);
    return { path, after: text, problem };
  });
}
