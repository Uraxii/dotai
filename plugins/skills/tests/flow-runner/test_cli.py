import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import support

TOOL = "mcp__ox-security__getApplications"
REPO = "github.com/acme/billing-api"
BAD_SHAPE = {"app_id": "billing", "name": "billing-web", "matched_on": "repo_name",
             "source_tool": TOOL}
WRONG_APP = BAD_SHAPE | {"app_id": "5f3a9c0de1b2a3c4d5e6f701"}
RIGHT_APP = {"app_id": "5f3a9c0de1b2a3c4d5e6f7a8", "name": "billing-api",
             "matched_on": "repo_url", "source_tool": TOOL}
SECTION = f"""From: playbooks/ox.md > Find the application for a repo
  List the OX applications. Pick the one whose repository URL is `{REPO}`.
  If no URL matches, pick the one whose name is the repository name, and set
  `matched_on` to `repo_name`. Do not guess between two candidates: return the
  first exact match only.
Use: {TOOL}
Return: {{app_id: str matching ^[0-9a-f]{{24}}$, name: str, matched_on: repo_url|repo_name, \
source_tool: one of Use}}
"""
FIRST_CARD = f"""COLLECT find-app (critical-vulns, step 1 of 3, attempt 1 of 2)
Path: map-repo/attempt-1/find-app
Inputs: repo={REPO}
{SECTION}Answer with: flow done map-repo/attempt-1/find-app --json '<object>'
"""
INVALID_CARD = f"""COLLECT find-app (critical-vulns, step 1 of 3, attempt 1 of 2)
Path: map-repo/attempt-1/find-app
Inputs: repo={REPO}
Your last answer was invalid. This is the last try.
  FAIL  app_id: expected str matching ^[0-9a-f]{{24}}$, got "billing"
        fix: answer again with a value of that shape
{SECTION}Answer with: flow done map-repo/attempt-1/find-app --json '<object>'
"""
REPAIR_CARD = f"""COLLECT find-app (critical-vulns, step 1 of 3, attempt 2 of 2)
Path: map-repo/attempt-2/find-app
Inputs: repo={REPO}
Previous attempt failed: map-repo/attempt-1/verify-app: exit 1 (fixable)
  FAIL  app 5f3a9c0de1b2a3c4d5e6f701: not linked to {REPO}
        fix: return the application whose repository URL is this repo
{SECTION}Answer with: flow done map-repo/attempt-2/find-app --json '<object>'
"""
DONE_CARD = f"""DONE critical-vulns
{{"repo": "{REPO}", "app_id": "5f3a9c0de1b2a3c4d5e6f7a8", "critical": 3}}
"""
FAILED_CARD = """FAILED critical-vulns
Reason: criticals: exit 2 (fatal)
  FAIL  OX API: 401 unauthorized
        fix: set OX_API_KEY
Steps that ran: map-repo/attempt-1/find-app (agent), map-repo/attempt-1/verify-app (ok), \
criticals (fatal)
Record: .flow/runs/<run>
Next: stop. Do not retry. Report the reason to the user.
"""


class CliCase(unittest.TestCase):
    skill = support.FIXTURE

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if k != "OX_API_KEY"}

    def flow(self, *args: str, skill_flag: bool = True) -> tuple[int, str, str]:
        named = ["--skill", str(self.skill)] if skill_flag else []
        done = subprocess.run([sys.executable, str(support.RUNNER), *named, *args],
                              cwd=self.cwd, env=self.env, capture_output=True, text=True)
        return done.returncode, re.sub(r"runs/[\w-]+", "runs/<run>", done.stdout), done.stderr

    def start(self):
        return self.flow("start", "critical-vulns", "--set", f"repo={REPO}")

    def run_dir(self) -> Path:
        return next(self.cwd.glob(".flow/runs/*"))

    def hold(self, run_dir: Path) -> None:
        """Another process holds the lock of the run until the test ends."""
        holder = subprocess.Popen(
            [sys.executable, "-c",
             "import sys, time; sys.path.insert(0, sys.argv[1])\n"
             "from pathlib import Path\nfrom flow import journal\n"
             "with journal.locked(Path(sys.argv[2])):\n"
             "    print('held', flush=True); time.sleep(60)",
             str(support.SCRIPTS), str(run_dir)],
            stdout=subprocess.PIPE, text=True)
        self.addCleanup(holder.stdout.close)
        self.addCleanup(holder.wait)
        self.addCleanup(holder.kill)
        self.assertEqual(holder.stdout.readline(), "held\n")

    def journal_lines(self) -> list[dict]:
        files = list(self.cwd.glob(".flow/runs/*/journal.jsonl"))
        return [json.loads(line) for f in files for line in f.read_text().splitlines()]


