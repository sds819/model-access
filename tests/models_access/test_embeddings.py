"""The models that do not talk: the ones that embed and the ones that rerank."""

import litellm
import pytest

from models_access import LiteLLMBackend, ModelGateway
from models_access.prices import mode_of
from models_access.provider import provider_of


class _Vector:
    def __init__(self, embedding, index) -> None:
        self.embedding = embedding
        self.index = index


class _Usage:
    def __init__(self, prompt_tokens) -> None:
        self.prompt_tokens = prompt_tokens


class _Embedding:
    def __init__(self, data, usage) -> None:
        self.data = data
        self.usage = usage


class _Document:
    def __init__(self, text) -> None:
        self.text = text


class _Result:
    def __init__(self, index, relevance_score, document) -> None:
        self.index = index
        self.relevance_score = relevance_score
        self.document = document


class _Reranking:
    def __init__(self, results) -> None:
        self.results = results
        self.meta = None


def test_the_vectors_come_back_one_for_every_text(monkeypatch):
    calls: list[dict] = []

    def embedding(**kwargs):
        calls.append(kwargs)
        return _Embedding([_Vector([0.1, 0.2], 0), _Vector([0.3, 0.4], 1)], _Usage(1000))

    monkeypatch.setattr(litellm, "embedding", embedding)

    result = LiteLLMBackend("openai/text-embedding-3-small").embed(["the layer", "the agent"])

    assert result.vectors == [[0.1, 0.2], [0.3, 0.4]]
    assert calls[0]["input"] == ["the layer", "the agent"]


def test_the_vectors_keep_the_order_of_the_texts(monkeypatch):
    """The provider may answer in its own order: the vectors belong to their texts."""

    def embedding(**kwargs):
        return _Embedding([_Vector([0.3], 1), _Vector([0.1], 0)], _Usage(10))

    monkeypatch.setattr(litellm, "embedding", embedding)

    result = LiteLLMBackend("openai/text-embedding-3-small").embed(["the layer", "the agent"])

    assert result.vectors == [[0.1], [0.3]]


def test_the_cost_of_an_embedding_is_the_cost_of_its_tokens(monkeypatch):
    """The money of a call is the money of the model that was called."""

    def embedding(**kwargs):
        return _Embedding([_Vector([0.1], 0)], _Usage(1000))

    monkeypatch.setattr(litellm, "embedding", embedding)

    result = LiteLLMBackend("openai/text-embedding-3-small").embed(["a text"])

    assert result.tokens == 1000
    assert result.cost == pytest.approx(0.00002)


def test_the_call_carries_the_name_and_the_key_of_the_vendor(monkeypatch):
    """A bare name is not enough for litellm: the vendor is put in front of it."""
    calls: list[dict] = []

    def embedding(**kwargs):
        calls.append(kwargs)
        return _Embedding([_Vector([0.1], 0)], _Usage(10))

    monkeypatch.setattr(litellm, "embedding", embedding)
    LiteLLMBackend("text-embedding-3-small", model_kwargs={"api_key": "sk-the-key"}).embed(["a text"])

    assert calls[0]["model"] == "openai/text-embedding-3-small"
    assert calls[0]["api_key"] == "sk-the-key"


def test_the_documents_come_back_the_best_first(monkeypatch):
    calls: list[dict] = []

    def rerank(**kwargs):
        calls.append(kwargs)
        return _Reranking([_Result(1, 0.9, _Document("the second")), _Result(0, 0.2, _Document("the first"))])

    monkeypatch.setattr(litellm, "rerank", rerank)

    result = LiteLLMBackend("cohere/rerank-v3.5").rerank("what is the layer?", ["a document", "another one"])

    assert result.results[0].index == 1
    assert result.results[0].score == 0.9
    assert result.results[0].document == "the second"
    assert calls[0]["query"] == "what is the layer?"
    assert calls[0]["documents"] == ["a document", "another one"]


def test_a_reranking_of_a_model_with_no_price_costs_nothing(monkeypatch):
    """The rerankings are free: the cost of them is zero, not unknown."""

    def rerank(**kwargs):
        return _Reranking([_Result(0, 0.5, _Document("a document"))])

    monkeypatch.setattr(litellm, "rerank", rerank)

    result = LiteLLMBackend("cohere/rerank-v3.5").rerank("a question", ["a document"])

    assert result.cost == 0.0


