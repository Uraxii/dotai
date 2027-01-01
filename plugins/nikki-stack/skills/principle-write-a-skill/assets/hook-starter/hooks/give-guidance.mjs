import { createHash } from 'node:crypto';
import { escapeControlCharacters } from './guidance-files.mjs';
import { PLUGIN_NAME } from './plugin-name.mjs';
import { readState, writeState } from './session-state.mjs';

const MAX_LENGTH = 9000;
const MAX_PLACES_SHOWN = 10;

const agentState = (name, { agentId }) => `${name}-${agentId ?? 'main'}`;
const guidanceText = ({ id, body }) => `[${id}] ${body}`;
const uniqueById = (rules) => [...new Map(rules.map((rule) => [rule.id, rule])).values()];
const guidanceFor = (rules, { detector }) => rules.filter(({ detectors, body }) => detectors.includes(detector) && body.trim());

const escapeControls = (text) => escapeControlCharacters(String(text));
const effectText = (commandHits) => [...new Set(commandHits.map(({ effect, detector }) => escapeControls(effect || detector)))].join('\n');

function denyWith(effects, rules) {
  return { deny: [effects, ...rules.map(guidanceText)].join('\n\n'), guidanceIds: rules.map(({ id }) => id) };
}

/** Gives each rule one time for each session and agent. */
export function giveOnce(event, name, header, rules) {
  const stateName = agentState(name, event);
  const sent = readState(event.sessionId, stateName, []);
  const texts = [];
  const guidanceIds = [];
  let { length } = header;
  for (const rule of uniqueById(rules).filter(({ id }) => !sent.includes(id))) {
    const text = guidanceText(rule);
    if (length + text.length + 2 > MAX_LENGTH) continue;
    length += text.length + 2;
    texts.push(text);
    guidanceIds.push(rule.id);
  }
  if (!texts.length) return null;
  writeState(event.sessionId, stateName, [...sent, ...guidanceIds]);
  return { context: [header, ...texts].filter(Boolean).join('\n\n'), guidanceIds };
}

export function forgetAfterCompaction(event, name) {
  if (['compact', 'clear'].includes(event.source)) writeState(event.sessionId, agentState(name, event), []);
  return null;
}

/**
 * Gives the correction of `hits`, as advice. Select `block` only if the agent must not continue with such a line.
 * `giveNotes` runs only with a hit, and its `giveOnce` result goes with the correction.
 */
export function correctNow(header, hits, giveNotes = () => null, { block = false } = {}) {
  if (!hits.length) return null;
  const groups = [...Map.groupBy(hits, ({ rule }) => rule.id)];
  const texts = groups.map(([, ruleHits]) => {
    const places = [...new Set(ruleHits.map(({ place }) => place))];
    const shown = places.slice(0, MAX_PLACES_SHOWN).join(', ');
    return `${guidanceText(ruleHits[0].rule)}\nThese lines break this guideline. Correct the ones that you wrote, and report the others. Places: ${places.length}. ${shown}`;
  });
  let notes = null;
  try {
    notes = giveNotes();
  } catch (error) {
    process.stderr.write(`${PLUGIN_NAME}: cannot add the notes to the correction: ${error.message}\n`);
  }
  return {
    [block ? 'deny' : 'context']: [header, ...texts, ...(notes ? [notes.context] : [])].join('\n\n'),
    guidanceIds: [...groups.map(([id]) => id), ...(notes?.guidanceIds ?? [])],
  };
}

/** Stops the first edit of each file, for each session and agent. */
export function stopOnce(event, name, rules, paths) {
  const stateNames = paths
    .map((path) => `${agentState(name, event)}-${createHash('sha256').update(path).digest('hex').slice(0, 16)}`)
    .filter((stateName) => !readState(event.sessionId, stateName, false));
  if (!rules.length || !stateNames.length) return null;
  try {
    if (!event.sessionId) throw new Error('no session ID');
    for (const stateName of stateNames) writeState(event.sessionId, stateName, true);
  } catch (error) {
    process.stderr.write(`${PLUGIN_NAME}: cannot record a stop, so the edit passes: ${error.message}\n`);
    return null;
  }
  const unique = uniqueById(rules);
  return { deny: unique.map(guidanceText).join('\n\n'), guidanceIds: unique.map(({ id }) => id) };
}

/** Stops one time for each session, agent, and guidance file. Then asks the user. */
export function stopThenAsk(event, name, rules, commandHits) {
  if (!commandHits.length) return null;
  const effects = effectText(commandHits);
  const ask = { confirm: effects, guidanceIds: [] };
  const guidance = commandHits.map((hit) => guidanceFor(rules, hit));
  if (!event.sessionId || guidance.some((found) => !found.length)) return ask;
  const stateName = ({ id }) => `${agentState(name, event)}-${id}`;
  const unseen = uniqueById(guidance.flat()).filter((rule) => !readState(event.sessionId, stateName(rule), false));
  if (!unseen.length) return ask;
  try {
    for (const rule of unseen) writeState(event.sessionId, stateName(rule), true);
  } catch {
    return ask;
  }
  return denyWith(effects, unseen);
}

export function alwaysStop(rules, commandHits) {
  if (!commandHits.length) return null;
  return denyWith(effectText(commandHits), uniqueById(commandHits.flatMap((hit) => guidanceFor(rules, hit))));
}

/** Wraps the `run` of a guard. When `run` throws, this asks the user. */
export function askIfFails(run) {
  return async (event) => {
    try {
      return await run(event);
    } catch (error) {
      const reason = escapeControls(error?.message ?? error);
      return { confirm: `The check of this command failed (${reason}), so it is not known to be safe.`, guidanceIds: [] };
    }
  };
}
