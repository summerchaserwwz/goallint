from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run_cli(
    *args: str, input_text: str | None = None
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "goallint", *args],
        cwd=ROOT,
        env=env,
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
    )


class CliTests(unittest.TestCase):
    def test_version(self) -> None:
        result = run_cli("--version")
        self.assertEqual(result.returncode, 0)
        self.assertIn("goallint 0.1.0", result.stdout)

    def test_inspect_json(self) -> None:
        result = run_cli("inspect", ".", "--json")
        self.assertEqual(result.returncode, 0)
        payload = json.loads(result.stdout)
        self.assertIn("python", payload["kinds"])
        self.assertIn("pyproject.toml", payload["manifests"])

    def test_new_json_separates_budget(self) -> None:
        result = run_cli(
            "new",
            "--outcome",
            "Add a stable JSON report for goal checks.",
            "--include",
            "src/goallint/",
            "--exclude",
            "packaging",
            "--rule",
            "Preserve text output.",
            "--evidence",
            "`python -m unittest discover -s tests -v` exits 0.",
            "--evidence",
            "`python -m goallint --version` exits 0.",
            "--evidence",
            "tests/test_cli.py verifies report fields.",
            "--halt",
            "A public field must be removed.",
            "--budget",
            "60000",
            "--format",
            "json",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["token_budget"], 60_000)
        self.assertNotIn("60000", payload["objective"])
        self.assertTrue(payload["audit"]["passed"])

    def test_build_reads_contract_json(self) -> None:
        spec = {
            "version": 1,
            "outcome": "Document and test the contract JSON build path.",
            "working_set": {"include": ["src/", "tests/"]},
            "rules": ["Keep schema version 1 compatible."],
            "evidence": [
                "`python -m unittest` exits 0.",
                "`goallint build sample.json` exits 0.",
                "README.md contains the JSON example.",
            ],
            "halt_conditions": ["The schema requires an incompatible field."],
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "goal.json"
            path.write_text(json.dumps(spec), encoding="utf-8")
            result = run_cli("build", str(path), "--format", "objective")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Evidence required", result.stdout)

    def test_check_bad_goal_returns_one(self) -> None:
        result = run_cli("check", "-", input_text="Improve everything.")
        self.assertEqual(result.returncode, 1)
        self.assertIn("GL101", result.stdout)

    def test_skill_install_is_non_destructive_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            first = run_cli("skill", "install", "--destination", directory)
            second = run_cli("skill", "install", "--destination", directory)
            forced = run_cli("skill", "install", "--destination", directory, "--force")
            skill_file = Path(directory) / "goallint" / "SKILL.md"
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(second.returncode, 2)
            self.assertEqual(forced.returncode, 0, forced.stderr)
            self.assertTrue(skill_file.is_file())


if __name__ == "__main__":
    unittest.main()