def test_the_rerank_of_a_gateway_goes_to_the_face_that_has_it(monkeypatch):
    """The OpenAI protocol has no rerank: the gateway has a face of its own."""
    calls: list[dict] = []

    def rerank(**kwargs):
        calls.append(kwargs)
        return _Reranking([_Result(0, 0.9, _Document("the best"))])

    monkeypatch.setattr(litellm, "rerank", rerank)
    backend = LiteLLMBackend(
        "openai/qwen3-rerank",
        model_kwargs={"api_base": "https://gateway.example.com/compatible-mode/v1", "api_key": "sk-the-key"},
    )

    result = backend.rerank("a question", ["a document"])

    assert calls[0]["model"] == "dashscope/qwen3-rerank"
    assert calls[0]["api_base"] == "https://gateway.example.com/compatible-api/v1"
    assert calls[0]["api_key"] == "sk-the-key"
    assert result.results[0].document == "the best"


def test_a_rerank_that_litellm_knows_stays_where_it_is(monkeypatch):
    """A rerank that is in a protocol of litellm is not sent to a face of its own."""
    calls: list[dict] = []

    def rerank(**kwargs):
        calls.append(kwargs)
        return _Reranking([_Result(0, 0.9, _Document("the best"))])

    monkeypatch.setattr(litellm, "rerank", rerank)
    backend = LiteLLMBackend("cohere/rerank-v3.5", model_kwargs={"api_base": "https://api.cohere.com/v1"})

    backend.rerank("a question", ["a document"])

    assert calls[0]["model"] == "cohere/rerank-v3.5"
    assert calls[0]["api_base"] == "https://api.cohere.com/v1"


def test_a_relay_without_the_family_of_the_gateway_stays_where_it_is(monkeypatch):
    """The face of the rerank is the one of the family: another relay has none."""
    calls: list[dict] = []

    def rerank(**kwargs):
        calls.append(kwargs)
        return _Reranking([_Result(0, 0.9, _Document("the best"))])

    monkeypatch.setattr(litellm, "rerank", rerank)
    backend = LiteLLMBackend(
        "openai/there-is-no-such-rerank",
        model_kwargs={"api_base": "https://relay.example.com/compatible-mode/v1"},
    )

    backend.rerank("a question", ["a document"])

    assert calls[0]["model"] == "openai/there-is-no-such-rerank"
    assert calls[0]["api_base"] == "https://relay.example.com/compatible-mode/v1"


def test_the_embedding_of_a_gateway_goes_to_the_face_that_has_it(monkeypatch):
    """The Anthropic protocol has no embeddings: the gateway has a face of its own."""
    calls: list[dict] = []

    def embedding(**kwargs):
        calls.append(kwargs)
        return _Embedding([_Vector([0.1], 0)], _Usage(10))

    monkeypatch.setattr(litellm, "embedding", embedding)
    backend = LiteLLMBackend(
        "anthropic/qwen3.7-text-embedding-flash",
        model_kwargs={"api_base": "https://gateway.example.com/apps/anthropic", "api_key": "sk-the-key"},
    )

    backend.embed(["a text"])

    assert calls[0]["model"] == "openai/qwen3.7-text-embedding-flash"
    assert calls[0]["api_base"] == "https://gateway.example.com/compatible-mode/v1"
    assert calls[0]["api_key"] == "sk-the-key"


def test_an_embedding_that_litellm_knows_stays_where_it_is(monkeypatch):
    """An embedding that is in a protocol of litellm is not sent to a face of its own."""
    calls: list[dict] = []

    def embedding(**kwargs):
        calls.append(kwargs)
        return _Embedding([_Vector([0.1], 0)], _Usage(10))

    monkeypatch.setattr(litellm, "embedding", embedding)
    backend = LiteLLMBackend("openai/text-embedding-3-small", model_kwargs={"api_base": "https://api.openai.com/v1"})

    backend.embed(["a text"])

    assert calls[0]["model"] == "openai/text-embedding-3-small"
    assert calls[0]["api_base"] == "https://api.openai.com/v1"


def test_an_embedding_over_the_anthropic_protocol_is_refused_in_the_words_of_the_layer(monkeypatch):
    """The layer says what is wrong: the Anthropic protocol has no embeddings."""

    def embedding(**kwargs):
        raise AssertionError("the model must not be called")

    monkeypatch.setattr(litellm, "embedding", embedding)
    backend = LiteLLMBackend(
        "anthropic/there-is-no-such-embedding",
        model_kwargs={"api_base": "https://relay.example.com/apps/anthropic"},
    )

    with pytest.raises(ValueError, match="the Anthropic protocol has no embeddings"):
        backend.embed(["a text"])


