"""The gateways of the DashScope family: the face that talks, and the face that reranks.

The OpenAI protocol has no rerank. A gateway of this family keeps the rerank
on a face of its own: the face that speaks the OpenAI protocol is for the
chat and for the embeddings, and the face of the rerank is for the rerank.
"""

CHAT_FACE = "/compatible-mode/v1"
"""The face of a gateway of this family that speaks the OpenAI protocol."""

RERANK_FACE = "/compatible-api/v1"
"""The face of the same gateway that has the rerank."""

VENDOR = "dashscope"
"""The vendor of the models of this family."""


def rerank_face(api_base: str) -> str:
    """The address of the rerank of a gateway, from the address of its chat.

    An address that is not the face of the chat of such a gateway has no
    rerank of its own to point at.
    """
    base = api_base.strip().rstrip("/")
    return f"{base[: -len(CHAT_FACE)]}{RERANK_FACE}" if base.endswith(CHAT_FACE) else ""
