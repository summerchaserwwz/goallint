import unittest

from goallint.engine import compile_goal
from goallint.lint import audit_goal
from goallint.model import GoalContract


GOOD = GoalContract(
    outcome="Add JSON output to the inspect command.",
    include=("src/goallint/cli.py", "tests/test_cli.py"),
    exclude=("packaging metadata",),
    rules=("Preserve text output compatibility.",),
    evidence=(
        "`python -m unittest tests.test_cli -v` exits 0.",
        "`python -m goallint inspect . --json` exits 0.",
        "tests/test_cli.py contains a JSON schema assertion.",
    ),
    halt_conditions=("The existing text output changes.",),
)


class AuditGoalTests(unittest.TestCase):
    def test_generated_strong_goal_passes(self) -> None:
        report = audit_goal(compile_goal(GOOD).objective)
        self.assertTrue(report.passed)
        self.assertGreaterEqual(report.score, 75)

    def test_empty_goal_has_gl001(self) -> None:
        report = audit_goal(" ")
        self.assertFalse(report.passed)
        self.assertEqual(report.diagnostics[0].code, "GL001")

    def test_over_limit_goal_has_gl002(self) -> None:
        report = audit_goal("x" * 101, max_chars=100)
        self.assertIn("GL002", {item.code for item in report.diagnostics})

    def test_vague_wording_is_penalized(self) -> None:
        report = audit_goal("Improve everything and clean up all the code.")
        self.assertIn("GL101", {item.code for item in report.diagnostics})
        self.assertFalse(report.passed)

    def test_missing_scope_evidence_and_halts_are_explained(self) -> None:
        report = audit_goal("Outcome: Add a parser with predictable behavior.")
        codes = {item.code for item in report.diagnostics}
        self.assertTrue({"GL103", "GL105", "GL106"}.issubset(codes))

    def test_chinese_contract_is_recognized(self) -> None:
        contract = GoalContract(
            outcome="为检查命令增加稳定 JSON 输出。",
            include=("src/", "tests/"),
            rules=("保持现有文本输出。",),
            evidence=(
                "`python -m unittest` 退出码为 0。",
                "`python -m goallint check sample.md --json` 退出码为 0。",
                "tests/test_cli.py 包含字段断言。",
            ),
            halt_conditions=("现有输出发生不兼容变化。",),
            language="zh",
        )
        self.assertTrue(audit_goal(compile_goal(contract).objective).passed)


if __name__ == "__main__":
    unittest.main()
