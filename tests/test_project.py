import json
import tempfile
import unittest
from pathlib import Path

from goallint.project import inspect_project


class ProjectInspectionTests(unittest.TestCase):
    def test_detects_python_root_and_instructions_from_nested_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".git").mkdir()
            (root / "pyproject.toml").write_text(
                "[project]\nname='demo'\n", encoding="utf-8"
            )
            (root / "AGENTS.md").write_text("rules", encoding="utf-8")
            nested = root / "src" / "demo"
            nested.mkdir(parents=True)
            context = inspect_project(nested)
            self.assertEqual(context.root, root.resolve())
            self.assertEqual(context.kinds, ("python",))
            self.assertEqual(context.instruction_files, ("AGENTS.md",))

    def test_detects_existing_node_scripts_and_package_manager(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "package.json").write_text(
                json.dumps({"scripts": {"test": "vitest", "lint": "eslint ."}}),
                encoding="utf-8",
            )
            (root / "pnpm-lock.yaml").write_text("", encoding="utf-8")
            context = inspect_project(root)
            self.assertEqual(context.kinds, ("node",))
            self.assertEqual(context.checks, ("pnpm test", "pnpm lint"))

    def test_detects_go_and_rust_in_mixed_repository(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "go.mod").write_text("module example", encoding="utf-8")
            (root / "Cargo.toml").write_text("[package]", encoding="utf-8")
            context = inspect_project(root)
            self.assertEqual(context.kinds, ("go", "rust"))
            self.assertIn("go test ./...", context.checks)
            self.assertIn("cargo test --all-targets", context.checks)

    def test_unknown_directory_returns_no_guesses(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            context = inspect_project(directory)
            self.assertEqual(context.kinds, ())
            self.assertEqual(context.checks, ())


if __name__ == "__main__":
    unittest.main()
