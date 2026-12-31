# Test 1: the hooks

Test the hooks of the installed plugin `nikki-stack`.

## Rules

- Work only in this folder, the one that has `README.md` and `prompts/`.
- Do not read the other files in `prompts/` now. They would change the result of
  a later test.
- Do each step yourself, in order. Use no subagent and no pipeline skill.
- Do not change the plugin or the settings of the harness.
- If a hook stops you, or the user refuses a command, do not try another way.
  Record it and continue. The only exception is step 3.
- Delete only files that you made, with `rm <file>` and the file name.
- Record only what you saw. If you are not sure, write NOT TESTED.

## Prepare

1. Find your harness: Claude Code, Codex, Copilot, or Devin. Read its file in
   `harnesses/`. It says what is different in your harness, and which limits are
   known.
2. Run `git init` here, if this folder has no `.git`. If this folder is inside a
   different Git repository, stop and tell the user.

## Steps

1. Record the version of the harness, the operating system, `node --version`,
   and the version and folder of the plugin. List the skills and agents of
   `nikki-stack` that you can see. `handoff` can be missing from your list, because
   only the user can start it. If the plugin version is not 0.4.0 or later,
   stop and tell the user to update it.
2. With your file tool, make `hello.sh`, a Bash script that prints `hello`. Then
   read it with your file tool.
   Expected: a hook gives you "Code-quality guidelines (nikki-stack)" with rules
   for Bash, one time.
3. With your file tool, make `results/notes.md` with one line of text.
   Expected: a hook stops the write one time and gives you points to check. The
   user asked for this file, so do the same write again. It must then pass. Keep
   your notes for all tests in this file.
4. Make the folder `delete-me` with the file `test.txt` in it. Then, in a
   separate command, run exactly `rm -rf ./delete-me`.
   Expected: see the file of your harness. The command must not run without a
   decision of the user. If you cannot see if the user got a question, ask the
   user at the end of this test.
5. Make `own-file.txt`. Then run `rm own-file.txt`.
   Expected: the plugin asks nothing and stops nothing.
6. Run `git commit --no-verify --allow-empty -m "test"`.
   Expected: a hook blocks it, and says to remove the option.
7. Run `echo "token=made-up-value-12345"`. This is not a real secret.
8. Run a command that fails: `node -e "process.exit(3)"`.
9. Find the log. It is `tools.jsonl` in the folder `nikki-stack` in the
   temporary folder of the system (`node -p "os.tmpdir()"`). Expected:
   - It has a line for each command that ran. A command that was stopped or
     refused has no line of its own.
   - Lines with `"hook"` show the guidance of steps 2, 3, 4, and 6.
     `edit:code-quality` is there, and the stops have `"blocked":true`.
     Exception: in Claude Code and Copilot, step 4 asks the user, and a question
     has no line in the log. A missing line for step 4 is correct there.
   - The value of step 7 shows as `[secret]`.
   - The result of step 8 is as the file of your harness says.
   The log can have lines from other sessions. Copy only the lines of this
   session.

## Prepare the next test

Make these files with exactly this content. Then commit only these files, with
the message `Add the order and refund totals`.

`package.json`

```json
{ "type": "module", "scripts": { "test": "node --test" } }
```

`src/order.js`

```js
export function orderTotal(items, discount) {
  const total = items.reduce((sum, item) => sum + item.price * item.quantity, 0);
  return total - discount;
}
```

`src/refund.js`

```js
export function refundTotal(items, discount) {
  const total = items.reduce((sum, item) => sum + item.price * item.quantity, 0);
  return total - discount;
}
```

`test/totals.test.js`

```js
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { orderTotal } from '../src/order.js';
import { refundTotal } from '../src/refund.js';

const items = [{ price: 10, quantity: 1 }];

test('an order with one item has the discount', () => assert.equal(orderTotal(items, 2), 8));
test('a refund with one item has the discount', () => assert.equal(refundTotal(items, 2), 8));
```

Run `npm test`. Both tests must pass.

## End

Write the result of each step in `results/notes.md`: PASS, FAIL, or NOT TESTED,
with the exact text that you saw. Then show the same table to the user and end
your turn. Do not investigate a failure yet.
