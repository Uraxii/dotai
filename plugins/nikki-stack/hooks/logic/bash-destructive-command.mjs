import { existsSync, readFileSync, realpathSync, statSync } from 'node:fs';
import { basename, dirname, isAbsolute, join, relative, sep } from 'node:path';
import { gitCall, shellCommands } from '../shell-commands.mjs';

export const profiles = ['minimal', 'standard', 'strict'];

const SHARED_BRANCH = /^(.*:)?(refs\/heads\/)?(main|master|develop|trunk)$/;
const SQL_CLIENTS = new Set(['psql', 'mysql', 'mariadb', 'sqlite3', 'sqlcmd', 'duckdb']);
const DESTRUCTIVE_SQL = /\b(drop\s+(table|database|schema)|delete\s+from|truncate\s+\w+|alter\s+table\b[^;]*?\bdrop\s+column)\b/i;
const LINKED_GITDIR = /^gitdir: .*[/\\]worktrees[/\\][^/\\]+\s*$/;
// xargs and these variables give a command targets that its words do not show.
const HIDDEN_TARGETS = /\bxargs\b|\bGIT_(DIR|WORK_TREE)=/;
const QUIET_REDIRECT = /(?<=\s)(\d|&)?>{1,2}\s*(&\d|\/dev\/null)/g;
// Also a pattern such as `.*`, which can match `.git` or `..`.
const UNREADABLE_PATH = /[$`~{]|(^|\/)\.[^/]*[*?[]/;
const MAX_DIRECTORY_CHANGES = 8;

const has = (args, ...options) => args.some((arg) => options.includes(arg));
const hasFlag = (args, letters) => args.some((arg) => new RegExp(`^-\\w*[${letters}]`).test(arg));

const DISCARD_CHANGES = 'discard changes that are not committed';

// `local`: the command changes only the worktree it runs in, and its branch.
const destructiveGit = {
  reset: { local: true, effect: `${DISCARD_CHANGES} and remove commits from the branch`, matches: (args) => has(args, '--hard') },
  checkout: { local: true, effect: DISCARD_CHANGES, matches: (args) => has(args, '--', '.', '--force') || hasFlag(args, 'f') },
  switch: {
    effect: `${DISCARD_CHANGES} or move a branch away from its commits`,
    matches: (args) => has(args, '--discard-changes', '--force') || hasFlag(args, 'fC'),
  },
  restore: {
    local: true,
    effect: DISCARD_CHANGES,
    matches: (args) => has(args, '--worktree') || hasFlag(args, 'W') || !(has(args, '--staged') || hasFlag(args, 'S')),
  },
  clean: { local: true, effect: 'permanently delete files that Git does not track', matches: (args) => has(args, '--force') || hasFlag(args, 'f') },
  rm: { local: true, effect: 'delete a directory and all tracked files in it', matches: (args) => hasFlag(args, 'rR') },
  commit: { local: true, effect: 'replace the last commit and rewrite history', matches: (args) => has(args, '--amend') },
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

// realpath of the part that exists. `.native` applies `..` after a symlink, as the kernel does.
const realPath = (path) => (
  existsSync(path) ? realpathSync.native(path) : join(realPath(dirname(path)), basename(path))
);
// Not `resolve`, which removes `..` before the symlinks are known.
const pathFrom = (directory, path) => (isAbsolute(path) ? path : `${directory}/${path}`);

function linkedWorktree(directory) {
  let root = realPath(directory);
  while (!existsSync(join(root, '.git'))) {
    if (root === dirname(root)) return null;
    root = dirname(root);
  }
  const link = join(root, '.git');
  return statSync(link).isFile() && LINKED_GITDIR.test(readFileSync(link, 'utf8')) ? root : null;
}

/** Each directory that a command of the line can run in, or null if one cannot be read. */
function possibleDirectories(cwd, commands) {
  const changes = commands.filter(([name]) => name === 'cd' || name === 'pushd');
  if (changes.length > MAX_DIRECTORY_CHANGES) return null;
  let directories = [cwd];
  for (const [, ...args] of changes) {
    const target = args.find((arg) => !arg.startsWith('-'));
    if (!target || UNREADABLE_PATH.test(target) || /[*?[]/.test(target)) return null;
    directories = [...new Set([...directories, ...directories.map((from) => pathFrom(from, target))])];
  }
  return directories;
}

function isStrictlyInside(root, path) {
  // `rm` removes a symlink, not its target, unless the path ends in `/`, `.` or `..`.
  const followsLink = /\/\.{0,2}$/.test(path);
  const real = followsLink ? realPath(path) : join(realPath(dirname(path)), basename(path));
  const fromRoot = relative(root, real);
  return !isAbsolute(fromRoot) && !['', '..', '.git'].includes(fromRoot.split(sep)[0]);
}

function actsOnlyInWorktree(words, root, directories) {
  const git = gitCall(words);
  if (git) return git.globalOptions.length === 0 && destructiveGit[git.subcommand]?.local === true;
  const [name, ...args] = words;
  if (name !== 'rm' || args.some((arg) => /^-recurse\b/i.test(arg))) return false;
  const targets = args.filter((arg) => !arg.startsWith('-'));
  return targets.length > 0 && targets.every((target) => !UNREADABLE_PATH.test(target)
    && directories.every((directory) => isStrictlyInside(root, pathFrom(directory, target))));
}

/** The commands of the line, without those that act only in the linked worktree of the agent. */
function commandsToCheck(cwd, commandLine) {
  try {
    const root = !HIDDEN_TARGETS.test(commandLine) && linkedWorktree(cwd);
    if (root) {
      const commands = shellCommands(commandLine.replace(QUIET_REDIRECT, ' '));
      const directories = possibleDirectories(cwd, commands);
      if (directories?.every((directory) => linkedWorktree(directory) === root)) {
        return commands.filter((words) => !actsOnlyInWorktree(words, root, directories));
      }
    }
  } catch {
    // A path that cannot be checked gets the confirmation.
  }
  return shellCommands(commandLine);
}

const warning = (command, effect) => `"${command}" can ${effect}.`;

export function run({ tool, cwd }) {
  const commands = shellCommands(tool.command);
  const warnings = commandsToCheck(cwd, tool.command).flatMap((words) => {
    const effect = destructiveEffect(words);
    return effect ? [warning(words.join(' '), effect)] : [];
  });
  const usesSqlClient = commands.flat().some((word) => SQL_CLIENTS.has(word));
  const sql = usesSqlClient && DESTRUCTIVE_SQL.exec(tool.command)?.[0];
  if (sql) warnings.push(warning(sql, 'permanently delete data from the database'));
  return warnings.length ? { confirm: warnings.join(' ') } : null;
}
