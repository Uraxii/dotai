import fs, { existsSync, readFileSync, realpathSync, statSync } from 'node:fs';
import { basename, dirname, isAbsolute, join, relative, sep } from 'node:path';
import { gitCall, shellCommands, simpleCommand } from '../shell-commands.mjs';
import { resolvedCommands } from '../shell-variables.mjs';

export const profiles = ['minimal', 'standard', 'strict'];

const SHARED_BRANCH = /^(.*:)?(refs\/heads\/)?(main|master|develop|trunk)$/;
const SQL_CLIENTS = new Set(['psql', 'mysql', 'mariadb', 'sqlite3', 'sqlcmd', 'duckdb']);
const DESTRUCTIVE_SQL = /\b(drop\s+(table|database|schema)|delete\s+from|truncate\s+\w+|alter\s+table\b[^;]*?\bdrop\s+column)\b/i;
const LINKED_GITDIR = /^gitdir: (.*[/\\]worktrees[/\\][^/\\\r\n]+)\s*$/;
// xargs and these variables give a command targets that its words do not show.
const HIDDEN_TARGETS = /\bxargs\b|\bGIT_(DIR|WORK_TREE)=/;
const QUIET_REDIRECT = /(?<=\s)(\d|&)?>{1,2}\s*(&\d|\/dev\/null)/g;
// A pattern such as `.*` can match `.git` or `..`.
const HIDDEN_PATTERN = /(^|\/)\.[^/]*[*?[]/;
// `find`: the options before its start paths, and the start of its expression.
const FIND_GLOBAL_OPTION = /^-([HLP]|O\d*|D|-)$/;
const FIND_EXPRESSION = /^-|^[()!,]$/;
// Tests that limit what `find` deletes, and other words that have a value.
const FIND_LIMIT = /^-(i?(name|path|wholename|lname|regex)|newer\w*|[acm](time|min)|size|empty|user|group|uid|gid|perm|samefile|used|inum|links)$/;
const FIND_OTHER_WITH_VALUE = /^-(x?type|(max|min)depth|fstype|printf|regextype)$/;
const MAX_DIRECTORY_CHANGES = 8;
// Bounds on the work for one command line. Above them the user is asked.
const MAX_COMMAND_LENGTH = 50_000;
const MAX_GLOB_MATCHES = 2000;
const MAX_PATH_CHECKS = 2000;
// How much of the commands of a line a message shows.
const SHOWN_CHARACTERS = 2000;
const SHOWN_CHARACTERS_PER_COMMAND = { min: 80, max: 400 };
const MAX_SHOWN_COMMANDS = 60;
// These paths name a process, and the shell that runs the line is not the process of this check.
const PROCESS_PATH = /\/proc\/(self|thread-self|\d+)(\/|$)/;
const LOOP_OR_FUNCTION = /\b(for|while|until|repeat|foreach|function)\b|\(\s*\)/;
// With these, a command can run before one that is earlier in the line: also `&`, a pipe, and a substitution.
const UNCERTAIN_ORDER = new RegExp([
  LOOP_OR_FUNCTION.source, /\b(select|coproc)\b/.source, /[$<>=]\(|`/.source,
  /(?<![&<>])&(?![&>])/.source, /(?<![|>])\|(?!\|)/.source,
].join('|'));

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

/** How a `find` deletes, with the indexes of its start paths. Null for all other commands. */
function findDelete(words) {
  if (words[0] !== 'find') return null;
  let at = 1;
  while (FIND_GLOBAL_OPTION.test(words[at])) at += words[at] === '-D' ? 2 : 1;
  const options = words.slice(1, at);
  const starts = [];
  for (; at < words.length && !FIND_EXPRESSION.test(words[at]); at += 1) starts.push(at);
  const found = { starts, followsAll: options.includes('-L'), followsStarts: options.includes('-H') };
  let deletes = false;
  const lastOr = words.findLastIndex((word) => ['-o', '-or', ','].includes(word));
  for (; at < words.length; at += 1) {
    const word = words[at];
    if (word === '-exec' || word === '-execdir') {
      const end = words.findIndex((next, index) => index > at
        && (next === ';' || (next === '+' && words[index - 1] === '{}')));
      const last = end === -1 ? words.length : end;
      deletes ||= simpleCommand(words.slice(at + 1, last))?.command[0] === 'rm';
      at = last;
      continue;
    }
    deletes ||= word === '-delete';
    found.followsAll ||= word === '-follow';
    // A test after the delete, a negated one, or one that prunes before an `-o` does not limit the delete.
    found.limited ||= FIND_LIMIT.test(word) && !deletes
      && !['!', '-not'].includes(words[at - 1]) && !(words[at + 2] === '-prune' && lastOr > at);
    if (word !== '-empty' && (FIND_LIMIT.test(word) || FIND_OTHER_WITH_VALUE.test(word))) at += 1;
  }
  return deletes ? found : null;
}

const ruleOf = ({ subcommand }) => (Object.hasOwn(destructiveGit, subcommand) ? destructiveGit[subcommand] : null);

function destructiveEffect(words) {
  const git = gitCall(words);
  if (!git) {
    return isRecursiveForceDelete(words) || findDelete(words) ? 'permanently delete files and directories' : null;
  }
  const rule = ruleOf(git);
  return rule?.matches(git.args) ? rule.effect : null;
}

// realpath of the part that exists. `.native` applies `..` after a symlink, as the kernel does.
const realPath = (path) => (
  existsSync(path) ? realpathSync.native(path) : join(realPath(dirname(path)), basename(path))
);
// Not `resolve`, which removes `..` before the symlinks are known.
const pathFrom = (directory, path) => (isAbsolute(path) ? path : `${directory}/${path}`);

function linkedWorktree(directory) {
  if (PROCESS_PATH.test(directory)) return null;
  let root = realPath(directory);
  while (!existsSync(join(root, '.git'))) {
    if (root === dirname(root)) return null;
    root = dirname(root);
  }
  const link = join(root, '.git');
  if (!statSync(link).isFile()) return null;
  const gitdir = LINKED_GITDIR.exec(readFileSync(link, 'utf8'))?.[1];
  if (!gitdir) return null;
  // Git writes the path back to the `.git` file. Without it, any directory could claim to be a worktree.
  const admin = realPath(pathFrom(root, gitdir));
  const back = pathFrom(admin, readFileSync(`${admin}/gitdir`, 'utf8').trim());
  return realPath(back) === link ? root : null;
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

function isStrictlyInside(root, path, orRoot = false) {
  // `rm` removes a symlink, not its target, unless the path ends in `/`, `.` or `..`.
  const followsLink = /\/\.{0,2}$/.test(path);
  const real = followsLink ? realPath(path) : join(realPath(dirname(path)), basename(path));
  const fromRoot = relative(root, real);
  if (orRoot && fromRoot === '') return true;
  // Some file systems ignore case, so `.GIT` can be `.git`.
  return !isAbsolute(fromRoot) && !['', '..', '.git'].includes(fromRoot.split(sep)[0].toLowerCase());
}

function spend(budget, name) {
  budget[name] -= 1;
  if (budget[name] < 0) throw new Error(`too many ${name} to check`);
}

/** What bash can match for each directory prefix of `target` that has a glob. */
function globbedPrefixes(directory, target, budget) {
  let matches = [isAbsolute(target) ? '/' : directory];
  let globbed = false;
  // One segment at a time: `globSync` misses a name after a link that a glob matched.
  return target.split('/').slice(0, -1).flatMap((segment) => {
    const isGlob = /[*?[]/.test(segment);
    globbed ||= isGlob;
    // `globSync` expands braces, and bash does not expand the quoted braces that are left here.
    if (isGlob && /[{}]/.test(segment)) throw new Error('cannot check braces in a pattern');
    matches = matches.flatMap((from) => {
      if (!isGlob) return [`${from}/${segment}`];
      // bash without globstar reads `**` as `*`.
      return fs.globSync(segment.replace(/\*+/g, '*'), { cwd: from }).map((name) => {
        spend(budget, 'matches');
        return `${from}/${name}`;
      });
    });
    return globbed ? matches : [];
  });
}

/** The texts that each path of an `rm` or a deleting `find` can be, with null for one that is not known. */
function deleteTargets({ words, values }, find) {
  if (!find) return values.flatMap((found, index) => (index && !words[index].startsWith('-') ? found ?? [null] : []));
  const starts = find.starts.length ? find.starts.flatMap((index) => values[index] ?? [null]) : ['.'];
  // With `-H`, `find` follows a start path that is a link, as a `/` at its end does.
  return find.followsStarts ? starts.map((start) => start && `${start}/`) : starts;
}

/** Where an `rm` or a deleting `find` of a linked worktree deletes: `inside`, `outside`, or `unclear`. */
function placeOfDelete(command, { root, directories, changesDirectory, budget }) {
  const find = findDelete(command.words);
  // Links can lead anywhere, so the user decides.
  if (find?.followsAll) return 'outside';
  const reachesOut = (target, directory) => {
    spend(budget, 'paths');
    const path = pathFrom(directory, target);
    // The worktree itself as a start path is common work, when a test limits the delete.
    return PROCESS_PATH.test(path) || !isStrictlyInside(root, path, find?.limited)
      || globbedPrefixes(directory, target, budget).some((match) => !isStrictlyInside(root, `${match}/`));
  };
  const places = deleteTargets(command, find).map((target) => {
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

/** `moved`: an `ln` or `mv` that can run first can change where a path of the command leads. */
function placeOf(command, line) {
  const git = gitCall(command.words);
  const [name, ...args] = command.words;
  const local = git
    ? ruleOf(git).local
    : (name === 'rm' || name === 'find') && !args.some((arg) => /^-recurse\b/i.test(arg));
  if (!local) return { place: 'outside' };
  // A Git command with no `-C` and no `cd` acts on this worktree.
  const usesPath = !git || git.globalOptions.length > 0 || line.changesDirectory;
  const moved = usesPath && line.commands.indexOf(command) > line.movedFrom;
  if (line.hidesTargets) return { place: 'unclear', moved };
  return { place: git ? placeOfGit(git.globalOptions, command.values[2], line) : placeOfDelete(command, line), moved };
}

/** The index of the command after which an `ln` or `mv` can have changed where a path leads. */
function movedFrom(commandLine, commands) {
  const first = commands.findIndex(({ words }) => words.some((word) => /(^|[/`])(ln|mv)$/.test(word)));
  if (first === -1) return Infinity;
  return UNCERTAIN_ORDER.test(commandLine) ? -1 : first;
}

