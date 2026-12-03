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
     placeholders, the loop model, errors, the validator, and the CLI
     commands `start`, `done`, `next`, `show`, `step`, `vars`, `validate`,
     `test`.
   - Sample flow: `critical-vulns` (see "Sample flow"). Run it with
     `flow test` and fake answers.
   - Run fresh agents through the sample flow with a forced fixable error
     (exit 1) and a forced fatal error (exit 2). Record whether they keep
     order, recover, and exit gracefully.
   - Add `Router`, then `parallel` and `pmap`, last.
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
   - For each skill with `shape: runbook`, the skill-quality lint runs
     `flow validate` on each file in `flows/`.
   - It warns when a runbook's vendored runner differs from the master copy
     (hash compare).
   - It warns about routing words in a runbook's playbook markdown ("go to
     step", "skip to", "if ... then go"). Router playbooks keep their
     routing words, because the agent follows them.
7. Helper skill `runbook-builder`: convert and harden playbooks (see "Helper skill").

## Flow-runner design

### Principles

- Judgment produces values; control flow is deterministic. The agent never
  picks the next step.
- Every agent task is bounded: one instruction, the given context, and a
  fixed output type or a fixed list of options. No free-form planning.
- Markdown holds the content (what to do and how). People read and edit it.
  Python holds the paths (order, conditions, inputs, outputs).
- The agent moves through a playbook only with the `flow` CLI. The CLI
  returns the next step card with exactly the context that the step needs.
  The agent does not choose which file to read.
- The agent finds, a script verifies, scripts use. When the agent extracts
  a value, a script checks it before later steps depend on it.
- Each run records the basis of its result: rule, agent or human.

### Runtime and layout

- Flows are restricted Python files. Python 3.11+ standard library only.
- The runner is vendored into each skill (`scripts/flow/`). The master copy
  lives in `skill-quality`.
- Resume uses deterministic replay: each core call is journaled. When an
  agent or human step has no recorded answer, the runner stops and prints a
  step card. `flow done` records the answer and replays `main()` from the
  top. A changed flow file (hash mismatch) fails closed. A changed markdown
  section (hash mismatch) gives a warning only, because it does not change
  the path.

Runbook skill layout:

```
my-skill/
  SKILL.md                     # shape: runbook; short: "Run: flow start <id>"
  playbooks/<name>.md          # content, one heading per step
  references/<name>.md         # shared context
  flows/main.py                # entry flow or router
  flows/<name>.py              # paths for each playbook
  flows/steps.py               # optional skill-local primitives
  scripts/                     # deterministic scripts used by Command steps
  scripts/flow/                # vendored runner
```

### Object model

Metadata and options are typed properties on objects, not loose arguments.

- `Flow` (base class). Class properties: `id`, `version`, `trigger`,
  `inputs` (dataclass), `output` (dataclass), `limits`
  (`Limits(max_steps, max_minutes, max_parallel)`), `requires`
  (`[Tool("python", "3.12"), ...]`, checked at start, exit 2 if missing),
  `secrets` (`[Secret("NAME")]`, values redacted everywhere), `workdir`,
  `writes` (paths the flow may write). Entry point:
  `main(self, i: Inputs) -> Output`. `flow start --set k=v` parses the
  input fields (str, int, float, bool, Path, Literal, list, dataclass,
  datetime, date; a datetime without a time zone is rejected).
- `Router(Flow)`: `routes = [Route(name, when, flow, not_for)]` and
  `default` (an `Ask`). Route order decides which route wins. The first
  step is a `Decide` over the routes. This lets one runbook cover several
  flows. It is separate from the router skill shape.
- `Doc(path)` and `Doc(path).section(heading)`: markdown content. The CLI
  loads the text into the step card.
- Step kinds:
  - `Command(argv, timeout, env, cwd, check, returns)`: a script. The
    runner runs it. The agent never sees it. `returns` parses stdout JSON
    into a type.
  - `Do(doc, context, returns)`: an instruction for the agent. `returns`
    can be `None` (the agent only marks the step done).
  - `Collect(doc, use, args, returns, forbid)`: the agent gets
    data with the named tools only (for example an MCP) and returns it in
    the `returns` type. Each record carries `source_tool`; the runner
    rejects a tool that is not in `use`.
  - `Decide(question, facts, options, cite)`: the agent picks one option
    from a fixed dict of `{label: meaning}`, using only the named facts.
    With `cite=True` the answer must name existing fact IDs.
  - `Ask(question, options)`: a question for the human.
