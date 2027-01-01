// Starts each example hook as each harness does, with the command of its wiring file.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, readFileSync, symlinkSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { describe, test } from 'node:test';
import { harnessCall, PLUGIN_ROOT, readOutcome, temporaryDirectory } from './harness-calls.mjs';

// CHANGE: the hook IDs, then the commands, files, and guidance IDs of the tests below.
const GUARD = 'example:guard-command';
const STOP_EDIT = 'example:stop-edit';
const FILE_RULES = 'example:file-rules';

const HARNESSES = ['claude', 'codex', 'copilot', 'devin'];
const NATIVE_EVENTS = {
  'session-start': ['SessionStart', 'sessionStart'],
  'pre-tool': ['PreToolUse', 'preToolUse'],
  'post-tool': ['PostToolUse', 'postToolUse'],
  'post-tool-failure': ['PostToolUseFailure', 'postToolUseFailure'],
};
// Codex and Devin cannot ask the user, so the question is a stop.
const ASK = { claude: 'ask', codex: 'deny', copilot: 'ask', devin: 'deny' };
const hasOpengrep = spawnSync('opengrep', ['--version']).status === 0;
// A plugin can take only some of the examples. The tests of the others are skipped.
const needs = (hookId) => ({
  skip: !existsSync(`${PLUGIN_ROOT}/hooks/logic/${hookId.replace(':', '-')}.mjs`) && `no logic file for ${hookId}`,
});

/** The one wired command of a hook for an event, with its matcher. */
function wiringOf(root, harness, event, hookId) {
  const wiringFile = harness === 'devin' ? 'hooks.json' : `hooks/${harness}-hooks.json`;
  const file = JSON.parse(readFileSync(`${root}/${wiringFile}`, 'utf8'));
  const [name, copilotName] = NATIVE_EVENTS[event];
  const entries = harness === 'copilot'
    ? file.hooks[copilotName].map(({ matcher, bash, powershell }) => ({ matcher, command: bash, powershell }))
    : (file.hooks ?? file)[name].flatMap(({ matcher, hooks }) => hooks.map(({ command }) => ({ matcher, command })));
  const found = entries.filter(({ command }) => command.includes(`${harness} ${event} ${hookId}`));
  assert.equal(found.length, 1, `${harness} ${event} ${hookId}`);
  if (harness === 'copilot') assert.ok(found[0].powershell.includes(`${harness} ${event} ${hookId}`));
  return found[0];
}

/** A project, a new session, and a function that sends a tool call to a hook as a harness does. */
function startSession(t, harness, { root = PLUGIN_ROOT, path = process.env.PATH } = {}) {
  const project = temporaryDirectory(t);
  const state = temporaryDirectory(t);
  mkdirSync(join(project, '.git'));

  const start = (event, hookId, input) => {
    const { matcher, command } = wiringOf(root, harness, event, hookId);
    const toolName = input.tool_name ?? input.toolName;
    if (matcher && toolName) assert.match(toolName, new RegExp(`^(?:${matcher})$`));
    const rootVariable = harness === 'claude' ? 'CLAUDE_PLUGIN_ROOT' : 'PLUGIN_ROOT';
    const result = spawnSync('/bin/sh', ['-c', command], {
      input: JSON.stringify(input),
      encoding: 'utf8',
      cwd: project,
      env: { PATH: path, TMPDIR: state, [rootVariable]: root },
    });
    assert.equal(result.status, 0, result.stderr);
    // The IDs are for a log. No harness gets them.
    assert.doesNotMatch(result.stdout, /guidanceIds/);
    return { ...readOutcome(result.stdout), stderr: result.stderr };
  };
  const call = (event, hookId, action) => start(event, hookId, harnessCall(harness, { cwd: project, ...action }));
  const writeFile = (name, content) => {
    const file = join(project, name);
    mkdirSync(dirname(file), { recursive: true });
    writeFileSync(file, content);
    return { kind: 'write', path: file, content };
  };
  return { start, call, writeFile };
}

const posix = { skip: process.platform === 'win32' && 'the commands are started with sh' };

