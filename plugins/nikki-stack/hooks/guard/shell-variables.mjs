// The values that each word of a command line can have. Only a simple line can set a variable.
import { shellSegments, simpleCommand, unquote } from '../shell-commands.mjs';

const MAX_VALUES = 16;
const MAX_VALUE_LENGTH = 4096;
const PART = /'([^']*)'|"((?:\\[\s\S]|\$\w+(?![\w[]|:\w)|\$\{\w+(?::\?)?\}|[^"\\$`])*)"|\\([\s\S])|\$(\w+)(?![\w[]|:\w)|\$\{(\w+)(?::\?)?\}|([^\s;&|()<>'"\\$`])/.source;
const PARTS = new RegExp(`${PART}|([\\s\\S])`, 'g');
const DOUBLE_QUOTED = /\\([$`"\\])|\$(\w+)|\$\{(\w+)(?::\?)?\}|([\s\S])/g;
// What a simple line is made of: comments, words, `&&`, `;`, and new lines.
const SIMPLE_PARTS = new RegExp(`(?<![^\\s;&])#[^\\n]*|&&|[ \\t\\n;]|${PART}`, 'g');
const ASSIGNMENT = /^(\w+)=([\s\S]*)$/;
// The places where a line only sets a variable or reads it.
const SET_OR_READ = /(?<=(^|[;&\n])[ \t]*((export|do) +)?)\w+=|\bfor +\w+(?= +in\b)|\$(\w+|\{\w+(:\?)?\})/g;
// A line with one of these commands is not simple.
const NOT_SIMPLE = new Set(['if', 'then', 'elif', 'else', 'fi', 'while', 'until', 'for', 'do', 'done', 'case', 'esac', 'select', 'function', '{', '}', '!', '[[', 'time', 'coproc', 'repeat', 'foreach', 'end', 'always', 'eval', 'source', '.', 'trap', 'alias', 'emulate']);
// The shell changes these itself, or reads them to decide what other words mean.
const SPECIAL = new Set(['_', 'PWD', 'OLDPWD', 'IFS', 'REPLY', 'DIRSTACK', 'PATH', 'path', 'CDPATH', 'cdpath']);

const join = (heads, tails) => {
  const fits = heads && tails && heads.length * tails.length <= MAX_VALUES;
  const joined = fits ? heads.flatMap((head) => tails.map((tail) => head + tail)) : null;
  return joined?.every((text) => text.length <= MAX_VALUE_LENGTH) ? joined : null;
};

/** The texts that a raw word can become, or null if not known. `splits`: bash splits and globs it. */
function expand(word, valueOf, splits = true) {
  const reference = (name, quoted) => {
    const values = valueOf(name);
    return !quoted && splits && values?.some((value) => /[\s*?[]/.test(value)) ? null : values;
  };
  const home = /^~(?=\/|$)/.test(word);
  // zsh reads `=name` as the path of a command.
  if (!home && /^[~=]/.test(word)) return null;
  let results = home ? valueOf('HOME') : [''];
  for (const [, single, double, escaped, plain, braced, char, unknown] of word.slice(home ? 1 : 0).matchAll(PARTS)) {
    if (double !== undefined) {
      for (const [, mark, name, other, inner] of double.matchAll(DOUBLE_QUOTED)) {
        results = join(results, name ?? other ? reference(name ?? other, true) : /[$`]/.test(inner) ? null : [mark ?? inner]);
      }
    } else if (plain ?? braced) {
      results = join(results, reference(plain ?? braced, false));
    } else {
      results = join(results, unknown !== undefined || char === '{' ? null : [single ?? escaped ?? char]);
    }
    if (!results) return null;
  }
  return results;
}

/** Each command that the raw words run, with the values of its words. */
function commandsOf(words, valueOf) {
  const found = simpleCommand(words.map(unquote));
  if (!found) return [];
  const { start, command, scriptAt } = found;
  const values = [null, ...words.slice(start + 1).map((word) => expand(word, valueOf))];
  return [{ words: command, values }, ...(scriptAt ? literalCommands(command[scriptAt]) : [])];
}

/** For a line that is not simple: no variable has a value. */
const literalCommands = (line) => shellSegments(line).flatMap(({ words }) => commandsOf(words, () => null));

/** The variables of a simple line. */
function variablesOf(line, { home, cwd }) {
  const table = new Map(home ? [['HOME', [home]]] : []);
  const plain = line.replace(/['"\\]/g, '');
  if (!/\b(cd|pushd|popd)\b/.test(plain)) table.set('PWD', [cwd]);
  // A name that the line uses in any other way, for example `read NAME`, is not followed.
  const usedElsewhere = new Set(plain.replace(SET_OR_READ, ' ').match(/\w+/g));
  // Names that were set after a command that can fail: they are known only in the same `&&` chain.
  const unsure = [];
  return {
    valueOf: (name) => (usedElsewhere.has(name) ? null : table.get(name) ?? null),
    set(name, values, mayNotRun) {
      table.set(name, SPECIAL.has(name) ? null : values);
      if (mayNotRun) unsure.push(name);
    },
    endChain: () => unsure.splice(0).forEach((name) => table.set(name, null)),
  };
}

/** Runs the assignments of a simple line in order. Gives null if a part of the line is not simple. */
function follow(segments, variables) {
  const commands = [];
  let mayFail = false;
  let loop = false;
  for (const { words, separator } of segments) {
    if (!loop && !separator.startsWith('&&')) {
      variables.endChain();
      mayFail = false;
    }
    if (words[0] === 'for') {
      const [, name, keyword, ...list] = words;
      if (loop || keyword !== 'in') return null;
      const values = list.map((word) => expand(word, variables.valueOf));
      variables.set(name, values.every(Boolean) ? values.flat() : null, mayFail);
      loop = true;
      continue;
    }
    const body = loop && words[0] === 'do' ? words.slice(1) : words;
    if (loop && body[0] === 'done') {
      loop = false;
      mayFail = true;
      continue;
    }
    const exported = body[0] === 'export';
    const pairs = body.slice(exported ? 1 : 0).map((word) => ASSIGNMENT.exec(word));
    if (pairs.length > 0 && pairs.every(Boolean)) {
      // `export` expands all its words before it sets one, so only one word is simple.
      if (loop || (exported && pairs.length > 1)) return null;
      for (const [, name, value] of pairs) variables.set(name, expand(value, variables.valueOf, false), mayFail);
      continue;
    }
    const found = commandsOf(body, variables.valueOf);
    const names = [unquote(body.find((word) => !ASSIGNMENT.test(word)) ?? ''), found[0]?.words[0]];
    // More than one command: a shell runs a script.
    if (found.length > 1 || names[0].includes('$') || names.some((name) => NOT_SIMPLE.has(name))) return null;
    commands.push(...found);
    mayFail = true;
  }
  return commands;
}

/**
 * The commands of `shellCommands`, each with `values`: for each word, every text that it can become,
 * or null if the line does not show it. Only `home` and `cwd` come from outside the line.
 */
export function resolvedCommands(commandLine, outside) {
  const line = commandLine.replace(/\\\n/g, '');
  const simple = line.replace(SIMPLE_PARTS, '') === '';
  return (simple && follow(shellSegments(line), variablesOf(line, outside))) || literalCommands(commandLine);
}
