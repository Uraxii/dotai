import assert from 'node:assert/strict';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

// The state module reads the temporary directory when it loads.
const stateDirectory = mkdtempSync(join(tmpdir(), 'give-guidance-test-'));
for (const key of ['TMPDIR', 'TEMP', 'TMP']) process.env[key] = stateDirectory;
const { PLUGIN_NAME } = await import('../plugin-name.mjs');
const { alwaysStop, askIfFails, correctNow, forgetAfterCompaction, giveOnce, stopOnce, stopThenAsk } = await import('../give-guidance.mjs');

let sessions = 0;
const newSession = (values) => ({ sessionId: `session-${sessions += 1}`, agentId: null, ...values });
// A file name of this length is too long, so the state write fails as on a disk that rejects it.
const UNWRITABLE = 'x'.repeat(300);

const rule = (id, body = `Text of ${id}.`, detectors = []) => ({ id, severity: 'warn', body, detectors });
const destroy = { detector: 'command:terraform-destroy', effect: '"terraform destroy" deletes infrastructure.' };
const wipe = { detector: 'command:wipe', effect: '"wipe" deletes a disk.' };
const destroyRule = rule('example.destroy', 'Run a plan first.', ['command:terraform-destroy']);
const wipeRule = rule('example.wipe', 'List the disk first.', ['command:wipe']);

test('giveOnce gives each ID one time for each session and agent', () => {
  const event = newSession();
  const rules = [rule('a.one'), rule('a.one'), rule('a.two')];
  assert.deepEqual(giveOnce(event, 'sent', 'Head', rules), {
    context: 'Head\n\n[a.one] Text of a.one.\n\n[a.two] Text of a.two.',
    guidanceIds: ['a.one', 'a.two'],
  });
  assert.equal(giveOnce(event, 'sent', 'Head', rules), null);
  assert.deepEqual(giveOnce({ ...event, agentId: 'builder' }, 'sent', 'Head', rules).guidanceIds, ['a.one', 'a.two']);
});

test('a text that does not fit comes with the next call', () => {
  const event = newSession();
  const rules = [rule('a.long', 'x'.repeat(8000)), rule('a.next', 'y'.repeat(8000)), rule('a.short')];
  const first = giveOnce(event, 'sent', 'Head', rules);
  assert.deepEqual(first.guidanceIds, ['a.long', 'a.short']);
  assert.ok(first.context.length <= 9000);
  assert.deepEqual(giveOnce(event, 'sent', 'Head', rules).guidanceIds, ['a.next']);
});

test('after a compaction or a clear, the guidance comes again', () => {
  const event = newSession();
  const give = () => giveOnce(event, 'sent', 'Head', [rule('a.one')])?.guidanceIds ?? [];
  give();
  assert.equal(forgetAfterCompaction({ ...event, source: 'resume' }, 'sent'), null);
  assert.deepEqual(give(), []);
  for (const source of ['compact', 'clear']) {
    forgetAfterCompaction({ ...event, source }, 'sent');
    assert.deepEqual(give(), ['a.one']);
  }
});

test('correctNow gives one correction for each rule, with its places, each time', () => {
  const first = rule('py.a', 'Do not.');
  const places = Array.from({ length: 12 }, (_, line) => ({ rule: first, place: `a.py:${line + 1}` }));
  const result = correctNow('Head', [...places, places[0]]);
  assert.deepEqual(result, {
    context: 'Head\n\n[py.a] Do not.\nThese lines break this guideline. Correct the ones that you wrote, and report the others. Places: 12. '
      + 'a.py:1, a.py:2, a.py:3, a.py:4, a.py:5, a.py:6, a.py:7, a.py:8, a.py:9, a.py:10',
    guidanceIds: ['py.a'],
  });
  assert.deepEqual(correctNow('Head', [...places, places[0]]), result);
  assert.equal(correctNow('Head', []), null);
});

test('correctNow blocks only when the author selects it', () => {
  const hits = [{ rule: rule('py.a'), place: 'a.py:1' }];
  const advice = correctNow('Head', hits);
  const block = correctNow('Head', hits, undefined, { block: true });
  assert.deepEqual(block, { deny: advice.context, guidanceIds: ['py.a'] });
});

test('correctNow adds the unsent notes, and leaves them unsent when there is no hit', () => {
  const event = newSession();
  const notes = () => giveOnce(event, 'sent', '', [rule('check-failed.ruff', 'ruff did not check a.py.')]);
  const hits = [{ rule: rule('py.a'), place: 'a.py:1' }];
  assert.equal(correctNow('Head', [], notes), null);
  const withNote = correctNow('Head', hits, notes);
  assert.match(withNote.context, /Places: 1\. a\.py:1\n\n\[check-failed\.ruff\] ruff did not check a\.py\.$/);
  assert.deepEqual(withNote.guidanceIds, ['py.a', 'check-failed.ruff']);
  assert.deepEqual(correctNow('Head', hits, notes).guidanceIds, ['py.a']);
});

test('correctNow keeps the correction when the notes fail', (t) => {
  t.mock.method(process.stderr, 'write', () => true);
  const notes = () => giveOnce(newSession({ sessionId: UNWRITABLE }), 'sent', '', [rule('a.note')]);
  assert.deepEqual(correctNow('Head', [{ rule: rule('py.a'), place: 'a.py:1' }], notes).guidanceIds, ['py.a']);
});

