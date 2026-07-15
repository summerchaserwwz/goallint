import unittest

from goallint.model import GoalContract


class GoalContractTests(unittest.TestCase):
    def test_from_mapping_accepts_nested_working_set(self) -> None:
        contract = GoalContract.from_mapping(
            {
                "outcome": "Ship the parser",
                "working_set": {"include": ["src/"], "exclude": ["docs/"]},
                "evidence": ["tests pass"],
                "token_budget": 50_000,
            }
        )
        self.assertEqual(contract.include, ("src/",))
        self.assertEqual(contract.exclude, ("docs/",))
        self.assertEqual(contract.token_budget, 50_000)

    def test_items_are_trimmed_and_deduplicated(self) -> None:
        contract = GoalContract(
            outcome="  Deliver result  ", rules=(" Keep API ", "Keep API")
        )
        self.assertEqual(contract.outcome, "Deliver result")
        self.assertEqual(contract.rules, ("Keep API",))

    def test_rejects_empty_outcome(self) -> None:
        with self.assertRaisesRegex(ValueError, "outcome"):
            GoalContract(outcome=" ")

    def test_rejects_non_positive_budget(self) -> None:
        with self.assertRaisesRegex(ValueError, "positive"):
            GoalContract(outcome="Do it", token_budget=0)

    def test_rejects_non_integer_budget(self) -> None:
        with self.assertRaisesRegex(ValueError, "integer"):
            GoalContract(outcome="Do it", token_budget="50000")  # type: ignore[arg-type]

    def test_rejects_unknown_json_field(self) -> None:
        with self.assertRaisesRegex(ValueError, "unknown contract fields"):
            GoalContract.from_mapping({"outcome": "Do it", "evdience": ["typo"]})

    def test_rejects_unknown_contract_version(self) -> None:
        with self.assertRaisesRegex(ValueError, "unsupported"):
            GoalContract(outcome="Do it", version=2)


if __name__ == "__main__":
    unittest.main()
