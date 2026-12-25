// Turns one event into guidance for the agent, or a deny of the pending edit.
import { readState, writeState } from '../session-state.mjs';
import { CONTEXT_HEADER, DENY_HEADER, GuidanceMessage } from './guidance-message.mjs';
import { pendingFiles, projectOf, writtenFiles } from './project-files.mjs';
import { appliesToPath, hasKeyword, isAmbient, labelOf, languageOf, loadRules } from './rule-files.mjs';
import { runTools } from './runners.mjs';

const REPEAT_LINE = 'Change each line above to follow this guideline, and do not repeat this problem in later edits.';
const RESEND_AFTER_PROMPTS = 20;
const MAX_PLACES_SHOWN = 10;
const DROPPED_NOTICE_RESERVE = 100;
const PRE_WRITE_BUDGET_MS = 2500;
const POST_WRITE_BUDGET_MS = 5000;
// With the budget, this ends inside the time limit of run-hook.mjs.
const SETTINGS_GRACE_MS = 4000;
const EXCLUDED_PATH = /(^|\/)(\.git|node_modules|\.venv|venv|site-packages|__pycache__)\/|^(dist|build|vendor)\/|\.min\.js$/;
const PATH_IN_PROMPT = /\.?[\p{L}\p{N}_]+(?:[./\\-]+[\p{L}\p{N}_]+)*/gu;

const newState = () => ({
  prompts: 0,
  languages: [],
  // Rule ID to the prompt count when the agent got the rule.
  sent: {},
  shownProblems: [],
  // Rule IDs that did not fit in a message.
  pending: [],
  // Path, tool, and rule ID to the count of hits before the last checked edit.
  baseline: {},
  knownPrograms: [],
});

function countBy(items, keyOf) {
  const counts = {};
  for (const item of items) counts[keyOf(item)] = (counts[keyOf(item)] ?? 0) + 1;
  return counts;
}

// A Ruff code in a rule is a prefix, as in Ruff. Other codes match exactly.
const matchesCode = (tool, found, code) => (tool === 'ruff' ? found.startsWith(code) : found === code);

/** The rule with the longest code that matches the finding. */
function ruleOf(tool, { code: found }, rules) {
  return rules.flatMap((rule) => rule.detectors.map((detector) => ({ rule, ...detector })))
    .filter((detector) => detector.tool === tool && matchesCode(tool, found, detector.code))
    .sort((a, b) => b.code.length - a.code.length)[0]?.rule;
}

const detectorOf = ({ tool, code }) => `${tool}:${code}`;

/**
 * The hits of each detector that the edit finds more often than before.
 * An edit that keeps the count, such as a changed comment on an old line, adds none.
 */
function newHits(after, before) {
  const oldCounts = countBy(before, detectorOf);
  const oldLines = countBy(before, (hit) => `${detectorOf(hit)} ${hit.text}`);
  return Object.entries(countBy(after, detectorOf))
    .filter(([detector, count]) => count > (oldCounts[detector] ?? 0))
    .flatMap(([detector]) => {
      const hits = after.filter((hit) => detectorOf(hit) === detector);
      const fresh = hits.filter((hit) => {
        const key = `${detector} ${hit.text}`;
        oldLines[key] = (oldLines[key] ?? 0) - 1;
        return oldLines[key] < 0;
      });
      return fresh.length ? fresh : hits;
    });
}

class Engine {
  #event;
  #project;
  #rules;
  #state;
  #deadline;
  #notices;
  #hits = [];
  // Rules to give in full, as ID to label.
  #queued = new Map();

  constructor(event, state) {
    const { rules, notices } = loadRules();
    this.#event = event;
    this.#project = projectOf(event);
    this.#rules = rules.filter(({ enabled }) => enabled);
    this.#state = state;
    this.#deadline = Date.now() + (event.type === 'pre-tool' ? PRE_WRITE_BUDGET_MS : POST_WRITE_BUDGET_MS);
    this.#notices = notices;
  }

