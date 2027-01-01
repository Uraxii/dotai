// Lists the files that a glob or a search in a shell command can reach, without their names in the command.
import { opendirSync, statSync } from 'node:fs';
import { homedir } from 'node:os';
import { isAbsolute, join, parse, resolve } from 'node:path';
import { shellCommands } from '../shell-commands.mjs';

// shortcut: one command reaches only so many entries and levels; raise them if a file of a large tree is missed.
const MAX_ENTRIES = 2000;
const MAX_DEPTH = 8;
const SKIPPED_DIRECTORIES = new Set(['.git', 'node_modules']);
const GLOB = /[*?[]/;
const GLOB_PARTS = /(\*+|\?|\[[!^]?[^\]]+\])/;
// Each star can make a match try again, so a pattern with more of them matches nothing.
const MAX_STARS = 4;
const GLOB_WORD_END = /[\s'"`;|&()<>=]+/;
const BRACE_GROUP = /\{([^{}]*)\}/g;
const MAX_BRACE_WORDS = 64;
const SEARCH_PROGRAMS = new Set(['find', 'rg', 'rgrep']);
const RECURSIVE_OPTION = /^(-[A-Za-z]*[rR]|--(dereference-)?recursive$|--directories=recurse$)/;
const OPTION_BEFORE_RECURSE = /^(-[A-Za-z]*d|--directories)$/;
// A loop that reads the names that another command lists.
const LOOP_OVER_LIST = /\|\s*while\b[^;\n]*\bread\b|\bfor\s+\w+\s+in\s[^;\n]*(\$\(|`)/;

/** Reads the entries one by one, so a large directory costs no more than the budget. */
function entriesOf(directory, budget) {
  if (budget.left <= 0) return [];
  const entries = [];
  let handle = null;
  budget.left -= 1;
  try {
    handle = opendirSync(directory);
    while (budget.left > 0) {
      const entry = handle.readSync();
      if (!entry) break;
      budget.left -= 1;
      entries.push(entry);
    }
  } catch {
    // A directory that cannot be read has no entry.
  }
  handle?.closeSync();
  return entries;
}

/** The files and links below a directory, the nearest ones first. */
function filesBelow(directory, budget) {
  const files = [];
  let level = [directory];
  for (let depth = 1; depth <= MAX_DEPTH && level.length && budget.left > 0; depth += 1) {
    const next = [];
    for (const parent of level) {
      for (const entry of entriesOf(parent, budget)) {
        const path = join(parent, entry.name);
        if (!entry.isDirectory()) files.push(path);
        else if (!SKIPPED_DIRECTORIES.has(entry.name)) next.push(path);
      }
    }
    level = next;
  }
  return files;
}

function globPartSource(part, index) {
  if (index % 2 === 0) return part.replace(/[\\^$.*+?()[\]{}|]/g, '\\$&');
  if (part.startsWith('*')) return '.*';
  if (part === '?') return '.';
  return part.replaceAll('\\', '\\\\').replace(/^\[!/, '[^');
}

function matcherOf(segment) {
  if ((segment.match(/\*+/g)?.length ?? 0) > MAX_STARS) return () => false;
  try {
    const pattern = new RegExp(`^${segment.split(GLOB_PARTS).map(globPartSource).join('')}$`, 's');
    // As in a shell, a star does not match the dot of a hidden file.
    return (name) => (!name.startsWith('.') || segment.startsWith('.')) && pattern.test(name);
  } catch {
    return () => false;
  }
}

function expand(word, directory, budget) {
  const pattern = word.replace(/^~(?=\/|$)/, homedir());
  const root = isAbsolute(pattern) ? parse(pattern).root : '';
  const segments = pattern.slice(root.length).split('/').filter(Boolean);
  if (segments.filter((segment) => GLOB.test(segment)).length > MAX_DEPTH) return [];
  let found = [root || directory];
  for (const segment of segments) {
    if (!GLOB.test(segment)) {
      found = found.map((path) => resolve(path, segment));
      continue;
    }
    const matches = matcherOf(segment);
    found = found.flatMap((path) => entriesOf(path, budget)
      .filter(({ name }) => matches(name))
      .map(({ name }) => join(path, name)));
  }
  return found;
}

/** `src/{a,b}*` gives `src/a*` and `src/b*`. A comma also ends a word. */
function globWords(word) {
  let found = [word];
  for (const [group, list] of word.matchAll(BRACE_GROUP)) {
    const items = list.split(',');
    if (items.length > 1 && found.length * items.length <= MAX_BRACE_WORDS) {
      found = found.flatMap((each) => items.map((item) => each.replace(group, () => item)));
    }
  }
  return found.flatMap((each) => each.split(','));
}

function isSearch([name, ...args]) {
  if (SEARCH_PROGRAMS.has(name)) return true;
  if (name === 'git') return args.includes('grep');
  return name.endsWith('grep') && args.some((argument, index) => (
    RECURSIVE_OPTION.test(argument) || (argument === 'recurse' && OPTION_BEFORE_RECURSE.test(args[index - 1]))
  ));
}

const isDirectory = (path) => {
  try {
    return statSync(path).isDirectory();
  } catch {
    return false;
  }
};

/** The directories that a search names. A search that names none reads the last directory of the command. */
function searchedDirectories(command, directories) {
  const simple = shellCommands(command.replaceAll('`', ';'));
  if (!/\bxargs\b/.test(command) && !LOOP_OVER_LIST.test(command) && !simple.some(isSearch)) return [];
  const named = simple.flatMap(([, ...args]) => args)
    .flatMap((word) => directories.map((directory) => resolve(directory, word)))
    .filter(isDirectory);
  return named.length ? named : [directories.at(-1)];
}

/** The paths that the globs of the commands match, and the files of the directories that they search. */
export function reachedPaths(commands, directories) {
  const budget = { left: MAX_ENTRIES };
  const globs = new Set(commands.flatMap((command) => command.split(GLOB_WORD_END).flatMap(globWords)).filter((word) => GLOB.test(word)));
  const matched = [...globs].flatMap((word) => directories.flatMap((directory) => expand(word, directory, budget)));
  const searched = new Set(commands.flatMap((command) => searchedDirectories(command, directories)));
  return [...matched, ...[...searched].flatMap((directory) => filesBelow(directory, budget))];
}
