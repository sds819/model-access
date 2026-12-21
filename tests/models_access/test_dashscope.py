"""The gateways of the DashScope family: the face that talks, and the face that reranks."""

from models_access.dashscope import CHAT_FACE, RERANK_FACE, rerank_face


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
