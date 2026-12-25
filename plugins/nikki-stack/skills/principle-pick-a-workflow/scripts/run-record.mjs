// Usage, in the repository that has the run:
//   node run-record.mjs start --workflow NAME --name SHORT_NAME --tier TIER --reason TEXT [--session ID] [STAGE | 'STAGE, skip: REASON']...
//   node run-record.mjs next STAGE RESULT [--skip | --redo EARLIER_STAGE]
//   node run-record.mjs save-output AGENT [--agent-id ID]
// `next` closes the running STAGE and opens the next one. `save-output` reads the text from stdin, or the last
// message of a Claude Code agent from its transcript.
import { execFileSync } from 'node:child_process';
import { appendFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { basename, join } from 'node:path';
import { parseArgs } from 'node:util';

const RUNS = join('.ai', 'runs');
const ACTIVE = join(RUNS, 'active');
const STAGES_WITHOUT_AGENT = new Set([
  'Intake', 'Clarify', 'Plan', 'Commit', 'Split', 'Publish', 'Answer', 'State the question', 'Show the result',
  'Prepare the branch', 'Write the body', 'Open',
]);

const git = (...args) => execFileSync('git', args, { encoding: 'utf8' }).trim();
const now = () => new Date().toLocaleString('sv-SE');
const isRunning = ({ state }) => state === 'running';

function activeRun() {
  if (!existsSync(ACTIVE)) throw new Error('No run is active. Use start first.');
  const directory = join(RUNS, readFileSync(ACTIVE, 'utf8').trim());
  return { directory, record: JSON.parse(readFileSync(join(directory, 'run.json'), 'utf8')) };
}

const writeRecord = (directory, record) => writeFileSync(join(directory, 'run.json'), `${JSON.stringify(record, null, 2)}\n`);

function nextDirectoryName(directory, stageName) {
  const numbers = readdirSync(directory).map((name) => Number(/^(\d\d)-/.exec(name)?.[1] ?? 0));
  const number = String(Math.max(0, ...numbers) + 1).padStart(2, '0');
  return `${number}-${stageName.toLowerCase().replaceAll(' ', '-')}`;
}

/** Opens the first pending stage and tells which one it is. */
function openStage(directory, record) {
  const stage = record.stages.find(({ state }) => state === 'pending');
  if (!stage) return null;
  stage.state = 'running';
  if (STAGES_WITHOUT_AGENT.has(stage.name)) return `Running: ${stage.name}`;
  stage.directory = nextDirectoryName(directory, stage.name);
  const stageDirectory = join(directory, stage.directory);
  mkdirSync(stageDirectory);
  return `Running: ${stage.name}, in ${stageDirectory}`;
}

function start(stageArguments, { workflow, name, tier, reason, session }) {
  if (!workflow || !name || !tier || !reason) throw new Error('start needs --workflow, --name, --tier, and --reason.');
  const plan = stageArguments.map((argument) => {
    const [, stageName, skipReason] = /^(.+?)(?:, skip: (.+))?$/.exec(argument);
    return { stageName, skipReason };
  });
  const run = `${now().slice(0, 16).replace(' ', '-').replace(':', '')}-${workflow}-${name}`;
  const directory = join(RUNS, run);
  mkdirSync(RUNS, { recursive: true });
  mkdirSync(directory);
  const record = {
    workflow,
    tier,
    tierReason: reason,
    sessionId: session ?? null,
    branch: git('branch', '--show-current'),
    stateBranch: null,
    stages: plan.map(({ stageName, skipReason }) => ({ name: stageName, state: skipReason ? 'skipped' : 'pending' })),
  };
  const opened = openStage(directory, record);
  writeRecord(directory, record);
  const tasks = plan.map(({ stageName, skipReason }) => `- [ ] ${stageName}${skipReason ? `, \`skip: ${skipReason}\`` : ''}\n`);
  writeFileSync(join(directory, 'tasks.md'), tasks.join(''));
  writeFileSync(join(directory, 'stages.log'), '');
  writeFileSync(ACTIVE, `${run}\n`);
  return [`Run: ${directory}`, opened].filter(Boolean).join('\n');
}

/** Changes the line that `find` gives. A plan can have the same stage two times. */
function setTask(directory, find, text) {
  const path = join(directory, 'tasks.md');
  const lines = readFileSync(path, 'utf8').split('\n');
  const index = find(lines);
  if (index === -1) return;
  lines[index] = text;
  writeFileSync(path, lines.join('\n'));
}
const firstOpen = (name) => (lines) => lines.indexOf(`- [ ] ${name}`);
const lastDone = (name) => (lines) => lines.lastIndexOf(`- [x] ${name}`);

function next([name, result], { skip, redo }) {
  if (!name || !result) throw new Error('next needs the name of the running stage and its result in one sentence.');
  const { directory, record } = activeRun();
  const { stages } = record;
  const index = stages.findIndex(isRunning);
  if (stages[index]?.name !== name) throw new Error(`${name} is not the running stage. Running: ${stages[index]?.name ?? 'none'}.`);

  const stageLine = `${name} (${index + 1}/${stages.length}): ${skip ? 'skipped. ' : ''}${result}`;
  if (redo) {
    const first = stages.slice(0, index + 1).findLastIndex((stage) => stage.name === redo);
    if (first === -1) throw new Error(`${redo} is not an earlier stage of this run.`);
    const again = stages.slice(first, index + 1).filter(({ state }) => state !== 'skipped');
    for (const stage of again.filter(({ state }) => state === 'done')) setTask(directory, lastDone(stage.name), `- [ ] ${stage.name}`);
    stages[index].state = 'failed';
    stages.splice(index + 1, 0, ...again.map((stage) => ({ name: stage.name, state: 'pending' })));
  } else {
    stages[index].state = skip ? 'skipped' : 'done';
    setTask(directory, firstOpen(name), skip ? `- [ ] ${name}, \`skip: ${result}\`` : `- [x] ${name}`);
  }
  const opened = openStage(directory, record);
  writeRecord(directory, record);
  appendFileSync(join(directory, 'stages.log'), `${now().slice(11, 16)} ${stageLine}\n`);
  if (!opened) rmSync(ACTIVE);
  return `${stageLine}\n${opened ?? 'The run is complete. No run is active.'}`;
}

