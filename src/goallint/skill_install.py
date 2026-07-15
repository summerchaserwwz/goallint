"""Install the bundled Codex skill without overwriting by default."""

from __future__ import annotations

import os
import shutil
from importlib.resources import files
from pathlib import Path


def bundled_skill_path() -> Path:
    return Path(str(files("goallint").joinpath("bundled_skill", "goallint")))


def default_skill_home() -> Path:
    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    return codex_home / "skills"


def install_skill(
    destination: str | Path | None = None, *, force: bool = False
) -> Path:
    root = Path(destination).expanduser() if destination else default_skill_home()
    target = root / "goallint"
    if target.exists():
        if not force:
            raise FileExistsError(
                f"{target} already exists; pass --force to replace this skill only"
            )
        shutil.rmtree(target)
    root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(bundled_skill_path(), target)
    return target
