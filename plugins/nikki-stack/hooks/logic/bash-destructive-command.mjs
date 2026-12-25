import { gitCall, shellCommands } from '../shell-commands.mjs';

export const profiles = ['minimal', 'standard', 'strict'];

const SHARED_BRANCH = /^(.*:)?(refs\/heads\/)?(main|master|develop|trunk)$/;
const SQL_CLIENTS = new Set(['psql', 'mysql', 'mariadb', 'sqlite3', 'sqlcmd', 'duckdb']);
const DESTRUCTIVE_SQL = /\b(drop\s+(table|database|schema)|delete\s+from|truncate\s+\w+|alter\s+table\b[^;]*?\bdrop\s+column)\b/i;

const has = (args, ...options) => args.some((arg) => options.includes(arg));
const hasFlag = (args, letters) => args.some((arg) => new RegExp(`^-\\w*[${letters}]`).test(arg));

const destructiveGit = {
  reset: (args) => has(args, '--hard'),
  checkout: (args) => has(args, '--', '.', '--force') || hasFlag(args, 'f'),
  switch: (args) => has(args, '--discard-changes', '--force') || hasFlag(args, 'fC'),
  restore: (args) => has(args, '--worktree') || hasFlag(args, 'W') || !(has(args, '--staged') || hasFlag(args, 'S')),
  clean: (args) => has(args, '--force') || hasFlag(args, 'f'),
  rm: (args) => hasFlag(args, 'rR'),
  commit: (args) => has(args, '--amend'),
  branch: (args) => hasFlag(args, 'D') || (has(args, '--delete') && has(args, '--force')),
  stash: ([action]) => ['drop', 'clear'].includes(action),
  reflog: ([action]) => ['expire', 'delete'].includes(action),
  'update-ref': (args) => has(args, '-d', '--delete'),
  push: (args) => {
    if (has(args, '--force') || hasFlag(args, 'f')) return true;
    const hasLease = args.some((arg) => arg.startsWith('--force-with-lease'));
    return hasLease ? args.some((arg) => SHARED_BRANCH.test(arg)) : args.some((arg) => /^\+\D/.test(arg));
  },
};

function isRecursiveForceDelete([name, ...args]) {
  if (name === 'rm') {
    const flags = args.filter((arg) => /^-[dfiIrRvx]+$/.test(arg)).join('');
    if ((/r/i.test(flags) || has(args, '--recursive')) && (flags.includes('f') || has(args, '--force'))) return true;
  }
  return /^(remove-item|rm|ri|rd|rmdir|del)$/i.test(name) && /-recurse\b/i.test(args) && /-force\b/i.test(args);
}

function isDestructive(words) {
  const git = gitCall(words);
  if (git) return Boolean(destructiveGit[git.subcommand]?.(git.args));
  return isRecursiveForceDelete(words);
}

export function run({ tool }) {
  const commands = shellCommands(tool.command);
  const usesSqlClient = commands.flat().some((word) => SQL_CLIENTS.has(word));
  const destructive = commands.find(isDestructive)?.join(' ')
    ?? (usesSqlClient && DESTRUCTIVE_SQL.exec(tool.command)?.[0]);
  if (!destructive) return null;
  return {
    deny: `Blocked: "${destructive}" can delete work permanently or rewrite history. Use a command that keeps the data. If this command is necessary, ask the user to run it.`,
  };
}
