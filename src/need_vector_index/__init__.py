"""Do your embeddings need a vector index, and what is the cheapest option that fits?"""

from .data import build_filters, load_filters, load_metadata, load_vectors
from .measure import Settings
from .options import Option, default_options
from .problem import CostModel, InputError, Problem, Targets
from .recommend import Recommendation, recommend
from .report import recommendation_text, validation_text
from .validate import Validation, validate, validate_many

__version__ = "0.1.0"
__all__ = [
    "CostModel", "InputError", "Option", "Problem", "Recommendation", "Settings", "Targets",
    "Validation", "build_filters", "default_options", "load_filters", "load_metadata",
    "load_vectors", "recommend", "recommendation_text", "validate", "validate_many",
    "validation_text",
]  # fmt: skip
