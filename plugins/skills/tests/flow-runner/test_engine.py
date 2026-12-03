import unittest

import support
from flow import loader
from flow.engine import Done, UsageError
from support import FakeExec

RIGHT = {"app_id": "5f3a9c0de1b2a3c4d5e6f7a8", "name": "billing-api", "matched_on": "repo_url"}
REPO = {"repo": "github.com/acme/billing-api"}


class CriticalVulns(unittest.TestCase):
    """The sample flow, driven through the engine with fake command exits."""

    def start(self, commands):
        file = support.FIXTURE / "flows" / "critical_vulns.py"
        skill = support.Skill.__new__(support.Skill)
        skill.root, skill.file = support.FIXTURE, file
        skill.flow = loader.load_flow(file, support.FIXTURE)
        tmp = support.tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        skill.state = support.Path(tmp.name)
        self.first = skill.start(REPO, commands)
        return skill

    def test_happy_path_ends_done(self):
        skill = self.start({"verify-app": [FakeExec(0)],
                            "criticals": [FakeExec(0, {"count": 3})]})
        self.assertEqual(self.first.outcome.pending.path, "find-app")
        after = skill.answer("find-app", RIGHT).replay
        self.assertEqual(after.outcome, Done({"repo": "github.com/acme/billing-api",
                                              "app_id": "5f3a9c0de1b2a3c4d5e6f7a8",
                                              "critical": 3}))
        self.assertEqual(skill.effects.ran, [
            ["scripts/ox-app.py", "verify", "5f3a9c0de1b2a3c4d5e6f7a8", "--repo",
             "github.com/acme/billing-api"],
            ["scripts/ox-issues.py", "count", "--app", "5f3a9c0de1b2a3c4d5e6f7a8",
             "--severity", "critical", "--json"]])
        self.assertEqual(skill.effects.said, [
            "run verify-app ... exit 0 (0.0s)",
            "run criticals ... exit 0 (0.0s)"])

    def test_hole_8_first_invalid_answer_is_refused_and_not_recorded(self):
        skill = self.start({})
        refused = skill.answer("find-app", RIGHT | {"app_id": "billing"})
        finding = ('FAIL  app_id: expected str matching ^[0-9a-f]{24}$, got "billing"\n'
                   "      fix: answer again with a value of that shape")
        self.assertEqual((refused.status, refused.detail), ("rejected", finding))
        self.assertEqual(refused.replay.outcome.pending.rejected, finding)
        self.assertEqual(skill.paths(), [])

    def test_hole_8_second_invalid_answer_fails_the_run_without_a_retry(self):
        skill = self.start({})
        skill.answer("find-app", RIGHT | {"app_id": "billing"})
        ended = skill.answer("find-app", RIGHT | {"name": 7}).replay
        self.assertEqual(ended.outcome.failure.reason,
                         "find-app: the answer was invalid twice (name: expected str, got 7)")
        self.assertEqual(skill.paths(), ["find-app", "$failed"])

    def test_a_non_object_answer_is_an_invalid_answer(self):
        skill = self.start({})
        refused = skill.answer("find-app", "billing-api")
        self.assertEqual((refused.status, refused.detail), ("rejected", (
            "FAIL  expected {app_id: str matching ^[0-9a-f]{24}$, name: str, "
            'matched_on: repo_url|repo_name}, got "billing-api"\n'
            "      fix: answer again with a value of that shape")))
        self.assertEqual(skill.paths(), [])

    def test_done_for_an_unknown_step_is_a_usage_error(self):
        skill = self.start({})
        with self.assertRaises(UsageError) as caught:
            skill.answer("verify-app", RIGHT)
        self.assertEqual(str(caught.exception), "no step `verify-app` waits for an answer "
                         "(waiting: find-app)")


LOOP = '''
    @dataclass(frozen=True)
    class In:
        pass

    @dataclass(frozen=True)
    class Out:
        notes: list[str]

    class Loop(Flow):
        id = "loop"
        inputs = In
        output = Out
        review = Do(Doc("playbooks/p.md").section("Work"), returns=str)

        def main(self, i: In) -> Out:
            notes = [self.do("review", self.review, repo=name) for name in ["a", "b"]]
            return self.done(Out(notes=notes))
'''


class LoopAddressing(unittest.TestCase):
    def test_hole_2_second_iteration_gets_its_own_path(self):
        skill = support.Skill(self, LOOP)
        first = skill.start()
        self.assertEqual(first.outcome.pending.path, "review")
        second = skill.answer("review", "one").replay
        self.assertEqual(second.outcome.pending.path, "review#2")
        self.assertEqual(skill.answer("review#2", "two").replay.outcome,
                         Done({"notes": ["one", "two"]}))
        self.assertEqual(skill.paths(), ["review", "review#2", "$done"])

BUILD = '''
    @dataclass(frozen=True)
    class Empty:
        pass

    class Build(Flow):
        id = "build"
        inputs = Empty
        output = Empty
        build = Command(["scripts/build.sh", "--out", "{out}"])

        def main(self, i: Empty) -> Empty:
            self.run("build", self.build, out="dist")
            return self.done(Empty())
'''