class EndToEnd(CliCase):
    def test_start_bad_answer_repair_then_done(self):
        self.env["OX_API_KEY"] = "test-key"
        code, out, err = self.start()
        self.assertEqual((code, out), (0, FIRST_CARD))
        self.assertRegex(err, r"^# run critical-vulns-\d{8}T\d{6}Z-[0-9a-f]{4}\n")

        code, out, err = self.flow("done", "find-app", "--json", json.dumps(BAD_SHAPE))
        self.assertEqual((code, out), (1, INVALID_CARD))
        self.assertEqual(self.journal_lines()[-1]["t"], "reject")

        code, out, err = self.flow("done", "map-repo/attempt-1/find-app", "--json",
                                   json.dumps(WRONG_APP))
        self.assertEqual((code, out), (0, REPAIR_CARD))
        self.assertRegex(err, r"# run map-repo/attempt-1/verify-app \.\.\. exit 1 \(fixable\) "
                              r"\(\d+\.\ds\)\n# replayed 1, executed 1\n")

        code, out, err = self.flow("next")
        self.assertEqual((code, out, err), (0, REPAIR_CARD, "# replayed 2, executed 0\n"))

        code, out, err = self.flow("done", "map-repo/attempt-2/find-app", "--json",
                                   json.dumps(RIGHT_APP))
        self.assertEqual((code, out), (0, DONE_CARD))
        self.assertIn("# replayed 3, executed 2\n", err)

        self.assertEqual(self.flow("next"), (0, DONE_CARD, "# replayed 0, executed 0\n"))
        self.assertEqual([r["path"] for r in self.journal_lines() if r["t"] == "entry"], [
            "map-repo/attempt-1/find-app", "map-repo/attempt-1/verify-app",
            "map-repo/attempt-2/find-app", "map-repo/attempt-2/verify-app", "criticals", "$done"])

    def test_exit_2_prints_the_failed_card_and_the_run_stays_failed(self):
        self.start()
        code, out, err = self.flow("done", "find-app", "--json", json.dumps(RIGHT_APP))
        self.assertEqual((code, out), (2, FAILED_CARD))
        self.assertRegex(err, r"# run criticals \.\.\. exit 2 \(fatal\)")
        self.assertEqual(self.flow("next"), (2, FAILED_CARD, "# replayed 0, executed 0\n"))

    def test_hole_1_repeated_done_reprints_the_current_card_and_records_nothing(self):
        self.start()
        answer = ("done", "map-repo/attempt-1/find-app", "--json", json.dumps(WRONG_APP))
        self.flow(*answer)
        lines = len(self.journal_lines())
        code, out, err = self.flow(*answer)
        self.assertEqual((code, out), (0, REPAIR_CARD))
        self.assertEqual(err, "# map-repo/attempt-1/find-app already has an answer; nothing was "
                              "recorded\n# replayed 2, executed 0\n")
        code, out, err = self.flow("done", "find-app", "--json", json.dumps(WRONG_APP))
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err, "FAIL  `find-app` names 2 steps: map-repo/attempt-2/find-app, "
                              "map-repo/attempt-1/find-app\n"
                              "      fix: name the step by its full path, as the card shows it\n")
        self.assertEqual(len(self.journal_lines()), lines)

    def test_vars_and_step_show_the_recorded_values(self):
        self.start()
        self.flow("done", "find-app", "--json", json.dumps(WRONG_APP))
        code, out, _ = self.flow("vars")
        self.assertEqual((code, out), (0, (
            'map-repo/attempt-1/find-app    collect  agent  {"app_id": "5f3a9c0de1b2a3c4d5e6f701", '
            '"name": "billing-web", "matched_on": "repo_name"}\n'
            "map-repo/attempt-1/verify-app  run      rule   Fixable: exit 1 (fixable)\n")))
        code, out, err = self.flow("step", "verify-app")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, (
            "RUN verify-app (critical-vulns)\n"
            "Path: map-repo/attempt-1/verify-app\n"
            f"Inputs: app_id=5f3a9c0de1b2a3c4d5e6f701, repo={REPO}\n"
            'Argv: ["scripts/ox-app.py", "verify", "5f3a9c0de1b2a3c4d5e6f701", "--repo", '
            f'"{REPO}"]\n'
            "Outcome: Fixable: exit 1 (fixable)\n"
            "Log: .flow/runs/<run>/logs/2.log\n"))


