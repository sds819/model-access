"""The gateways of the DashScope family: the face that talks, and the face that reranks.

The OpenAI protocol has no rerank. A gateway of this family keeps the rerank
on a face of its own: the face that speaks the OpenAI protocol is for the
chat and for the embeddings, and the face of the rerank is for the rerank.

The Anthropic protocol has neither an embedding nor a rerank. The gateway of
this family that speaks the Anthropic protocol to the coding agent keeps the
embeddings on the face that speaks the OpenAI protocol: the face of the chat
of a gateway is not the face of its embedding.
"""

CHAT_FACE = "/compatible-mode/v1"
"""The face of a gateway of this family that speaks the OpenAI protocol."""

RERANK_FACE = "/compatible-api/v1"
"""The face of the same gateway that has the rerank."""

ANTHROPIC_FACE = "/apps/anthropic"
"""The face of the same gateway that speaks the Anthropic protocol."""

VENDOR = "dashscope"
"""The vendor of the models of this family."""


def _other_face(api_base: str, face: str, other: str) -> str:
    """The other face of a gateway, from one of its faces.

    An address that is not that face has no other face to point at.
    """
    base = api_base.strip().rstrip("/")
    if not base.endswith(face):
        return ""
    return f"{base[: -len(face)]}{other}"


def embed_face(api_base: str) -> str:
    """The address of the embeddings of a gateway, from the address of its chat.

    The Anthropic protocol has no embeddings: the embeddings of a gateway of this
    family are on the face that speaks the OpenAI protocol. An address that is
    not a face of such a gateway has no embedding of its own to point at.
    """
    base = api_base.strip().rstrip("/")
    if base.endswith(ANTHROPIC_FACE):
        return _other_face(base, ANTHROPIC_FACE, CHAT_FACE)
    return base if base.endswith(CHAT_FACE) else ""


def rerank_face(api_base: str) -> str:
    """The address of the rerank of a gateway, from the address of its chat.

    An address that is not the face of the chat of such a gateway has no
    rerank of its own to point at.
    """
    for face in (CHAT_FACE, ANTHROPIC_FACE):
        base = _other_face(api_base, face, RERANK_FACE)
        if base:
            return base
    return ""