  #queue(rules) {
    for (const rule of rules) this.#queued.set(rule.id, labelOf(rule));
  }

  #rulesFor(language) {
    return this.#rules.filter(({ languages }) => languages.includes(language));
  }

  /** The first file of a language gives the agent the ambient rules of that language. */
  #noteLanguage(language, rules) {
    if (this.#state.languages.includes(language)) return;
    this.#state.languages.push(language);
    this.#queue(rules.filter(isAmbient));
  }

  /** Gives `{ path, relativePath, language, rules }`, or null when no rule covers the file. */
  #codeFile(path, content = null) {
    const language = languageOf(path, content ?? '');
    const relativePath = path.slice(this.#project.root.length).replaceAll('\\', '/').replace(/^\//, '');
    if (!language || EXCLUDED_PATH.test(relativePath)) return null;
    const rules = this.#rulesFor(language).filter((rule) => appliesToPath(rule, relativePath));
    return { path, relativePath, language, rules };
  }

  #isSuppressed(ruleId) {
    if (!Object.hasOwn(this.#state.sent, ruleId)) return false;
    return this.#event.agentId !== null || this.#state.prompts - this.#state.sent[ruleId] < RESEND_AFTER_PROMPTS;
  }

  /** Gives the hits, and the result of each tool. */
  #scan({ path, rules, language, relativePath }, content) {
    const results = runTools({ path, root: this.#project.root, content }, language, rules.flatMap(({ detectors }) => detectors), {
      deadline: this.#deadline,
      knownPrograms: this.#state.knownPrograms,
    });
    const lines = content.split('\n');
    const hits = results.flatMap(({ tool, findings }) => (findings ?? []).map((finding) => ({
      ...finding,
      tool: tool.name,
      rule: ruleOf(tool.name, finding, rules),
      relativePath,
      text: (lines[finding.line - 1] ?? '').trim(),
      severity: 'warn',
    })));
    return { hits, results };
  }

  /** Each problem is shown one time, because the agent cannot correct it. */
  #reportProblems({ relativePath }, results) {
    const toolsByProblem = Map.groupBy(results.filter(({ problem }) => problem), ({ problem }) => problem);
    for (const [problem, failures] of toolsByProblem) {
      if (this.#state.shownProblems.includes(problem)) continue;
      this.#state.shownProblems.push(problem);
      this.#notices.push(`Notice: ${problem}, so ${failures.map(({ tool }) => tool.name).join(' and ')} did not check ${relativePath}.`);
    }
  }

  prompt() {
    const text = this.#event.prompt ?? '';
    if (this.#event.agentId === null) this.#state.prompts += 1;
    for (const [path] of text.matchAll(PATH_IN_PROMPT)) {
      const language = languageOf(path);
      if (language) this.#noteLanguage(language, this.#rulesFor(language));
    }
    this.#queue(this.#rules.filter((rule) => (
      rule.languages.some((language) => this.#state.languages.includes(language)) && hasKeyword(rule, text)
    )));
  }

  /** A compaction can drop the rules that the agent got. */
  compacted() {
    this.#state.sent = {};
    for (const language of this.#state.languages) this.#queue(this.#rulesFor(language).filter(isAmbient));
  }

  read(path) {
    const projectPath = this.#project.pathOf(path);
    const file = projectPath && this.#codeFile(projectPath);
    if (file) this.#noteLanguage(file.language, file.rules);
  }

  #projectChanges(changes) {
    return changes.map((change) => ({ ...change, path: this.#project.pathOf(change.path) })).filter(({ path }) => path);
  }

  beforeWrite(changes) {
    const files = pendingFiles(this.#projectChanges(changes));
    for (const file of files) this.#beforeWriteOf(file, files);
  }

  #beforeWriteOf({ path, before, beforeProblem, after, problem }, files) {
    const file = this.#codeFile(path, after ?? before);
    if (!file) return;
    if (problem) this.#notices.push(`Notice: did not check ${file.relativePath}: ${problem}, so the hook checks it after the write.`);
    if (after === null) return;
    this.#noteLanguage(file.language, file.rules);
    this.#queue(file.rules.filter((rule) => hasKeyword(rule, after)));

    const { hits, results } = this.#scan(file, after);
    this.#reportProblems(file, results);
    const old = before !== null && hits.length ? this.#scan(file, before) : { hits: [], results: [] };
    const uncheckedTools = old.results.filter(({ findings }) => !findings).map(({ tool }) => tool.name);
    this.#state.baseline[path] = Object.fromEntries(results
      .filter(({ tool, findings }) => findings && !uncheckedTools.includes(tool.name))
      .map(({ tool }) => [tool.name, countBy(old.hits.filter((hit) => hit.tool === tool.name), ({ rule }) => rule.id)]));

    const fresh = newHits(hits, old.hits);
    let blocking = fresh.filter(({ rule, isWarning }) => rule.severity === 'block' && !isWarning);
    if (blocking.length && beforeProblem) {
      this.#notices.push(`Notice: could not read the current ${file.relativePath}: ${beforeProblem}, so its findings are warnings.`);
      return;
    }
    for (const { tool, programs } of results) {
      if (!blocking.some((hit) => hit.tool === tool.name)) continue;
      const doubt = this.#doubtOf({ tool, programs }, file, files, uncheckedTools);
      if (!doubt) continue;
      this.#notices.push(doubt);
      blocking = blocking.filter((hit) => hit.tool !== tool.name);
    }
    if (blocking.length) {
      this.#hits.push(...fresh.map((hit) => (blocking.includes(hit) ? { ...hit, severity: 'block' } : hit)));
    }
  }

  /** Says why the result of the tool is not sure enough for a deny, or gives null. */
  #doubtOf({ tool, programs }, { path, relativePath }, files, uncheckedTools) {
    if (uncheckedTools.includes(tool.name)) {
      return `Notice: ${tool.name} could not check the current ${relativePath}, so its findings in this edit are warnings.`;
    }
    const { root } = this.#project;
    const changes = files.map((file) => ({ path: file.path, text: file.after }));
    const settings = tool.settingsIn(changes, { path, root, programs, deadline: this.#deadline + SETTINGS_GRACE_MS });
    if (!settings.length) return null;
    const names = settings.map((setting) => setting.slice(root.length + 1)).join(', ');
    return `Notice: this edit also changes ${names}, so ${tool.name} findings in ${relativePath} are warnings until it is written.`;
  }

  afterWrite(changes) {
    for (const { path, after, problem } of writtenFiles(this.#projectChanges(changes))) {
      const file = this.#codeFile(path, after);
      if (!file) continue;
      if (problem) this.#notices.push(`Notice: did not check ${file.relativePath}: ${problem}.`);
      this.#noteLanguage(file.language, file.rules);
      if (after === null) continue;
      const { hits, results } = this.#scan(file, after);
      this.#reportProblems(file, results);
      this.#hits.push(...this.#relevantHits(path, hits));
    }
  }

  /** The hits of a rule that the agent does not have, or that the edit breaks more often than before. */
  #relevantHits(path, hits) {
    const baseline = this.#state.baseline[path] ?? {};
    delete this.#state.baseline[path];
    const keyOf = ({ tool, rule }) => `${tool} ${rule.id}`;
    const counts = countBy(hits, keyOf);
    return hits.filter((hit) => !this.#isSuppressed(hit.rule.id)
      || (baseline[hit.tool] && counts[keyOf(hit)] > (baseline[hit.tool][hit.rule.id] ?? 0)));
  }

  #markSent(ruleId) {
    this.#state.sent[ruleId] = this.#state.prompts;
  }

  #addNotices(message) {
    for (const notice of new Set(this.#notices)) message.add(notice);
  }

  /** Adds one item for each broken rule: its places and its text, or only its places when the text does not fit. */
  #addHits(message) {
    const ordered = this.#hits.toSorted((a, b) => (
      Number(b.severity === 'block') - Number(a.severity === 'block')
      || a.relativePath.localeCompare(b.relativePath)
      || a.line - b.line
    ));
    let droppedCount = 0;
    for (const [ruleId, hits] of Map.groupBy(ordered, ({ rule }) => rule.id)) {
      const places = [...new Set(hits.map(({ relativePath, line }) => `${relativePath}:${line}`))];
      const head = `[${ruleId}] ${hits[0].severity} at ${places.slice(0, MAX_PLACES_SHOWN).join(', ')}`;
      droppedCount += Math.max(places.length - MAX_PLACES_SHOWN, 0);
      const reserve = DROPPED_NOTICE_RESERVE;
      if (message.add(`${head}\n${hits[0].rule.body}\n${REPEAT_LINE}`, { issues: ruleId, reserve })) this.#markSent(ruleId);
      else if (!message.add(head, { reserve })) droppedCount += Math.min(places.length, MAX_PLACES_SHOWN);
    }
    if (droppedCount) message.add(`Notice: ${droppedCount} more findings did not fit in this message.`);
  }

  /** The queued rules that the agent does not have, with the ones that did not fit before. */
  #rulesToSend() {
    const ids = [...new Set([...this.#state.pending, ...this.#queued.keys()])].sort();
    return ids.map((id) => this.#rules.find((rule) => rule.id === id)).filter((rule) => rule && !this.#isSuppressed(rule.id));
  }

  #addRules(message) {
    this.#state.pending = this.#rulesToSend().filter((rule) => {
      const isAdded = message.add(`[${rule.id}] ${labelOf(rule)}\n${rule.body}`, { issues: rule.id });
      if (isAdded) this.#markSent(rule.id);
      return !isAdded;
    }).map(({ id }) => id);
  }

  result() {
    const isDenied = this.#hits.some(({ severity }) => severity === 'block');
    const message = new GuidanceMessage(isDenied ? DENY_HEADER : CONTEXT_HEADER);
    if (isDenied) {
      this.#addHits(message);
      this.#addNotices(message);
      this.#state.pending = this.#rulesToSend().map(({ id }) => id);
      return { deny: message.toString() };
    }
    this.#addNotices(message);
    this.#addHits(message);
    this.#addRules(message);
    return message.isEmpty ? null : { context: message.toString() };
  }
}

function handle(engine, { type, source, tool }) {
  if (type === 'session-start' && source === 'compact') engine.compacted();
  if (type === 'prompt') engine.prompt();
  if (type === 'pre-tool' && tool.kind === 'edit') engine.beforeWrite(tool.fileChanges);
  if (type === 'post-tool' && tool.kind === 'edit') engine.afterWrite(tool.fileChanges);
  if (type === 'post-tool' && tool.kind === 'read') engine.read(tool.path);
}

/** Takes the normal event of run-hook.mjs, and gives `{ deny }`, `{ context }`, or null. */
export function runCodeQualityHook(event) {
  const stateName = `code-quality-${event.agentId ?? 'main'}`;
  const isCleared = event.type === 'session-start' && event.source === 'clear';
  const state = isCleared ? newState() : readState(event.sessionId, stateName, newState());
  const engine = new Engine(event, state);
  handle(engine, event);
  const result = engine.result();
  writeState(event.sessionId, stateName, state);
  return result;
}
