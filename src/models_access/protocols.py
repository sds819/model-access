"""The protocol of a model backend.

It sits next to the events it speaks in, so that nothing has to reach back
into the coding agent to say what a backend is.
"""

from collections.abc import Iterator
from typing import Any, Protocol

from models_access.embeddings import Embedding, Reranking
from models_access.streaming import ModelEvent


class ModelBackend(Protocol):
    """A language model backend."""

    def query(self, messages: list[dict], tools: list[dict] | None = None, **kwargs) -> dict:
        """Return a normalized assistant message: content, tool_calls and cost."""
        ...

    def query_stream(self, messages: list[dict], tools: list[dict] | None = None, **kwargs) -> Iterator[ModelEvent]:
        """Yield the answer as it arrives."""
        ...

    def embed(self, texts: list[str], **kwargs) -> Embedding:
        """Return the vectors of the texts, one for every text."""
        ...

    def rerank(self, query: str, documents: list[str], **kwargs) -> Reranking:
        """Return the documents of a reranking, the best first."""
        ...

    def get_template_vars(self) -> dict[str, Any]: ...