class ExitCodes(unittest.TestCase):
    def run_build(self, fakes):
        skill = support.Skill(self, BUILD)
        return skill, skill.start(commands={"build": fakes})

    def test_hole_7_unknown_exit_code_is_fatal_and_journaled(self):
        skill, ended = self.run_build([FakeExec(127, stderr="sh: not found")])
        self.assertEqual(ended.outcome.failure.reason,
                         "build: exit 127 (unknown exit code, treated as fatal)")
        self.assertEqual(ended.outcome.failure.record,
                         {"step": "build", "kind": "FATAL", "error": "Fatal",
                          "exit_code": 127, "detail": "sh: not found"})
        entry = skill.records()[0]
        self.assertEqual((entry["err"]["type"], entry["err"]["kind"]), ("Fatal", 2))

    def test_exit_75_is_an_unknown_code_and_runs_once(self):
        skill, ended = self.run_build([FakeExec(75), FakeExec(0)])
        self.assertEqual(ended.outcome.failure.reason,
                         "build: exit 75 (unknown exit code, treated as fatal)")
        self.assertEqual(len(skill.effects.ran), 1)

    def test_timeout_is_fatal(self):
        skill, ended = self.run_build([FakeExec(timed_out=True)])
        self.assertEqual(ended.outcome.failure.reason, "build: timed out after 60s")
        self.assertEqual(ended.outcome.failure.record["error"], "Fatal")


def plain_flow(body: str) -> str:
    return f'''
    @dataclass(frozen=True)
    class In:
        token: str = ""

    @dataclass(frozen=True)
    class Out:
        text: str = ""

    @dataclass(frozen=True)
    class Token:
        token: str

    class Plain(Flow):
        id = "plain"
        inputs = In
        output = Out
        work = Do(Doc("playbooks/p.md").section("Work"))
        fetch = Command(["scripts/fetch.sh"], returns=Token)
        probe = Command(["scripts/probe.sh"], check=False)

        def main(self, i: In) -> Out:
            {body}
    '''


class Failures(unittest.TestCase):
    def test_next_after_a_lost_card_runs_no_command(self):
        skill = support.Skill(self, plain_flow(
            'self.run("probe", self.probe)\n            self.do("work", self.work)'))
        first = skill.start(commands={"probe": [FakeExec(0)]})
        self.assertEqual(first.outcome.pending.path, "work")
        self.assertEqual(skill.replay().outcome.pending.path, "work")
        self.assertEqual(len(skill.effects.ran), 1)

    def test_hole_9_uncaught_python_error_is_journaled_as_failed(self):
        skill = support.Skill(self, plain_flow(
            'self.run("probe", self.probe)\n            raise ValueError("boom")'))
        ended = skill.start(commands={"probe": [FakeExec(0)]})
        self.assertEqual(ended.outcome.failure.reason,
                         "uncaught ValueError in the flow code: boom")
        self.assertEqual(ended.outcome.failure.record["detail"].splitlines()[-1],
                         "ValueError: boom")
        self.assertEqual(skill.paths(), ["probe", "$failed"])
        skill.reopen()
        self.assertEqual(skill.replay().outcome, ended.outcome)

    def test_main_without_done_fails(self):
        skill = support.Skill(self, plain_flow("return Out()"))
        self.assertEqual(skill.start().outcome.failure.reason, "main() returned without done()")

    def test_failed_carries_the_authors_safe_state(self):
        skill = support.Skill(self, plain_flow(
            'self.failed(Failure("no app", safe_state="nothing was changed"))'))
        self.assertEqual(skill.start().outcome.failure.safe_state, "nothing was changed")

    def test_check_false_returns_the_result(self):
        body = ('code = self.run("probe", self.probe).exit_code\n            '
                "return self.done(Out(text=str(code)))")
        skill = support.Skill(self, plain_flow(body))
        self.assertEqual(skill.start(commands={"probe": [FakeExec(1)]}).outcome,
                         Done({"text": "1"}))

    def test_check_false_returns_the_result_for_an_unknown_exit_code(self):
        body = ('code = self.run("probe", self.probe).exit_code\n            '
                "return self.done(Out(text=str(code)))")
        skill = support.Skill(self, plain_flow(body))
        self.assertEqual(skill.start(commands={"probe": [FakeExec(3)]}).outcome,
                         Done({"text": "3"}))

    def test_wrong_stdout_shape_is_fatal(self):
        body = 'self.run("fetch", self.fetch)\n            return self.done(Out())'
        skill = support.Skill(self, plain_flow(body))
        ended = skill.start(commands={"fetch": [FakeExec(0, {"count": 1})]})
        self.assertEqual(ended.outcome.failure.reason,
                         "fetch: stdout is not the declared type: count: expected one of token, "
                         'got "an unknown key"')

if __name__ == "__main__":
    unittest.main()