class UsageAndExitCodes(CliCase):
    def test_hole_8_unparseable_json_is_a_usage_error_and_changes_nothing(self):
        self.start()
        code, out, err = self.flow("done", "find-app", "--json", "{not json")
        self.assertEqual((code, out), (2, ""))
        self.assertRegex(err, r"^FAIL  --json is not valid JSON \(.*\)\n"
                              r"      fix: pass one JSON value in single quotes\n$")
        self.assertEqual(self.journal_lines(), [])
        self.assertEqual(self.flow("next")[:2], (0, FIRST_CARD))

    def test_hole_8_bad_name_value_syntax_is_a_usage_error_and_changes_nothing(self):
        self.start()
        code, out, err = self.flow("done", "find-app", "billing")
        self.assertEqual((code, out, err), (2, "", (
            "FAIL  `billing` is not name=value\n"
            "      fix: write each value as name=value, or pass one --json value\n")))
        self.assertEqual(self.journal_lines(), [])

    def test_help_exits_0_and_names_the_exit_codes(self):
        code, out, err = self.flow("--help")
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.startswith("usage: flow [-h] [--skill SKILL] command ..."))
        self.assertIn("  2  stop: usage error", out)

    def test_missing_command_prints_usage_to_stderr_and_exits_2(self):
        code, out, err = self.flow()
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("usage: flow"))

    def test_next_without_a_run_exits_2_with_the_fix(self):
        code, out, err = self.flow("next")
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err.splitlines()[1], "      fix: start one with `flow start <flow-id>`")

    def test_unknown_flow_lists_the_known_flows(self):
        code, _, err = self.flow("start", "nope")
        self.assertEqual(code, 2)
        self.assertIn("(flows: critical-vulns)", err)

    def test_missing_input_exits_2(self):
        code, out, err = self.flow("start", "critical-vulns")
        self.assertEqual((code, out, err), (2, "", (
            'FAIL  input repo: expected str, got "nothing"\n'
            "      fix: pass each input as --set name=value\n")))

    def test_start_dry_run_creates_no_run(self):
        code, out, _ = self.flow("start", "critical-vulns", "--set", f"repo={REPO}", "--dry-run")
        self.assertEqual((code, out),
                         (0, f'would start critical-vulns with {{"repo": "{REPO}"}}\n'))
        self.assertFalse((self.cwd / ".flow").exists())

    def test_done_dry_run_checks_the_answer_and_records_nothing(self):
        self.start()
        code, out, _ = self.flow("done", "find-app", "--dry-run", "--json", json.dumps(RIGHT_APP))
        self.assertEqual(code, 0)
        self.assertEqual(out, 'would record find-app: {"value": {"app_id": '
                              '"5f3a9c0de1b2a3c4d5e6f7a8", "name": "billing-api", '
                              '"matched_on": "repo_url"}}\n')
        code, out, _ = self.flow("done", "find-app", "--dry-run", "--json", json.dumps(BAD_SHAPE))
        self.assertEqual((code, out.splitlines()[0]), (
            1, 'FAIL  app_id: expected str matching ^[0-9a-f]{24}$, got "billing"'))
        self.assertEqual(self.journal_lines(), [])

    def test_old_python_exits_2_with_both_versions(self):
        code = ("import runpy, sys\nsys.version_info = (3, 10, 4, 'final', 0)\n"
                f"runpy.run_path({str(support.RUNNER)!r}, run_name='__main__')")
        done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout, done.stderr),
                         (2, "", "flow: needs Python 3.11 or later, found 3.10.4\n"))

    def test_test_command_runs_every_case(self):
        code, out, err = self.flow("test", "critical-vulns")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "ok    exit-1-repair\nok    exit-1-twice\nok    exit-2-fatal\n"
                              "ok    happy\nok    invalid-answer-twice\n")

    def test_test_command_exits_1_on_a_failing_case(self):
        case = json.loads((self.skill / "flows/tests/critical-vulns/happy.json").read_text())
        case["expect"]["status"] = "failed"
        (self.cwd / "wrong.json").write_text(json.dumps(case))
        code, out, _ = self.flow("test", "critical-vulns", "--case", "wrong.json")
        self.assertEqual((code, out), (1, (
            "FAIL  wrong: status: expected failed, got done\n"
            "      fix: change the flow or the case file wrong.json\n")))


