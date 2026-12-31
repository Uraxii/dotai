// Stops a dangerous command. The tables here find the command, so a broken guidance file cannot hide one.
import { fileURLToPath } from 'node:url';
import { loadRules } from '../guidance-files.mjs';
import { alwaysStop, askIfFails, stopThenAsk } from '../give-guidance.mjs';
import { shellCommands } from '../shell-commands.mjs';

export const profiles = ['minimal', 'standard', 'strict'];

// CHANGE: the guidance folder and the state name, to the name of this hook.
const DIRECTORY = fileURLToPath(new URL('../guidance/example-guard-command', import.meta.url));
const STATE = 'example-guard-command';

// CHANGE: the program that runs the dangerous commands.
const PROGRAM = /(^|\/)terraform(\.exe)?$/;

// A longer command can take the reader more time than the hook has, and then the command runs.
const MAX_COMMAND_LENGTH = 10_000;

// Also reads the script after each `-c`, as in `sudo -u deploy bash -c "..."`.
const withScripts = (words) => [words, ...words.flatMap((word, i) => (
  /^-\w*c$/.test(word) ? shellCommands(words[i + 1] ?? '').flatMap(withScripts) : []
))];

// Gives the text of each `$(...)` and backtick pair, also a quoted or nested one, then the line without them.
const SUBSTITUTION = /\$\(([^()`]*)\)|`([^`]*)`/;
const linesIn = (line) => {
  const found = SUBSTITUTION.exec(line);
  return found ? [found[1] ?? found[2], ...linesIn(line.replace(found[0], () => 'x'))] : [line];
};

// Each word after the program counts, so an option before the subcommand, also one of `sudo`, hides nothing.
const argsAfterProgram = (words) => {
  const at = words.findIndex((word) => PROGRAM.test(word));
  return at === -1 ? [] : words.slice(at + 1);
};
const hasOption = (args, name) => args.some((arg) => new RegExp(`^--?${name}(=(1|t|T|true|TRUE|True))?$`).test(arg));

// CHANGE: both tables. Each code is in the `detectors` of a guidance file, as `command:<code>`.
const ALWAYS_STOP = {
  'terraform-auto-approve': {
    effect: '"terraform -auto-approve" changes real infrastructure with no review.',
    matches: (args) => (args.includes('apply') || args.includes('destroy')) && hasOption(args, 'auto-approve'),
  },
};
const STOP_THEN_ASK = {
  'terraform-destroy': {
    effect: '"terraform destroy" can permanently delete real infrastructure and its data.',
    matches: (args) => args.includes('destroy') || (args.includes('apply') && hasOption(args, 'destroy')),
  },
};

const hitsIn = (table, commands) => Object.entries(table)
  .filter(([, { matches }]) => commands.some(matches))
  .map(([code, { effect }]) => ({ detector: `command:${code}`, effect }));

export const run = askIfFails((event) => {
  const { command } = event.tool;
  if (command.length > MAX_COMMAND_LENGTH) throw new Error('it is too long to read');
  // The full line too: a quoted `$(` or backtick can make `linesIn` cut a real command out.
  const lines = [command, ...linesIn(command)];
  const commands = lines.flatMap(shellCommands).flatMap(withScripts).map(argsAfterProgram);
  const rules = loadRules(DIRECTORY);
  return alwaysStop(rules, hitsIn(ALWAYS_STOP, commands))
    ?? stopThenAsk(event, STATE, rules, hitsIn(STOP_THEN_ASK, commands));
});