def test_a_rerank_over_the_anthropic_protocol_is_refused_in_the_words_of_the_layer(monkeypatch):
    """The layer says what is wrong: the Anthropic protocol has no rerank."""

    def rerank(**kwargs):
        raise AssertionError("the model must not be called")

    monkeypatch.setattr(litellm, "rerank", rerank)
    backend = LiteLLMBackend(
        "anthropic/there-is-no-such-rerank",
        model_kwargs={"api_base": "https://relay.example.com/apps/anthropic"},
    )

    with pytest.raises(ValueError, match="the Anthropic protocol has no rerank"):
        backend.rerank("a question", ["a document"])


def test_the_rerank_of_the_face_of_the_agent_goes_to_the_face_of_the_rerank(monkeypatch):
    """The face that speaks the Anthropic protocol has no rerank of its own."""
    calls: list[dict] = []

    def rerank(**kwargs):
        calls.append(kwargs)
        return _Reranking([_Result(0, 0.9, _Document("the best"))])

    monkeypatch.setattr(litellm, "rerank", rerank)
    backend = LiteLLMBackend(
        "anthropic/qwen3-rerank",
        model_kwargs={"api_base": "https://gateway.example.com/apps/anthropic", "api_key": "sk-the-key"},
    )

    backend.rerank("a question", ["a document"])

    assert calls[0]["model"] == "dashscope/qwen3-rerank"
    assert calls[0]["api_base"] == "https://gateway.example.com/compatible-api/v1"
    assert calls[0]["api_key"] == "sk-the-key"


@pytest.mark.parametrize("key", ["input", "query", "documents"])
def test_the_parameters_of_the_call_may_not_be_set_by_the_user(key):
    """The texts of the call are the ones of the caller of the call."""
    with pytest.raises(ValueError, match=f"must not have '{key}'"):
        LiteLLMBackend("openai/text-embedding-3-small", model_kwargs={key: "mine"})


def test_a_wrong_key_fails_at_once_and_does_not_wait_for_the_retries(monkeypatch):
    """A relay station without a key answers with a 500. Waiting does not make the key good."""
    calls: list[dict] = []

    def embedding(**kwargs):
        calls.append(kwargs)
        raise litellm.exceptions.InternalServerError(
            "Invalid token: no api key", "openai", "openai/text-embedding-3-small"
        )

    monkeypatch.setattr(litellm, "embedding", embedding)

    with pytest.raises(litellm.exceptions.AuthenticationError):
        LiteLLMBackend("openai/text-embedding-3-small", max_retries=3).embed(["a text"])

    assert len(calls) == 1


def test_the_mode_of_a_model_says_what_it_does():
    """The table of the prices knows what a model is for."""
    assert mode_of("text-embedding-3-small") == "embedding"
    assert mode_of("openai/text-embedding-3-small") == "embedding"
    assert mode_of("openai:text-embedding-3-small") == "embedding"
    assert mode_of("rerank-v3.5") == "rerank"
    assert mode_of("gpt-4o") == "chat"


def test_a_model_that_the_table_does_not_know_chats():
    """A model the layer knows nothing about is a model that answers."""
    assert mode_of("there-is-no-such-model") == "chat"


def test_the_families_of_the_layer_know_the_models_that_do_not_talk():
    """The family of a name says its vendor, for these models as well."""
    assert provider_of("text-embedding-3-small") == "openai"
    assert provider_of("embed-english-v3.0") == "cohere"
    assert provider_of("rerank-v3.5") == "cohere"
    assert provider_of("rerank-english-v3.0") == "cohere"
    assert provider_of("rerank-multilingual-v2.0") == "cohere"


def test_the_gateway_books_the_cost_of_an_embedding(monkeypatch):
    """The gateway keeps the track of what the model spends, whatever it does."""

    def embedding(**kwargs):
        return _Embedding([_Vector([0.1], 0)], _Usage(1000))

    monkeypatch.setattr(litellm, "embedding", embedding)
    gateway = ModelGateway(LiteLLMBackend("openai/text-embedding-3-small"))

    gateway.embed(["a text"])

    assert gateway.total_cost == pytest.approx(0.00002)
    assert gateway.total_tokens_in == 1000
    assert gateway.n_calls == 1
