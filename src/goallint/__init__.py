"""GoalLint public interface."""

from .engine import BuildResult, GoalTooLongError, compile_goal
from .lint import AuditReport, audit_goal
from .model import GoalContract
from .project import ProjectContext, inspect_project

__all__ = [
    "AuditReport",
    "BuildResult",
    "GoalContract",
    "GoalTooLongError",
    "ProjectContext",
    "audit_goal",
    "compile_goal",
    "inspect_project",
]

__version__ = "0.1.0"
