const HEADER = /^\*\*\* (Add File|Update File|Delete File|Move to): (.+)$/;

/** Lists the files that an apply_patch text changes, as `{ action, path, newText }`. */
export function fileChangesInPatch(patch) {
  const changes = [];
  let current = null;
  for (const line of patch.split(/\r?\n/)) {
    // apply_patch permits spaces before a header, except in an update, where a space starts a context line.
    const [, keyword, path] = HEADER.exec(current?.action === 'edit' ? line.trimEnd() : line.trim()) ?? [];
    if (keyword === 'Move to') {
      changes.splice(-1, 0, { action: 'delete', path: current.path, newText: '' });
      current.path = path;
    } else if (keyword) {
      const action = { 'Add File': 'write', 'Update File': 'edit', 'Delete File': 'delete' }[keyword];
      current = { action, path, newText: '' };
      changes.push(current);
    } else if (line.trimEnd() === '*** End Patch') {
      current = null;
    } else if (current && line.startsWith('+')) {
      current.newText += `${line.slice(1)}\n`;
    }
  }
  if (changes.length === 0) throw new Error('the patch names no file');
  return changes;
}
