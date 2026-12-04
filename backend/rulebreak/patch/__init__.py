"""Bounded candidate generation, protected scenarios and reproducible synthesis."""

from .mutations import Edit
from .scenarios import GoldenCase, GoldenResult, evaluate_goldens
from .synthesis import Candidate, Synthesis, nondominated, synthesize

__all__ = [
    "Candidate",
    "Edit",
    "GoldenCase",
    "GoldenResult",
    "Synthesis",
    "evaluate_goldens",
    "nondominated",
    "synthesize",
]
