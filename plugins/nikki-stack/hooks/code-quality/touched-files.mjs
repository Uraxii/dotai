// Finds the languages of the files that a tool call touched. It is a wide text search, not a shell parser:
// a language that the agent did not touch costs less than a touched one that is missed.
import { lstatSync, realpathSync, statSync } from 'node:fs';
import { homedir } from 'node:os';
import { extname, resolve } from 'node:path';
import { reachedPaths } from './file-search.mjs';
import { languageOf, languageOfName, shebangLanguage } from './rule-files.mjs';

const SHELL_TEXT_FIELD = /^(command|cmd|script)$/;
const PATH_FIELD = /path|file|glob/i;
const ONE_WORD = /^\S+$/;
const BRACE_EXTENSIONS = /\.\{([\w+-]+(?:,[\w+-]+)+)\}/g;
const WORD_END = /(?:[\s'"`;|&()<>=,:{}[\]$*?]|\\[ntr])+/;
const SHEBANG = /#![^\S\n]*[^'"`\\\n;|&<>]+/g;
const DIRECTORY_CHANGE = /(?:\b(?:cd|pushd|Set-Location)|\s-C)\s+(?:(?:--|-Path|-LiteralPath)\s+)?("[^"\n]*"|'[^'\n]*'|[^\s;&|()<>]+)/g;
const PATCH_HEADER = /^\*\*\* (?:\w+ File|Move to): (.+)$/gm;
// The lines of `git diff` and `grep -rn` that name a file which the command does not name.
const DIFF_LINE = /^\+\+\+ [a-z]\/([^\t\r\n]+)/gm;
const MATCH_LINE = /^((?:[A-Za-z]:)?[^:\r\n]+):/gm;
// `patch` names each file that it changes.
const PATCHED_LINE = /^(?:patching|checking) file '?([^'\r\n]+?)'?(?: \(.*\))?$/gm;
// `$PWD`, `${PWD}`, `$(pwd)`, and `~+`.
const WORKING_DIRECTORY = /\$PWD\b|\$\{PWD\}|\$\(\s*pwd(?:\s+-[LP])?\s*\)|~\+(?![\w-])/g;
const QUOTES_AND_ESCAPES = /["'\\]/g;
// shortcut: only so many files with no extension are read for a `#!` line; raise it if a script is missed.
const MAX_LOOKUPS = 200;

const words = (text) => text.replace(BRACE_EXTENSIONS, (match, list) => ` .${list.split(',').join(' .')} `)
  .split(WORD_END).map((word) => word.replace(/(?<!\.)\.+$/, '')).filter(Boolean);

const captures = (text, pattern) => [...text.matchAll(pattern)].map(([, capture]) => capture);

/** Gives each string in a tool input as `[fieldName, text]`. The items of a list have the name of the list. */
function stringFields(value, name = '') {
  if (typeof value === 'string') return [[name, value]];
  if (value === null || typeof value !== 'object') return [];
  return Object.entries(value).flatMap(([key, item]) => stringFields(item, Array.isArray(value) ? name : key));
}

/** The shell texts and the paths of a tool that no adapter reads. A prompt or other prose is not a path. */
function textsOfOtherTool(toolInput) {
  const fields = stringFields(toolInput);
  const others = fields.filter(([name]) => !SHELL_TEXT_FIELD.test(name));
  const paths = others
    .filter(([name, text]) => !text.includes('\n') && (ONE_WORD.test(text) || PATH_FIELD.test(name)))
    .flatMap(([, text]) => words(text));
  return {
    commands: fields.filter(([name]) => SHELL_TEXT_FIELD.test(name)).map(([, text]) => text),
    paths: [...paths, ...others.flatMap(([, text]) => captures(text, PATCH_HEADER))],
  };
}

/** The working directory, and each directory that a command goes to. */
function directoriesOf(commands, cwd) {
  const directories = [cwd];
  for (const target of commands.flatMap((command) => captures(command, DIRECTORY_CHANGE))) {
    const path = target.replace(/^(["'])(.*)\1$/, '$2').replace(/^~(?=\/|$)/, homedir());
    directories.push(resolve(directories.at(-1), path), resolve(cwd, path));
  }
  return [...new Set(directories)];
}

/** The file that a link points to, or the path itself. */
function linkTarget(path) {
  try {
    return lstatSync(path).isSymbolicLink() ? realpathSync(path) : path;
  } catch {
    return path;
  }
}

const isFile = (path) => {
  try {
    return statSync(path).isFile();
  } catch {
    return false;
  }
};

function languagesOfFiles(paths) {
  let lookups = 0;
  return paths.map((path) => {
    const named = languageOfName(path);
    if (named || extname(path) || !isFile(path)) return named;
    lookups += 1;
    return lookups > MAX_LOOKUPS ? null : languageOf(path);
  });
}

function searchTexts({ tool, toolInput, response, cwd }) {
  const texts = tool.kind === 'shell' ? { commands: [tool.command], paths: [] } : textsOfOtherTool(toolInput);
  const commands = texts.commands.map((command) => command.replace(WORKING_DIRECTORY, '.'));
  // A shell joins the parts of `"a""b"`, so the words are also read with no quote and no backslash.
  const readings = [...commands, ...commands.map((command) => command.replace(QUOTES_AND_ESCAPES, ''))];
  const result = response ?? '';
  const resultNames = [DIFF_LINE, MATCH_LINE, PATCHED_LINE].flatMap((pattern) => captures(result, pattern));
  const named = [...new Set([...readings.flatMap(words), ...texts.paths, ...resultNames])];
  const shebangs = commands.flatMap((command) => command.match(SHEBANG) ?? []).map(shebangLanguage);
  const directories = directoriesOf(commands, cwd);
  const resolved = named.map((word) => word.replace(/^~(?=\/|$)/, homedir()))
    .flatMap((word) => directories.map((directory) => resolve(directory, word)));
  const paths = [...new Set([...resolved, ...reachedPaths(readings, directories)].map(linkTarget))];
  return { languages: [...named.map(languageOfName), ...languagesOfFiles(paths), ...shebangs], paths, directories };
}

/**
 * Takes the normal event of a tool call. Gives the languages that it touched, and for a tool that is not
 * a file tool also the paths that its texts can name and the directories that they can be in.
 */
export function touchedFiles(event) {
  const { kind, path, fileChanges } = event.tool;
  let found;
  if (kind === 'read') found = { languages: [languageOf(path)], paths: [], directories: [] };
  else if (kind === 'edit') found = { languages: fileChanges.map((change) => languageOf(change.path)), paths: [], directories: [] };
  else found = searchTexts(event);
  return { ...found, languages: new Set(found.languages.filter(Boolean)) };
}
