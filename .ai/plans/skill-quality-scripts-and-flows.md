# Plan: skill-quality scripts, CLI tools and flow-runner

## Objective

Update the dotai `skill-quality` skill so that agents write skills that work
like programs:

1. Deterministic, repeatable work goes into scripts or CLI tools. Only
   judgment stays with the agent.
2. Skills reference scripts in one fixed form: command, expected result, and
   a route for each exit code. Prose never restates a script's logic.
3. Procedures are flows with steps, conditions, loops and variables.
4. Flows handle errors. They try to return to the happy path. When they
   cannot, they exit gracefully: safe state, record, report.
5. Dependencies are declared in `compatibility`, with minimum versions
   (for example "Requires Python 3.12+").
6. The agent makes as few decisions as possible. It moves through a playbook
   only with a common CLI. The CLI gives it one bounded task at a time, with
   exactly the context, facts and options that the task needs.
7. Deferred (user decision, 2026-12-03): a helper skill that converts a
   playbook into a flow. Build it only after a second real runbook exists.
8. There are three skill shapes:
   - Simple: `SKILL.md`, maybe references and a few scripts. The agent
     reads it and does the task.
   - Router: `SKILL.md` as a router, markdown playbooks, references and
     scripts. The agent picks a route and follows the playbook itself.
   - Runbook: `SKILL.md`, markdown playbook content, Python flows, scripts
     and the vendored runner. The `flow` CLI drives the path; the agent
     does only bounded steps.

Terms: a runbook is the skill shape. A flow is a Python file in a runbook.
The runner is the `flow` CLI that runs flows.

The skill must also follow its own rules. Its "What to read" section must
match the format of the rest of the skill.

## Scope and constraints

- Change only `plugins/skills/skills/skill-quality/`, its own hook and tests
  in `plugins/skills/hooks/`. Do not change other dotai skills.
- Branch `claude/nifty-allen-l3xggo`, based on `develop`. Never
  push to `main`. Open a PR only when the user asks.
- No `ocr` review for this branch (user decision, 2026-12-03).
- Bump `metadata.version` in `SKILL.md` from `1.3.0` to `1.4.0`. Do not edit
  `README.md` by hand; `scripts/generate-plugin-manifests.py` generates it.

## Tasks

Order: tasks 1, 2 and 3 first, one commit each (they do not need the
runner). Then task 4, then tasks 5 and 6, then task 7.

1. Restructure "What to read".
   - New `## Write a playbook or router` section in the imperative style of
     "Create a skill": one "Read X when Y" sentence per reference.
   - Template chooser: build-and-verify = new behavior; diagnose-loop =
     defect; ordered-irreversible = irreversible steps; read-only-answer =
     a question; run-to-predicate = long run to a condition;
     router-entry = a router.
   - Move the loose bullets to `### Playbook and router smells` as bold
     smells: No stop predicate, Compound branch, Step without expected
     state, Critical item late, Unvalidated agent-written playbook,
     Overlapping routes, No default route.
   - Update the hook text in `plugins/skills/hooks/skill-quality-guidance`
     and its test `plugins/skills/hooks/tests/skill-quality-guidance.test.sh`.
2. Script and CLI guidance.
   - New `## Script and tool smells` in `SKILL.md`: Missing utility script
     (moved), Prose doing a script's job, Unclear execution intent
     ("Run" vs "Read"), Unlisted script, Interactive script, Opaque
     failure, Unstructured or unbounded output, Undeclared dependency,
     Unsafe rerun (no idempotency or `--dry-run`), Script restated in prose.
   - New `references/scripts-and-tools.md`, loaded "when you add, change,
     or review a script or CLI in a skill": a script / CLI / prose chooser
     as a flow; what can be scripted and what stays with the agent; the
     script contract (usage and `--help`, exit 0/1/2, stdout data and
     stderr progress, FAIL/WARN line format, non-interactive, idempotent,
     `--dry-run` on state change, bounded output, skill-root-relative
     paths, version check at start that exits 2 with a clear message);
     how to reference scripts; plan-validate-execute.
   - Add "and bundled scripts" to the description.
3. Dependencies in `compatibility`.
   - Template comment and the Undeclared dependency smell: name each
     runtime and tool with its minimum version. Guidance only. No lint
     check. No new metadata field.
