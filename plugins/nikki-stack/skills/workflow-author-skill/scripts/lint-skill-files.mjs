#!/usr/bin/env node
// Checks skill, agent, and workflow files.
// Usage: node lint-skill-files.mjs <file or directory>...
// Exit code: 0 no problem, 1 problems, 2 nothing to check.
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { basename, dirname, join, relative, resolve } from 'node:path';

const AGENT_DIRECTORIES = ['agents', 'agent-roles'];
const NAMED_FILE =
  /`((?:\.\.?|scripts|references|workflows|examples|assets)\/[^`\s]*[^`\s/])`/g;
const LINK = /\]\(<?([^)>\s]+)/g;
const PLACEHOLDER = /[<>*{}$]/;
const NOT_LOCAL = /^([a-z][a-z+.-]*:|\/|#)/i;
const BLOCK_START = /^([>|][-+]?|'''|""")$/;

function fileType(path) {
  if (basename(path) === 'SKILL.md') return 'skill';
  const parents = [dirname(path), dirname(dirname(path))].map((p) => basename(p));
  const isAgent = parents.some((name) => AGENT_DIRECTORIES.includes(name));
  if (path.endsWith('.toml')) return isAgent ? 'codex-agent' : null;
  if (path.endsWith('.md')) return isAgent ? 'agent' : 'markdown';
  return null;
}

function filesUnder(path) {
  if (!statSync(path).isDirectory()) return [path];
  return readdirSync(path, { recursive: true }).sort().map((name) => join(path, name));
}

// shortcut: a line match, not a parser; use one if a check needs nested keys.
function keyValue(text, key) {
  const lines = text.split(/\r?\n/);
  const start = new RegExp(`^${key}\\s*[:=]\\s*(.*)$`);
  const index = lines.findIndex((line) => start.test(line));
  if (index === -1) return '';
  const value = lines[index].match(start)[1].trim();
  const content = BLOCK_START.test(value) ? lines[index + 1] ?? '' : value;
  return content.trim().replace(/^["']+|["']+$/g, '');
}

function keyProblems(path, type, text) {
  if (type === 'markdown') return [];
  const isToml = type === 'codex-agent';
  const head = isToml ? text : text.match(/^---\r?\n([\s\S]*?)\r?\n---/)?.[1] ?? '';
  const keys = ['name', 'description', ...(isToml ? ['developer_instructions'] : [])];
  const problems = keys
    .filter((key) => !keyValue(head, key))
    .map((key) => `1: keys: ${key} is missing or empty`);
  const name = keyValue(head, 'name');
  const directory = basename(dirname(path));
  if (type === 'skill' && name && name !== directory) {
    problems.push(`1: keys: name is "${name}", but the directory is "${directory}"`);
  }
  return problems;
}

function pathProblems(path, text) {
  const here = dirname(path);
  const problems = [];
  let inFence = false;
  text.split(/\r?\n/).forEach((line, index) => {
    if (/^\s*(```|~~~)/.test(line)) inFence = !inFence;
    if (inFence) return;
    const check = (rule, target, bases) => {
      if (PLACEHOLDER.test(target) || NOT_LOCAL.test(target)) return;
      const file = target.split('#')[0].replaceAll('%20', ' ');
      if (bases.some((base) => existsSync(resolve(base, file)))) return;
      problems.push(`${index + 1}: ${rule}: ${file} does not exist`);
    };
    for (const [, target] of line.matchAll(NAMED_FILE)) {
      check('files', target, [here, dirname(here)]);
    }
    for (const [, target] of line.replace(/`[^`]*`/g, '').matchAll(LINK)) {
      check('links', target, [here]);
    }
  });
  return problems;
}

function main(paths) {
  const missing = paths.filter((path) => !existsSync(path));
  if (paths.length === 0 || missing.length > 0) {
    console.error(missing.length > 0
      ? `Path not found: ${missing.join(', ')}`
      : 'Usage: node lint-skill-files.mjs <file or directory>...');
    return 2;
  }
  const files = paths.flatMap((path) => filesUnder(resolve(path))).filter(fileType);
  if (files.length === 0) {
    console.error('No skill, agent, or workflow file found.');
    return 2;
  }
  let count = 0;
  for (const path of files) {
    const text = readFileSync(path, 'utf8');
    const problems = [...keyProblems(path, fileType(path), text), ...pathProblems(path, text)];
    for (const problem of problems) console.log(`${relative('.', path)}:${problem}`);
    count += problems.length;
  }
  console.log(`${files.length} files checked, ${count} problems`);
  return count > 0 ? 1 : 0;
}

process.exitCode = main(process.argv.slice(2));
