"""The try-out of the model: what it says when the model does not answer.

The parts that need the coding agent are tested there: the tests of a package
may not import the agent.
"""

from models_access.check import check_litellm_config, greet, report_text
from models_access.check import test_connection as try_out
from models_access.embeddings import Embedding as Vector
from models_access.embeddings import Reranked
from models_access.embeddings import Reranking as Ranking

"""The name is an alias: pytest would take the name of the test for a test."""


def test_the_layer_says_hello_to_the_model():
    class Recording:
        def __init__(self):
            self.messages = []

        def query(self, messages, tools=None, **kwargs):
            self.messages.extend(messages)
            return {"role": "assistant", "content": "你好！"}

    backend = Recording()
    greet(backend)

    assert backend.messages[0]["role"] == "user"
    assert backend.messages[0]["content"] == "你好"
    """The try-out is a real talk: the model is greeted, and it may answer."""


def test_the_report_says_the_answer_of_the_model():
    text = report_text({"resolved": {"model_name": "x/y"}, "content": "你好！有什么可以帮你的吗？"})

    assert "query: 你好" in text
    assert "answer: 你好！有什么可以帮你的吗？" in text
    """What was said and what came back: both are what the user wants to see."""


def test_a_model_that_answers_nothing_is_not_usable():
    class Silent:
        def query(self, messages, tools=None, **kwargs):
            return {"role": "assistant", "content": "", "extra": {}}

    report = try_out({"model_name": "x/y", "model_kwargs": {}}, backend=Silent())

    assert report["ok"] is False
    """No answer means no answer: the state of the model is a red one."""
    assert "the model did not answer" in report_text(report)


def test_the_report_says_the_error():
    text = report_text({"resolved": {"model_name": "x/y"}, "error": "AuthenticationError: no key"})

    assert "model: x/y" in text
    assert "error: AuthenticationError: no key" in text


def test_the_report_says_the_tools_and_the_latency():
    text = report_text(
        {
            "resolved": {"model_name": "x/y", "provider": "openai"},
            "latency_ms": 123,
            "cost": 0.5,
            "tools": {"ok": True},
        }
    )

    assert "latency: 123 ms" in text
    assert "the model calls the tools" in text


def test_the_file_of_the_aliases_is_reported():
    assert check_litellm_config("")["ok"] is True
    assert check_litellm_config("/nope/there.yaml")["error"] == "the file does not exist"


def test_the_try_out_calls_the_model_twice():
    """The greeting says that the model answers, the tool says that it calls the tools."""

    class Recording:
        def __init__(self):
            self.calls = 0

        def query(self, messages, tools=None, **kwargs):
            self.calls += 1
            if tools:
                return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "ping"}}]}
            return {"role": "assistant", "content": "你好！", "extra": {}}

    backend = Recording()
    report = try_out({"model_name": "x/y", "model_kwargs": {}}, backend=backend)

    assert backend.calls == 2
    assert report["ok"] is True
    assert report["tools"]["ok"] is True


def test_the_error_of_the_model_does_not_show_the_key():
    """The vendor may write the key it refused into the error."""

    class Refusing:
        def query(self, messages, tools=None, **kwargs):
            raise ValueError("Incorrect API key provided: sk-the-secret")

    report = try_out({"model_name": "x/y", "model_kwargs": {"api_key": "sk-the-secret"}}, backend=Refusing())

    assert "sk-the-secret" not in report["error"]
    assert "********cret" in report["error"]
    """What is left is the hint of the key: enough to recognize it."""


def test_the_error_of_the_tools_does_not_show_the_key():
    """The tools are called with the same key: their error says nothing of it."""

    class Refusing:
        def query(self, messages, tools=None, **kwargs):
            if tools:
                raise ValueError("the key sk-the-secret is not good")
            return {"role": "assistant", "content": "你好！", "extra": {}}

    report = try_out({"model_name": "x/y", "model_kwargs": {"api_key": "sk-the-secret"}}, backend=Refusing())

    assert report["tools"]["ok"] is False
    assert "sk-the-secret" not in report["tools"]["error"]


def test_a_model_that_embeds_is_not_greeted():
    """An embedding model has no answer to give: it is asked for vectors."""

    class Embedding:
        def __init__(self):
            self.texts = []

        def embed(self, texts, **kwargs):
            self.texts.extend(texts)
            return Vector(vectors=[[0.1, 0.2]], cost=0.5, tokens=7)

        def query(self, messages, tools=None, **kwargs):
            raise AssertionError("the model was greeted")

    backend = Embedding()
    report = try_out({"model_name": "openai/text-embedding-3-small", "model_kwargs": {}}, backend=backend)

    assert backend.texts == ["你好"]
    assert report["ok"] is True
    assert report["vectors"] == 1
    assert report["dimensions"] == 2
    assert report["tokens"] == 7
    assert "tools" not in report
    """The tools are not asked of a model that does not talk."""


def test_a_model_that_reranks_is_asked_for_the_documents():
    class Reranking:
        def __init__(self):
            self.documents = []

        def rerank(self, query, documents, **kwargs):
            self.documents.extend(documents)
            return Ranking(
                results=[
                    Reranked(index=0, score=0.9, document="the best"),
                    Reranked(index=1, score=0.1, document="the other"),
                ],
                cost=0.25,
                tokens=11,
            )

        def query(self, messages, tools=None, **kwargs):
            raise AssertionError("the model was greeted")

    backend = Reranking()
    report = try_out({"model_name": "cohere/rerank-v3.5", "model_kwargs": {}}, backend=backend)

    assert backend.documents == ["你好", "再见"]
    assert report["ok"] is True
    assert report["documents"] == 2
    assert report["best"] == "the best"
    assert report["tokens"] == 11


def test_the_user_says_what_a_model_does():
    """A model the table of the prices does not know may be an embedding model."""

    class Embedding:
        def __init__(self):
            self.texts = []

        def embed(self, texts, **kwargs):
            self.texts.extend(texts)
            return Vector(vectors=[[0.1, 0.2]], cost=0.0, tokens=3)

        def query(self, messages, tools=None, **kwargs):
            raise AssertionError("the model was greeted")

    backend = Embedding()
    report = try_out(
        {"model_name": "openai/qwen3.7-text-embedding-flash", "model_kwargs": {}, "mode": "embedding"},
        backend=backend,
    )

    assert backend.texts == ["你好"]
    assert report["mode"] == "embedding"
    assert report["ok"] is True
    """The mode of the user wins over the table of the prices."""


def test_the_report_says_what_a_model_that_does_not_answer_does():
    class Reranking:
        def rerank(self, query, documents, **kwargs):
            return Ranking(results=[Reranked(index=0, score=0.9, document="the best")], cost=0.0, tokens=4)

    report = try_out({"model_name": "cohere/rerank-v3.5", "model_kwargs": {}}, backend=Reranking())

    assert "the model does not answer: it ranks the documents" in report_text(report)
    assert "模型不会回答" in report_text(report, "zh")
    """The report is in the language of the reader, as it is everywhere else."""


def test_the_report_says_the_vectors_of_a_model_that_embeds():
    report = report_text(
        {
            "resolved": {"model_name": "x/y"},
            "mode": "embedding",
            "does_not_answer": "embedding",
            "vectors": 2,
            "dimensions": 1024,
            "cost": 0.5,
            "latency_ms": 12,
        }
    )

    assert "the model does not answer: it embeds the texts" in report
    assert "answer: 2 vectors, 1024 dimensions" in report
    assert "latency: 12 ms" in report
    assert "tools" not in report
