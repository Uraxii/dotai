// Reads the rule files of the user, .claude/hookify.<name>.local.md, in the ECC hookify format.
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

export const profiles = ['minimal', 'standard', 'strict'];

const RULE_FILE = /^hookify\..+\.local\.md$/;

function readRule(path) {
  const [, header, message] = /^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/.exec(readFileSync(path, 'utf8')) ?? [];
  const fields = Object.fromEntries([...(header ?? '').matchAll(/^(\w+):[ \t]*(.*?)[ \t\r]*$/gm)]
    .map(([, key, value]) => [key, value.replace(/^(['"])(.*)\1$/, '$2')]));
  if (!fields.pattern || !message.trim()) throw new Error('it needs a pattern and a message');
  return { ...fields, message: message.trim(), pattern: new RegExp(fields.pattern, 'i') };
}

function readRules(directory) {
  if (!existsSync(directory)) return [];
  return readdirSync(directory).filter((name) => RULE_FILE.test(name)).flatMap((name) => {
    try {
      return [readRule(join(directory, name))];
    } catch (error) {
      console.error(`nikki-stack: the rule file ${name} is ignored: ${error.message}`);
      return [];
    }
  });
}

function matchTarget({ tool, prompt }) {
  if (!tool) return { event: 'prompt', texts: [prompt ?? ''] };
  if (tool.kind === 'shell') return { event: 'bash', texts: [tool.command] };
  return { event: 'file', texts: (tool.fileChanges ?? []).flatMap(({ path, newText }) => [path, newText ?? '']) };
}

export function run(normalEvent) {
  const { event, texts } = matchTarget(normalEvent);
  const matches = readRules(join(process.env.CLAUDE_PROJECT_DIR || normalEvent.cwd, '.claude'))
    .filter((rule) => rule.enabled !== 'false' && [event, 'all'].includes(rule.event) && texts.some((text) => rule.pattern.test(text)));
  const textOf = (rules) => rules.map(({ name, message }) => `[${name}] ${message}`).join('\n\n');

  const blocks = matches.filter(({ action }) => action === 'block');
  if (blocks.length && normalEvent.type === 'pre-tool') return { deny: textOf(blocks) };
  return matches.length ? { context: textOf(matches) } : null;
}
