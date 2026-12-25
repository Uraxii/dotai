import { gitCall, shellCommands } from '../shell-commands.mjs';

export const profiles = ['minimal', 'standard', 'strict'];

const SHARED_BRANCH = /^(.*:)?(refs\/heads\/)?(main|master|develop|trunk)$/;
const SQL_CLIENTS = new Set(['psql', 'mysql', 'mariadb', 'sqlite3', 'sqlcmd', 'duckdb']);
const DESTRUCTIVE_SQL = /\b(drop\s+(table|database|schema)|delete\s+from|truncate\s+\w+|alter\s+table\b[^;]*?\bdrop\s+column)\b/i;

const has = (args, ...options) => args.some((arg) => options.includes(arg));
const hasFlag = (args, letters) => args.some((arg) => new RegExp(`^-\\w*[${letters}]`).test(arg));

const DISCARD_CHANGES = 'discard changes that are not committed';

const destructiveGit = {
  reset: { effect: `${DISCARD_CHANGES} and remove commits from the branch`, matches: (args) => has(args, '--hard') },
  checkout: { effect: DISCARD_CHANGES, matches: (args) => has(args, '--', '.', '--force') || hasFlag(args, 'f') },
  switch: {
    effect: `${DISCARD_CHANGES} or move a branch away from its commits`,
    matches: (args) => has(args, '--discard-changes', '--force') || hasFlag(args, 'fC'),
  },
  restore: {
    effect: DISCARD_CHANGES,
    matches: (args) => has(args, '--worktree') || hasFlag(args, 'W') || !(has(args, '--staged') || hasFlag(args, 'S')),
  },
  clean: { effect: 'permanently delete files that Git does not track', matches: (args) => has(args, '--force') || hasFlag(args, 'f') },
  rm: { effect: 'delete a directory and all tracked files in it', matches: (args) => hasFlag(args, 'rR') },
  commit: { effect: 'replace the last commit and rewrite history', matches: (args) => has(args, '--amend') },
  branch: {
    effect: 'delete a branch and lose the commits that are only on it',
    matches: (args) => hasFlag(args, 'D') || (has(args, '--delete') && has(args, '--force')),
  },
  stash: { effect: 'permanently delete stashed changes', matches: ([action]) => ['drop', 'clear'].includes(action) },
  reflog: { effect: 'delete the record that recovers lost commits', matches: ([action]) => ['expire', 'delete'].includes(action) },
  'update-ref': { effect: 'delete a ref and lose the commits that are only on it', matches: (args) => has(args, '-d', '--delete') },
  push: {
    effect: 'overwrite the remote branch and remove commits of other people from it',
    matches: (args) => {
      if (has(args, '--force') || hasFlag(args, 'f')) return true;
      const hasLease = args.some((arg) => arg.startsWith('--force-with-lease'));
      return hasLease ? args.some((arg) => SHARED_BRANCH.test(arg)) : args.some((arg) => /^\+\D/.test(arg));
    },
  },
};

function isRecursiveForceDelete([name, ...args]) {
  if (name === 'rm') {
    const flags = args.filter((arg) => /^-[dfiIrRvx]+$/.test(arg)).join('');
    if ((/r/i.test(flags) || has(args, '--recursive')) && (flags.includes('f') || has(args, '--force'))) return true;
  }
  return /^(remove-item|rm|ri|rd|rmdir|del)$/i.test(name) && /-recurse\b/i.test(args) && /-force\b/i.test(args);
}

function destructiveEffect(words) {
  const git = gitCall(words);
  if (!git) return isRecursiveForceDelete(words) ? 'permanently delete files and directories' : null;
  const rule = destructiveGit[git.subcommand];
  return rule?.matches(git.args) ? rule.effect : null;
}

const warning = (command, effect) => `"${command}" can ${effect}.`;

export function run({ tool }) {
  const commands = shellCommands(tool.command);
  const warnings = commands.flatMap((words) => {
    const effect = destructiveEffect(words);
    return effect ? [warning(words.join(' '), effect)] : [];
  });
  const usesSqlClient = commands.flat().some((word) => SQL_CLIENTS.has(word));
  const sql = usesSqlClient && DESTRUCTIVE_SQL.exec(tool.command)?.[0];
  if (sql) warnings.push(warning(sql, 'permanently delete data from the database'));
  return warnings.length ? { confirm: warnings.join(' ') } : null;
}