function lastAgentMessage(agentId) {
  const projects = join(process.env.CLAUDE_CONFIG_DIR ?? join(homedir(), '.claude'), 'projects');
  const transcript = readdirSync(projects, { recursive: true }).find((path) => basename(path) === `agent-${agentId}.jsonl`);
  if (!transcript) throw new Error(`No Claude Code transcript has the agent ID ${agentId}.`);
  const messages = readFileSync(join(projects, transcript), 'utf8').split('\n').filter(Boolean)
    .map((line) => JSON.parse(line))
    .filter(({ type }) => type === 'assistant')
    // In some modes an agent returns its output with the SubagentHandback tool, not as text.
    .map(({ message }) => message.content.map((block) => (
      block.name === 'SubagentHandback' ? block.input.message : block.text ?? '')).join(''));
  return messages.findLast(Boolean) ?? '';
}

function saveOutput([agent], { 'agent-id': agentId }) {
  if (!agent) throw new Error('save-output needs the name of the agent.');
  const { directory, record } = activeRun();
  const stage = record.stages.find(isRunning);
  if (!stage?.directory) throw new Error(`The running stage has no directory. Running: ${stage?.name ?? 'none'}.`);
  const text = agentId ? lastAgentMessage(agentId) : readFileSync(0, 'utf8');
  if (!text.trim()) throw new Error('There is no text to save. Give it on stdin, or give --agent-id.');
  const pathOf = (suffix) => join(directory, stage.directory, `output-${agent}${suffix}.md`);
  let path = pathOf('');
  for (let count = 2; existsSync(path); count += 1) path = pathOf(`-${count}`);
  writeFileSync(path, text);
  return `Saved: ${path}`;
}

const commands = { start, next, 'save-output': saveOutput };
const text = { type: 'string' };
try {
  const { positionals: [command, ...args], values } = parseArgs({
    allowPositionals: true,
    options: {
      workflow: text, name: text, tier: text, reason: text, session: text,
      skip: { type: 'boolean' }, redo: text, 'agent-id': text,
    },
  });
  if (!Object.hasOwn(commands, command ?? '')) throw new Error('Usage: run-record.mjs start | next | save-output. See the first lines of the script.');
  process.chdir(git('rev-parse', '--show-toplevel'));
  console.log(commands[command](args, values));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