TRIAGE = '''
    @dataclass(frozen=True)
    class In:
        ticket: str

    @dataclass(frozen=True)
    class Out:
        route: str
        approved: str

    class Triage(Flow):
        id = "triage"
        inputs = In
        output = Out
        pick = Decide("Which team owns {ticket}?", {"api": "the API team", "web": "the web team"},
                      facts=["labels"], cite=True)
        confirm = Ask("Send {ticket} to {team}?", {"yes": "send it", "no": "stop"})
        apply = Do(Doc("playbooks/p.md").section("Work"))

        def main(self, i: In) -> Out:
            team = self.decide("pick", self.pick, ticket=i.ticket, labels=["backend", "p1"])
            approved = self.ask("confirm", self.confirm, ticket=i.ticket, team=team)
            self.do("apply", self.apply, repo=team)
            return self.done(Out(route=team, approved=approved))
'''


class OtherStepKinds(CliCase):
    def setUp(self):
        super().setUp()
        self.skill = support.Skill(self, TRIAGE).root

    def test_decide_ask_and_do_cards_and_answers(self):
        code, out, _ = self.flow("start", "triage", "--set", "ticket=T-1")
        self.assertEqual((code, out), (0, (
            "DECIDE pick (triage, step 1 of 3)\n"
            'Inputs: ticket=T-1, labels=["backend","p1"]\n'
            "Question: Which team owns T-1?\n"
            "Facts:\n"
            '  labels: ["backend","p1"]\n'
            "Options:\n"
            "  api: the API team\n"
            "  web: the web team\n"
            "Cite: list the fact IDs that you used\n"
            "Answer with: flow done pick --json "
            """'{"option": "<label>", "cite": ["<fact id>"]}'\n""")))

        code, out, _ = self.flow("done", "pick", "--json", '{"option": "api", "cite": ["mood"]}')
        self.assertEqual(code, 1)
        self.assertIn(
            '  FAIL  cite: expected a list with one or more of labels, got ["mood"]\n', out)

        code, out, _ = self.flow("done", "pick", "--json", '{"option": "api", "cite": ["labels"]}')
        self.assertEqual((code, out), (0, (
            "ASK confirm (triage, step 2 of 3)\n"
            "Inputs: ticket=T-1, team=api\n"
            "Ask the user this question. Do not answer it yourself.\n"
            "Question: Send T-1 to api?\n"
            "Options:\n"
            "  yes: send it\n"
            "  no: stop\n"
            "Answer with: flow done confirm answer=<label>\n")))

        code, out, _ = self.flow("done", "confirm", "answer=yes")
        self.assertEqual((code, out), (0, (
            "DO apply (triage, step 3 of 3)\n"
            "Inputs: repo=api\n"
            "From: playbooks/p.md > Work\n"
            "  Do the work for api.\n"
            "Return: nothing\n"
            "Answer with: flow done apply\n")))

        self.assertEqual(self.flow("done", "apply")[:2],
                         (0, 'DONE triage\n{"route": "api", "approved": "yes"}\n'))
        entries = [r for r in self.journal_lines() if r["t"] == "entry"]
        self.assertEqual([(e["basis"], e.get("meta", {}).get("cite")) for e in entries],
                         [("agent", ["labels"]), ("human", None), ("agent", None), ("rule", None)])


