"""The models that do not talk: the ones that embed and the ones that rerank.

Their answers are not a text but a number: a vector for every text, or a rank
for every document. The layer gives them out in dataclasses of their own, and
the cost of the call travels with them.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Embedding:
    """The vectors of the texts, one for every text, in the order of the texts."""

    vectors: list[list[float]] = field(default_factory=list)
    cost: float = 0.0
    """What the call cost. A model with no price costs nothing: the cost is unknown, not zero."""
    tokens: int = 0
    """The tokens of the call: what the texts weighed."""


@dataclass(frozen=True)
class Reranked:
    """One document of a reranking: where it was, and how good it is."""

    index: int = 0
    """The place of the document in the list that was given."""
    score: float = 0.0
    """What the provider says of it: the higher, the better."""
    document: str = ""
    """The document itself, when the provider gives it back."""


@dataclass(frozen=True)
class Reranking:
    """The documents of a reranking, the best first."""

    results: list[Reranked] = field(default_factory=list)
    cost: float = 0.0
    """What the call cost. A model with no price costs nothing: the cost is unknown, not zero."""
    tokens: int = 0
    """The tokens of the call: what the documents weighed."""
