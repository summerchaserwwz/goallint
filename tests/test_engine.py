import unittest
from pathlib import Path

from goallint.engine import GoalTooLongError, compile_goal
from goallint.model import GoalContract
from goallint.project import ProjectContext


def strong_contract(**overrides: object) -> GoalContract:
    values = {
        "outcome": "Add deterministic contract validation to the command-line workflow.",
        "include": ("src/goallint/", "tests/"),
        "exclude": ("public interfaces outside goallint",),
        "rules": ("Keep the package dependency-free.",),
        "evidence": (
            "`python -m unittest discover -s tests -v` exits 0.",
            "`python -m goallint --version` exits 0.",
            "README.md documents installation and first use.",
        ),
        "halt_conditions": ("A new runtime dependency becomes necessary.",),
    }
    values.update(overrides)
    return GoalContract(**values)


class CompileGoalTests(unittest.TestCase):
    def test_renders_all_contract_sections(self) -> None:
        result = compile_goal(strong_contract())
        self.assertIn("Outcome:", result.objective)
        self.assertIn("Working set:", result.objective)
        self.assertIn("Evidence required:", result.objective)
        self.assertIn("Halt conditions:", result.objective)
        self.assertFalse(result.compacted)

    def test_token_budget_stays_outside_objective(self) -> None:
        result = compile_goal(strong_contract(token_budget=80_000))
        self.assertEqual(result.token_budget, 80_000)
        self.assertNotIn("80000", result.objective)
        self.assertNotIn("token budget", result.objective.casefold())

    def test_project_defaults_add_instruction_file_and_checks(self) -> None:
        context = ProjectContext(
            root=Path("/tmp/repo"),
            kinds=("python",),
            instruction_files=("AGENTS.md",),
            checks=("python -m unittest",),
        )
        contract = GoalContract(
            outcome="Make the project pass its repository verification.",
            include=("src/",),
            halt_conditions=("Repository instructions conflict.",),
        )
        result = compile_goal(contract, project=context)
        self.assertIn("AGENTS.md", result.objective)
        self.assertIn("python -m unittest", result.objective)

    def test_explicit_evidence_is_not_augmented(self) -> None:
        context = ProjectContext(root=Path("/tmp/repo"), checks=("unwanted check",))
        result = compile_goal(strong_contract(), project=context)
        self.assertNotIn("unwanted check", result.objective)

    def test_chinese_labels(self) -> None:
        result = compile_goal(strong_contract(language="zh"))
        self.assertIn("目标结果：", result.objective)
        self.assertIn("完成证据：", result.objective)

    def test_compacts_before_failing(self) -> None:
        contract = strong_contract(
            outcome="Produce a bounded objective with all required facts preserved.",
            rules=tuple(f"Rule {index} must remain observable." for index in range(8)),
        )
        full = compile_goal(contract, max_chars=2_000)
        compact_limit = len(full.objective) - 20
        compacted = compile_goal(contract, max_chars=compact_limit)
        self.assertTrue(compacted.compacted)
        self.assertLessEqual(compacted.characters, compact_limit)

    def test_never_silently_truncates(self) -> None:
        contract = strong_contract(outcome="x" * 500)
        with self.assertRaises(GoalTooLongError) as caught:
            compile_goal(contract, max_chars=300)
        self.assertGreater(caught.exception.actual, caught.exception.maximum)
        self.assertIn("Outcome", caught.exception.sections)

    def test_rejects_tiny_character_limit(self) -> None:
        with self.assertRaisesRegex(ValueError, "at least 200"):
            compile_goal(strong_contract(), max_chars=100)


if __name__ == "__main__":
    unittest.main()