class SkillRoot(CliCase):
    def test_next_and_done_work_as_the_card_prints_them_without_the_skill_flag(self):
        self.start()
        self.assertEqual(self.flow("next", skill_flag=False)[:2], (0, FIRST_CARD))
        code, out, _ = self.flow("done", "find-app", "--json", json.dumps(BAD_SHAPE),
                                 skill_flag=False)
        self.assertEqual((code, out), (1, INVALID_CARD))

    def test_a_wrong_skill_root_names_the_skill_of_the_run(self):
        self.start()
        run_id = self.run_dir().name
        self.skill = support.Skill(self, TRIAGE).root
        code, out, err = self.flow("next")
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err, (
            f"FAIL  run {run_id} belongs to the skill {support.FIXTURE}, not {self.skill}\n"
            "      fix: run the command again without --skill, or with --skill "
            f"{support.FIXTURE}\n"))

    def test_start_warns_about_a_run_that_still_waits_and_not_about_an_ended_run(self):
        self.start()
        waiting = self.run_dir().name
        code, out, err = self.start()
        self.assertEqual((code, out), (0, FIRST_CARD))
        self.assertIn(f"# warning: run {waiting} still waits for an answer; "
                      f"`flow next --run {waiting}` goes back to it\n", err)
        self.assertEqual(self.flow("done", "find-app", "--json", json.dumps(RIGHT_APP))[0], 2)
        self.assertNotIn("warning", self.start()[2])

    def test_start_warns_about_a_run_that_another_command_holds(self):
        self.start()
        busy = self.run_dir().name
        self.hold(self.run_dir())
        code, out, err = self.start()
        self.assertEqual((code, out), (0, FIRST_CARD))
        self.assertIn(f"# warning: another flow command still works on run {busy}; "
                      f"`flow next --run {busy}` goes back to it\n", err)


TORN = '{"t":"entry","seq":1,"pa'
WHOLE = '{"t":"intent","path":"criticals","at":"2026-12-03T10:00:00+00:00"}\n'


class JournalReaders(CliCase):
    def torn_journal(self) -> Path:
        self.start()
        file = self.run_dir() / "journal.jsonl"
        file.write_text(WHOLE + TORN)
        return file

    def test_a_reader_is_refused_while_a_writer_holds_the_run_and_cuts_nothing(self):
        file = self.torn_journal()
        self.hold(file.parent)
        for command in ("vars", "next"):
            with self.subTest(command):
                code, out, err = self.flow(command)
                self.assertEqual((code, out, err), (2, "", (
                    f"FAIL  another flow command holds the run {file.parent.name}\n"
                    "      fix: wait for it to end, then run this command again\n")))
                self.assertEqual(file.read_text(), WHOLE + TORN)

    def test_a_reader_never_repairs_a_torn_line_and_the_next_writer_does(self):
        file = self.torn_journal()
        self.assertEqual(self.flow("vars"), (0, "\n", ""))
        self.assertEqual(file.read_text(), WHOLE + TORN)
        code, out, err = self.flow("next")
        self.assertEqual((code, out), (0, FIRST_CARD))
        self.assertEqual(err, "# cut a torn last line from the journal\n"
                              "# replayed 0, executed 0\n")
        self.assertEqual(file.read_text(), WHOLE)


