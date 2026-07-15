"""Compile a GoalContract into a bounded Codex objective."""

from __future__ import annotations

from dataclasses import dataclass, replace

from .model import GoalContract
from .project import ProjectContext


DEFAULT_MAX_CHARS = 3_900


class GoalTooLongError(ValueError):
    def __init__(self, actual: int, maximum: int, sections: dict[str, int]) -> None:
        self.actual = actual
        self.maximum = maximum
        self.sections = sections
        details = ", ".join(f"{name}={size}" for name, size in sections.items())
        super().__init__(
            f"goal is {actual} characters; limit is {maximum}. Section sizes: {details}"
        )


@dataclass(frozen=True)
class BuildResult:
    objective: str
    token_budget: int | None
    characters: int
    compacted: bool
    contract: GoalContract

    def command(self) -> str:
        return f"/goal {self.objective}"

    def to_mapping(self) -> dict[str, object]:
        return {
            "objective": self.objective,
            "token_budget": self.token_budget,
            "characters": self.characters,
            "compacted": self.compacted,
            "contract": self.contract.to_mapping(),
        }


LABELS = {
    "en": {
        "outcome": "Outcome",
        "working_set": "Working set",
        "include": "Include",
        "exclude": "Exclude",
        "kickoff": "Start by",
        "rules": "Rules",
        "evidence": "Evidence required",
        "halts": "Halt conditions",
        "follow": "Read and follow repository instructions in {files}.",
        "exit": "`{command}` exits 0; report the result.",
    },
    "zh": {
        "outcome": "目标结果",
        "working_set": "工作范围",
        "include": "包含",
        "exclude": "排除",
        "kickoff": "开始前",
        "rules": "执行规则",
        "evidence": "完成证据",
        "halts": "停止条件",
        "follow": "读取并遵守 {files} 中的仓库规则。",
        "exit": "`{command}` 退出码为 0，并报告结果。",
    },
}


def _enrich(contract: GoalContract, project: ProjectContext | None) -> GoalContract:
    if project is None:
        return contract
    labels = LABELS[contract.language]
    kickoff = list(contract.kickoff)
    evidence = list(contract.evidence)
    if project.instruction_files:
        rule = labels["follow"].format(files=", ".join(project.instruction_files))
        if rule not in kickoff:
            kickoff.insert(0, rule)
    if not evidence:
        evidence.extend(
            labels["exit"].format(command=check) for check in project.checks
        )
    return replace(contract, kickoff=tuple(kickoff), evidence=tuple(evidence))


def _full_sections(contract: GoalContract) -> list[tuple[str, str]]:
    labels = LABELS[contract.language]
    sections: list[tuple[str, str]] = [(labels["outcome"], contract.outcome)]
    scope = []
    if contract.include:
        scope.append(f"- {labels['include']}: " + ", ".join(contract.include))
    if contract.exclude:
        scope.append(f"- {labels['exclude']}: " + ", ".join(contract.exclude))
    if scope:
        sections.append((labels["working_set"], "\n".join(scope)))
    for key, values, numbered in (
        ("kickoff", contract.kickoff, False),
        ("rules", contract.rules, False),
        ("evidence", contract.evidence, True),
        ("halts", contract.halt_conditions, False),
    ):
        if values:
            lines = [
                f"{index}. {value}" if numbered else f"- {value}"
                for index, value in enumerate(values, 1)
            ]
            sections.append((labels[key], "\n".join(lines)))
    return sections


def _separator(sections: list[tuple[str, str]]) -> str:
    return "：" if sections and sections[0][0] == LABELS["zh"]["outcome"] else ":"


def _render_full(sections: list[tuple[str, str]]) -> str:
    separator = _separator(sections)
    return "\n\n".join(f"{heading}{separator}\n{body}" for heading, body in sections)


def _render_compact(sections: list[tuple[str, str]]) -> str:
    separator = _separator(sections)
    blocks = []
    for heading, body in sections:
        flattened = " ".join(line.strip().lstrip("- ") for line in body.splitlines())
        blocks.append(f"{heading}{separator} {flattened}")
    return "\n".join(blocks)


def compile_goal(
    contract: GoalContract,
    *,
    project: ProjectContext | None = None,
    max_chars: int = DEFAULT_MAX_CHARS,
    use_project_defaults: bool = True,
) -> BuildResult:
    """Compile without truncating requirements or embedding budget metadata."""

    if max_chars < 200:
        raise ValueError("max_chars must be at least 200")
    enriched = _enrich(contract, project) if use_project_defaults else contract
    sections = _full_sections(enriched)
    objective = _render_full(sections)
    compacted = False
    if len(objective) > max_chars:
        objective = _render_compact(sections)
        compacted = True
    if len(objective) > max_chars:
        sizes = {heading: len(body) for heading, body in sections}
        raise GoalTooLongError(len(objective), max_chars, sizes)
    return BuildResult(
        objective=objective,
        token_budget=enriched.token_budget,
        characters=len(objective),
        compacted=compacted,
        contract=enriched,
    )
