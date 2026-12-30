import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { dirname, isAbsolute, join, relative, resolve, sep } from 'node:path';
import { realPath } from '../real-path.mjs';
import { shown } from '../shown-text.mjs';

export const profiles = ['standard', 'strict'];

const PRODUCT_ROLES = ['programmer', 'skill-writer'];
const ROLES = [...PRODUCT_ROLES, 'architect', 'critic', 'diagnoser', 'explorer', 'reviewer', 'security-reviewer', 'verifier'];
const SHOWN_PATH_CHARACTERS = 400;

/** The checkouts that can hold a run: that of cwd, and the main one of a linked worktree. */
function checkouts(cwd) {
  let root = cwd;
  while (!existsSync(join(root, '.git'))) {
    if (root === dirname(root)) return [cwd];
    root = dirname(root);
  }
  const link = join(root, '.git');
  if (!statSync(link).isFile()) return [root];
  const main = /^gitdir: (.+)[/\\]\.git[/\\]worktrees[/\\][^/\\]+\s*$/.exec(readFileSync(link, 'utf8'))?.[1];
  return main ? [root, resolve(root, main)] : [root];
}

/** The folder of the role with the highest number in the active run, or null. */
function newestFolder(runs, folderName) {
  try {
    const run = join(runs, readFileSync(join(runs, 'active'), 'utf8').trim());
    const newest = readdirSync(run).filter((name) => folderName.test(name))
      .sort((a, b) => parseInt(a, 10) - parseInt(b, 10)).at(-1);
    return newest ? join(run, newest) : null;
  } catch {
    return null;
  }
}

export function run({ agentRole, cwd, tool }) {
  if (!ROLES.includes(agentRole)) return null;
  const runDirectories = checkouts(cwd).map((checkout) => join(checkout, '.ai', 'runs'));
  const realRunDirectories = runDirectories.map(realPath);
  const folderName = new RegExp(`^\\d+-${agentRole}$`);
  const changesProduct = PRODUCT_ROLES.includes(agentRole);
  const allowed = (path) => {
    const real = realPath(path);
    const fromRuns = realRunDirectories.map((runs) => relative(runs, real))
      .find((from) => from.split(sep)[0] !== '..' && !isAbsolute(from));
    if (fromRuns === undefined) return changesProduct;
    const [, folder, ...inFolder] = fromRuns.split(sep);
    return inFolder.length > 0 && folderName.test(folder);
  };
  const denied = (tool.fileChanges ?? []).find(({ path }) => !allowed(path));
  if (!denied) return null;

  const shownPath = (path) => shown(path, SHOWN_PATH_CHARACTERS);
  const runs = runDirectories.find((directory) => existsSync(join(directory, 'active'))) ?? runDirectories[0];
  const folder = newestFolder(runs, folderName);
  const advice = folder
    ? `${changesProduct ? 'In .ai/runs/, write' : 'Write'} only in "${shownPath(folder)}/".`
    : `Your folder has the form "${shownPath(runs)}/<run>/<number>-${agentRole}/", and the hook finds none in an active run. Report this, and do not write in a different place.`;
  return { deny: `Blocked: the ${agentRole} agent cannot edit "${shownPath(denied.path)}". ${advice}` };
}