/** True if the line can change the directory in a way that `possibleDirectories` does not see. */
function hidesDirectory(commandLine, commands, changesDirectory) {
  if (/cdpath/i.test(commandLine) || commands.some(({ words: [name] }) => ['eval', 'source', '.'].includes(name))) return true;
  return changesDirectory && LOOP_OR_FUNCTION.test(commandLine);
}

/** The commands to confirm, and those to write again because their place is not clear. */
function commandsToCheck(cwd, commandLine) {
  try {
    const root = linkedWorktree(cwd);
    if (root) {
      const quiet = commandLine.replace(QUIET_REDIRECT, ' ');
      const commands = resolvedCommands(quiet, { cwd, home: process.env.HOME });
      const changesDirectory = commands.some(({ words: [name] }) => name === 'cd' || name === 'pushd');
      const directories = hidesDirectory(commandLine, commands, changesDirectory)
        ? null : possibleDirectories(cwd, commands);
      const line = {
        root,
        directories: directories?.every((directory) => linkedWorktree(directory) === root) ? directories : null,
        changesDirectory,
        hidesTargets: HIDDEN_TARGETS.test(commandLine),
        commands,
        movedFrom: movedFrom(quiet, commands),
        budget: { matches: MAX_GLOB_MATCHES, paths: MAX_PATH_CHECKS },
      };
      const destructive = commands.filter(({ words }) => destructiveEffect(words));
      const placed = destructive.map((command) => ({ ...placeOf(command, line), words: command.words }));
      const isBlocked = ({ place, moved }) => moved || place === 'unclear';
      const toConfirm = placed.filter((found) => !isBlocked(found) && found.place === 'outside').map(({ words }) => words);
      return { root, toConfirm, blocked: placed.filter(isBlocked), line };
    }
  } catch {
    // A path that cannot be checked gets the confirmation.
  }
  return { toConfirm: shellCommands(commandLine), blocked: [] };
}

