import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';

/** The directory of the run that `.ai/runs/active` names, in `cwd` or the nearest directory above it, or null. */
export function activeRunDirectory(cwd) {
  const runs = join(cwd, '.ai', 'runs');
  const pointer = join(runs, 'active');
  if (existsSync(pointer)) return join(runs, readFileSync(pointer, 'utf8').trim());
  const parent = dirname(cwd);
  return parent === cwd ? null : activeRunDirectory(parent);
}
