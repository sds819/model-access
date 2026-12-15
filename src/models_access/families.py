"""The families of the models: the beginning of a name that says the vendor.

The layer knows the families that come with it. The user may write his own
relations in the file of the layer; the file wins over the ones that come with
it, and the ones that come with it are the floor: a relation is never taken
away.

A relation of the file with no vendor is a family that says nothing: it was
taken away, and the ones of the layer do not come back for it until the
relations of the layer are brought in again.
"""

import os
import threading
from functools import lru_cache
from pathlib import Path

import yaml

from models_access.paths import model_home

FILE_NAME = "families.yaml"
"""The name of the file of the relations, in the home of the layer."""

LOCK = threading.Lock()
"""The writing of the file: the page and the command may write at the same time."""

DEFAULT = {
    "gpt-": "openai",
    "o1": "openai",
    "o3": "openai",
    "o4": "openai",
    "claude": "anthropic",
    "gemini": "gemini",
    "deepseek": "deepseek",
    "grok": "xai",
    "qwen": "dashscope",
    "kimi": "moonshot",
    "minimax": "minimax",
    "mistral": "mistral",
    "command": "cohere",
    "sonar": "perplexity",
    "text-embedding-": "openai",
    "embed-": "cohere",
    "rerank-v": "cohere",
    "rerank-english": "cohere",
    "rerank-multilingual": "cohere",
}
"""The relations that come with the layer: the family of a name says its vendor.

The models that do not talk have families as well: the embeddings of OpenAI and
the embeddings and the rerankings of Cohere. The family of a reranking is not
one but three: Voyage has `rerank-2`, and a family of `rerank-` would send it
to Cohere.
"""


def families_path() -> Path:
    """The file of the relations of the families."""
    return model_home() / FILE_NAME


@lru_cache(maxsize=8)
def _read(path: str, stamp: int) -> dict[str, str]:
    """The relations of the file, as they are at this moment.

    The stamp is the key of the cache: a file that changes is read again, and
    a file that does not change is read once.
    """
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        """A file that cannot be read is no file: the ones of the layer are the floor."""
        return {}
    if not isinstance(data, dict):
        return {}
    return {
        str(key): str(value).strip() if value is not None else "" for key, value in data.items() if str(key).strip()
    }


def read() -> dict[str, str]:
    """The relations of the file of the user: a family, and the vendor of it.

    A family with no vendor is a family that says nothing: the ones of the
    layer do not come back for it.
    """
    path = families_path()
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        """A file that is not there is no file: the ones of the layer are the floor."""
        return {}
    return dict(_read(str(path), stamp))


def mapping() -> dict[str, str]:
    """The relations the layer uses: the file first, the ones of the layer after.

    The relations of the file come first: a family of the user is the one that
    is found first, even when the ones of the layer are of the same family. A
    family that the file mentions with no vendor is not there: it was taken
    away, and the ones of the layer do not come back for it.
    """
    own = read()
    return {
        **{prefix: vendor for prefix, vendor in own.items() if vendor},
        **{prefix: vendor for prefix, vendor in DEFAULT.items() if prefix not in own},
    }


def update() -> Path:
    """The relations that come with the layer, in the file of the user.

    A relation that the file has keeps its value: the user may have changed
    it. A relation that was taken away comes back: the update brings in the
    relations of the layer, and it takes none away.
    """
    with LOCK:
        _read.cache_clear()
        """The file is read again: a file that the user changed by hand is not lost."""
        return _write({**DEFAULT, **{prefix: vendor for prefix, vendor in read().items() if vendor}})


def save(prefix: str, vendor: str) -> Path:
    """One relation, written by the user: a new one, or one that is changed."""
    with LOCK:
        _read.cache_clear()
        return _write({**read(), prefix: vendor})


def delete(prefix: str) -> Path:
    """One relation, taken away by the user.

    A relation that comes with the layer is not forgotten: it is written down
    with no vendor, so that it does not come back on its own. The update brings
    it back.
    """
    with LOCK:
        _read.cache_clear()
        current = read()
        if prefix in DEFAULT:
            current[prefix] = ""
        else:
            current.pop(prefix, None)
        return _write(current)


def _write(relations: dict[str, str]) -> Path:
    """The relations, written to the file of the layer."""
    path = families_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    aside = path.with_suffix(path.suffix + ".tmp")
    aside.write_text(yaml.safe_dump(relations, sort_keys=True, allow_unicode=True), encoding="utf-8")
    os.replace(aside, path)
    """The file is written beside the old one and put in its place: a reader
    never sees half a file."""
    _read.cache_clear()
    """What was read a moment ago is not what the file says now."""
    return path
