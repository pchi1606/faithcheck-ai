"""faithcheck-ai: screen LLM outputs for ungrounded claims.

The package offers three checkers. The scorer based faithfulness
check and the self consistency check form the top level API; the
API backed LLM judge lives in :mod:`faithcheckai.judge`.
"""

from .faithfulness import check_faithfulness, FaithfulnessReport, ClaimResult
from .consistency import self_consistency, ConsistencyReport

__version__ = "0.1.0"

__all__ = [
    "check_faithfulness",
    "self_consistency",
    "FaithfulnessReport",
    "ClaimResult",
    "ConsistencyReport",
    "__version__",
]