/** Makes control and format characters visible, and removes the middle of a long text. */
function shown(text, limit = SHOWN_CHARACTERS_PER_COMMAND.max) {
  const safe = text.replace(/[\p{Cc}\p{Cf}\u2028\u2029]/gu,
    (char) => `<U+${char.codePointAt(0).toString(16).toUpperCase().padStart(4, '0')}>`);
  if (safe.length <= limit) return safe;
  const tail = Math.floor(limit / 4);
  return `${safe.slice(0, limit - tail)} [... ${safe.length - limit} more characters] ${safe.slice(-tail)}`;
}

/** One text for each command, so that the start of each one stays visible. */
function listed(commands, textOf) {
  const { min, max } = SHOWN_CHARACTERS_PER_COMMAND;
  const limit = Math.min(max, Math.max(min, Math.floor(SHOWN_CHARACTERS / commands.length)));
  const texts = commands.slice(0, MAX_SHOWN_COMMANDS).map((words) => textOf(shown(words.join(' '), limit), words));
  const more = commands.length - texts.length;
  return more > 0 ? [...texts, `The line has ${more} more destructive commands.`] : texts;
}

/** How to write the path of an unclear `rm` or `find`. */
function pathAdvice(root, name) {
  const [call, avoid] = name === 'rm'
    ? [(path) => `rm -rf ${path}`,
      'a relative path after "cd", braces, or a pattern that starts with "."; name each file']
    : [(path) => `find ${path} -name "*.log" -delete`,
      'a relative start path after "cd", or a start path with braces or a pattern that starts with "."'];
  return `Write the full path, for example: ${call(`"${root}/dist"`)}. `
    + 'A variable also works in a line of simple commands joined with ";", "&&", or a new line, '
    + 'when the line uses its name only to set and to read it, '
    + `for example: D="${root}/dist" && ${call('"$D"')}. Do not use ${avoid}.`;
}

