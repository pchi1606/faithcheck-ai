"""faithcheck: screen LLM outputs for ungrounded claims."""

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
