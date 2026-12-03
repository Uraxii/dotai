import unittest

import support
from flow import validate
from test_cli import CliCase

TEMPLATE = '''
@dataclass(frozen=True)
class In:
    repo: str

@dataclass(frozen=True)
class Out:
    text: str = ""

P = Doc("playbooks/p.md")

class Sample(Flow):
    id = "sample"
    inputs = In
    output = Out
    work = Do(P.section("Work"))
    other = Do(P.section("Other"))
    build = Command(["scripts/build.sh", "{repo}"])

    def main(self, i: In) -> Out:
        BODY
ATTRS
MODULE
'''
STEPS = ['self.do("work", self.work, repo=i.repo)', 'self.do("other", self.other)',
         'self.run("build", self.build, repo=i.repo)']
DONE = "return self.done(Out())"
MAIN_LINE = 23   # the line of `def main` in the file that TEMPLATE makes


class Rules(unittest.TestCase):
    def findings(self, body=(*STEPS, DONE), attrs=(), module=()) -> list[str]:
        source = (TEMPLATE.replace("BODY", "\n        ".join(body))
                  .replace("ATTRS", "\n".join(f"    {line}" for line in attrs))
                  .replace("MODULE", "\n".join(module)))
        skill = support.Skill(self, source, load=False)
        self.assertEqual(skill.file.read_text().splitlines()[MAIN_LINE - 1],
                         "    def main(self, i: In) -> Out:")
        self.tail = MAIN_LINE + len(body)   # the last line of main()
        return [f.render() for f in validate.validate(skill.file, skill.root)]

    def one(self, expected_line: int, message: str, fix: str, level="FAIL", **parts):
        self.assertEqual(self.findings(**parts), [
            f"{level}  flows/main.py:{expected_line}: {message}\n      fix: {fix}"])

    def test_a_valid_flow_has_no_finding(self):
        self.assertEqual(self.findings(), [])

    def test_allowed_loops_handlers_and_branches_have_no_finding(self):
        body = [*STEPS,
                "names = [n for n in [1, 2]]",
                "for n in names:", "    pass",
                "for n in range(3):", "    pass",
                "try:", "    text = str(names)",
                "except FlowError as error:", "    text = str(error)",
                "finally:", "    for n in [1]:", "        break",
                "if text:", "    size = 1", "else:", "    size = 2",
                "pick = lambda item: item + size",
                "return self.done(Out(text=str(pick(1))))"]
        self.assertEqual(self.findings(body=body), [])

    def test_import_outside_the_allowed_modules(self):
        self.one(29, "import of `os`", "import only from `flow`, the skill's `flows/`, "
                 "dataclasses, enum and typing", module=["import os"])

    def test_banned_call(self):
        self.one(27, "call to `open`", "use a Command step for this work",
                 body=[*STEPS, 'open("x")', DONE])

    def test_while_loop(self):
        self.one(27, "`while` loop", "use `for` over a list or range(N), or "
                 "`retry=Retry(...)` on a step", body=[*STEPS, "while i.repo:", "    pass", DONE])

    def test_recursion(self):
        fix = "\n      fix: remove the recursion; loop with `for` or `retry=`"
        found = self.findings(attrs=["def again(self):", "    self.other_way()",
                                     "def other_way(self):", "    self.again()"])
        self.assertEqual(found, [
            "FAIL  flows/main.py:28: `again` calls itself, directly or through another "
            f"function{fix}",
            "FAIL  flows/main.py:30: `other_way` calls itself, directly or through another "
            f"function{fix}"])

    def test_step_id_must_be_a_literal(self):
        self.one(24, "the step id of self.do(...) is not a string literal",
                 'write the id as a literal, for example "find-app"',
                 body=["self.do(i.repo, self.work, repo=i.repo)", *STEPS[1:], DONE])

    def test_step_id_shape(self):
        for bad in ("Find_App", "attempt-2", "a/b", "$done", "review#2"):
            with self.subTest(bad):
                self.one(24, f'step id "{bad}" is not a usable id',
                         "use lower-case words joined by `-`; `attempt-<n>` is reserved",
                         body=[f'self.do("{bad}", self.work, repo=i.repo)', *STEPS[1:], DONE])

    def test_step_id_used_twice(self):
        self.one(27, 'step id "work" is already used on line 24',
                 "give each step and each @step scope its own id",
                 body=[*STEPS, 'self.do("work", self.other)', DONE])

    def test_for_over_a_set_or_a_dict_view(self):
        for loop in ("for n in {1, 2}:", "for n in set(names):", "for n in table.keys():"):
            with self.subTest(loop):
                self.one(29, "loop over a set or a dict view; its order can change between "
                         "replays", "loop over a list, or over sorted(...) of it",
                         body=[*STEPS, "names = [1]", "table = {}", loop, "    pass", DONE])

    def test_comprehension_over_a_set(self):
        self.one(27, "loop over a set or a dict view; its order can change between replays",
                 "loop over a list, or over sorted(...) of it",
                 body=[*STEPS, "names = [n for n in {1, 2}]", DONE])

    def test_for_over_a_call(self):
        self.one(27, "`for` over something that is not a list or range(N)",
                 "loop over a list literal, a list variable, or range(<number>)",
                 body=[*STEPS, "for n in sorted(i.repo):", "    pass", DONE])

    def test_retry_needs_a_literal_count(self):
        self.one(24, "Retry `retries` is not a literal number",
                 "write the number, for example Retry(retries=2)",
                 body=['self.do("work", self.work, repo=i.repo, retry=Retry(retries=len(i.repo)))',
                       *STEPS[1:], DONE])

    def test_catch_all_handlers(self):
        for handler, what in (("except:", "bare `except:`"),
                              ("except BaseException:", "`except BaseException`"),
                              ("except (ValueError, BaseException):", "`except BaseException`")):
            with self.subTest(handler):
                self.one(29, f"{what} can catch the runner's stop signal",
                         "catch FlowError or one of its subclasses",
                         body=[*STEPS, "try:", "    pass", handler, "    pass", DONE])

    def test_names_that_end_the_python_process(self):
        for line, name in (("raise SystemExit(1)", "SystemExit"), ("exit()", "exit"),
                           ("quit(1)", "quit"), ("raise KeyboardInterrupt", "KeyboardInterrupt")):
            with self.subTest(line):
                self.one(27, f"`{name}` stops the runner and leaves no record of the run",
                         "end the run with `self.failed(Failure(...))`",
                         body=[*STEPS, line, DONE])

    def test_return_break_and_continue_inside_finally(self):
        for word in ("return", "break", "continue"):
            with self.subTest(word):
                found = self.findings(body=[
                    *STEPS, "for n in [1]:", "    try:", "        pass", "    finally:",
                    f"        {word}", DONE])
                self.assertIn(
                    f"FAIL  flows/main.py:31: `{word}` inside `finally` can drop the runner's "
                    f"stop signal\n      fix: move the `{word}` out of the `finally` block", found)

    def test_main_must_end_in_done_or_failed(self):
        self.one(23, "a path through main() does not end in done() or failed()",
                 "end every branch with `return self.done(...)` or `self.failed(...)`",
                 body=[*STEPS, "if i.repo:", f"    {DONE}"])

    def test_branches_that_all_end_are_accepted(self):
        self.assertEqual(self.findings(body=[
            *STEPS, "if i.repo:", f"    {DONE}", "else:",
            '    self.failed(Failure("no repo"))']), [])

    def test_plain_return_from_main(self):
        self.assertEqual(self.findings(body=[*STEPS, "return Out()"])[0],
                         "FAIL  flows/main.py:23: a path through main() does not end in done() "
                         "or failed()\n      fix: end every branch with "
                         "`return self.done(...)` or `self.failed(...)`")

    def test_variable_set_on_one_branch_only_warns(self):
        self.one(29, "`text` may be read before a step sets it",
                 "set `text` on every path before this line", level="WARN",
                 body=[*STEPS, "if i.repo:", '    text = "x"', "return self.done(Out(text=text))"])

    def test_wrong_spec_kind(self):
        found = self.findings(body=[STEPS[0], STEPS[1], 'self.run("build", self.work, repo=i.repo)',
                                    DONE])
        self.assertEqual(found, ["FAIL  flows/main.py:26: self.run(...) needs a Command, but "
                                 "`work` is a Do\n      fix: pass a Command that is a class "
                                 "attribute or a module name"])

    def test_inline_spec(self):
        self.one(26, "self.run(...) needs a Command, but its spec is not a name",
                 "pass a Command that is a class attribute or a module name",
                 body=[STEPS[0], STEPS[1], 'self.run("build", Command(["x"]))', DONE])

    def test_missing_heading(self):
        self.one(28, "`gone`: playbooks/p.md: no heading `Missing`",
                 "correct the path or the heading, or add the section",
                 attrs=['gone = Do(P.section("Missing"))'])

    def test_unused_playbook_section_warns(self):
        self.assertEqual(self.findings(body=[STEPS[0], STEPS[2], DONE]), [])
        source = (TEMPLATE.replace("BODY", DONE).replace("ATTRS", "").replace("MODULE", "")
                  .replace('    other = Do(P.section("Other"))\n', ""))
        skill = support.Skill(self, source, load=False)
        self.assertEqual([f.render() for f in validate.validate(skill.file, skill.root)], [
            "WARN  playbooks/p.md: no step uses the section `Other`\n"
            "      fix: use it in a step, or delete it"])

    def test_command_placeholder_without_a_value(self):
        self.one(26, 'placeholder {repo} in `build` has no value at step "build"',
                 'pass repo=... to self.run("build", ...)',
                 body=[STEPS[0], STEPS[1], 'self.run("build", self.build)', DONE])

    def test_markdown_placeholder_without_a_value_warns(self):
        self.one(24, 'placeholder {repo} in `work` has no value at step "work"',
                 'pass repo=... to self.do("work", ...)', level="WARN",
                 body=['self.do("work", self.work)', *STEPS[1:], DONE])

    def test_decide_and_collect_shape(self):
        self.assertEqual(self.findings(attrs=[
            'pick = Decide("Which?", {"only": "one"})',
            'fetch = Collect(P.section("Work"), use=[], returns=Out)']), [
            "FAIL  flows/main.py:28: Decide `pick` has fewer than 2 options\n"
            "      fix: give 2 or more options, or remove the step",
            "FAIL  flows/main.py:29: Collect `fetch` needs `use` and `returns`\n"
            "      fix: name the tools in `use` and the type in `returns`"])

    def test_import_error_is_a_finding(self):
        self.one(1, "cannot import the flow: NameError: name 'missing' is not defined",
                 "correct the error, then validate again", attrs=["broken = missing"])

    def test_syntax_error_and_two_flow_classes(self):
        self.one(27, "syntax error: invalid syntax", "correct the Python syntax",
                 body=[*STEPS, "return return", DONE])
        self.one(1, "expected one Flow subclass, found 2",
                 "define one `class <Name>(Flow)` in each flow file",
                 module=["class Second(Flow):", "    pass"])


