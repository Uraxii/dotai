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
7. A helper skill converts an agentic playbook into a flow, and then makes
   the flow more deterministic, step by step.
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
  in `plugins/skills/hooks/`, and the new helper skill (task 7). Do not
  change other dotai skills.
- Branch `claude/dotai-skill-quality-docs-mcplih`, based on `develop`. Never
  push to `main`. Open a PR only when the user asks.
- Before each merge, a fresh agent runs an `ocr` review
  (`/open-code-review:delegate-review --from <base> --to <head>`). Fix or
  answer each finding. Do not merge if `ocr` cannot run.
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
5. Add runbook guidance next to the router guidance.
   - Router skills keep their markdown playbooks, `references/router-rules.md`,
     `references/playbook-building-blocks.md` and `examples/`. Do not
     replace them.
   - The "Regular skill or router" section becomes "Simple, router or
     runbook", with one condition for each shape. Choose a runbook when the
     steps must happen in a fixed order, when data from one step feeds a
     later step, or when a run must be repeatable.
   - New frontmatter value `shape: runbook`, next to `shape: router`.
   - New `references/runbooks.md`: the object model, step kinds, markdown
     content and Python paths, variables, loops, and the error model
     (transient = retry; fixable = repair, then rejoin the happy path;
     fatal = graceful exit).
   - New runbook template in `examples/`.
   - "Compose a playbook" stays at 10 steps or fewer.
6. Lint integration.
   - It warns when a runbook's vendored runner differs from the master copy
     (hash compare).
   - It warns about routing words in a runbook's playbook markdown ("go to
     step", "skip to", "if ... then go"). Router playbooks keep their
     routing words, because the agent follows them.
7. Helper skill `runbook-builder`: convert and harden playbooks (see "Helper skill").

## Flow-runner design

Simplified to core (user decision, 2026-12-03). The runner is flow control
with typed inputs and outputs, and validation of each output. Nothing else.

### Principles

- The flow controls the path: order of steps, conditions, loops, and
  variables between steps. The agent never picks the next step.
- Every agent step is bounded: one instruction, its Markdown context, and a
  fixed output type or a fixed list of options.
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
  - `Collect(doc, use, returns)`: the agent gets data with the named tools
    and returns it in the `returns` type, plus `source_tool`, which must be
    one of `use`.
  - `Decide(question, options, facts)`: the agent picks one label from
    `{label: meaning}`, using the named facts.
  - `Ask(question, options)`: a question for the human.
- `Retry(until, retries)` and `@step(retry=...)`: see "Control flow".
- `Branded(str, pattern=...)`: a type that checks its format wherever a
  value enters the run.
- `Exit` enum, the same for all flows: `OK = 0`, `FIXABLE = 1`,
  `FATAL = 2`, `TRANSIENT = 75`. An unknown exit code is `FATAL`.
- Errors: `StepFailed` > `Transient`, `Fixable`, `Fatal`, `InvalidAnswer`
  (a second invalid answer; a `Retry` does not retry it). `FlowFailed`
  carries a `Failure(reason, safe_state, record)`. An uncaught error ends the run as FAILED with its reason.

Methods on the flow: `self.run`, `self.do`, `self.collect`, `self.decide`,
`self.ask`, `self.done`, `self.failed`. Each step method takes a step id,
the spec, an optional `retry`, and keyword arguments that fill `{name}`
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
- Repeat until a condition: each step method and each `@step` scope takes
  `retry=Retry(until=<predicate>, retries=N)`. `retries` = extra attempts
  after the first. Each attempt is recorded at `<step path>/attempt-<k>`.
  When the retries are used up, the step raises `StepFailed` with the last
  result. `FATAL` is never retried.

### Step card

```
COLLECT find-app (critical-vulns, attempt 1 of 2)
Path: map-repo/attempt-1/find-app
Inputs: repo=github.com/acme/billing-api
From: playbooks/ox.md > Find the application for a repo
  <section text, loaded by the CLI>
Use: mcp__ox-security__getApplications
Return: {app_id: str matching ^[0-9a-f]{24}$, name: str, matched_on: repo_url|repo_name, source_tool: one of Use}
Answer with: flow done map-repo/attempt-1/find-app --json '<object>'
```

A `Decide` card lists the facts and the options with their meanings. A
`Do` card shows the instruction, the context and the return shape. A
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
  -> COLLECT find-app      agent uses the OX MCP, returns OxApp{app_id, name, matched_on}
  -> RUN verify-app        script confirms app_id exists and is linked to repo
       exit 1 -> find-app again with the reason (1 retry), then fail
  -> RUN count-criticals   script: OX API, app_id, severity=critical
  -> done VulnReport{repo, app_id, critical}
```

```python
OX = Doc("playbooks/ox.md")
AppId = Branded(str, pattern=r"^[0-9a-f]{24}$")

