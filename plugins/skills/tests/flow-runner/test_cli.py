import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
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


class RunIds(CliCase):
    def test_a_run_id_that_leaves_the_runs_directory_is_refused(self):
        self.start()
        shutil.copytree(self.run_dir(), self.cwd / "elsewhere")
        code, out, err = self.flow("vars", "--run", "../../elsewhere")
        self.assertEqual((code, out, err), (2, "", (
            "FAIL  `../../elsewhere` is not a run id\n"
            "      fix: pass the name of a directory in .flow/runs\n")))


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
        holder = subprocess.Popen(
            [sys.executable, "-c",
             "import sys, time; sys.path.insert(0, sys.argv[1])\n"
             "from pathlib import Path\nfrom flow import journal\n"
             "with journal.locked(Path(sys.argv[2])):\n"
             "    print('held', flush=True); time.sleep(60)",
             str(support.SCRIPTS), str(file.parent)],
            stdout=subprocess.PIPE, text=True)
        self.addCleanup(holder.stdout.close)
        self.addCleanup(holder.wait)
        self.addCleanup(holder.kill)
        self.assertEqual(holder.stdout.readline(), "held\n")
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

        def main(self, i: In) -> Out:
            self.run("show", self.show, name=i.name)
            return self.done(Out())
"""
SHOW_SCRIPT = """\
import json, os, sys
if sys.argv[1] == "secret":
    print(json.dumps({"token": os.environ["FLOW_TEST_KEY"]}, ensure_ascii=False))
if sys.argv[1] == "big":
    print(json.dumps("x" * 2_000_000))
"""
REDACTED = "[redacted:FLOW_TEST_KEY]"


class SecretsAndBounds(CliCase):
    def setUp(self):
        super().setUp()
        skill = support.Skill(self, PROBE)
        (skill.root / "scripts").mkdir()
        (skill.root / "scripts" / "show.py").write_text(SHOW_SCRIPT)
        self.skill = skill.root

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

    def test_a_very_short_secret_is_refused_before_a_run_starts(self):
        self.env["FLOW_TEST_KEY"] = "true"
        self.assertEqual(self.flow("start", "probe"), (2, "", (
            "FAIL  the secret FLOW_TEST_KEY has 4 characters; a value that short cannot be "
            "redacted without damage to other text\n"
            "      fix: give FLOW_TEST_KEY a value of 8 or more characters\n")))
        self.assertFalse((self.cwd / ".flow").exists())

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


if __name__ == "__main__":
    unittest.main()