class ValidateCommand(CliCase):
    def bad_skill(self):
        source = (TEMPLATE.replace("BODY", "\n        ".join([*STEPS, "while i.repo:", "    pass",
                                                              DONE]))
                  .replace("ATTRS", "").replace("MODULE", ""))
        self.skill = support.Skill(self, source, load=False).root

    def test_fail_lines_exit_1_with_a_summary_on_stderr(self):
        self.bad_skill()
        finding = ("FAIL  flows/main.py:27: `while` loop\n      fix: use `for` over a list or "
                   "range(N), or `retry=Retry(...)` on a step\n")
        self.assertEqual(self.flow("validate"),
                         (1, finding, "flow validate: 1 failed, 0 warnings\n"))
        self.assertEqual(self.flow("validate", "sample")[0], 1)

    def test_start_refuses_a_flow_with_fail_lines(self):
        self.bad_skill()
        code, out, err = self.flow("start", "sample", "--set", "repo=r")
        self.assertEqual(code, 2)
        self.assertIn("FAIL  flows/main.py:27: `while` loop\n", out)
        self.assertEqual(err, "FAIL  sample has FAIL lines; a run cannot start\n      fix: fix "
                              "each FAIL line, then check with `flow validate sample`\n")
        self.assertFalse((self.cwd / ".flow").exists())

    def test_internal_error_exits_2_not_1(self):
        source = TEMPLATE.replace("BODY", DONE).replace("ATTRS", "    broken = missing")
        self.skill = support.Skill(self, source.replace("MODULE", ""), load=False).root
        code, out, err = self.flow("test", "sample")
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err.splitlines()[-2], "FAIL  flow stopped on an internal error: "
                         "NameError: name 'missing' is not defined")

    def test_sample_flow_is_valid_and_its_tree_names_each_step(self):
        self.assertEqual(self.flow("validate"), (0, "", "flow validate: 0 failed, 0 warnings\n"))
        self.assertEqual(self.flow("show", "critical-vulns", "--tree"), (0, (
            "critical-vulns  flows/critical_vulns.py\n"
            "  scope map-repo (retry 1)\n"
            "    collect find-app: playbooks/ox.md > Find the application for a repo\n"
            "    run verify-app: scripts/ox-app.py\n"
            "  run criticals: scripts/ox-issues.py\n"
            "  done\n"), ""))


if __name__ == "__main__":
    unittest.main()