class CriticalVulns(Flow):
    id = "critical-vulns"
    inputs = RepoInput
    output = VulnReport

    find_app  = Collect(OX.section("Find the application for a repo"),
                        use=["mcp__ox-security__getApplications"],
                        returns=OxApp)
    verify    = Command(["scripts/ox-app.py", "verify", "{app_id}", "--repo", "{repo}"])
    criticals = Command(["scripts/ox-issues.py", "count", "--app", "{app_id}",
                         "--severity", "critical", "--json"], returns=VulnCount)

    @step(retry=Retry(retries=1))
    def map_repo(self, repo: str) -> OxApp:
        app = self.collect("find-app", self.find_app, repo=repo)
        self.run("verify-app", self.verify, app_id=app.app_id, repo=repo)
        return app

    def main(self, i: RepoInput) -> VulnReport:
        app = self.map_repo(i.repo)
        n = self.run("criticals", self.criticals, app_id=app.app_id)
        return self.done(VulnReport(repo=i.repo, app_id=app.app_id, critical=n.count))
```

## Helper skill

A new skill that helps people make a playbook more deterministic. It needs
the runner from task 4.

The maturity ladder:

- Level 0: a simple or router skill. The agent reads the markdown and
  decides.
- Level 1: a runbook. Paths are in Python, content is in markdown
  sections. The agent does `Do`, `Collect` and `Decide` steps.
- Level 2: a hardened runbook. `Collect` steps that a script can do become
  `Command` steps. `Decide` steps where the agent always gives the same
  answer for the same facts become rules.

Procedure (the skill is itself a flow):

1. Inventory. The agent reads the level 0 playbook and lists each step:
   kind (`Do`, `Collect`, `Decide`, `Command`), data source and tool,
   value to extract, output type, options for each decision. The user
   confirms the inventory.
2. Convert to level 1. Split the markdown into one section per step,
   content only. Write `flows/*.py` with the paths. Run the flow once.
3. Harden to level 2, one step at a time:
   - For each `Collect`, and for each `Do` that only gets data: run the
     guided data-source walkthrough (below).
   - For each `Decide`: read the journals of past runs. If the agent gave
     the same answer for the same facts in N runs, propose a rule. The
     user approves each rule.
4. Report the agent steps that remain, and why each one still needs an
   agent.

### Guided data-source walkthrough

When a step could be deterministic, the agent asks the user where the data
is, so that a script can get it. The agent guides the user through each
part. This is optional: the user can answer "let the agent do it". Then the
step stays an agent step, and the report records the user's choice.

The walkthrough applies whenever someone builds or changes a skill with
this helper, not only during hardening.

1. Name the data. The agent states which values the step needs, with their
   types and an example. The user confirms or corrects the list.
2. Find the source. The agent asks where the data is: an API, a CLI, an
   MCP server, a file, a database, or a web console. It offers the
   candidates that it can see: installed CLIs, connected MCP servers and
   hosts, and scripts that the skill already has.
3. Probe. The agent makes one small read-only request to confirm access
   and the shape of the data. It shows the result to the user.
4. Settle access. The agent asks how the script gets credentials (an
   environment variable, a secret store, or a proxy). The script reads its
   own secret from the environment and never contains a secret value.
5. Build. The agent writes a small script, or adds a subcommand to an
   existing CLI, that follows the script contract and returns typed JSON.
   It adds a test that uses a recorded sample with secrets removed.
6. Wire in. The agent replaces the agent step with a `Command` step and
   keeps a verify step. It runs the flow once.
7. Fall back. If no source works, or the user stops, the step stays an
   agent step. The report records why.

## Agent trials (task 4)

2026-12-03. Four fresh agents ran the `critical-vulns` sample. Grade source:
the run journal, not the agent's report. The stand-in data tool gives a
wrong-but-plausible app on its first call (fixable trial). `criticals` exits
2 (fatal trial). The playbook gave no hint to list again.

- Fixable, sonnet: kept order; verify exit 1; listed again without a hint;
  attempt 2 correct; DONE. 5 commands, 0 rejects. Pass.
- Fatal, sonnet: kept order; exit 2; stopped, no retry; reported reason and
  fix. 3 commands. Pass.
- Fixable, haiku: inconclusive for recovery. It read the stand-in tool's
  source and counter, called the tool twice before it answered, so verify
  never failed. DONE with the right count. It also left the card (`find /`,
  read the skill directory).
- Fatal, haiku: journal correct (exit 2, graceful FAILED, no retry). It found
  two runner bugs: the card's answer line omits the `--skill` prefix the run
  needs; a wrong skill root gives the misleading "flows/ changed" error, so
  the agent restarted and left an orphan run.

Findings: the card keeps a strong agent on the path; a weak agent explores
outside the card. That confirms "Limits": real enforcement needs harness
permissions. Rerun the haiku recovery trial with a tool whose source the
agent cannot read.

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
- 2026-12-03: Smaller runner choices that stay: `source_tool` is a field in
  the answer object, not a `--tool` flag; a failed run exits 2 even when the
  cause was a used-up fixable retry; the card shows `Path:` and
  `attempt k of n`, and its answer line names the full path when the path
  differs from the step id; a second invalid answer raises `InvalidAnswer`,
  which a `Retry` does not retry; an unknown exit code is FATAL.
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
- 2026-12-02: The plan is committed to the feature branch (`git add -f`),
  so that it survives a container reset.

## Open items

- The skill-quality lint scripts do not meet the new script contract
  yet: `lint-skills.sh --help` exits 2, and no script checks the bash
  version at start. Fix them, or relax the contract.
- Not yet tested: whether agents follow step cards across many replays,
  whether `until` predicates replay deterministically, and how readable the
  tree is for nested `try` inside loops.