for (const harness of HARNESSES) {
  describe(harness, posix, () => {
    const shell = (session, command) => session.call('pre-tool', GUARD, { kind: 'shell', command });

    test('a destroy command stops one time, then asks the user', needs(GUARD), (t) => {
      const session = startSession(t, harness);
      const first = shell(session, 'terraform -chdir=infra destroy');
      assert.equal(first.decision, 'deny');
      assert.match(first.text, /\[example\.terraform-destroy\]/);
      const second = shell(session, 'sudo terraform destroy');
      assert.equal(second.decision, ASK[harness]);
      assert.doesNotMatch(second.text, /\[example\.terraform-destroy\]/);
      for (const command of [
        'sudo -u deploy terraform apply -destroy',
        'sudo -u deploy bash -c "terraform destroy"',
        `docker exec ci sh -c "bash -c 'terraform destroy'"`,
        'terraform apply -destroy=1',
      ]) {
        assert.equal(shell(session, command).decision, ASK[harness], command);
      }
    });

    test('a command that skips the review stops each time', needs(GUARD), (t) => {
      const session = startSession(t, harness);
      for (const command of [
        'terraform apply -auto-approve',
        'terraform -chdir=infra destroy --auto-approve',
        'sudo -u deploy bash -c "terraform apply -auto-approve"',
        'docker exec ci sh -c "terraform apply -auto-approve"',
        'terraform apply -auto-approve=1',
        'terraform apply -auto-approve=t',
        'terraform apply -auto-approve=TRUE',
      ]) {
        const { decision, text } = shell(session, command);
        assert.equal(decision, 'deny', command);
        assert.match(text, /\[example\.terraform-auto-approve\]/);
      }
    });

    test('a command in a substitution is found, also in quotes', needs(GUARD), (t) => {
      const session = startSession(t, harness);
      for (const command of [
        'out="$(terraform destroy -auto-approve 2>&1)"',
        'echo `terraform apply -auto-approve`',
        'echo "$(echo "$(terraform apply -auto-approve)")"',
        'echo "`echo $(terraform apply -auto-approve)`"',
        'terraform apply -var "at=$(date)" -auto-approve',
      ]) {
        assert.equal(shell(session, command).decision, 'deny', command);
      }
      assert.equal(shell(session, 'echo "$(terraform destroy)"').decision, 'deny');
      for (const command of ['echo "`terraform destroy`"', 'x="$(cat "$(terraform destroy)")"']) {
        assert.equal(shell(session, command).decision, ASK[harness], command);
      }
      assert.equal(shell(session, 'echo "$(terraform plan -destroy)"').decision, 'pass');
    });

    test('a quoted substitution opener hides no command', needs(GUARD), (t) => {
      for (const command of [
        `grep '$(' deploy.sh && terraform destroy -auto-approve && echo ':)'`,
        "echo 'a ` b' && terraform apply -auto-approve && echo 'c ` d'",
        "grep '`' a.md; terraform apply -auto-approve; grep '`' b.md",
      ]) {
        assert.equal(shell(startSession(t, harness), command).decision, 'deny', command);
      }
      for (const command of [
        `grep -c '$(' main.sh; terraform destroy; grep -c ')' main.sh`,
        'echo "\\`" ; terraform destroy ; echo "\\`"',
      ]) {
        const session = startSession(t, harness);
        assert.match(shell(session, command).text, /\[example\.terraform-destroy\]/, command);
        assert.equal(shell(session, command).decision, ASK[harness], command);
      }
    });

    test('a command of more than 10,000 characters is asked about, not read', needs(GUARD), (t) => {
      const session = startSession(t, harness);
      assert.equal(shell(session, `echo ${'a'.repeat(9_995)}`).decision, 'pass');
      const { decision, text } = shell(session, `cat <<EOF${'\n'.repeat(10_000)}x\nterraform destroy`);
      assert.equal(decision, ASK[harness]);
      assert.match(text, /too long/);
    });

    test('a safe command passes', needs(GUARD), (t) => {
      const session = startSession(t, harness);
      for (const command of ['terraform plan -destroy', 'terraform apply tfplan', 'terraform apply -auto-approve=false tfplan', 'echo "terraform destroy"']) {
        assert.equal(shell(session, command).decision, 'pass', command);
      }
    });

    test('with the guidance folder deleted, a guard still stops and asks', needs(GUARD), (t) => {
      const root = temporaryDirectory(t);
      cpSync(`${PLUGIN_ROOT}/hooks`, `${root}/hooks`, { recursive: true, filter: (source) => !source.endsWith('guidance') });
      cpSync(`${PLUGIN_ROOT}/hooks.json`, `${root}/hooks.json`);
      const session = startSession(t, harness, { root });
      const always = shell(session, 'terraform apply -auto-approve');
      assert.equal(always.decision, 'deny');
      assert.match(always.text, /with no review/);
      assert.match(always.stderr, /no guidance files/);
      assert.equal(shell(session, 'terraform destroy').decision, ASK[harness]);
    });

    test('the first edit of a CI workflow stops one time', needs(STOP_EDIT), (t) => {
      const session = startSession(t, harness);
      const workflow = session.writeFile('.github/workflows/ci.yml', 'on: push\n');
      const first = session.call('pre-tool', STOP_EDIT, workflow);
      assert.equal(first.decision, 'deny');
      assert.match(first.text, /\[example\.ci-workflow\]/);
      assert.equal(session.call('pre-tool', STOP_EDIT, workflow).decision, 'pass');
      assert.equal(session.call('pre-tool', STOP_EDIT, session.writeFile('ci.yml', 'a: 1\n')).decision, 'pass');
    });

    test('a file gets its rule one time, and again after a compaction', needs(FILE_RULES), (t) => {
      const session = startSession(t, harness);
      const written = session.writeFile('app.py', 'x = 1\n');
      // Codex does not report reads.
      const action = harness === 'codex' ? written : { kind: 'read', path: written.path };
      const first = session.call('post-tool', FILE_RULES, action);
      assert.equal(first.decision, 'context');
      assert.match(first.text, /\[example\.python\.log-not-print\]/);
      assert.equal(session.call('post-tool', FILE_RULES, action).decision, 'pass');
      session.start('session-start', FILE_RULES, { session_id: 's1', sessionId: 's1', source: 'compact' });
      assert.match(session.call('post-tool', FILE_RULES, action).text, /\[example\.python\.log-not-print\]/);
    });

    test('a written file that breaks a rule gets the correction', needs(FILE_RULES), (t) => {
      const session = startSession(t, harness);
      const { decision, text } = session.call('post-tool', FILE_RULES, session.writeFile('app.py', 'x = 1\nbreakpoint()\n'));
      // The correction is advice, not a block.
      assert.equal(decision, 'context');
      assert.match(text, /\[example\.python\.no-breakpoint\][^]*Correct the ones that you wrote, and report the others[^]*app\.py:2/);
    });

    test('a shell command that names a file of its type gets the rule', needs(FILE_RULES), (t) => {
      for (const command of [
        "cat > app.py <<'EOF'\nx = 1\nEOF",
        'sed -i s/a/b/ src/app.py',
        "grep -rn retry --include='*.py' .",
        'python3 -c "open(\'out.py\', \'w\')"',
      ]) {
        const { decision, text } = startSession(t, harness).call('post-tool', FILE_RULES, { kind: 'shell', command });
        assert.equal(decision, 'context', command);
        assert.match(text, /\[example\.python\.log-not-print\]/, command);
      }
      const session = startSession(t, harness);
      for (const command of ['git status', 'cat notes.txt', 'echo python']) {
        assert.equal(session.call('post-tool', FILE_RULES, { kind: 'shell', command }).decision, 'pass', command);
      }
    });

    test('a file outside the project or in an excluded folder gets the rule, and no checker', needs(FILE_RULES), (t) => {
      const content = 'x = 1\nbreakpoint()\n';
      const outside = join(temporaryDirectory(t), 'app.py');
      writeFileSync(outside, content);
      for (const inExcludedFolder of [false, true]) {
        const session = startSession(t, harness);
        const written = inExcludedFolder
          ? session.writeFile('node_modules/pkg/app.py', content)
          : { kind: 'write', path: outside, content };
        const { text } = session.call('post-tool', FILE_RULES, written);
        assert.match(text, /\[example\.python\.log-not-print\]/);
        assert.doesNotMatch(text, /no-breakpoint|check-failed/);
      }
    });

    // Codex does not tell a hook that a call failed, so its other shell test covers it.
    test('a failed shell command also gets the rule', { skip: needs(FILE_RULES).skip || (harness === 'codex' && 'Codex does not report a failure') }, (t) => {
      const session = startSession(t, harness);
      const failure = { claude: { error: 'exit code 1' }, copilot: { error: { message: 'failed' } }, devin: { tool_response: { success: false } } };
      const input = harnessCall(harness, { kind: 'shell', command: 'python3 app.py' });
      const event = harness === 'devin' ? 'post-tool' : 'post-tool-failure';
      const { text } = session.start(event, FILE_RULES, { ...input, ...failure[harness] });
      assert.match(text, /\[example\.python\.log-not-print\]/);
    });

    test('a missing checker gives a note', needs(FILE_RULES), (t) => {
      const bin = temporaryDirectory(t);
      symlinkSync(process.execPath, join(bin, 'node'));
      const session = startSession(t, harness, { path: bin });
      const { text } = session.call('post-tool', FILE_RULES, session.writeFile('app.py', 'x = 1\n'));
      assert.match(text, /\[check-failed\.opengrep\] opengrep did not check app\.py \(opengrep not installed\)/);
    });

    test('Opengrep finds a request with no timeout', { skip: needs(FILE_RULES).skip || (!hasOpengrep && 'opengrep not installed') }, (t) => {
      const session = startSession(t, harness);
      const written = session.writeFile('get.py', 'import requests\nrequests.get("https://example.com")\n');
      const { text } = session.call('post-tool', FILE_RULES, written);
      assert.match(text, /\[example\.python\.request-timeout\][^]*get\.py:2/);
    });
  });
}

// Only Codex, Copilot, and Devin send a patch of many files.
test('a missing checker gives a note also for a patch of 110 files', { skip: posix.skip || needs(FILE_RULES).skip }, (t) => {
  const bin = temporaryDirectory(t);
  symlinkSync(process.execPath, join(bin, 'node'));
  const session = startSession(t, 'codex', { path: bin });
  const names = Array.from({ length: 110 }, (_, i) => `src/services/customer_accounts/handlers/module_number_${i}.py`);
  for (const name of names) session.writeFile(name, 'x = 1\n');
  const patch = ['*** Begin Patch', ...names.flatMap((name) => [`*** Add File: ${name}`, '+x = 1']), '*** End Patch'].join('\n');
  const { text } = session.start('post-tool', FILE_RULES, { session_id: 's1', tool_name: 'apply_patch', tool_input: { command: patch } });
  assert.match(text, /\[check-failed\.opengrep\] opengrep did not check [^\n]*module_number_9\.py and 100 more files \(opengrep not installed\)/);
});