- `Retry(until, retries, delay)`: see "Loops".
- `@step(retry=..., irreversible=..., rollback=..., timeout=...)`: a scope
  that groups several steps. Its options are properties.
- `Result`: `ok`, `kind` (`Exit`), `json`, `duration`, `parse(type)`.
- `Exit` enum, the same for all flows: `OK = 0`, `FIXABLE = 1`,
  `FATAL = 2`, `TRANSIENT = 75`.
- `Failure(reason, safe_state, record)`: the argument of `failed()`.
- Errors: `FlowError` > `StepFailed(step_path, kind, result)` >
  `Transient`, `Fixable`, `Fatal`; `Timeout`; `Rejected`; `InvalidAnswer`
  (an invalid agent answer is shown again once, then raises);
  `FlowFailed`. An uncaught error goes to `failed()` and runs open
  `finally` blocks.
- `Parallel(join="all"|"any"|"first_ok", max_parallel)` and
  `pmap(id, items, fn, max_parallel)`. Journal keyed by step path. Pending
  agent steps are answered by path.

### Methods on the flow

All journaled: `self.run`, `self.do`, `self.collect`, `self.decide`,
`self.ask`, `self.call`, `self.read`, `self.write` (paths in `writes`
only), `self.secret`, `self.wait`, `self.sleep`,
`self.now(id, tz="UTC") -> datetime`, `self.today(id, tz) -> date`,
`self.deadline(id, after=timedelta)`, `self.expired(id, dl)`, `self.note`,
`self.done`, `self.failed`.

Time types re-exported from `flow`: `datetime`, `date`, `timedelta`,
`ZoneInfo`. Every journal entry stores `started_at` and `ended_at` in UTC.
A missing tz database exits 2 with a clear message.

### Variables

- A step's return value is a normal Python variable with a declared type.
  Later steps use it, whether they are agent steps or scripts.
- `{name}` placeholders in a `Command` argv or in `Doc` text are filled
  from the step's arguments.
- Branded types, for example `AppId = Branded(str, pattern=...)`, check
  the format when the agent answers. A wrong value never reaches a script.
- The journal stores each value, so a replay gives the same value without
  asking the agent again. `flow vars` lists them.

### Control flow and loops

- Plain Python `if`/`elif`/`else`/`match`, `for ... else`, `break`,
  `continue`, functions, lambdas, comprehensions, f-strings, dataclasses,
  Enum, Literal. Helper: `expect`.
- Loops use Ansible's model. Two mechanisms only:
  - Loop over items: plain `for` over a finite list or `range(N)`. No
    `while`.
  - Repeat until a condition: every step method and every `@step` scope
    takes `retry=Retry(until=<predicate on the result>, retries=3,
    delay=5)`. `retries` = extra attempts after the first. The delay is a
    journaled `sleep`. Each attempt is journaled at
    `<step path>/attempt-<k>`. When the retries are used up, the step
    raises `StepFailed` with the last result.
  - `Retry` on a `@step` scope is our extension; Ansible does not allow
    `until` on a block. It covers repeats of more than one step, such as
    collect, then verify, then collect again.

### Step card

```
COLLECT find-app (critical-vulns, step 1 of 3)
Inputs: repo=github.com/acme/billing-api
From: playbooks/ox.md > Find the application for a repo
  <section text, loaded by the CLI>
Use: mcp__ox-security__getApplications
Return: {app_id: 24 hex chars, name: str, matched_on: repo_url|repo_name}
Answer with: flow done find-app --json '<object>'
```

A `Decide` card lists the facts (with IDs) and the options with their
meanings. A `Do` card shows the instruction, the context and the return
shape.

### CLI

`start`, `next`, `done <path> k=v | --json`, `abort`, `resume`;
`show --tree|--mermaid|--json` (nodes labeled with markdown headings),
`step <path>`, `vars`, `log <path> [--pass N]`, `status`, `history`;
`validate`, `test` (fake exits and answers), `plan`; `report`; `export`,
`import`; `gc`.

### Validator

- Imports only from `flow` and the skill's `flows/`. No `while`,
  recursion, `eval`, `exec`, `open`, `os`, `subprocess`, `time`.
