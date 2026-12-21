"""The prices of the models: the table that comes with litellm."""

import subprocess
import sys

from models_access import prices


def test_the_table_answers_for_the_model():
    """The name of a model may carry the provider in front of it."""
    assert prices.known("gpt-4o")
    assert prices.known("openai/gpt-4o")
    assert not prices.known("there-is-no-such-model")


def test_the_mode_of_a_model_is_what_the_table_says():
    assert prices.mode_of("text-embedding-3-small") == "embedding"
    assert prices.mode_of("rerank-v3.5") == "rerank"
    assert prices.mode_of("gpt-4o") == "chat"
    assert prices.mode_of("there-is-no-such-model") == "chat"
    """A model the table does not know chats: that is what the layer does with it."""


def test_the_user_says_what_a_model_does():
    """A model the table does not know may be an embedding model all the same."""
    assert prices.mode_of("openai/qwen3.7-text-embedding-flash", "embedding") == "embedding"
    assert prices.mode_of("gpt-4o", "embedding") == "embedding"
    assert prices.mode_of("gpt-4o", "speaks") == "chat"
    """A mode that is not a mode says nothing: the table has the last word."""


def test_the_name_of_a_model_says_what_it_does():
    """The table of the prices does not know the models of a gateway: the name does."""
    assert prices.mode_of_name("openai/qwen3.7-text-embedding-flash") == "embedding"
    assert prices.mode_of_name("cohere/embed-english-v3.0") == "embedding"
    assert prices.mode_of_name("cohere/rerank-multilingual-v3.0") == "rerank"
    assert prices.mode_of_name("voyage/rerank-2") == "rerank"
    assert prices.mode_of_name("openai/gpt-4o") == ""
    """A name that says nothing says nothing: the layer asks the table again."""


def test_the_words_of_a_name_are_whole_ones():
    """A name says what it does by a word of it, not by a piece of a word."""
    assert prices.mode_of_name("openai/qwen3.7-text-rerank") == "rerank"
    assert prices.mode_of_name("some/reranker-model") == "rerank"
    assert prices.mode_of_name("some/embeddings-model") == "embedding"
    assert prices.mode_of_name("some/embeddable") == ""
    """A piece of a word says nothing: the layer asks the table again."""


def test_the_price_is_known_without_importing_litellm():
    """The import of litellm takes seconds: the money is not worth it."""
    script = (
        "from models_access.backends import has_price;"
        "assert has_price('gpt-4o');"
        "assert not has_price('there-is-no-such-model');"
        "import sys;"
        "assert 'litellm' not in sys.modules"
    )
    done = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
