"""Read-only project inspection for concrete verification suggestions."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


ROOT_MARKERS = (
    ".git",
    "pyproject.toml",
    "package.json",
    "go.mod",
    "Cargo.toml",
    "Package.swift",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
)


@dataclass(frozen=True)
class ProjectContext:
    root: Path
    kinds: tuple[str, ...] = field(default_factory=tuple)
    manifests: tuple[str, ...] = field(default_factory=tuple)
    instruction_files: tuple[str, ...] = field(default_factory=tuple)
    checks: tuple[str, ...] = field(default_factory=tuple)

    def to_mapping(self) -> dict[str, object]:
        return {
            "root": str(self.root),
            "kinds": list(self.kinds),
            "manifests": list(self.manifests),
            "instruction_files": list(self.instruction_files),
            "checks": list(self.checks),
        }


def _find_root(start: Path) -> Path:
    current = start.resolve()
    if current.is_file():
        current = current.parent
    candidates = [current, *current.parents]
    for candidate in candidates:
        if (candidate / ".git").exists():
            return candidate
    for candidate in candidates:
        if any((candidate / marker).exists() for marker in ROOT_MARKERS[1:]):
            return candidate
    return current


def _relative_files(root: Path, names: tuple[str, ...]) -> tuple[str, ...]:
    found: list[str] = []
    for name in names:
        path = root / name
        if path.is_file():
            found.append(path.relative_to(root).as_posix())
    return tuple(found)


def _node_checks(root: Path) -> tuple[str, ...]:
    try:
        package = json.loads((root / "package.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ()
    scripts = package.get("scripts") or {}
    if not isinstance(scripts, dict):
        return ()
    runner = "npm run"
    if (root / "pnpm-lock.yaml").exists():
        runner = "pnpm"
    elif (root / "yarn.lock").exists():
        runner = "yarn"
    checks = []
    for name in ("test", "lint", "typecheck", "check", "build"):
        if name in scripts:
            command = f"{runner} {name}"
            if runner == "npm run" and name == "test":
                command = "npm test"
            checks.append(command)
    return tuple(checks)


def inspect_project(start: str | Path = ".") -> ProjectContext:
    """Inspect project markers without running project commands."""

    root = _find_root(Path(start))
    kinds: list[str] = []
    manifests: list[str] = []
    checks: list[str] = []

    def add(kind: str, manifest: str, commands: tuple[str, ...]) -> None:
        if (root / manifest).is_file():
            kinds.append(kind)
            manifests.append(manifest)
            checks.extend(commands)

    add("python", "pyproject.toml", ())
    if "python" in kinds:
        if (root / "pytest.ini").exists() or _contains(
            root / "pyproject.toml", "[tool.pytest"
        ):
            checks.append("pytest -q")
        elif (root / "tests").is_dir():
            checks.append("python -m unittest discover -s tests -v")
    add("node", "package.json", _node_checks(root))
    add("go", "go.mod", ("go test ./...",))
    add("rust", "Cargo.toml", ("cargo test --all-targets",))
    add("swift", "Package.swift", ("swift test",))
    add("java", "pom.xml", ("mvn test",))
    if (root / "gradlew").is_file():
        kinds.append("gradle")
        manifests.append("gradlew")
        checks.append("./gradlew test")

    instructions = _relative_files(root, ("AGENTS.md", "CLAUDE.md"))
    return ProjectContext(
        root=root,
        kinds=tuple(dict.fromkeys(kinds)),
        manifests=tuple(dict.fromkeys(manifests)),
        instruction_files=instructions,
        checks=tuple(dict.fromkeys(checks)),
    )


def _contains(path: Path, needle: str) -> bool:
    try:
        return needle in path.read_text(encoding="utf-8")
    except OSError:
        return False