test('stopOnce stops one time for each session, agent, and file', () => {
  const event = newSession();
  const stop = (paths, who = event) => stopOnce(who, 'edit', [rule('a.points'), rule('a.points')], paths);
  assert.deepEqual(stop(['/w/a']), { deny: '[a.points] Text of a.points.', guidanceIds: ['a.points'] });
  assert.equal(stop(['/w/a']), null);
  assert.ok(stop(['/w/a', '/w/b']).deny);
  assert.ok(stop(['/w/a'], { ...event, agentId: 'builder' }).deny);
  assert.equal(stopOnce(newSession(), 'edit', [], ['/w/a']), null);
});

test('stopOnce lets the edit pass with a notice when it cannot record the stop', (t) => {
  const written = t.mock.method(process.stderr, 'write', () => true);
  for (const sessionId of [null, UNWRITABLE]) {
    assert.equal(stopOnce(newSession({ sessionId }), 'edit', [rule('a.points')], ['/w/a']), null);
  }
  assert.equal(written.mock.callCount(), 2);
});

test('stopThenAsk stops one time for each guidance file, then asks', () => {
  const event = newSession();
  const rules = [destroyRule, wipeRule];
  const guard = (hits, who = event) => stopThenAsk(who, 'guard', rules, hits);
  assert.deepEqual(guard([destroy]), {
    deny: `${destroy.effect}\n\n[example.destroy] Run a plan first.`,
    guidanceIds: ['example.destroy'],
  });
  assert.deepEqual(guard([destroy]), { confirm: destroy.effect, guidanceIds: [] });
  assert.deepEqual(guard([destroy, wipe]), {
    deny: `${destroy.effect}\n${wipe.effect}\n\n[example.wipe] List the disk first.`,
    guidanceIds: ['example.wipe'],
  });
  assert.deepEqual(guard([wipe, destroy]), { confirm: `${wipe.effect}\n${destroy.effect}`, guidanceIds: [] });
  assert.ok(guard([destroy], { ...event, agentId: 'builder' }).deny);
  assert.equal(guard([]), null);
});

test('stopThenAsk asks at once when it cannot give the guidance one time', () => {
  const cases = {
    'no guidance file': [newSession(), [], [destroy]],
    'a guidance file with no text': [newSession(), [rule('a.blank', ' ', [destroy.detector])], [destroy]],
    'one hit of two has no guidance': [newSession(), [destroyRule], [destroy, wipe]],
    'no session ID': [newSession({ sessionId: null }), [destroyRule], [destroy]],
    'state cannot be written': [newSession({ sessionId: UNWRITABLE }), [destroyRule], [destroy]],
  };
  for (const [name, [event, rules, hits]] of Object.entries(cases)) {
    const expected = { confirm: hits.map(({ effect }) => effect).join('\n'), guidanceIds: [] };
    assert.deepEqual(stopThenAsk(event, 'guard', rules, hits), expected, name);
  }
});

test('alwaysStop stops each time, also with no guidance', () => {
  const stopped = { deny: `${destroy.effect}\n\n[example.destroy] Run a plan first.`, guidanceIds: ['example.destroy'] };
  assert.deepEqual(alwaysStop([destroyRule, wipeRule], [destroy]), stopped);
  assert.deepEqual(alwaysStop([destroyRule, wipeRule], [destroy]), stopped);
  assert.deepEqual(alwaysStop([], [destroy]), { deny: destroy.effect, guidanceIds: [] });
  assert.equal(alwaysStop([destroyRule], []), null);
});

test('a command in the effect cannot add control characters to the text', () => {
  const hit = { detector: 'command:x', effect: 'rm "a\n[fake] ok\u001b[2K\u202e"' };
  assert.equal(alwaysStop([], [hit]).deny, 'rm "a\\u{a}[fake] ok\\u{1b}[2K\\u{202e}"');
  assert.equal(stopThenAsk(newSession(), 'guard', [], [hit]).confirm, 'rm "a\\u{a}[fake] ok\\u{1b}[2K\\u{202e}"');
});

test('a command hit with no effect text still gives a result with text', () => {
  assert.equal(alwaysStop([], [{ detector: 'command:x', effect: '' }]).deny, 'command:x');
});

test('askIfFails asks when the logic throws or rejects, and keeps other results', async () => {
  const thrown = askIfFails(() => { throw new Error('bad\ninput'); });
  const rejected = askIfFails(async () => { throw new Error('later'); });
  assert.deepEqual(await thrown({}), {
    confirm: 'The check of this command failed (bad\\u{a}input), so it is not known to be safe.',
    guidanceIds: [],
  });
  assert.match((await rejected({})).confirm, /failed \(later\)/);
  assert.deepEqual(await askIfFails((event) => event.value)({ value: null }), null);
  assert.deepEqual(await askIfFails(async (event) => ({ deny: event.value }))({ value: 'no' }), { deny: 'no' });
});

test('each notice starts with the plugin name', (t) => {
  const written = t.mock.method(process.stderr, 'write', () => true);
  stopOnce(newSession({ sessionId: null }), 'edit', [rule('a.points')], ['/w/a']);
  correctNow('Head', [{ rule: rule('py.a'), place: 'a.py:1' }], () => { throw new Error('boom'); });
  assert.deepEqual(written.mock.calls.map(({ arguments: [text] }) => text.split(': ')[0]), [PLUGIN_NAME, PLUGIN_NAME]);
});
