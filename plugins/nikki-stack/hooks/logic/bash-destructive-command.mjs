import fs, { existsSync, readFileSync, realpathSync, statSync } from 'node:fs';
import { basename, dirname, isAbsolute, join, relative, sep } from 'node:path';
import { gitCall, shellCommands } from '../shell-commands.mjs';
import { resolvedCommands } from '../shell-variables.mjs';

export const profiles = ['minimal', 'standard', 'strict'];

const SHARED_BRANCH = /^(.*:)?(refs\/heads\/)?(main|master|develop|trunk)$/;
const SQL_CLIENTS = new Set(['psql', 'mysql', 'mariadb', 'sqlite3', 'sqlcmd', 'duckdb']);
const DESTRUCTIVE_SQL = /\b(drop\s+(table|database|schema)|delete\s+from|truncate\s+\w+|alter\s+table\b[^;]*?\bdrop\s+column)\b/i;
const LINKED_GITDIR = /^gitdir: .*[/\\]worktrees[/\\][^/\\]+\s*$/;
// xargs and these variables give a command targets that its words do not show.
const HIDDEN_TARGETS = /\bxargs\b|\bGIT_(DIR|WORK_TREE)=/;
const QUIET_REDIRECT = /(?<=\s)(\d|&)?>{1,2}\s*(&\d|\/dev\/null)/g;
// A pattern such as `.*` can match `.git` or `..`.
const HIDDEN_PATTERN = /(^|\/)\.[^/]*[*?[]/;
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
  const changes = commands.filter(({ words: [name] }) => name === 'cd' || name === 'pushd');
  if (changes.length > MAX_DIRECTORY_CHANGES) return null;
  let directories = [cwd];
  for (const { words, values } of changes) {
    const targets = values[words.findIndex((word, index) => index > 0 && !word.startsWith('-'))];
    // `cd` with an empty word that is not quoted goes to the home directory.
    if (!targets || targets.some((target) => !target || /[*?[]/.test(target))) return null;
    const next = targets.flatMap((target) => directories.map((from) => pathFrom(from, target)));
    directories = [...new Set([...directories, ...next])];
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

/** What bash can match for each directory prefix of `target` that has a glob. */
function globbedPrefixes(directory, target) {
  let matches = [isAbsolute(target) ? '/' : directory];
  let globbed = false;
  // One segment at a time: `globSync` misses a name after a link that a glob matched.
  return target.split('/').slice(0, -1).flatMap((segment) => {
    const isGlob = /[*?[]/.test(segment);
    globbed ||= isGlob;
    matches = matches.flatMap((from) => (isGlob
      // bash without globstar reads `**` as `*`.
      ? fs.globSync(segment.replace(/\*+/g, '*'), { cwd: from }).map((name) => `${from}/${name}`)
      : [`${from}/${segment}`]));
    return globbed ? matches : [];
  });
}

/** Where an `rm` of a linked worktree deletes: `inside`, `outside`, or `unclear`. */
function placeOfDelete({ words, values }, { root, directories, changesDirectory }) {
  const reachesOut = (target, directory) => !isStrictlyInside(root, pathFrom(directory, target))
    || globbedPrefixes(directory, target).some((match) => !isStrictlyInside(root, `${match}/`));
  const targets = values.flatMap((found, index) => (index && !words[index].startsWith('-') ? found ?? [null] : []));
  const places = targets.map((target) => {
    if (target === null || HIDDEN_PATTERN.test(target)) return 'unclear';
    if (!target) return 'outside';
    if (isAbsolute(target)) return reachesOut(target, root) ? 'outside' : 'inside';
    if (!directories) return 'unclear';
    if (!directories.some((directory) => reachesOut(target, directory))) return 'inside';
    return changesDirectory ? 'unclear' : 'outside';
  });
  if (places.includes('unclear')) return 'unclear';
  return places.length > 0 && !places.includes('outside') ? 'inside' : 'outside';
}

/** Where a local Git command of a linked worktree acts. Of the global options, only one `-C` is known. */
function placeOfGit([option, , ...more], paths, { root, directories }) {
  if (option === undefined) return directories ? 'inside' : 'unclear';
  if (option !== '-C' || more.length > 0) return 'outside';
  if (!paths || paths.some((path) => /[*?[]/.test(path))) return 'unclear';
  if (paths.every((path) => isAbsolute(path) && linkedWorktree(path) === root)) return 'inside';
  return directories || paths.every(isAbsolute) ? 'outside' : 'unclear';
}

function placeOf(command, line) {
  const git = gitCall(command.words);
  const [name, ...args] = command.words;
  const local = git
    ? destructiveGit[git.subcommand].local
    : name === 'rm' && !args.some((arg) => /^-recurse\b/i.test(arg));
  if (!local) return 'outside';
  if (line.hidesTargets) return 'unclear';
  return git ? placeOfGit(git.globalOptions, command.values[2], line) : placeOfDelete(command, line);
}

/** The commands to confirm, and those to write again because their place is not clear. */
function commandsToCheck(cwd, commandLine) {
  try {
    const root = linkedWorktree(cwd);
    if (root) {
      const commands = resolvedCommands(commandLine.replace(QUIET_REDIRECT, ' '), { cwd, home: process.env.HOME });
      const directories = possibleDirectories(cwd, commands);
      const line = {
        root,
        directories: directories?.every((directory) => linkedWorktree(directory) === root) ? directories : null,
        changesDirectory: commands.some(({ words: [name] }) => name === 'cd' || name === 'pushd'),
        hidesTargets: HIDDEN_TARGETS.test(commandLine),
      };
      const destructive = commands.filter(({ words }) => destructiveEffect(words));
      const placed = destructive.map((command) => [placeOf(command, line), command.words]);
      const at = (place) => placed.filter(([found]) => found === place).map(([, words]) => words);
      return { root, toConfirm: at('outside'), unclear: at('unclear'), hidesTargets: line.hidesTargets };
    }
  } catch {
    // A path that cannot be checked gets the confirmation.
  }
  return { toConfirm: shellCommands(commandLine), unclear: [] };
}

/** Tells the agent how to write the path, so that the check can read it. */
function guidance({ root, unclear, hidesTargets }) {
  const quoted = unclear.map((words) => `"${words.join(' ')}"`).join(' and ');
  const git = unclear.map(gitCall).find(Boolean);
  return [
    `Blocked: the hook cannot tell which files ${quoted} deletes, and no part of the command line ran.`,
    `Your worktree is ${root}.`,
    unclear.some(([name]) => name === 'rm') && `Write the full path, for example: rm -rf "${root}/dist". `
      + 'A variable works if the same command line first sets it to a literal value. '
      + 'Do not use a relative path after "cd", braces, or a pattern that starts with "."; name each file.',
    git && `Name the directory that you mean, for example: git -C "${root}" ${[git.subcommand, ...git.args].join(' ')}`,
    hidesTargets && 'Name each target directly, with no "xargs", "GIT_DIR=", or "GIT_WORK_TREE=" in the line.',
  ].filter(Boolean).join(' ');
}

const warning = (command, effect) => `"${command}" can ${effect}.`;

export function run({ tool, cwd }) {
  const commands = shellCommands(tool.command);
  const checked = commandsToCheck(cwd, tool.command);
  if (checked.unclear.length) return { deny: guidance(checked) };
  const warnings = checked.toConfirm.flatMap((words) => {
    const effect = destructiveEffect(words);
    return effect ? [warning(words.join(' '), effect)] : [];
  });
  const usesSqlClient = commands.flat().some((word) => SQL_CLIENTS.has(word));
  const sql = usesSqlClient && DESTRUCTIVE_SQL.exec(tool.command)?.[0];
  if (sql) warnings.push(warning(sql, 'permanently delete data from the database'));
  return warnings.length ? { confirm: warnings.join(' ') } : null;
}