/** Tells the agent how to write the path, so that the check can read it. */
function guidance({ root, blocked, line }) {
  const quoted = listed(blocked.map(({ words }) => words), (text) => `"${text}"`).join(' and ');
  // Only these need the path written in a different way.
  const unclear = blocked.filter(({ place }) => place === 'unclear').map(({ words }) => words);
  const git = unclear.map(gitCall).find(Boolean);
  return [
    `Blocked: the hook cannot tell which files ${quoted} deletes, and no part of the command line ran.`,
    `Your worktree is ${root}.`,
    ...['rm', 'find'].filter((call) => unclear.some(([name]) => name === call))
      .map((call) => pathAdvice(root, call)),
    git && `Name the directory that you mean, for example: git -C "${root}" ${shown([git.subcommand, ...git.args].join(' '))}`,
    line.hidesTargets && 'Name each target directly, with no "xargs", "GIT_DIR=", or "GIT_WORK_TREE=" in the line.',
    blocked.some(({ moved }) => moved) && 'Run the delete and "ln" or "mv" in separate command lines, and keep their order.',
  ].filter(Boolean).join(' ');
}

const warning = (command, effect) => `"${command}" can ${effect}.`;

// A cheap test, in linear time, for a line that can destroy something.
function canDestroy(commandLine) {
  const text = commandLine.replace(/[\\'"]/g, '');
  const deletes = /\b(rm|ri|rd|rmdir|del|remove-item)\b/i.test(text) && text.includes('-');
  const usesGit = /\bgit\b/.test(text)
    && Object.keys(destructiveGit).some((name) => new RegExp(`\\b${name}\\b`).test(text));
  return deletes || usesGit || /\b(drop|delete|truncate)\b/i.test(text);
}

const unchecked = (commandLine, why) => ({ confirm: `${why} Read it before you approve it: "${shown(commandLine)}"` });

/** The result when the check fails or takes too long, so that the line does not pass. */
export const onFailure = ({ tool }) => (canDestroy(tool.command)
  ? unchecked(tool.command, 'The check of this command failed or took too long.') : null);

export function run({ tool, cwd }) {
  if (tool.command.length > MAX_COMMAND_LENGTH) {
    return canDestroy(tool.command) ? unchecked(tool.command, 'This command is too long to check.') : null;
  }
  const commands = shellCommands(tool.command);
  const checked = commandsToCheck(cwd, tool.command);
  if (checked.blocked.length) return { deny: guidance(checked) };
  const destructive = checked.toConfirm.filter((words) => destructiveEffect(words));
  const warnings = listed(destructive, (text, words) => warning(text, destructiveEffect(words)));
  const usesSqlClient = commands.flat().some((word) => SQL_CLIENTS.has(word));
  const sql = usesSqlClient && DESTRUCTIVE_SQL.exec(tool.command)?.[0];
  if (sql) warnings.push(warning(shown(sql), 'permanently delete data from the database'));
  return warnings.length ? { confirm: warnings.join(' ') } : null;
}
