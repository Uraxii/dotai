import { existsSync, realpathSync } from 'node:fs';
import { delimiter, isAbsolute, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const PLUGIN_DIRECTORY = fileURLToPath(new URL('.', import.meta.url));

export function isInside(parent, child) {
  const path = relative(parent, child);
  return path !== '..' && !path.startsWith(`..${sep}`) && !isAbsolute(path);
}

function isOfUser(entry, root) {
  if (!isAbsolute(entry) || isInside(root, resolve(entry))) return false;
  return !existsSync(entry) || !isInside(root, realpathSync(entry));
}

/** The `cwd` and `env` of `spawnSync`, with only the entries of PATH that are not in the project. */
export function userProgramOptions(root, env = {}) {
  const PATH = (process.env.PATH ?? '').split(delimiter).filter((entry) => isOfUser(entry, root)).join(delimiter);
  return { cwd: PLUGIN_DIRECTORY, env: { ...process.env, ...env, PATH } };
}
