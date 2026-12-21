"""The prices of the models, read from the table that comes with litellm.

Importing litellm takes seconds. The table of the prices is a json file that
comes with it, and reading that file is fast. It is the table litellm itself
uses: the agent asks litellm for the local one, so that no price map is
fetched from the internet.
"""

import importlib.util
import json
from functools import cache
from pathlib import Path

from models_access.provider import split

TABLE = "model_prices_and_context_window_backup.json"
"""The name of the file of the price table in the package of litellm."""

CHAT = "chat"
"""What a model does when the table of the prices does not say: it chats."""

EMBEDDING = "embedding"
"""What a model does when it weighs the texts instead of answering them."""

RERANK = "rerank"
"""What a model does when it ranks the documents instead of answering them."""

MODES = (CHAT, EMBEDDING, RERANK)
"""The modes of a model: the layer knows no other."""

NAME_MODES = (("embedding", EMBEDDING), ("embed-", EMBEDDING), ("rerank", RERANK))
"""The words of a name that say what a model does.

The table of the prices knows most of the models of litellm; the models of a
gateway are not in it. The name of such a model says it: a name of an
embedding says it embeds, and a name of a reranking says it reranks.

The words are whole ones: `embedding` says an embedding, `embed-` says the
embeddings of Cohere, and `rerank` says a reranking — `reranker` and
`rerank` are the same word.
"""


@cache
def table() -> dict | None:
    """The table of the prices: the models litellm knows, and what they cost.

    None when the file is not there: litellm then has to answer, and that
    costs the seconds that its import costs.
    """
    spec = importlib.util.find_spec("litellm")
    if spec is None or not spec.submodule_search_locations:
        return None
    for folder in spec.submodule_search_locations:
        file = Path(folder) / TABLE
        if file.is_file():
            try:
                return json.loads(file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
    return None


def known(model: str) -> bool:
    """Whether the table of the prices has the model.

    The name of a model may carry the provider in front of it: litellm looks
    for `openai/gpt-4o` and for `gpt-4o`, and finds the second one.
    """
    prices = table()
    if prices is None:
        return False
    if model in prices:
        return True
    return "/" in model and model.split("/", 1)[1] in prices


def mode_of(model: str, declared: str = "") -> str:
    """What a model does: it chats, it embeds, it reranks.

    The table of the prices says it: every entry has a mode. A model that the
    table does not know chats, because that is what the layer does with a model
    it knows nothing about.

    The user may say it too: a model the table does not know is still an
    embedding model for the one who put it in the registry.
    """
    said = str(declared or "").strip()
    if said in MODES:
        return said
    prices = table()
    if prices is None:
        return CHAT
    """The name of the model, with the vendor of it taken away: the table knows
    the model, not the vendor that carries it."""
    entry = prices.get(split(model)[1])
    if not isinstance(entry, dict):
        return CHAT
    mode = entry.get("mode")
    return mode if isinstance(mode, str) and mode else CHAT


def mode_of_name(model: str) -> str:
    """What the name of a model says it does: it embeds, it reranks, or it chats.

    The table of the prices does not know the models of a gateway: the name is
    what is left. A name that says nothing gives nothing, and the layer asks
    the table again.
    """
    said = str(model or "").lower()
    for word, mode in NAME_MODES:
        if word in said:
            return mode
    return ""