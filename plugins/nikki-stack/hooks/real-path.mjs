import { existsSync, realpathSync } from 'node:fs';
import { basename, dirname, join } from 'node:path';

// realpath of the part that exists. `.native` applies `..` after a symlink, as the kernel does.
export const realPath = (path) => (
  existsSync(path) ? realpathSync.native(path) : join(realPath(dirname(path)), basename(path))
);
