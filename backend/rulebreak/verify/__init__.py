"""Independent fresh bounded revalidation of a proposed policy revision."""

from .regression import OldPairResult, Verification, verify

__all__ = ["OldPairResult", "Verification", "verify"]
