"""Immutable data exchanged through GoalLint's public interface."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping


def _items(value: Any, field_name: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, Iterable) or isinstance(value, (bytes, Mapping)):
        raise ValueError(f"{field_name} must be a list of strings")
    result = tuple(str(item).strip() for item in value if str(item).strip())
    return tuple(dict.fromkeys(result))


@dataclass(frozen=True)
class GoalContract:
    """A versioned, client-independent description of a Codex objective."""

    outcome: str
    include: tuple[str, ...] = field(default_factory=tuple)
    exclude: tuple[str, ...] = field(default_factory=tuple)
    kickoff: tuple[str, ...] = field(default_factory=tuple)
    rules: tuple[str, ...] = field(default_factory=tuple)
    evidence: tuple[str, ...] = field(default_factory=tuple)
    halt_conditions: tuple[str, ...] = field(default_factory=tuple)
    token_budget: int | None = None
    language: str = "en"
    version: int = 1

    def __post_init__(self) -> None:
        outcome = self.outcome.strip()
        if not outcome:
            raise ValueError("outcome must not be empty")
        object.__setattr__(self, "outcome", outcome)
        if self.language not in {"en", "zh"}:
            raise ValueError("language must be 'en' or 'zh'")
        if self.version != 1:
            raise ValueError(f"unsupported contract version: {self.version}")
        if self.token_budget is not None:
            if isinstance(self.token_budget, bool) or not isinstance(
                self.token_budget, int
            ):
                raise ValueError("token_budget must be an integer")
            if self.token_budget <= 0:
                raise ValueError("token_budget must be positive")
        for name in (
            "include",
            "exclude",
            "kickoff",
            "rules",
            "evidence",
            "halt_conditions",
        ):
            object.__setattr__(self, name, _items(getattr(self, name), name))

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "GoalContract":
        allowed = {
            "version",
            "language",
            "outcome",
            "working_set",
            "include",
            "exclude",
            "kickoff",
            "rules",
            "evidence",
            "halt_conditions",
            "halts",
            "token_budget",
        }
        unknown = sorted(set(value) - allowed)
        if unknown:
            raise ValueError(f"unknown contract fields: {', '.join(unknown)}")
        working_set = value.get("working_set") or {}
        if not isinstance(working_set, Mapping):
            raise ValueError("working_set must be an object")
        unknown_working_set = sorted(set(working_set) - {"include", "exclude"})
        if unknown_working_set:
            raise ValueError(
                f"unknown working_set fields: {', '.join(unknown_working_set)}"
            )
        return cls(
            outcome=str(value.get("outcome", "")),
            include=_items(working_set.get("include", value.get("include")), "include"),
            exclude=_items(working_set.get("exclude", value.get("exclude")), "exclude"),
            kickoff=_items(value.get("kickoff"), "kickoff"),
            rules=_items(value.get("rules"), "rules"),
            evidence=_items(value.get("evidence"), "evidence"),
            halt_conditions=_items(
                value.get("halt_conditions", value.get("halts")), "halt_conditions"
            ),
            token_budget=value.get("token_budget"),
            language=str(value.get("language", "en")),
            version=int(value.get("version", 1)),
        )

    def to_mapping(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "language": self.language,
            "outcome": self.outcome,
            "working_set": {
                "include": list(self.include),
                "exclude": list(self.exclude),
            },
            "kickoff": list(self.kickoff),
            "rules": list(self.rules),
            "evidence": list(self.evidence),
            "halt_conditions": list(self.halt_conditions),
            "token_budget": self.token_budget,
        }
