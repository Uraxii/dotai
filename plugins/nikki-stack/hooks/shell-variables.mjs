// The values that each word of a command line can have, from what the line itself sets.
import { shellCommands, shellSegments, simpleCommand, unquote } from './shell-commands.mjs';

const MAX_VALUES = 16;
// These can set a variable to a value that the line does not show.
const HIDDEN_SETTERS = new Set(['read', 'eval', 'source', '.', 'unset', 'getopts', 'mapfile', 'readarray', 'declare', 'typeset', 'local', 'let', 'select']);
const UNQUOTED = /'([^']*)'|"((?:\\[\s\S]|[^"\\])*)"|\\([\s\S])|(\$\{[^{}]*\}|\$\w*(?:\[|:\w)?)|([\s\S])/g;
const DOUBLE_QUOTED = /\\([$`"\\])|(\$\{[^{}]*\}|\$\w*(?:\[|:\w)?)|([\s\S])/g;
const REFERENCE = /^\$(?:(\w+)|\{(\w+)(?::(\?|-)([^'"\\]*))?\})$/;
const ASSIGNMENT = /^(\w+)(\+|\[[^\]]*\]\+?)?=([\s\S]*)$/;
const BLOCK_END = new Set(['fi', 'done', 'esac', '}']);
const BLOCK_START = new Set(['if', 'while', 'until', '{']);
const KEYWORDS = new Set([...BLOCK_START, ...BLOCK_END, 'then', 'do', 'else', 'elif', '!', 'time']);

const join = (heads, tails) => (heads && tails && heads.length * tails.length <= MAX_VALUES
  ? heads.flatMap((head) => tails.map((tail) => head + tail))
  : null);

/** The texts that a raw word can become, or null if not known. `splits`: bash splits and globs it. */
function expand(word, table, splits = true) {
  const reference = (text, quoted) => {
    const [, plain, braced, operator, fallback] = REFERENCE.exec(text) ?? [];
    let values = table.get(plain ?? braced);
    if (values && operator === '-') {
      const other = expand(fallback, table, false);
      values = other && [...values, ...other];
    }
    return !quoted && splits && values?.some((value) => /[\s*?[]/.test(value)) ? null : values ?? null;
  };
  const home = /^~(?=\/|$)/.test(word);
  if (!home && word.startsWith('~')) return null;
  let results = home ? table.get('HOME') ?? null : [''];
  for (const [, single, double, escaped, variable, other] of word.slice(home ? 1 : 0).matchAll(UNQUOTED)) {
    if (double !== undefined) {
      for (const [, mark, inner, char] of double.matchAll(DOUBLE_QUOTED)) {
        results = join(results, inner ? reference(inner, true) : char === '`' ? null : [mark ?? char]);
      }
    } else {
      results = join(results, variable ? reference(variable, false) : /[`{]/.test(other) ? null : [single ?? escaped ?? other]);
    }
  }
  return results;
}

function assign(table, name, values) {
  const before = table.has(name) ? table.get(name) : [];
  table.set(name, before && values && [...new Set([...before, ...values])]);
}

/** Applies the assignments of one command after another. Gives each command with the values of its words. */
function walk(commandLine, outside, table) {
  const segments = shellSegments(commandLine);
  const blocks = [];
  let parentheses = 0;
  let assigned = false;
  return segments.flatMap(({ words, separator }, index) => {
    for (const mark of separator) parentheses = Math.max(0, parentheses + ({ '(': 1, ')': -1 }[mark] ?? 0));
    let start = 0;
    for (; KEYWORDS.has(words[start]); start += 1) {
      if (BLOCK_END.has(words[start])) blocks.pop();
      if (BLOCK_START.has(words[start])) blocks.push(words[start]);
    }
    const [first, ...rest] = words.slice(start);
    const next = segments[index + 1]?.separator ?? '';
    // Not after `||`, `|`, `&`, or a command that can fail, and not in a pipe, a background job, or an array.
    const runs = parentheses === 0 && /^[;\n)]*$/.test(assigned ? separator.replace('&&', '') : separator)
      && !/^(\||&(?!&)|\()/.test(next);
    const pairs = (first === 'export' ? rest.filter((word) => word.includes('=')) : [first ?? '', ...rest])
      .map((word) => ASSIGNMENT.exec(word));
    assigned = pairs.length > 0 && pairs.every(Boolean) && runs && blocks.length === 0;
    if (pairs.length > 0 && pairs.every(Boolean)) {
      for (const [, name, append, value] of pairs) {
        assign(table, name, runs && blocks.length === 0 && !append ? expand(value, table, false) : null);
      }
    }
    if (first === 'for') {
      const known = runs && blocks.every((block) => block === 'for') && rest[1] === 'in';
      const lists = rest.slice(2).map((word) => expand(word, table));
      assign(table, rest[0], known && lists.every(Boolean) ? lists.flat() : null);
    }
    if (first === 'for' || first === 'case') blocks.push(first);
    return resolved(words, outside, table);
  });
}

function resolved(words, outside, table) {
  const found = simpleCommand(words.map(unquote));
  if (!found) return [];
  const { start, command, scriptAt } = found;
  const values = [null, ...words.slice(start + 1).map((word) => expand(word, table))];
  if (!scriptAt) return [{ words: command, values }];
  const script = values[scriptAt]?.length === 1 && values[scriptAt][0];
  const inner = script
    ? resolvedCommands(script, outside)
    : shellCommands(command[scriptAt]).map((inside) => ({ words: inside, values: inside.map(() => null) }));
  return [{ words: command, values }, ...inner];
}

/**
 * The commands of `shellCommands`, each with `values`: for each word, every text that it can become,
 * or null if the line does not show it. Only `home` and `cwd` come from outside the line.
 */
export function resolvedCommands(commandLine, outside) {
  const commands = shellCommands(commandLine);
  const table = new Map();
  if (outside.home) table.set('HOME', [outside.home]);
  if (!commands.some(([name]) => ['cd', 'pushd', 'popd'].includes(name))) table.set('PWD', [outside.cwd]);
  const hidden = /\bIFS=/.test(commandLine)
    || commands.some(([name, option]) => HIDDEN_SETTERS.has(name) || (name === 'printf' && option === '-v'));
  // A first pass finds each name that is not known anywhere, for example one that a loop sets again.
  const first = new Map(table);
  walk(commandLine, outside, first);
  for (const [name, values] of first) if (hidden || !values) table.set(name, null);
  return walk(commandLine, outside, table);
}
