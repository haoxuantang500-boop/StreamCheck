"""StreamCheck — replay, inspect and reproduce streaming tool-call failures."""

__version__ = "0.1.0"

from .adapter import Adapter
from .chunks import Plan
from .compare import compare_runs
from .engine import Result, analyze, minimize
from .model import Case

__all__ = ["Adapter", "Case", "Plan", "Result", "analyze", "compare_runs", "minimize"]
