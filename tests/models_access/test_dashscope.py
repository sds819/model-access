"""The gateways of the DashScope family: the face that talks, and the face that reranks."""

from models_access.dashscope import ANTHROPIC_FACE, CHAT_FACE, RERANK_FACE, embed_face, rerank_face


def test_the_face_of_the_rerank_is_the_one_of_the_same_gateway():
    assert rerank_face("https://gateway.example.com/compatible-mode/v1") == "https://gateway.example.com/compatible-api/v1"


def test_a_gateway_without_the_face_of_the_chat_has_no_rerank_of_its_own():
    assert rerank_face("https://api.cohere.com/v1") == ""
    assert rerank_face("") == ""


def test_the_face_of_the_chat_is_at_the_end_of_the_address():
    """What is in front of the face is the path of the gateway, not another face."""
    assert rerank_face(f"https://gateway.example.com/a/path{CHAT_FACE}") == (
        f"https://gateway.example.com/a/path{RERANK_FACE}"
    )


def test_the_rerank_of_the_face_of_the_agent_is_on_the_face_of_the_rerank():
    """The face that speaks the Anthropic protocol has no rerank of its own."""
    assert rerank_face(f"https://gateway.example.com{ANTHROPIC_FACE}") == (
        f"https://gateway.example.com{RERANK_FACE}"
    )


def test_the_embeddings_are_on_the_face_that_speaks_the_openai_protocol():
    """The Anthropic protocol has no embeddings: they are on the other face."""
    assert embed_face(f"https://gateway.example.com{ANTHROPIC_FACE}") == (
        f"https://gateway.example.com{CHAT_FACE}"
    )


def test_the_face_of_the_openai_protocol_is_the_face_of_the_embeddings():
    assert embed_face(f"https://gateway.example.com{CHAT_FACE}") == f"https://gateway.example.com{CHAT_FACE}"


def test_a_gateway_without_the_face_of_the_chat_has_no_embedding_of_its_own():
    assert embed_face("https://api.cohere.com/v1") == ""
    assert embed_face("") == ""