4. flow-runner prototype.
   - Build the object model, the step kinds, `Doc` loading, variables and
     placeholders, the loop model, errors, and the CLI commands `start`,
     `done`, `next`, `step`, `vars`. Done, then simplified to core
     (2026-12-03): the validator and `show`, `validate`, `test` are removed.
   - Sample flow: `critical-vulns` (see "Sample flow"), in the runner tests.
   - Run fresh agents through the sample flow with a forced fixable error
     (exit 1) and a forced fatal error (exit 2). Record whether they keep
     order, recover, and exit gracefully.
   - `Router`, `parallel` and `pmap`: not in the core. Add only if the user
     asks.
5. Runbook guidance, small. Start only after the user has tried the runner.
   - New frontmatter value `shape: runbook`, next to `shape: router`.
   - New short `references/runbooks.md`: the step kinds, Markdown content
     and Python paths, variables, loops, and errors. The test fixture
     `critical-vulns` is the example; no separate template.
6. Lint integration: cut (user decision, 2026-12-03). One runbook exists, so
   a vendored copy cannot drift yet, and routing words in runbook markdown
   are not a seen problem.
7. Helper skill `runbook-builder`: deferred (see Objective item 7).

## Flow-runner design

Simplified to core (user decision, 2026-12-03). The runner is flow control
with typed inputs and outputs, and validation of each output. Nothing else.

### Principles

- The flow controls the path: order of steps, conditions, loops, and
  variables between steps. The agent never picks the next step.
- Every agent step is bounded: one instruction, its Markdown context, and a
  fixed output type. A `Literal` type gives a fixed list of options.
- Markdown holds the content (what to do and how). Python holds the path.
- The runner validates each answer and each script output against its type
  before a later step uses it. A wrong answer gets one retry. A second wrong
  answer stops the run with a clear reason.
- Not goals: security, crash recovery, protection against a bad author.
  Flow authors and callers are trusted.

### Runtime and layout

- Flows are Python files that import from `flow`. Python 3.11+ standard
  library only. No validator: the subset in "Control flow" is guidance.
- The runner is vendored into each skill (`scripts/flow/`). The master copy
  lives in `skill-quality`.
- Resume uses replay. The journal records the outcome of each step. When an
  agent or human step has no answer, the runner stops and prints its step
  card. `flow done` records the answer and replays `main()` from the top.
  Recorded steps return their values and do not run again.
- Run state: `.flow/current` and `.flow/runs/<run-id>/` (`state.json`,
  `journal.jsonl`). Keep it out of git.

Runbook skill layout:

```
my-skill/
  SKILL.md                     # shape: runbook; short: "Run: flow start <id>"
  playbooks/<name>.md          # content, one heading per step
  references/<name>.md         # shared context
  flows/<name>.py              # the paths
  scripts/                     # deterministic scripts used by Command steps
  scripts/flow/                # vendored runner
```

### Object model

- `Flow` (base class). Class properties: `id`, `inputs` (dataclass),
  `output` (dataclass). Entry point: `main(self, i: Inputs) -> Output`.
  `flow start <id> --set k=v` (or `--json`) parses the input fields.
- `Doc(path)` and `Doc(path).section(heading)`: Markdown content. The CLI
  loads the text into the step card.
- Step kinds:
  - `Command(argv, timeout, check, returns)`: a script. The runner runs it
    in the skill root, with no shell. `returns` parses stdout JSON into a
    type. With `check=False` the step returns a `Result` for any exit code.
  - `Do(doc, context, returns)`: an instruction for the agent. `returns`
    can be `None` (the agent only marks the step done).
  - `Ask(question, options)`: a question for the human.
- `Branded(str, pattern=...)`: a type that checks its format wherever a
  value enters the run.
- `Exit` enum, the same for all flows: `OK = 0`, `FIXABLE = 1`,
  `FATAL = 2`. An unknown exit code and a timeout are `FATAL`.
- Errors: `StepFailed` > `Fixable`, `Fatal`, `InvalidAnswer` (a second
  invalid answer). `FlowFailed` carries a
  `Failure(reason, safe_state, record)`. An uncaught error ends the run as
  FAILED with its reason.

Methods on the flow: `self.run`, `self.do`, `self.ask`, `self.done`,
`self.failed`. Each step method takes a step id, the spec, and keyword
arguments that fill `{name}`
placeholders and show on the card as Inputs.

### Variables

- A step's return value is a normal Python variable with a declared type.
  Later steps use it, whether they are agent steps or scripts.
- `{name}` placeholders in a `Command` argv or in `Doc` text are filled
  from the step's arguments.
- The journal stores each value, so a replay gives the same value without
  asking the agent again. `flow vars` lists them.

### Control flow

