const HEADER = /^\*\*\* (Add File|Update File|Delete File|Move to): (.+)$/;

const newHunk = (anchor = '') => ({ anchor, oldLines: [], newLines: [], isAtEnd: false });

function addHunkLine(hunks, line) {
  if (line.startsWith('@@')) {
    hunks.push(newHunk(line.slice(3).trimEnd()));
    return;
  }
  if (!hunks.length) hunks.push(newHunk());
  const hunk = hunks.at(-1);
  if (line.startsWith('*** End of File')) {
    hunk.isAtEnd = true;
    return;
  }
  if (!line.startsWith('+')) hunk.oldLines.push(line.slice(1));
  if (!line.startsWith('-')) hunk.newLines.push(line.slice(1));
}

/** Lists the files that an apply_patch text changes, as `{ action, path, newText }`. An edit also has its `hunks`. */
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
      current = { action, path, newText: '', ...(action === 'edit' && { hunks: [] }) };
      changes.push(current);
    } else if (line.trimEnd() === '*** End Patch') {
      current = null;
    } else if (current) {
      if (line.startsWith('+')) current.newText += `${line.slice(1)}\n`;
      if (current.hunks) addHunkLine(current.hunks, line);
    }
  }
  if (changes.length === 0) throw new Error('the patch names no file');
  return changes;
}

const indexOfLines = (lines, wanted, start) => lines.findIndex((_, index) => (
  index >= start && wanted.every((line, offset) => lines[index + offset] === line)
));

/** Gives the text of a file after the hunks of an update, with LF line endings, or null when a hunk does not match. */
export function applyHunks(text, hunks) {
  const lines = text.split(/\r?\n/);
  if (lines.at(-1) === '') lines.pop();
  let cursor = 0;
  for (const { anchor, oldLines, newLines, isAtEnd } of hunks) {
    if (anchor) {
      cursor = lines.indexOf(anchor, cursor) + 1;
      if (cursor === 0) return null;
    }
    // Codex adds a hunk that has no old lines at the end of the file.
    const index = oldLines.length
      ? indexOfLines(lines, oldLines, isAtEnd ? lines.length - oldLines.length : cursor)
      : lines.length;
    if (index === -1) return null;
    lines.splice(index, oldLines.length, ...newLines);
    cursor = index + newLines.length;
  }
  return `${lines.join('\n')}\n`;
}