- Step IDs are literal and unique.
- `for` only over a list literal, a list variable or `range(N)`. `Retry`
  only with a literal `retries`.
- Every path ends in `done` or `failed`.
- Parallel branches do not assign shared variables.
- Each referenced markdown file and heading exists. A playbook section
  that no step uses gives a warning.
- Each `{name}` placeholder has a value. No variable is used before a step
  sets it on every path.
- Each `Decide` has 2 or more options. Each `Collect` has `use` and
  `returns`.
- Router rules: one condition per route, a `not_for` for each near
  neighbor, a default route.
- The subset is a lint for authors, not a sandbox. Flows are trusted skill
  code.

### Limits

- The runner cannot see which tools the agent calls. `use` and `forbid`
  are instructions plus an audit (`source_tool`). Real enforcement needs
  harness permissions, for example a subagent that has only that tool.
- Run state: `.flow/runs/<run-id>/` (`state.json`, journal, step logs).
  Keep it out of git.

### Library

`require`, `gate`, `verify`, `with_rollback`, `irreversible`, `approve`,
`delegate`, `review`, `measure`, `compare`, `skip`, `checkpoint`.
Composites use only core methods.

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
   content only. Write `flows/*.py` with the paths. Run `flow validate`
   and `flow test`.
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
   environment variable, a secret store, or a proxy). The script never
   contains a secret value. The flow declares the secret in `secrets` and
   the tool in `requires`.
5. Build. The agent writes a small script, or adds a subcommand to an
   existing CLI, that follows the script contract and returns typed JSON.
   It adds a test that uses a recorded sample with secrets removed.
6. Wire in. The agent replaces the agent step with a `Command` step and
   keeps a verify step. It runs `flow validate` and `flow test`.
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
  one codec). Grafts: replay check of the finished run with zero new
  entries; factual failure card (steps that ran, record dir, next line);
  write-ahead intent entry before each command, with a stderr notice when
  a command runs again after a crash; `begin` entry for irreversible steps
  that fails closed; `replayed` and `executed` counters; `flock` lock.
  Design files: scratchpad `arena-flow-runner/` (not durable).
- 2026-12-03: New validator rule (user approved): FAIL on bare `except:`,
  `except BaseException`, and `return`, `break` or `continue` inside
  `finally`. They can swallow the runner's suspend signal.
- 2026-12-03: `Collect.if_empty` is removed (user choice). Empty can be a
  valid result. The `returns` type says whether empty is allowed, and the
  flow code decides what to do with it.
- 2026-12-03: Smaller runner choices: `source_tool` is a field in the
  answer object, not a `--tool` flag; a failed run exits 2 even when the
  cause was a used-up fixable retry; the card shows `Path:` and
  `attempt k of n`, and its answer line names the full path when the path
  differs from the step id; step ids may not contain `$`, `/` or `#`;
  `flow start` refuses a flow with validate FAILs; the validator imports the
  flow in a second phase (flows are trusted code); a second invalid answer
  raises `InvalidAnswer`, which a `Retry` does not retry; an unknown exit
  code is FATAL; an uncaught Python error goes to `failed()`.
- 2026-12-03: Threat model (user decision): the flow author is trusted.
  Redaction of declared `secrets` is a convenience against accidental
  leaks in tool output, not a sandbox. Do not harden the validator
  against flow code that reads the environment, and do not fix leaks that
  need hostile flow code or a secret value that equals flow text (a field
  name, option label, or step id). The round 2 review of `a155ed0` raised
  only such findings, so they are closed as out of scope. Four hardening
  rules from the review rounds are removed for the same reason: the
  validator no longer bans `KeyboardInterrupt`, payload dict keys are not
  redacted (string values only), a short secret value is not refused, and
  `--run` takes any run id.
- 2026-12-02: The plan is committed to the feature branch (`git add -f`),
  so that it survives a container reset.

## Open items

- The skill-quality lint scripts do not meet the new script contract
  yet: `lint-skills.sh --help` exits 2, and no script checks the bash
  version at start. Fix them, or relax the contract.
- Size risk: the runner is about 2,000 to 2,500 lines plus tests (a
  guess). Concurrency with replay is the riskiest part.
- Not yet tested: whether agents follow step cards across many replays,
  whether `until` predicates replay deterministically, and how readable the
  tree is for nested `try` inside loops.