PROBE = """
    @dataclass(frozen=True)
    class In:
        name: str = "none"
        token: str = ""

        def __post_init__(self):
            if self.token:
                raise RuntimeError(f"cannot use {self.token}")

    @dataclass(frozen=True)
    class Out:
        text: str = ""

    class Probe(Flow):
        id = "probe"
        inputs = In
        output = Out
        secrets = [Secret("FLOW_TEST_KEY")]
        show = Command(["python3", "scripts/show.py", "{name}"], check=False)
        typed = Command(["python3", "scripts/show.py", "{name}"], returns=str)
        work = Do(Doc("playbooks/p.md").section("Work"), returns=int)
        say = Do(Doc("playbooks/p.md").section("Work"), returns=str)

        def main(self, i: In) -> Out:
            if i.name == "ask":
                self.do("work", self.work, repo="r")
            elif i.name.startswith("late-"):
                self.do("hold", self.work, repo="r")
                self.run("late", self.show, name=i.name)
            elif i.name == "answer":
                self.run("echo", self.show, name=self.do("say", self.say, repo="r"))
            elif i.name == "big-value":
                self.run("typed", self.typed, name=i.name)
            else:
                self.run("show", self.show, name=i.name)
            return self.done(Out())
"""
SHOW_SCRIPT = """\
import json, os, sys, time
with open("argv.log", "a") as log:
    log.write(sys.argv[1] + "\\n")
if sys.argv[1] == "secret":
    print(json.dumps({"token": os.environ["FLOW_TEST_KEY"]}, ensure_ascii=False))
if sys.argv[1] in ("big", "big-value"):
    print(json.dumps("x" * 2_000_000))
if sys.argv[1] == "straddle":
    print("a" * 100 + os.environ["FLOW_TEST_KEY"] + "b" * 3980)
if sys.argv[1] == "wait" and not os.path.exists("started"):
    open("started", "w").close()
    time.sleep(60)
"""
REDACTED = "[redacted:FLOW_TEST_KEY]"
LONG_SECRET = "tok-0123456789abcdefghijABCDEFGHIJ-40chr"


