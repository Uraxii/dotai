# Playbook building blocks

A playbook is a skill, or a file in a skill, that holds numbered steps for one
procedure. A router is an entry file that sends each request to one playbook.
Use the [chooser in SKILL.md](../SKILL.md#regular-skill-or-router) before you
choose a template. Use this file to name and word the blocks a playbook uses.

## Contents

- [Core blocks](#core-blocks)
- [Optional blocks](#optional-blocks)
- [Compose a playbook](#compose-a-playbook)
- [Update a playbook](#update-a-playbook)
- [The shape check](#the-shape-check)

## Core blocks

Each playbook uses each of these blocks whose "When" line applies to it.
Trigger, Deliverable, Step with expected state, Stop predicate and Reply
contract apply to every playbook. Split a playbook with more than ten
top-level steps.

### Trigger

- When: every playbook and every route.
- Wording: `Use for "<user words>". Not for <near miss>; see <other>.`
- Fields: the words a user says, and one near miss.

### Deliverable

- When: every playbook. Name the artifact before the first step.
- Wording: `The deliverable is <artifact>, not <thing it is mistaken for>.`
- Fields: the artifact, and what does not count.

### Step with expected state

- When: every step, except a step in the wording of a Gate, Verify, Pause,
  Branch, Bounded loop, Wait or Failure handler. That wording states its own
  condition.
- Wording: `<N>. <Verb> <object>. Expect <observable state or value>.`
- Fields: one action, and the state after it. "Done" is not a state.

### Gate

- When: a step must not start until a condition holds.
- Wording: `Before step <N>, run <check>. If it fails, <stop or route>.`
- Fields: a check that can run, and the route on failure.

### Verify

- When: the playbook changes or produces something.
- Wording: `Verify on <real artifact>: <check>. A proxy is not a pass.`
- Fields: the real artifact, the check, and the pass condition.

### Stop predicate

- When: every playbook. Loops and long runs need it most.
- Wording: `Done when <predicate a reader or script can check>.`
- Fields: one checkable predicate. Do not join two with "and".

### Pause or escalate

- When: a step is irreversible, or needs a decision only a person can make.
- Wording: `Pause before <step>. Show <evidence>. Ask <who> to <decide>.`
- Fields: the trigger, the person, and what to show them.

### Reply contract

- When: every playbook. Make it the last line.
- Wording: `**Reply:** <item>, <item>, <item>.`
- Fields: each item the reply must hold.

## Optional blocks

Use a block only when the procedure needs it.

### Branch

- When: the next step depends on a result.
- Wording: `If <one condition>, go to step <N>. Otherwise, go to step <M>.`
- Fields: one atomic condition, and both arms.

### Bounded loop

- When: a step repeats until a result.
- Wording: `Repeat steps <N> to <M> at most <K> times, until <predicate>. After <K>, escalate.`
- Fields: the cap, the predicate, and the route after the cap.

### Parallel

- When: two or more units share no files or state.
- Wording: `Run <A> and <B> in parallel. Join when both report <result>.`
- Fields: the independent units, and the join condition.

### Delegate

- When: a worker does a unit of the procedure.
- Wording: `Give <worker> the goal, the files in scope, and the done check.`
- Fields: goal, scope, done check, and the form of the report.

### Baseline

- When: the playbook claims to improve a result.
- Wording: `Before the change, record <measure> without it.`
- Fields: the measure, and where the record goes.

### Independent review

- When: an error is costly, or the author cannot see their own mistakes.
- Wording: `A reviewer who did not write <artifact> checks it against <criteria>.`
- Fields: the reviewer, the artifact, and the criteria.

### Forbidden shortcuts

- When: a known shortcut passes the check but misses the goal.
- Wording: `Do not <shortcut>, because <reason>.`
- Fields: the shortcut, and the reason.

### Failure handler

- When: a step can fail and leave partial state.
- Wording: `If step <N> fails, <roll back or recover>, then <stop or continue>.`
- Fields: the recovery, and the next route. A state change also gets a dry run.

### Wait

- When: a step depends on an outside event.
- Wording: `Wait until <condition>, at most <time>. Then <route>.`
- Fields: the condition, the time limit, and the route after it.

### Skip-with-reason

- When: a step does not apply to some runs.
- Wording: `Skip step <N> when <condition>. Record "skip: <reason>".`
- Fields: the condition, and the recorded reason.

### Decision log

- When: the run is long, or a person reviews it later.
- Wording: `Log each decision: what, why, evidence, result.`
- Fields: the four columns, and the log path.

### Checkpoint

- When: the run can stop partway and resume in a new session.
- Wording: `After step <N>, write <state> to <file>.`
- Fields: the state, and the file.

## Compose a playbook

1. Run the task without the playbook, and record the failure. Expect a
   recorded failure.
2. If no failure occurs, stop and do not write the playbook. Otherwise, go
   to step 3.
3. Use the [chooser in SKILL.md](../SKILL.md#regular-skill-or-router).
   Expect one choice: regular or router.
4. Start from the nearest template in `examples/`. Each template has
   `shape: playbook` or `shape: router` in its frontmatter. In a `SKILL.md`,
   put the `shape:` line under `metadata:`. Expect the `shape:` line in the
   new file.
5. Name each building block that each step uses. Expect a block name for
   each step.
6. Run `scripts/checks/playbook-shape.sh` on the skill directory. Expect no
   FAIL.
7. Write about 20 queries. For a description, use equal numbers of triggers
   and near misses. For a router, cover each route and include near misses
   for the default. Set aside 40% for the final test. For a router, put at
   least one query for each route and the default in that 40%. Use only the
   other 60% to tune and select wording. Tune at most 5 rounds, until the score on
   that set stops rising. Check the selected wording once on the held-out
   set. Expect a held-out score.
8. Run a paired test: the same prompts with the playbook and without it.
   Give each assertion a descriptive name, and make each one objective. Flag
   each assertion that passes in both runs, because it does not measure the
   playbook. Expect a pass rate for each run.
9. Pause before release. Ask a person to approve only after lint passes and
   you record the baseline and test results. Show the step 7 and step 8
   results.

To update a skill that exists, keep its name. Copy the old version first, and
use the copy as the baseline in step 8.

Skip a step only when it does not apply. Record "skip: <step>, <reason>" in
the reply. Do not skip the baseline, lint, query test, paired test, or approval.

Done when a person approves the playbook.

**Reply:** the step 1 failure, the test score, the paired test result, who
approved, and each skipped step with its reason.

## Update a playbook

Prefer the smallest edit that keeps required behavior.

## The shape check

Run `scripts/checks/playbook-shape.sh <skill-dir>`. Use a `Reply:` label in
each playbook and a `Default:` label in each router.
