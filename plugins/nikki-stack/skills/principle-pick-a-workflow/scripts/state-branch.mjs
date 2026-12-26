// Usage, in the repository that has the run:
//   node state-branch.mjs save RUN [HANDOFF_FILE]
//   node state-branch.mjs restore RUN
//   node state-branch.mjs remove-state-commit
// RUN is the name of the run directory in .ai/runs/.
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const branchOf = (run) => `nikki-stack-state/${run}`;
const saveSubject = (run) => `state: save ${run}`;
const literalPattern = (text) => text.replace(/[\\.*^$[]/g, '\\$&');
const onlySavesOf = (run) => ['--no-show-signature', '--basic-regexp', `--grep=^${literalPattern(saveSubject(run))}$`];

const git = (args, options) => execFileSync('git', args, {
  encoding: 'utf8', maxBuffer: Infinity, stdio: ['ignore', 'pipe', 'inherit'], ...options,
});
const gitLine = (args, options) => git(args, options).trim();

/** Fetches the state branch and gives its commit, or null when the remote does not have it. */
function fetchState(run) {
  try {
    git(['fetch', '--quiet', 'origin', branchOf(run)], { stdio: 'pipe' });
  } catch {
    return null;
  }
  return gitLine(['rev-parse', 'FETCH_HEAD']);
}

/** Commits `paths` on top of `parent` with a temporary index, so that HEAD, the index, and the files do not change. */
function commitWithTemporaryIndex(paths, parent, message) {
  const directory = mkdtempSync(join(tmpdir(), 'nikki-stack-index-'));
  const env = { ...process.env, GIT_INDEX_FILE: join(directory, 'index') };
  try {
    if (parent) git(['read-tree', parent], { env });
    git(['add', '--force', '--all', '--', ...paths], { env });
    const tree = gitLine(['write-tree'], { env });
    return gitLine(['commit-tree', tree, ...(parent ? ['-p', parent] : []), '-m', message]);
  } finally {
    rmSync(directory, { recursive: true });
  }
}

function pushState(run) {
  try {
    git(['push', '--quiet', 'origin', `refs/heads/${branchOf(run)}`]);
    return true;
  } catch {
    return false;
  }
}

function save(run, handoffFile) {
  const paths = [`.ai/runs/${run}`, ...(handoffFile ? [handoffFile] : [])];
  const commit = commitWithTemporaryIndex(paths, fetchState(run), saveSubject(run));
  git(['update-ref', `refs/heads/${branchOf(run)}`, commit]);
  if (pushState(run)) return `Saved on the branch ${branchOf(run)}, and pushed.`;

  git(['add', '--force', '--all', '--', ...paths]);
  git(['commit', '--quiet', '-m', saveSubject(run), '--', ...paths]);
  return `The push of ${branchOf(run)} failed. Saved as the commit ${gitLine(['rev-parse', '--short', 'HEAD'])} on the current branch. It is not pushed.`;
}

/** The saves of the run, newest first, on its state branch and on every branch here. A failed push leaves an older state branch on the remote. */
function savesOf(run) {
  const fetched = fetchState(run);
  // A rebase of the work branch keeps the author date. For equal dates, --topo-order puts a later save before its parent.
  const saves = gitLine(['log', '--topo-order', '--format=%at %H', ...onlySavesOf(run), '--all', ...(fetched ? [fetched] : [])]);
  return saves.split('\n').filter(Boolean).sort((a, b) => Number.parseInt(b, 10) - Number.parseInt(a, 10)).map((save) => save.split(' ')[1]);
}

const handoffsSavedIn = (commit) => git(['diff-tree', '-r', '-z', '--root', '--no-commit-id', '--name-only', '--diff-filter=d', commit, '--', '.ai', ':!.ai/runs'])
  .split('\0').filter(Boolean);

function writeFilesOf(commit, paths) {
  execFileSync('tar', ['-xf', '-'], { input: git(['archive', commit, '--', ...paths], { encoding: 'buffer' }) });
}

function restore(run) {
  const saves = savesOf(run);
  if (!saves.length) throw new Error(`No state branch and no state: commit has the run ${run}.`);
  const [newest] = saves;
  writeFilesOf(newest, [`.ai/runs/${run}`]);
  // The state branch and the work branch can each have a handoff that the other does not have. Oldest first, so the newest version stays.
  for (const commit of saves.reverse()) {
    const handoffs = handoffsSavedIn(commit);
    if (handoffs.length) writeFilesOf(commit, handoffs);
  }
  return `Restored .ai/runs/${run} from the commit ${newest.slice(0, 7)}.`;
}

function removeStateCommit() {
  if (git(['diff', '--cached', '--name-only'])) throw new Error('There are staged changes. Commit or unstage them first.');
  const files = git(['ls-files', '-z', '.ai/runs', '.ai/.handoffs']).split('\0').filter(Boolean);
  if (!files.length) return 'Git tracks no run directory and no handoff file. Nothing to remove.';
  git(['rm', '--quiet', '--cached', '--', ...files]);
  git(['commit', '--quiet', '-m', 'state: remove the run directory and the handoff file']);
  return 'Removed the state from the current branch. The local files stay.';
}

const [action, run, handoffFile] = process.argv.slice(2);
const actions = {
  save: () => save(run, handoffFile),
  restore: () => restore(run),
  'remove-state-commit': removeStateCommit,
};
try {
  if (!actions[action] || (action !== 'remove-state-commit' && !run)) {
    throw new Error('Usage: state-branch.mjs save RUN [HANDOFF_FILE] | restore RUN | remove-state-commit');
  }
  process.chdir(gitLine(['rev-parse', '--show-toplevel']));
  console.log(actions[action]());
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
