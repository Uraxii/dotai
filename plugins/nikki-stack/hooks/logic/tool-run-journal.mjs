import { writeLogLine } from '../run-log.mjs';

export const profiles = ['standard', 'strict'];

// Longer input is cut before the patterns run, so no command makes the hook slow.
const MAX_SCANNED_LENGTH = 10_000;
const MAX_TARGET_LENGTH = 300;
// No field here carries a prompt or file text.
const SHORT_FIELDS = ['command', 'file_path', 'notebook_path', 'pattern', 'path', 'query', 'url', 'skill', 'subagent_type'];

// The start line of a heredoc of a shell or of a here-string of PowerShell, and a pattern for its end line.
// The end line of a heredoc can also close an outer quote or "$(".
const FILE_TEXT_FORMS = [
  [String.raw`((?<!<)<<-?[ \t]*\\?(["']?)([A-Za-z_][\w-]*)\2.*\n)`, String.raw`\t*\3(?=["')]|$)`],
  [String.raw`(@(["'])[ \t]*\n)`, String.raw`\2@`],
];

// A `<<` with no end line can be quoted text or a shift, so its lines stay, except after a cut.
function hideFileText(command, wasCut) {
  const cutEnd = wasCut ? String.raw`|(?![\s\S])` : '';
  return FILE_TEXT_FORMS.reduce((text, [start, end]) => (
    text.replace(new RegExp(String.raw`${start}[\s\S]*?(?=^${end}${cutEnd})`, 'gm'), '$1[file text]\n')
  ), command.replace(/\r\n/g, '\n'));
}

// Common secrets that secretlint misses. The group `secret` of a match is hidden.
const VALUE = String.raw`(?:"[^"\n]*"?|'[^'\n]*'?|[^\s"';&|<>]+)`;
const NAME = String.raw`(?:token|secret|passw(?:or)?d|api[_-]?key)`;
// The words of one command before an option. A quoted word can hold ";", "&", or "|".
const ARGS = String.raw`(?:"[^"\n]*"|'[^'\n]*'|[^\n|;&"'])*?`;
// A name can have each case ("i"). The options of the commands have one case.
const OWN_RULES = [
  [String.raw`(?:${NAME}\w*["']?\s*[:=]\s*|(?:--[\w-]*?${NAME}|\bconfigure\s+set\s+[\w.]*?${NAME}\w*)\s+)(?<secret>${VALUE})`, 'i'],
  // After a quote before the name, the value ends at the same quote.
  [String.raw`(?<quote>["'])[\w-]*?${NAME}\w*[:=]\s*(?<secret>(?!\s)(?:(?!\k<quote>)[^\n])+)`, 'i'],
  [String.raw`(?:authorization|cookie)["']?\s*[:=]\s*["']?(?<secret>[^"'\n]+)`, 'i'],
  [String.raw`\bcurl\b${ARGS}\s(?:-[a-zA-Z]*u\s*|--user[\s=]+)(?<secret>(?=["']?[^\s"']*:)(?:[^\s"':]+:)?${VALUE})`],
  [String.raw`\b(?:mysql(?:dump)?\b${ARGS}\s-p|sshpass\s+-p\s*|docker\s+login\b${ARGS}\s-p\s*)(?<secret>${VALUE})`],
  [String.raw`:\/\/(?<secret>[^\s\/"'@]+)@`],
  [String.raw`(?<secret>AIza[\w-]{30,}|\beyJ[\w-]+\.eyJ[\w-]+\.[\w-]+)`],
].map(([pattern, flags = '']) => new RegExp(pattern, `dg${flags}`));

// A rule in the form of secretlint, so that `secretlint-disable` applies to it too.
const ownSecrets = {
  meta: { id: 'nikki-stack', type: 'scanner', recommended: false, supportedContentTypes: ['text'] },
  create: (context) => ({
    file({ content }) {
      for (const rule of OWN_RULES) {
        for (const { indices } of content.matchAll(rule)) {
          context.report({ message: { message: 'secret' }, range: indices.groups.secret });
        }
      }
    },
  }),
};

async function hideSecrets(text) {
  const { lintSource, recommended } = await import('../secretlint/secretlint.bundle.mjs');
  const rules = [recommended, ownSecrets].map((rule) => ({ id: rule.meta.id, rule }));
  // secretlint needs a line end to apply `secretlint-disable-line` to the last line.
  const source = { content: `${text}\n`, contentType: 'text', filePath: 'command', ext: '' };
  const { messages } = await lintSource({ source, options: { config: { rules }, noPhysicFilePath: true } });
  let shown = '';
  let hiddenTo = 0;
  // Ranges of different rules can overlap.
  for (const [start, end] of messages.map(({ range }) => range).sort(([first], [second]) => first - second)) {
    if (start >= hiddenTo) shown += `${text.slice(hiddenTo, start)}[secret]`;
    hiddenTo = Math.max(hiddenTo, end);
  }
  return shown + text.slice(hiddenTo);
}

async function cleanTarget(text) {
  const wasCut = text.length > MAX_SCANNED_LENGTH;
  // The cut can split a secret from the text that shows that it is one, so the unfinished last word goes.
  const scanned = wasCut ? text.slice(0, MAX_SCANNED_LENGTH).replace(/(?<!\S)\S+$/, '') : text;
  const command = hideFileText(scanned, wasCut).replace(/\\\n/g, ' ');
  return (await hideSecrets(command))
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

export async function run(event) {
  const target = targetOf(event);
  const shown = target === null ? null : await cleanTarget(target);
  writeLogLine(event, { tool: event.tool.name, target: shown, result: event.result });
  return null;
}
