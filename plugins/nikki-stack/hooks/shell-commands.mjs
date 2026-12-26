// Reads the simple commands from a shell command line. It is not a full shell parser.
const HEREDOC = /<<-?\s*(['"]?)(\w+)\1(.*)\n[\s\S]*?^\s*\2\s*$/gm;
const TOKEN = /(?<![^\s;&|()])#[^\n]*|((?:\\[\s\S]|'[^']*'|"(?:\\[\s\S]|[^"\\])*"|[^\s;&|()<>'"\\])+)|[<>]+&?|([\n;&|()])/g;
const PREFIXES = new Set(['sudo', 'env', 'command', 'exec', 'nohup', 'time', 'timeout', 'xargs', 'if', 'then', 'else', 'do', 'while', '!', '{']);
const ASSIGNMENT_OPTION_OR_NUMBER = /^(\w+=|-|\d+\w?$)/;
const SHELLS = new Set(['sh', 'bash', 'zsh', 'dash']);
const GIT_OPTIONS_WITH_VALUE = new Set(['-c', '-C', '--git-dir', '--work-tree', '--namespace']);

const unquote = (word) => word.replace(
  /'([^']*)'|"((?:\\[\s\S]|[^"\\])*)"|\\([\s\S])/g,
  (match, single, double, escaped) => single ?? double ?? escaped,
);

/** `sudo git push && ls` gives `[['git', 'push'], ['ls']]`. Heredoc text and comments are not in the result. */
export function shellCommands(commandLine) {
  const commands = [[]];
  for (const [, word, separator] of commandLine.replace(/\\\n/g, ' ').replace(HEREDOC, '$3').matchAll(TOKEN)) {
    if (word) commands.at(-1).push(unquote(word));
    if (separator) commands.push([]);
  }
  return commands.flatMap((words) => {
    const start = words.findIndex((word) => !PREFIXES.has(word) && !ASSIGNMENT_OPTION_OR_NUMBER.test(word));
    if (start === -1) return [];
    const name = words[start].split('/').pop();
    const args = words.slice(start + 1);
    const script = SHELLS.has(name) && args[args.findIndex((arg) => /^-\w*c$/.test(arg)) + 1];
    return script ? [[name, ...args], ...shellCommands(script)] : [[name, ...args]];
  });
}

/** Splits the words of a Git command. Gives null for a different command. */
export function gitCall([name, ...words]) {
  if (name !== 'git') return null;
  let index = 0;
  while (words[index]?.startsWith('-')) index += GIT_OPTIONS_WITH_VALUE.has(words[index]) ? 2 : 1;
  return { globalOptions: words.slice(0, index), subcommand: words[index], args: words.slice(index + 1) };
}
