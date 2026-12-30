// Reads the simple commands from a shell command line. It is not a full shell parser.
const HEREDOC_START = /<<-?\s*(['"]?)(\w+)\1/g;
const TOKEN = /(?<![^\s;&|()])#[^\n]*|((?:\\[\s\S]|'[^']*'|"(?:\\[\s\S]|[^"\\])*"|[^\s;&|()<>'"\\])+)|[<>]+&?|([\n;&|()])/g;
const PREFIXES = new Set(['sudo', 'env', 'command', 'builtin', 'exec', 'nohup', 'time', 'timeout', 'xargs', 'if', 'then', 'else', 'do', 'while', '!', '{']);
const ASSIGNMENT_OPTION_OR_NUMBER = /^(\w+=|-|\d+\w?$)/;
const SHELLS = new Set(['sh', 'bash', 'zsh', 'dash']);
const GIT_OPTIONS_WITH_VALUE = new Set(['-c', '-C', '--git-dir', '--work-tree', '--namespace']);

export const unquote = (word) => word.replace(
  /'([^']*)'|"((?:\\[\s\S]|[^"\\])*)"|\\([\s\S])/g,
  (match, single, double, escaped) => single ?? double ?? escaped,
);

/** Removes the text of each heredoc that has its end line. Takes linear time for each line. */
function withoutHeredocs(commandLine) {
  const lines = commandLine.split('\n');
  const endLines = new Map();
  lines.forEach((line, index) => {
    const word = line.trim();
    if (!endLines.has(word)) endLines.set(word, []);
    endLines.get(word).push(index);
  });
  const passed = new Map();
  const nextEnd = (word, from) => {
    const found = endLines.get(word) ?? [];
    let at = passed.get(word) ?? 0;
    while (found[at] <= from) at += 1;
    passed.set(word, at);
    return found[at];
  };
  const kept = [];
  for (let index = 0; index < lines.length; index += 1) {
    let end = index;
    kept.push(lines[index].replace(HEREDOC_START, (start, quote, word) => {
      const found = nextEnd(word, end);
      if (found === undefined) return start;
      end = found;
      return '';
    }));
    index = end;
  }
  return kept.join('\n');
}

/** The words as written, with their quotes, and the separators before them. */
export function shellSegments(commandLine) {
  const segments = [{ words: [], separator: '' }];
  for (const [, word, separator] of withoutHeredocs(commandLine.replace(/\\\n/g, ' ')).matchAll(TOKEN)) {
    if (word) segments.at(-1).words.push(word);
    if (!separator) continue;
    if (segments.at(-1).words.length) segments.push({ words: [], separator });
    else segments.at(-1).separator += separator;
  }
  return segments;
}

/** The command that unquoted words run: where it starts, and the script that a shell gets with `-c`. */
export function simpleCommand(words) {
  // In `function NAME { rm ...`, the first command comes after the name.
  const body = words[0] === 'function' ? 2 : 0;
  const start = words.findIndex((word, index) => index >= body
    && !PREFIXES.has(word) && !ASSIGNMENT_OPTION_OR_NUMBER.test(word));
  if (start === -1) return null;
  const name = words[start].split('/').pop();
  const args = words.slice(start + 1);
  const script = args.findIndex((arg) => /^-\w*c$/.test(arg)) + 1;
  return { start, command: [name, ...args], scriptAt: SHELLS.has(name) && args[script] ? script + 1 : 0 };
}

/** `sudo git push && ls` gives `[['git', 'push'], ['ls']]`. Heredoc text and comments are not in the result. */
export function shellCommands(commandLine) {
  return shellSegments(commandLine).flatMap(({ words }) => {
    const found = simpleCommand(words.map(unquote));
    if (!found) return [];
    const { command, scriptAt } = found;
    return scriptAt ? [command, ...shellCommands(command[scriptAt])] : [command];
  });
}

/** Splits the words of a Git command. Gives null for a different command. */
export function gitCall([name, ...words]) {
  if (name !== 'git') return null;
  let index = 0;
  while (words[index]?.startsWith('-')) index += GIT_OPTIONS_WITH_VALUE.has(words[index]) ? 2 : 1;
  return { globalOptions: words.slice(0, index), subcommand: words[index], args: words.slice(index + 1) };
}
