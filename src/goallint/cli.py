"""Console adapter for GoalLint's compiler and auditor."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Sequence, TextIO

from . import __version__
from .engine import DEFAULT_MAX_CHARS, BuildResult, GoalTooLongError, compile_goal
from .lint import AuditReport, audit_goal
from .model import GoalContract
from .project import ProjectContext, inspect_project
from .skill_install import bundled_skill_path, install_skill


def _language(value: str, outcome: str) -> str:
    if value != "auto":
        return value
    return "zh" if re.search(r"[\u3400-\u9fff]", outcome) else "en"


def _split_items(value: str) -> list[str]:
    return [item.strip() for item in re.split(r"[;,，；]", value) if item.strip()]


def _ask(prompt: str, *, default: str = "", stream: TextIO = sys.stderr) -> str:
    suffix = f" [{default}]" if default else ""
    stream.write(f"{prompt}{suffix}: ")
    stream.flush()
    answer = sys.stdin.readline().strip()
    return answer or default


def _interactive_values(args: argparse.Namespace, project: ProjectContext) -> None:
    if args.outcome:
        return
    args.outcome = _ask("Concrete outcome / 明确结果")
    if not args.include:
        args.include = _split_items(_ask("Included paths (comma-separated) / 包含路径"))
    if not args.exclude:
        args.exclude = _split_items(_ask("Excluded paths / 排除路径"))
    if not args.rule:
        args.rule = _split_items(_ask("Rules / 执行规则"))
    if not args.evidence:
        suggested = "; ".join(project.checks)
        args.evidence = _split_items(
            _ask("Evidence commands or artifacts / 证据", default=suggested)
        )
    if not args.halt:
        args.halt = _split_items(_ask("Halt conditions / 停止条件"))


def _contract_from_args(
    args: argparse.Namespace, project: ProjectContext
) -> GoalContract:
    if not args.outcome:
        raise ValueError("--outcome is required when input is not interactive")
    language = _language(args.lang, args.outcome)
    return GoalContract(
        outcome=args.outcome,
        include=tuple(args.include or ()),
        exclude=tuple(args.exclude or ()),
        kickoff=tuple(args.kickoff or ()),
        rules=tuple(args.rule or ()),
        evidence=tuple(args.evidence or ()),
        halt_conditions=tuple(args.halt or ()),
        token_budget=args.budget,
        language=language,
    )


def _write_output(value: str, output: str | None) -> None:
    if output:
        Path(output).write_text(value.rstrip() + "\n", encoding="utf-8")
    else:
        print(value)


def _emit_result(result: BuildResult, args: argparse.Namespace) -> int:
    # The engine owns compilation; this adapter owns presentation only.
    report = audit_goal(
        result.objective, max_chars=args.max_chars, threshold=args.threshold
    )
    if args.format == "json":
        payload = result.to_mapping()
        payload["audit"] = report.to_mapping()
        rendered = json.dumps(payload, ensure_ascii=False, indent=2)
    elif args.format == "objective":
        rendered = result.objective
    else:
        rendered = result.command()
        if result.token_budget is not None:
            print(
                "note: token_budget is separate metadata; `/goal` text does not enforce it. "
                "Use the GoalLint Codex skill to start a budgeted goal.",
                file=sys.stderr,
            )
    _write_output(rendered, args.output)
    print(
        f"GoalLint: score={report.score}/100 chars={result.characters}/{args.max_chars} "
        f"compacted={str(result.compacted).lower()}",
        file=sys.stderr,
    )
    return 0 if report.passed else 1


def _new(args: argparse.Namespace) -> int:
    project = inspect_project(args.project)
    if not args.outcome and sys.stdin.isatty():
        _interactive_values(args, project)
    contract = _contract_from_args(args, project)
    result = compile_goal(
        contract,
        project=project,
        max_chars=args.max_chars,
        use_project_defaults=not args.no_project_defaults,
    )
    return _emit_result(result, args)


def _build(args: argparse.Namespace) -> int:
    payload = json.loads(_read_text(args.path))
    if not isinstance(payload, dict):
        raise ValueError("contract JSON must be an object")
    contract = GoalContract.from_mapping(payload)
    result = compile_goal(
        contract,
        project=inspect_project(args.project),
        max_chars=args.max_chars,
        use_project_defaults=not args.no_project_defaults,
    )
    return _emit_result(result, args)


def _read_text(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def _print_report(report: AuditReport) -> None:
    state = "PASS" if report.passed else "FAIL"
    print(
        f"{state} score={report.score}/100 chars={report.characters}/{report.maximum_characters}"
    )
    for name, score in report.dimensions.items():
        print(f"  {name:10} {score}")
    for item in report.diagnostics:
        print(f"  {item.severity.upper():7} {item.code} {item.message}")


def _check(args: argparse.Namespace) -> int:
    report = audit_goal(
        _read_text(args.path), max_chars=args.max_chars, threshold=args.threshold
    )
    if args.json:
        print(json.dumps(report.to_mapping(), ensure_ascii=False, indent=2))
    else:
        _print_report(report)
    return 0 if report.passed else 1


def _inspect(args: argparse.Namespace) -> int:
    project = inspect_project(args.path)
    if args.json:
        print(json.dumps(project.to_mapping(), ensure_ascii=False, indent=2))
    else:
        print(f"root: {project.root}")
        print(f"kinds: {', '.join(project.kinds) or 'unknown'}")
        print(f"manifests: {', '.join(project.manifests) or 'none'}")
        print(f"instructions: {', '.join(project.instruction_files) or 'none'}")
        print("checks:")
        for command in project.checks:
            print(f"  - {command}")
    return 0


def _skill(args: argparse.Namespace) -> int:
    if args.skill_command == "path":
        print(bundled_skill_path())
        return 0
    target = install_skill(args.destination, force=args.force)
    print(f"Installed GoalLint skill at {target}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="goallint", description="Build and verify evidence-ready Codex goals."
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    new = subparsers.add_parser("new", help="draft and lint a goal")
    new.add_argument("--outcome", help="concrete end result")
    new.add_argument(
        "--include", action="append", default=[], help="included path or subsystem"
    )
    new.add_argument(
        "--exclude", action="append", default=[], help="excluded path or subsystem"
    )
    new.add_argument(
        "--kickoff", action="append", default=[], help="first inspection action"
    )
    new.add_argument("--rule", action="append", default=[], help="non-negotiable rule")
    new.add_argument(
        "--evidence", action="append", default=[], help="proof of completion"
    )
    new.add_argument(
        "--halt", action="append", default=[], help="mechanical halt condition"
    )
    new.add_argument(
        "--budget", type=int, help="separate runtime token budget metadata"
    )
    new.add_argument("--lang", choices=("auto", "en", "zh"), default="auto")
    new.add_argument("--project", default=".", help="project path to inspect")
    new.add_argument("--no-project-defaults", action="store_true")
    new.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    new.add_argument("--threshold", type=int, default=75)
    new.add_argument(
        "--format", choices=("command", "objective", "json"), default="command"
    )
    new.add_argument("-o", "--output")
    new.set_defaults(handler=_new)

    build = subparsers.add_parser(
        "build", help="compile a versioned contract JSON file"
    )
    build.add_argument("path", nargs="?", default="-")
    build.add_argument("--project", default=".", help="project path to inspect")
    build.add_argument("--no-project-defaults", action="store_true")
    build.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    build.add_argument("--threshold", type=int, default=75)
    build.add_argument(
        "--format", choices=("command", "objective", "json"), default="command"
    )
    build.add_argument("-o", "--output")
    build.set_defaults(handler=_build)

    check = subparsers.add_parser("check", help="audit a goal from a file or stdin")
    check.add_argument("path", nargs="?", default="-")
    check.add_argument("--max-chars", type=int, default=4_000)
    check.add_argument("--threshold", type=int, default=75)
    check.add_argument("--json", action="store_true")
    check.set_defaults(handler=_check)

    inspect = subparsers.add_parser("inspect", help="show detected project facts")
    inspect.add_argument("path", nargs="?", default=".")
    inspect.add_argument("--json", action="store_true")
    inspect.set_defaults(handler=_inspect)

    skill = subparsers.add_parser("skill", help="locate or install the Codex skill")
    skill_subparsers = skill.add_subparsers(dest="skill_command", required=True)
    skill_path = skill_subparsers.add_parser("path", help="print bundled skill path")
    skill_path.set_defaults(handler=_skill)
    skill_install = skill_subparsers.add_parser(
        "install", help="install into CODEX_HOME"
    )
    skill_install.add_argument("--destination", help="skills directory override")
    skill_install.add_argument(
        "--force", action="store_true", help="replace GoalLint skill only"
    )
    skill_install.set_defaults(handler=_skill)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except (ValueError, OSError, json.JSONDecodeError, GoalTooLongError) as error:
        print(f"goallint: error: {error}", file=sys.stderr)
        return 2
