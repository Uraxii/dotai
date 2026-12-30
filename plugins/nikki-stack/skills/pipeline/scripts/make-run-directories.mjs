// Usage: node make-run-directories.mjs run WORKFLOW SHORT_NAME | agent AGENT | worktree BRANCH [BASE]
// Prints the full path of the directory that it made.
import { execFileSync } from 'node:child_process';
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

const USAGE = 'Usage: run <workflow> <short name> | agent <agent> | worktree <branch> [<base>]';
const git = (...args) => execFileSync('git', args, { encoding: 'utf8', stdio: 'pipe' });

// The worktree of a run is in the checkout that holds the record.
const root = () => resolve(git('rev-parse', '--show-toplevel').trimEnd().replace(/\/\.ai\/worktrees\/[^/]+$/, ''));
const pipelines = () => join(root(), '.ai', 'pipelines');

// Names become parts of paths, and they can come from an agent.
function checkName(name) {
  if (/^[a-z0-9]+(-[a-z0-9]+)*$/.test(name)) return name;
  throw new Error(`"${name}" is not a correct name. Use only a-z, 0-9, and single hyphens between them.`);
}

function activeRun() {
  try {
    return checkName(readFileSync(join(pipelines(), 'active'), 'utf8').trim());
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    throw new Error('No run is active. Use the command "run" first.');
  }
}

function startRun(workflow, shortName) {
  const [date, time] = new Date().toLocaleString('sv-SE').split(' ');
  const name = [date, time.slice(0, 5).replace(':', ''), checkName(workflow), checkName(shortName)].join('-');
  const directory = pipelines();
  const activeFile = join(directory, 'active');
  mkdirSync(directory, { recursive: true });
  try {
    writeFileSync(activeFile, `${name}\n`, { flag: 'wx' });
  } catch (error) {
    if (error.code !== 'EEXIST') throw error;
    throw new Error(`A run is active: ${activeRun()}. Resume it, or delete ${activeFile} if the user agrees.`);
  }
  mkdirSync(join(directory, name), { recursive: true });
  return join(directory, name);
}

function makeAgentDirectory(agent) {
  checkName(agent);
  const run = join(pipelines(), activeRun());
  mkdirSync(run, { recursive: true });
  const numbers = readdirSync(run).map((entry) => Number(/^(\d+)-/.exec(entry)?.[1] ?? 0));
  const directory = join(run, `${String(Math.max(0, ...numbers) + 1).padStart(2, '0')}-${agent}`);
  mkdirSync(directory);
  return directory;
}

function makeWorktree(branch, base) {
  // Git reads "-f" as an option, and "-" as the previous branch.
  if ([branch, base].some((value) => value?.startsWith('-'))) throw new Error('A branch or a base must not start with "-".');
  const directory = join(root(), '.ai', 'worktrees', activeRun());
  if (base === undefined) git('worktree', 'add', '--', directory, branch);
  else git('worktree', 'add', '--no-track', '-b', branch, '--', directory, base);
  return directory;
}

const COMMANDS = new Map([
  ['run', { make: startRun, counts: [2] }],
  ['agent', { make: makeAgentDirectory, counts: [1] }],
  ['worktree', { make: makeWorktree, counts: [1, 2] }],
]);

const [commandName, ...values] = process.argv.slice(2);
try {
  const command = COMMANDS.get(commandName);
  if (!command?.counts.includes(values.length)) throw new Error(USAGE);
  console.log(command.make(...values));
} catch (error) {
  // A failed Git command has the message of Git in stderr.
  console.error(error.stderr?.trim() || error.message);
  process.exitCode = 1;
}