- Plain Python: `if`/`elif`/`else`/`match`, `for`, `break`, `continue`,
  functions, dataclasses, Enum, Literal. Loop over finite lists or
  `range(N)`; do not use `while`.
- A step's path is its id. When a loop repeats an id, the runner records
  `id#2`, `id#3`, and so on.
- To recover from a `Fixable` step, the flow catches it in a plain `for` /
  `try` loop and passes the reason to the next step as an argument.

### Step card

```
DO find-app (critical-vulns)
Inputs: repo=github.com/acme/billing-api
From: playbooks/ox.md > Find the application for a repo
  <section text, loaded by the CLI>
Return: {app_id: str matching ^[0-9a-f]{24}$, name: str, matched_on: repo_url|repo_name}
Answer with: flow done find-app --json '<value>'
```

An `Ask` card tells the agent to ask the user and lists the options. A
FAILED card gives the reason, the steps that ran, the record directory,
and the next action.

### CLI

`start <flow-id>`, `next`, `done <path> k=v | --json`, `vars`,
`step <path>`. `--skill <root>` names the skill when the runner is not
vendored in it.

### Sample flow: critical-vulns

Input: a repo. Output: the number of critical vulnerabilities on its OX
application.

```
repo (input)
  -> DO find-app           agent uses the OX MCP, returns OxApp{app_id, name, matched_on}
  -> RUN verify-app        script confirms app_id exists and is linked to repo
       exit 1 -> the run fails with the reason
  -> RUN criticals         script: OX API, app_id, severity=critical
  -> done VulnReport{repo, app_id, critical}
```

```python
OX = Doc("playbooks/ox.md")
AppId = Branded(str, pattern=r"^[0-9a-f]{24}$")

class CriticalVulns(Flow):
    id = "critical-vulns"
    inputs = RepoInput
    output = VulnReport

    find_app  = Do(OX.section("Find the application for a repo"), returns=OxApp)
    verify    = Command(["scripts/ox-app.py", "verify", "{app_id}", "--repo", "{repo}"])
    criticals = Command(["scripts/ox-issues.py", "count", "--app", "{app_id}",
                         "--severity", "critical", "--json"], returns=VulnCount)

    def main(self, i: RepoInput) -> VulnReport:
        app = self.do("find-app", self.find_app, repo=i.repo)
        self.run("verify-app", self.verify, app_id=app.app_id, repo=i.repo)
        n = self.run("criticals", self.criticals, app_id=app.app_id)
        return self.done(VulnReport(repo=i.repo, app_id=app.app_id, critical=n.count))
```

## Proposed redesign: steps and nested runbooks (2026-12-03)

User direction; the structure waits for user confirmation. Focus: get the
right context to the agent at the right step, and validate input and output.
Diagrams are not a goal. Prototype on the real `pci-relevance` playbook.

- One interface: a step and a runbook each take a typed input and return a
  typed output. An agent does a step's body; Python does a runbook's body.
- `Step(id, instruction, input, output, context)` is a data object:
  - `instruction`: a plain string, or a `Doc` section loaded from a file.
  - `input`: a dataclass. The runner checks it before the card is shown;
    its fields show on the card and fill `{placeholders}`.
  - `output`: the allowed agent answers (`Literal`, dataclass, list,
    Optional). Invalid answer: one retry, then the run stops.
  - `context`: extra `Doc` files injected only for this step.
- `Runbook[I, O]` is Python: `run(self, i)` uses `if`, `for` and variables,
  calls `self.step(STEP, input)` and `self.runbook(Child, input)`. A child's
  steps get a path prefix (`internet-exposure/ox-tag`).
- Steps are standalone objects, so many runbooks can share one.
- Change from the current runner, not a rewrite: `Do` becomes `Step` with an
  `input` type and a string-or-`Doc` instruction; add `self.runbook(...)`
  with path prefixes. The replay engine stays.
- Open: whether `Ask` and `Command` still have a place.

## Agent trials (task 4)

2026-12-03, before the simplification. Four fresh agents ran the
`critical-vulns` sample with forced fixable and fatal errors. A strong agent
kept to the card, recovered and stopped as it should. A weak agent explored
outside the card. Further trials are deferred until real use shows a
problem.

## Decision log

- 2026-12-02: Loops use Ansible's model. Removed: `capped()`, the `until`
  and `retry` helpers, the `until_ok` library primitive, and
  `run(retry=, retry_on=)`. Rejected before this: a `loop(id, max=,
  timeout=)` function, and `while` with a runtime budget.