class SecretsAndBounds(CliCase):
    def setUp(self):
        super().setUp()
        self.use(PROBE)

    def use(self, source: str) -> None:
        skill = support.Skill(self, source)
        (skill.root / "scripts").mkdir()
        (skill.root / "scripts" / "show.py").write_text(SHOW_SCRIPT)
        self.skill = skill.root

    def kept(self, step: str = "show") -> str:
        """Every file of the run, and what `vars` and `step` print."""
        stored = "".join(f.read_text() for f in self.run_dir().rglob("*") if f.is_file())
        return stored + self.flow("vars")[1] + self.flow("step", step)[1]

    def argv(self) -> list[str]:
        """The value of {name} that each run of show.py got."""
        return (self.skill / "argv.log").read_text().splitlines()

    def result(self) -> dict:
        return next(r for r in self.journal_lines() if r.get("path") == "show"
                    and r["t"] == "entry")["ok"]["value"]

    def test_a_secret_inside_json_output_is_redacted_in_every_stored_form(self):
        secret = 'p"w\\é-secret'
        self.env["FLOW_TEST_KEY"] = secret
        code, out, _ = self.flow("start", "probe", "--set", "name=secret")
        self.assertEqual((code, out), (0, 'DONE probe\n{"text": ""}\n'))
        result = self.result()
        self.assertEqual(result["json"], {"token": REDACTED})
        self.assertEqual(result["stdout_tail"], '{"token": "%s"}' % REDACTED)
        stored = "".join(f.read_text() for f in self.run_dir().rglob("*") if f.is_file())
        shown = self.flow("vars")[1] + self.flow("step", "show")[1]
        once = json.dumps(secret)[1:-1]
        for form in (secret, once, json.dumps(once)[1:-1], "w\\\\\\\\"):
            self.assertNotIn(form, stored + shown)

    def test_a_start_input_with_a_secret_reaches_the_script_as_the_real_value(self):
        self.env["FLOW_TEST_KEY"] = "s3cr3t-value"
        code, out, _ = self.flow("start", "probe", "--set", "name=x-s3cr3t-value")
        self.assertEqual((code, out), (0, 'DONE probe\n{"text": ""}\n'))
        self.assertEqual(self.argv(), ["x-s3cr3t-value"])
        self.assertNotIn("s3cr3t-value", self.kept())

    def test_a_start_input_with_a_secret_reaches_the_script_on_a_replay(self):
        self.env["FLOW_TEST_KEY"] = "s3cr3t-value"
        self.assertEqual(self.flow("start", "probe", "--set", "name=late-s3cr3t-value")[0], 0)
        code, out, _ = self.flow("done", "hold", "--json", "1")
        self.assertEqual((code, out), (0, 'DONE probe\n{"text": ""}\n'))
        self.assertEqual(self.argv(), ["late-s3cr3t-value"])
        self.assertNotIn("s3cr3t-value", self.kept("late"))

    def test_an_answer_with_a_secret_reaches_a_later_script_as_the_real_value(self):
        self.env["FLOW_TEST_KEY"] = "s3cr3t-value"
        self.flow("start", "probe", "--set", "name=answer")
        code, out, _ = self.flow("done", "say", "--json", json.dumps("my-s3cr3t-value"))
        self.assertEqual((code, out), (0, 'DONE probe\n{"text": ""}\n'))
        self.assertEqual(self.argv(), ["my-s3cr3t-value"])
        self.assertNotIn("s3cr3t-value", self.kept("echo"))

    def test_a_one_letter_secret_gives_one_marker_per_place_and_the_script_the_input(self):
        self.env["FLOW_TEST_KEY"] = "t"
        self.flow("start", "probe", "--set", "name=late-t")
        self.assertEqual(self.flow("done", "hold", "--json", "1")[0], 0)
        self.assertEqual(self.argv(), ["late-t"])
        stored = json.loads((self.run_dir() / "state.json").read_text())["inputs"]["name"]
        self.assertEqual(stored, f"la{REDACTED}e-{REDACTED}")
        self.assertIn(f"Inputs: name=la{REDACTED}e-{REDACTED}\n", self.flow("step", "late")[1])

    def test_a_replay_that_needs_a_secret_that_is_not_set_names_it_and_records_nothing(self):
        self.env["FLOW_TEST_KEY"] = "s3cr3t-value"
        self.flow("start", "probe", "--set", "name=late-s3cr3t-value")
        before = self.journal_lines()
        del self.env["FLOW_TEST_KEY"]
        self.assertEqual(self.flow("done", "hold", "--json", "1"), (2, "", (
            "FAIL  the run holds a value of the secret FLOW_TEST_KEY, and FLOW_TEST_KEY is "
            "not set\n"
            "      fix: set FLOW_TEST_KEY to its value at `flow start`, then run the command "
            "again\n")))
        self.assertEqual(self.journal_lines(), before)
        self.assertFalse((self.skill / "argv.log").exists())

    def test_a_huge_output_line_is_cut_in_the_journal(self):
        self.assertEqual(self.flow("start", "probe", "--set", "name=big")[0], 0)
        result = self.result()
        self.assertEqual(result["stdout_tail"], "... 1996002 chars cut\n" + "x" * 3999 + '"')
        self.assertIsNone(result["json"])
        self.assertLess((self.run_dir() / "journal.jsonl").stat().st_size, 10_000)

    def test_a_long_line_is_cut_on_stdout(self):
        self.flow("start", "probe", "--set", "name=" + "a" * 5000)
        lines = self.flow("step", "show")[1].splitlines()
        self.assertEqual(lines[2], "Inputs: name=" + "a" * 3987 + "... 1013 chars cut")
        self.assertEqual(max(map(len, lines)), 4000 + len("... 1013 chars cut"))

    def test_a_value_that_starts_with_a_dash_never_reaches_the_script(self):
        code, out, _ = self.flow("start", "probe", "--set", "name=--help")
        self.assertEqual(code, 2)
        self.assertEqual(out.splitlines()[:2], [
            "FAILED probe", "Reason: show: the value of {name} starts with `-`; the script "
            "would read it as an option"])
        self.assertEqual(list(self.run_dir().glob("logs/*")), [])

    def test_the_traceback_of_an_internal_error_is_redacted(self):
        self.env["FLOW_TEST_KEY"] = "s3cr3t-value"
        code, out, err = self.flow("start", "probe", "--set", "token=s3cr3t-value")
        self.assertEqual((code, out), (2, ""))
        self.assertIn(f"RuntimeError: cannot use {REDACTED}\n", err)
        self.assertNotIn("s3cr3t-value", err)

    def test_a_secret_that_the_output_cut_would_split_is_redacted_whole(self):
        self.env["FLOW_TEST_KEY"] = LONG_SECRET
        self.assertEqual(self.flow("start", "probe", "--set", "name=straddle")[0], 0)
        self.assertEqual(self.result()["stdout_tail"],
                         "... 104 chars cut\n" + "acted:FLOW_TEST_KEY]" + "b" * 3980)
        self.assertNotIn(LONG_SECRET[-8:], self.kept())

    def test_a_secret_that_the_cut_of_a_wrong_answer_would_split_is_redacted_whole(self):
        self.env["FLOW_TEST_KEY"] = LONG_SECRET
        self.flow("start", "probe", "--set", "name=ask")
        code, out, err = self.flow("done", "work", "--json", json.dumps("a" * 180 + LONG_SECRET))
        self.assertEqual(code, 1)
        reject = next(r for r in self.journal_lines() if r["t"] == "reject")
        self.assertEqual(reject["reason"], (
            'FAIL  expected int, got "' + "a" * 180 + "[redacted:FLOW_TEST... 6 chars cut\n"
            "      fix: answer again with a value of that shape"))
        stored = "".join(f.read_text() for f in self.run_dir().rglob("*") if f.is_file())
        self.assertNotIn(LONG_SECRET[:8], stored + out + err)

    def test_a_secret_that_is_part_of_a_step_id_leaves_the_journal_ids_whole(self):
        self.use(PROBE.replace('"show", self.show', '"deploy-production", self.show'))
        self.env["FLOW_TEST_KEY"] = "production"
        code, out, _ = self.flow("start", "probe", "--set", "name=secret")
        self.assertEqual((code, out), (0, 'DONE probe\n{"text": ""}\n'))
        entry = self.journal_lines()[1]
        self.assertEqual((entry["path"], entry["kind"], entry["basis"]),
                         ("deploy-production", "run", "rule"))
        self.assertEqual(entry["ok"]["value"]["json"], {"token": REDACTED})
        self.assertEqual(self.flow("step", "deploy-production")[1].splitlines()[0],
                         "RUN deploy-production (probe)")

    def test_a_typed_value_over_the_size_limit_fails_the_step_and_is_not_stored(self):
        code, out, _ = self.flow("start", "probe", "--set", "name=big-value")
        self.assertEqual(code, 2)
        self.assertEqual(out.splitlines()[:2], [
            "FAILED probe", "Reason: typed: stdout has 2000003 characters; a step value may "
            "have 100000 at most"])
        self.assertLess((self.run_dir() / "journal.jsonl").stat().st_size, 20_000)

    def test_ctrl_c_prints_no_traceback_and_the_run_can_go_on(self):
        named = ["--skill", str(self.skill), "start", "probe", "--set", "name=wait"]
        running = subprocess.Popen([sys.executable, str(support.RUNNER), *named], cwd=self.cwd,
                                   env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   text=True)
        self.addCleanup(running.kill)
        deadline = time.monotonic() + 30
        while not (self.skill / "started").exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        running.send_signal(signal.SIGINT)
        out, err = running.communicate(timeout=30)
        self.assertEqual((running.returncode, out), (130, ""))
        self.assertEqual(err.splitlines()[-2:], [
            "FAIL  flow was interrupted; the run is still open",
            "      fix: run `flow next` to go on with the run"])
        self.assertNotIn("Traceback", err)
        code, out, err = self.flow("next")
        self.assertEqual((code, out), (0, 'DONE probe\n{"text": ""}\n'))
        self.assertIn("# run again show: an earlier run stopped before its result was "
                      "recorded\n", err)


if __name__ == "__main__":
    unittest.main()
