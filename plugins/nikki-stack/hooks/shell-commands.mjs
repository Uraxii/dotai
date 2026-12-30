// Reads the simple commands from a shell command line. It is not a full shell parser.
const HEREDOC = /<<-?\s*(['"]?)(\w+)\1(.*)\n[\s\S]*?^\s*\2\s*$/gm;
const TOKEN = /(?<![^\s;&|()])#[^\n]*|((?:\\[\s\S]|'[^']*'|"(?:\\[\s\S]|[^"\\])*"|[^\s;&|()<>'"\\])+)|[<>]+&?|([\n;&|()])/g;
const PREFIXES = new Set(['sudo', 'env', 'command', 'exec', 'nohup', 'time', 'timeout', 'xargs', 'if', 'then', 'else', 'do', 'while', '!', '{']);
const ASSIGNMENT_OPTION_OR_NUMBER = /^(\w+=|-|\d+\w?$)/;
const SHELLS = new Set(['sh', 'bash', 'zsh', 'dash']);
const GIT_OPTIONS_WITH_VALUE = new Set(['-c', '-C', '--git-dir', '--work-tree', '--namespace']);

export const unquote = (word) => word.replace(
  /'([^']*)'|"((?:\\[\s\S]|[^"\\])*)"|\\([\s\S])/g,
  (match, single, double, escaped) => single ?? double ?? escaped,
);

/** The words as written, with their quotes, and the separators before them. */
export function shellSegments(commandLine) {
  const segments = [{ words: [], separator: '' }];
  for (const [, word, separator] of commandLine.replace(/\\\n/g, ' ').replace(HEREDOC, '$3').matchAll(TOKEN)) {
    if (word) segments.at(-1).words.push(word);
    if (!separator) continue;
    if (segments.at(-1).words.length) segments.push({ words: [], separator });
    else segments.at(-1).separator += separator;
  }
  return segments;
}

/** The command that unquoted words run: where it starts, and the script that a shell gets with `-c`. */
export function simpleCommand(words) {
  const start = words.findIndex((word) => !PREFIXES.has(word) && !ASSIGNMENT_OPTION_OR_NUMBER.test(word));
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
