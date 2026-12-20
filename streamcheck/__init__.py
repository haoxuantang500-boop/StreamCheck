"""StreamCheck — replay, inspect and reproduce streaming tool-call failures."""

__version__ = "0.3.1"

from .adapter import Adapter
from .chunks import Plan
from .compare import compare_runs
from .engine import Result, analyze, minimize
from .model import Case
from .sweep import scan, summarize

__all__ = [
    "Adapter",
    "Case",
    "Plan",
    "Result",
    "analyze",
    "compare_runs",
    "minimize",
    "scan",
    "summarize",
]
