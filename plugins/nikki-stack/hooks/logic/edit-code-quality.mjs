// Gives the guidelines of each language that a tool call touched, and reports the rules that a written file breaks.
// Before a shell call, it records the start time, so that after the call it knows the files that the call wrote.
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, realpathSync } from 'node:fs';
import { basename, dirname, isAbsolute, join, relative } from 'node:path';
import { appliesToPath, languageOf, loadRules } from '../code-quality/rule-files.mjs';
import { findBrokenRules } from '../code-quality/runners.mjs';
import { touchedFiles } from '../code-quality/touched-files.mjs';
import { changedLines, writtenFiles } from '../code-quality/written-files.mjs';
import { readState, takeState, withStateLock, writeState } from '../session-state.mjs';

export const profiles = ['standard', 'strict'];

const HEADER = 'Code-quality guidelines (nikki-stack). Project standards, configs and lints override these defaults.';
const MAX_LENGTH = 9000;
// The part of a message for hits with the text of their rule, and for the shorter list of the others.
const MAX_HIT_TEXT_LENGTH = 4000;
const MAX_HIT_LIST_LENGTH = 3000;
const MAX_PLACES_SHOWN = 10;
// The time for Git, the linters, and the detectors together.
const CHECK_BUDGET_MS = 5000;
// The rule IDs that the agent got, the languages with rules that did not fit, and the notes that it got.
const NOTHING_SENT = { sent: [], waiting: [], noted: [] };
// A hit can be on a line of someone else, so the text is careful for each tool.
const ADVICE = "These uncommitted lines break this guideline. Correct the ones that you wrote, and report the others. Follow the project's own standard if it says otherwise.";

const realDirectory = (directory) => (existsSync(directory) ? realpathSync(directory) : directory);

function projectRootOf(cwd) {
  if (process.env.CLAUDE_PROJECT_DIR) return process.env.CLAUDE_PROJECT_DIR;
  for (let directory = cwd; ; directory = dirname(directory)) {
    if (existsSync(join(directory, '.git'))) return directory;
    if (directory === dirname(directory)) return cwd;
  }
}

/** A file outside the root has its full path as `relativePath`. */
function writtenFile(givenPath, root, rules) {
  const path = join(realDirectory(dirname(givenPath)), basename(givenPath));
  const fromRoot = relative(root, path).replaceAll('\\', '/');
  const inRoot = !isAbsolute(fromRoot) && !fromRoot.startsWith('../');
  const relativePath = inRoot ? fromRoot : path.replaceAll('\\', '/');
  const language = languageOf(path);
  const fileRules = rules.filter((rule) => rule.languages.includes(language) && appliesToPath(rule, relativePath));
  return { givenPath, path, root, inRoot, relativePath, language, rules: fileRules };
}

const withLfEnds = (text) => text.replaceAll('\r\n', '\n');
const trimmedLines = (text) => text.split('\n').map((line) => line.trim());

/** The lines of the new text that the old text does not have as often. */
function addedLines(newText, oldText) {
  const unused = new Map();
  for (const line of trimmedLines(oldText)) unused.set(line, (unused.get(line) ?? 0) + 1);
  return trimmedLines(newText).filter((line) => {
    const count = unused.get(line) ?? 0;
    unused.set(line, count - 1);
    return count <= 0;
  });
}

/** Where `part` starts in `text`, also where two places overlap. */
function* startsOf(text, part) {
  for (let at = text.indexOf(part); at !== -1; at = text.indexOf(part, at + 1)) yield at;
}

/**
 * The numbers of the lines that one edit changed. At each place of its new text, the whole lines are
 * compared with the same lines with the old text. Gives null when the content does not show a place.
 */
function linesOfEdit(content, { newText, oldText }) {
  const [inserted, removed] = [newText, oldText ?? ''].map(withLfEnds);
  const starts = inserted ? [...startsOf(content, inserted)] : [];
  if (!starts.length) return null;
  const numbers = [];
  let number = 1;
  let counted = 0;
  for (const at of starts) {
    const lineStart = at ? content.lastIndexOf('\n', at - 1) + 1 : 0;
    const nextBreak = content.indexOf('\n', at + inserted.length);
    const before = content.slice(lineStart, at);
    const after = content.slice(at + inserted.length, nextBreak === -1 ? content.length : nextBreak);
    const added = new Set(addedLines(before + inserted + after, before + removed + after));
    number += content.slice(counted, lineStart).split('\n').length - 1;
    counted = lineStart;
    trimmedLines(before + inserted + after).forEach((line, index) => {
      if (added.has(line)) numbers.push(number + index);
    });
  }
  return numbers;
}