- 2026-12-02: Metadata and options are typed properties on objects. The
  `FLOW = Meta(...)` global is replaced by the `Flow` base class. Exit codes
  are one `Exit` enum for all flows. Core calls are methods on the flow.
- 2026-12-02: The agent makes as few decisions as possible. Agent work is
  limited to bounded `Do`, `Collect` and `Decide` steps. The agent moves
  through a playbook only with the `flow` CLI, which injects the context.
- 2026-12-02: Markdown holds the playbook content; Python holds the paths.
  Steps load markdown sections with `Doc`.
- 2026-12-02: Step outputs are typed flow variables. The agent finds a
  value, a script verifies it, and scripts use it.
- 2026-12-02: Add a helper skill that converts playbooks to flows and
  hardens them.
- 2026-12-02: The helper skill guides the user to find each data source
  and builds a script for it. This is optional: the user can keep the agent
  step.
- 2026-12-02: Three skill shapes: simple, router and runbook. A runbook
  uses the flow runner. Router skills keep their markdown playbooks; the
  runbook guidance is added next to them, not in their place. The name
  "workflow" was rejected because Claude Code already has a Workflow tool.
- 2026-12-02: The helper skill is `runbook-builder` in
  `plugins/skills/skills/` (user choice; `harden-playbook` rejected).
- 2026-12-03: Runner design chosen by an architect arena (4 candidates,
  1 cross-judge). Base: candidate 2 (journal is the only state; two runtime
  primitives `effect` and `asked`; specs own `card_lines` and `accept`;
  one codec). The base stays. All grafts are removed by the simplification
  below: replay check of the finished run, write-ahead intent entry and
  crash-rerun notice, `begin` entry for irreversible steps, `flock` lock.
- 2026-12-03: `Collect.if_empty` is removed (user choice). Empty can be a
  valid result. The `returns` type says whether empty is allowed, and the
  flow code decides what to do with it.
- 2026-12-03: Smaller runner choices that stay: a failed run exits 2; a
  second invalid answer raises `InvalidAnswer`; an unknown exit code is
  FATAL.
- 2026-12-03: Threat model (user decision): flow authors and callers are
  trusted. The runner does not protect against a bad author.
- 2026-12-03: Simplified to core (user decision). The user's goal: "flow
  control with input and output structuring + validation". A flow controls
  the path. Each step gets typed inputs and returns a typed output, which
  the runner validates before the next step uses it. A wrong answer gets one
  retry, then the run stops with a clear reason. Security, crash recovery
  and protection against a bad author are not goals. Removed: secrets and
  redaction (scripts read their own secrets from the environment); the
  author tools `flow validate`, `flow test` and `flow show`, with all
  validator rules; write-ahead intent records, the crash-rerun notice and
  the `begin` record; reader and writer locks and the busy-run warning;
  flow-file and markdown hash checks, replay fingerprints and "replay
  diverged"; output byte caps and the value-length limit; Ctrl-C exit 130
  handling, `exit()` capture and the `failed()` latch; `done --dry-run`,
  the argv leading-`-` check, and the skill root in the run header;
  `Collect.forbid` and `Collect.args`, `Decide.cite`, `Command.env` and
  `Command.cwd`, the `Rejected` and `Timeout` errors (a timeout is
  `Transient`), journal corruption checks, `expect()`, and `Result.ok` and
  `Result.parse`. A `source_tool` outside
  `use` is now an invalid answer: one retry, then `InvalidAnswer`. Runner
  3,043 lines before, 1,629 after; tests with fixtures 2,008 before, 986
  after.
  Superseded by this entry: the earlier validator rule on bare `except:`
  and `finally` (no validator), "`flow start` refuses validate FAILs", and
  the secret-redaction hardening rules.
- 2026-12-03: Cut everything not needed now (user decision). Removed from
  the runner: `Retry`, `@step` scopes and the attempt paths, `Transient` and
  exit 75 (a timeout is `FATAL`), and the `Collect` and `Decide` step kinds
  (a `Do` with a `Literal` or dataclass return covers them). Removed from
  the plan: the lint task, the `runbook-builder` helper skill, further agent
  trials, and the version-check rule of the script contract. Task 5 is cut
  to `shape: runbook` and one short reference. Runner now 1,417 lines;
  tests with fixtures 880.
- 2026-12-03: The step kinds `Collect` and `Decide`, and Ansible-style
  `Retry`, from the 2026-12-02 entries are superseded by the entry above.
- 2026-12-02: The plan is committed to the feature branch (`git add -f`),
  so that it survives a container reset.

## Open items

- The user tries the runner (try-it steps in the handoff). Task 5 waits for
  it.
