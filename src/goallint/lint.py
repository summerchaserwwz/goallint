"""Explainable static checks for generated or hand-written goal objectives."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Diagnostic:
    code: str
    severity: str
    message: str

    def to_mapping(self) -> dict[str, str]:
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
        }


@dataclass(frozen=True)
class AuditReport:
    score: int
    threshold: int
    characters: int
    maximum_characters: int
    diagnostics: tuple[Diagnostic, ...]
    dimensions: dict[str, int]

    @property
    def passed(self) -> bool:
        return self.score >= self.threshold and not any(
            item.severity == "error" for item in self.diagnostics
        )

    def to_mapping(self) -> dict[str, object]:
        return {
            "passed": self.passed,
            "score": self.score,
            "threshold": self.threshold,
            "characters": self.characters,
            "maximum_characters": self.maximum_characters,
            "dimensions": self.dimensions,
            "diagnostics": [item.to_mapping() for item in self.diagnostics],
        }


VAGUE_PATTERNS = (
    r"\b(improve|optimi[sz]e|clean\s*up|everything|all\s+the)\b",
    r"全部|彻底|优化一下|完善一下|处理所有|清理一下",
)
OUTCOME_MARKERS = ("outcome", "目标结果", "目标：", "目标:")
SCOPE_MARKERS = ("working set", "include", "exclude", "工作范围", "包含", "排除")
EVIDENCE_MARKERS = ("evidence required", "evidence", "完成证据", "验收", "退出码")
HALT_MARKERS = ("halt conditions", "halt", "stop", "停止条件", "停止")


def _contains_any(text: str, markers: Iterable[str]) -> bool:
    lowered = text.casefold()
    return any(marker.casefold() in lowered for marker in markers)


def _count_evidence(text: str) -> int:
    evidence = 0
    evidence += min(len(re.findall(r"`[^`\n]+`", text)), 3)
    evidence += min(
        len(
            re.findall(
                r"\b(?:exit(?:s| code)?|退出码)\s*(?:is|为|=)?\s*0\b", text, re.I
            )
        ),
        2,
    )
    evidence += min(len(re.findall(r"(?:^|\s)[\w.-]+/[\w./*-]+", text)), 2)
    evidence += min(len(re.findall(r"(?:^|\n)\s*\d+[.)]\s+", text)), 3)
    return evidence


def audit_goal(
    text: str,
    *,
    max_chars: int = 4_000,
    threshold: int = 75,
) -> AuditReport:
    """Score observable goal quality without claiming semantic correctness."""

    objective = text.strip()
    diagnostics: list[Diagnostic] = []
    dimensions = {
        "outcome": 0,
        "scope": 0,
        "rules": 0,
        "evidence": 0,
        "halts": 0,
        "length": 0,
    }
    if not objective:
        diagnostics.append(Diagnostic("GL001", "error", "Goal text is empty."))
        return AuditReport(0, threshold, 0, max_chars, tuple(diagnostics), dimensions)

    if len(objective) > max_chars:
        diagnostics.append(
            Diagnostic(
                "GL002",
                "error",
                f"Goal has {len(objective)} characters; maximum is {max_chars}.",
            )
        )
    else:
        dimensions["length"] = 5

    vague = [
        pattern for pattern in VAGUE_PATTERNS if re.search(pattern, objective, re.I)
    ]
    if vague:
        diagnostics.append(
            Diagnostic(
                "GL101",
                "warning",
                "Replace broad wording with an enumerable result or measurable threshold.",
            )
        )

    if (
        _contains_any(objective, OUTCOME_MARKERS)
        or len(objective.splitlines()[0]) >= 24
    ):
        dimensions["outcome"] = 20
    else:
        dimensions["outcome"] = 10
        diagnostics.append(
            Diagnostic("GL102", "warning", "State one concrete end result.")
        )

    if _contains_any(objective, SCOPE_MARKERS):
        dimensions["scope"] = 15
    else:
        diagnostics.append(
            Diagnostic(
                "GL103",
                "warning",
                "Bound the working set with included or excluded paths/subsystems.",
            )
        )

    if _contains_any(objective, ("rules", "constraints", "执行规则", "约束")):
        dimensions["rules"] = 10
    else:
        dimensions["rules"] = 5
        diagnostics.append(
            Diagnostic(
                "GL104", "info", "Add non-negotiable execution rules if any exist."
            )
        )

    evidence_count = _count_evidence(objective)
    if _contains_any(objective, EVIDENCE_MARKERS):
        evidence_count += 2
    dimensions["evidence"] = min(35, evidence_count * 5)
    if dimensions["evidence"] < 20:
        diagnostics.append(
            Diagnostic(
                "GL105",
                "warning",
                "Add at least three concrete proofs such as commands, files, tests, or counts.",
            )
        )

    if _contains_any(objective, HALT_MARKERS):
        dimensions["halts"] = 15
    else:
        diagnostics.append(
            Diagnostic(
                "GL106",
                "warning",
                "Add mechanically detectable conditions that require stopping.",
            )
        )

    score = sum(dimensions.values())
    if vague:
        score = max(0, score - 10)
    if score < threshold:
        diagnostics.append(
            Diagnostic(
                "GL201",
                "error",
                f"Score {score} is below the required threshold {threshold}.",
            )
        )
    return AuditReport(
        score=score,
        threshold=threshold,
        characters=len(objective),
        maximum_characters=max_chars,
        diagnostics=tuple(diagnostics),
        dimensions=dimensions,
    )