/** Of the hits in a file, those on lines that Git does not have. With no usable repository, all of them. */
function uncommittedHits(file, { hits, missed }, deadline) {
  if (!hits.length) return { hits, missed };
  const changed = changedLines(file.path, file.root, deadline);
  const kept = hits.filter(({ line }) => !changed || changed.has(Number(line)));
  // With no time left for Git, no line is known, so the checks did not finish.
  const unfinished = !kept.length && Date.now() >= deadline
    ? hits.map(({ tool }) => ({ tool, file, tooLarge: false }))
    : [];
  return { hits: kept, missed: [...missed, ...unfinished] };
}

/** Gives the hits on the lines that the agent wrote. An edit does not own the other lines of the file. */
function hitsOfChanges(file, fileChanges, deadline) {
  const found = findBrokenRules(file, deadline);
  const changes = fileChanges.filter(({ path }) => path === file.givenPath);
  if (!found.hits.length || changes.some(({ action, newText }) => action === 'write' || newText === null)) {
    return uncommittedHits(file, found, deadline);
  }
  const content = withLfEnds(readFileSync(file.path, 'utf8'));
  const linesByEdit = changes.map((change) => linesOfEdit(content, change));
  // An edit with no place in the file can have changed any line, and advice is better than a miss.
  if (linesByEdit.includes(null)) return uncommittedHits(file, found, deadline);
  const edited = new Set(linesByEdit.flat());
  const written = found.hits.filter(({ line }) => edited.has(Number(line)));
  return uncommittedHits(file, { ...found, hits: written }, deadline);
}

const placed = (file, { hits, missed }) => ({
  hits: hits.map(({ rule, line }) => ({ rule, place: `${file.relativePath}:${line}` })),
  missed,
});

function checksOfEdit({ tool: { fileChanges } }, root, rules, deadline) {
  const paths = new Set(fileChanges.filter(({ action }) => action !== 'delete').map((change) => change.path));
  return [...paths].map((path) => ({ ...writtenFile(path, root, rules), byFileTool: true }))
    .map((file) => placed(file, hitsOfChanges(file, fileChanges, deadline)));
}

/** Checks the uncommitted lines of the files that a shell command wrote. */
function checksOfShell(paths, root, rules, deadline) {
  // Two paths can be the same file, through a symlink.
  const files = new Map(paths.map((path) => writtenFile(path, root, rules)).map((file) => [file.path, file]));
  return [...files.values()].map((file) => (
    placed(file, uncommittedHits(file, findBrokenRules(file, deadline), deadline))
  ));
}

/** Names the broken rules that have no room for their text, as far as the list has room. */
function hitList(broken) {
  const entries = broken.map(([{ id }, places]) => `${id} (${places.length}, first ${places[0]})`);
  let shown = entries.length;
  while (shown && entries.slice(0, shown).join('; ').length > MAX_HIT_LIST_LENGTH) shown -= 1;
  const others = shown < entries.length ? `; and ${entries.length - shown} more` : '';
  return `More guidelines that uncommitted lines break, as ID (places): ${entries.slice(0, shown).join('; ')}${others}`;
}

/** Gives one text for each broken rule, and one list for the rules that do not fit so. */
function brokenRuleTexts(hits) {
  const broken = [...Map.groupBy(hits, ({ rule }) => rule)]
    .map(([rule, ruleHits]) => [rule, [...new Set(ruleHits.map(({ place }) => place))]]);
  const texts = [];
  const listed = [];
  let length = 0;
  for (const [rule, places] of broken) {
    const shown = places.slice(0, MAX_PLACES_SHOWN).join(', ');
    const text = `[${rule.id}] ${rule.body}\n${ADVICE} Places: ${places.length}. ${shown}`;
    if (length + text.length > MAX_HIT_TEXT_LENGTH) {
      listed.push([rule, places]);
    } else {
      texts.push(text);
      length += text.length;
    }
  }
  return listed.length ? [...texts, hitList(listed)] : texts;
}

function reasonNotChecked({ tool, file, tooLarge, configIsCode }) {
  if (configIsCode) return [`${tool}:shell`, 'its config is code of the project, which does not run after a shell command'];
  if (tooLarge) return [`${tool}:size`, `a file over 1 MB is not read (${file.relativePath})`];
  return [tool, 'its program is missing or failed, or had no time left'];
}

/** One note for each tool and reason that left a file unchecked. */
function notesOf(missed) {
  return new Map(missed.map((check) => {
    const [key, reason] = reasonNotChecked(check);
    const text = `Not checked: ${check.tool} did not check a ${check.file.language} file, because ${reason}. No hit from it does not mean that the code is clean.`;
    return [key, text];
  }));
}

