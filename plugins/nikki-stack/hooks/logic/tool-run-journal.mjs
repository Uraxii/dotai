import { writeLogLine } from '../run-log.mjs';

export const profiles = ['standard', 'strict'];

// Longer input is cut before the patterns run, so no command makes the hook slow.
const MAX_SCANNED_LENGTH = 10_000;
const MAX_TARGET_LENGTH = 300;
// No field here carries a prompt or file text.
const SHORT_FIELDS = ['command', 'file_path', 'notebook_path', 'pattern', 'path', 'query', 'url', 'skill', 'subagent_type'];

// A heredoc of a shell, or a here-string of PowerShell. The delimiter's quotes can be escaped for an outer quote.
const TEXT_START = /(?<!<)<<(-?)[ \t]*(?:(?:\\"|'\\'')([^"'\\\n]+)(?:\\"|'\\'')|'([^'\n]+)'|"([^"\n]+)"|\\?([^\s"'`;&|<>()\\\d][^\s"'`;&|<>()]*))|@(["'])[ \t]*$/g;

const textEnds = (line) => [...line.matchAll(TEXT_START)].map(([, dash, escaped, single, double, bare, quote]) => {
  if (quote) return (next) => next.startsWith(`${quote}@`);
  const delimiter = escaped ?? single ?? double ?? bare;
  // The end line can also close an outer quote or "$(".
  return (next) => {
    const text = dash ? next.replace(/^\t+/, '') : next;
    return text.startsWith(delimiter) && /^(?:["')]|$)/.test(text.slice(delimiter.length));
  };
});

// A `<<` with no end line can be quoted text or a shift, so its lines stay, except after a cut.
function hideFileText(command, wasCut) {
  const lines = command.split(/\r?\n/);
  const kept = [];
  let next = 0;
  while (next < lines.length) {
    const line = lines[next++];
    kept.push(line);
    for (const isEnd of textEnds(line)) {
      let end = next;
      while (end < lines.length && !isEnd(lines[end])) end++;
      if (end === lines.length && !wasCut) continue;
      if (end > next) kept.push('[file text]');
      if (end < lines.length) kept.push(lines[end]);
      next = end + 1;
    }
  }
  return kept.join('\n');
}

// One quoted or bare piece of a word, also with escaped quotes. A quote with no end runs to the end of the text.
const BARE = String.raw`[^\s"'\\&]`;
const PIECE = String.raw`(?:\\"(?:(?!\\")[\s\S])*(?:\\")?|'[^']*'?|"(?:\\[\s\S]|[^"\\])*"?|\\[^"]?|${BARE}+)`;
// A shell joins adjacent pieces to one value. A quote after bare text and before a space closes an outer quote.
const joinedValue = (piece) => String.raw`${piece}(?:(?!(?<=${BARE})["'](?:\s|$))${piece})*`;
const VALUE = joinedValue(PIECE);
const KEY = String.raw`(?:token|secret|passw(?:or)?d|api[_-]?key)`;
// The quote after a name in JSON, also escaped.
const NAME_END = String.raw`(?:\\?["'])?`;
// `kept` is the part of a match that stays in the log. `user` must have a colon to hold a password.
const SECRETS = [
  // A quote before the name, as in "NAME=two words" or "Header: two words", ends the value.
  new RegExp(String.raw`(?<kept>["'])[\w-]*?(?:authorization|${KEY}\w*)\s*[=:](?:(?!\k<kept>)[\s\S])*(?:\k<kept>${VALUE})?`, 'gi'),
  new RegExp(String.raw`(?<kept>\bauthorization${NAME_END}\s*[:=]\s*)(?:[a-z]+\s+)?${VALUE}`, 'gi'),
  new RegExp(String.raw`\b(?:bearer|basic)\s+[\w.~+/=-](?:${VALUE})?`, 'gi'),
  new RegExp(String.raw`${KEY}\w*${NAME_END}\s*[=:]\s*${VALUE}`, 'gi'),
  // A flag takes "&" too, and a name or a scheme with the word after it.
  new RegExp(String.raw`(?<kept>--(?:token|secret|password|passwd|api-key)\s+)(?:(?:bearer|basic|[\w-]*?${KEY}\w*\s*[:=])\s*)?${joinedValue(`(?:${PIECE}|&)`)}`, 'gi'),
  new RegExp(String.raw`(?<kept>(?<!\S)(?:-[a-zA-Z]*[uU]|--(?:proxy-)?user)(?:\s+|=)?)(?<user>${VALUE})`, 'g'),
  /(?<=:\/\/)[^\s/:@]+:[^\s@]+(?=@)/g,
  /\b(?:gh[a-z]_|github_pat_|sk-|xox[a-z]-|AKIA)[\w-]{10,}/g,
];

// Every pattern reads the text as it was, so no pattern can remove a name that a different one needs.
function secretSpans(text) {
  const spans = [];
  for (const secret of SECRETS) {
    secret.lastIndex = 0;
    for (let match; (match = secret.exec(text)); ) {
      // A match can start inside the value of the match before it.
      secret.lastIndex = match.index + 1;
      const { kept = '', user } = match.groups ?? {};
      if (user === undefined || user.includes(':')) spans.push([match.index + kept.length, match.index + match[0].length]);
    }
  }
  return spans.sort(([first], [second]) => first - second);
}

function hideSecrets(text) {
  let shown = '';
  let hiddenTo = 0;
  for (const [start, end] of secretSpans(text)) {
    if (start >= hiddenTo) shown += `${text.slice(hiddenTo, start)}[secret]`;
    hiddenTo = Math.max(hiddenTo, end);
  }
  return shown + text.slice(hiddenTo);
}

function cleanTarget(text) {
  const wasCut = text.length > MAX_SCANNED_LENGTH;
  // The cut can split a secret from the text that shows that it is one, so the unfinished last word goes.
  const scanned = wasCut ? text.slice(0, MAX_SCANNED_LENGTH).replace(/(?<!\S)\S+$/, '') : text;
  const command = hideFileText(scanned, wasCut).replace(/\\\n/g, ' ');
  return hideSecrets(command)
    .replace(/[\s\p{Cc}]+/gu, ' ')
    .slice(0, MAX_TARGET_LENGTH);
}

function targetOf({ tool, toolInput }) {
  const known = tool.command ?? tool.path ?? tool.fileChanges?.map(({ path }) => path).join(', ');
  if (known !== undefined) return known;
  // A failed Devin call has no tool reader, and the command of apply_patch is file text.
  const fields = tool.name === 'apply_patch' ? SHORT_FIELDS.filter((field) => field !== 'command') : SHORT_FIELDS;
  const field = fields.find((name) => typeof toolInput?.[name] === 'string');
  return field === undefined ? null : toolInput[field];
}

export function run(event) {
  const target = targetOf(event);
  writeLogLine(event, { tool: event.tool.name, target: target === null ? null : cleanTarget(target), result: event.result });
  return null;
}