/** The touched file is not always known, so the text of a rule says which files it is for. */
function ruleText({ id, body, paths, exclude }) {
  const only = paths.length ? `\nOnly for: ${paths.join(', ')}` : '';
  const not = exclude.length ? `\nNot for: ${exclude.join(', ')}` : '';
  return `[${id}] ${body}${only}${not}`;
}

/** Adds to the hit texts the new notes, and the unsent rules of the languages as far as they fit. */
function messageWithRules({ hitTexts, notes }, languages, rules, { sent: sentIds, noted = [] }) {
  const due = new Set(languages.flatMap((language) => (
    rules.filter((rule) => rule.languages.includes(language) && !sentIds.includes(rule.id))
  )));
  const newNotes = [...notes].filter(([key]) => !noted.includes(key));
  const texts = [HEADER, ...hitTexts, ...newNotes.map(([, text]) => text)];
  let { length } = texts.join('\n\n');
  const sent = [...sentIds];
  for (const rule of due) {
    const text = ruleText(rule);
    if (length + text.length + 2 > MAX_LENGTH) continue;
    length += text.length + 2;
    texts.push(text);
    sent.push(rule.id);
  }
  const waiting = languages.filter((language) => (
    [...due].some((rule) => rule.languages.includes(language) && !sent.includes(rule.id))
  ));
  const state = { sent, waiting, noted: [...noted, ...newNotes.map(([key]) => key)] };
  return { context: texts.length > 1 ? texts.join('\n\n') : null, state };
}

/** Gives the message for one agent, and records what it sent. With no session ID there is no state. */
function messageOnce(found, touched, rules, sessionId, stateName) {
  const compose = (state) => (
    messageWithRules(found, [...new Set([...state.waiting, ...touched])], rules, state)
  );
  if (!sessionId) return compose(NOTHING_SENT).context;
  // Parallel calls of one agent must not send a rule two times, or drop the languages that wait.
  return withStateLock(sessionId, stateName, (locked) => {
    const state = readState(sessionId, stateName, NOTHING_SENT);
    // With no lock, a repeat is better than a loss: send all, and leave the state to the holder.
    if (!locked) return compose({ ...NOTHING_SENT, waiting: state.waiting }).context;
    const next = compose(state);
    writeState(sessionId, stateName, next.state);
    return next.context;
  });
}

/** The name of the record of one call. The tool input is the same before and after the call. */
function startRecordName({ agentId, tool, toolInput }) {
  const call = createHash('sha256').update(JSON.stringify([tool.name, toolInput])).digest('hex');
  return `shell-start-${agentId ?? 'main'}-${call}`;
}

function recordStart(event) {
  if (!event.sessionId || event.tool.kind !== 'shell') return;
  try {
    writeState(event.sessionId, startRecordName(event), Date.now());
  } catch {
    // The hook before a tool must not disturb the call. With no record, no file is checked.
  }
}

export function run(event) {
  const { type, source, sessionId, agentId, cwd, tool, result } = event;
  if (type === 'pre-tool') {
    recordStart(event);
    return null;
  }
  const stateName = `guidelines-${agentId ?? 'main'}`;
  if (type === 'session-start') {
    // A compaction or a clear can drop the guidelines that the agent got.
    if (sessionId && ['compact', 'clear'].includes(source)) {
      withStateLock(sessionId, stateName, () => writeState(sessionId, stateName, NOTHING_SENT));
    }
    return null;
  }
  // With no session ID there is no state, so each touch sends.
  const state = sessionId ? readState(sessionId, stateName, NOTHING_SENT) : NOTHING_SENT;
  const deadline = Date.now() + CHECK_BUDGET_MS;
  // A failed Devin call has the kind `other`, so the record, not the kind, says that it was a shell call.
  const startedAt = sessionId && ['shell', 'other'].includes(tool.kind)
    ? takeState(sessionId, startRecordName(event), null)
    : null;
  const { languages: touched, paths, directories } = touchedFiles(event);
  const root = realDirectory(projectRootOf(cwd));
  const written = startedAt === null ? [] : writtenFiles({ paths, directories, root, since: startedAt, deadline });
  for (const language of written.map(languageOf)) {
    if (language) touched.add(language);
  }
  // Most calls touch no code. They do not pay for reading the rule files.
  if (!touched.size && !state.waiting.length) return null;

  const rules = loadRules();
  const edited = tool.kind === 'edit' && result !== 'failed';
  const checks = [
    ...(edited ? checksOfEdit(event, root, rules, deadline) : []),
    ...checksOfShell(written, root, rules, deadline),
  ];
  const found = {
    hitTexts: brokenRuleTexts(checks.flatMap(({ hits }) => hits)),
    notes: notesOf(checks.flatMap(({ missed }) => missed)),
  };
  const context = messageOnce(found, [...touched], rules, sessionId, stateName);
  return context && { context };
}
