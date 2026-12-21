"""Model backends: the calls to the model, their retries and their cache control."""

import logging
from collections.abc import Iterator
from functools import cache, cached_property
from typing import Any

from models_access.cache_control import CACHE_BREAKPOINT, MODES, set_cache_control
from models_access.call import check_reserved
from models_access.dashscope import VENDOR as DASHSCOPE
from models_access.dashscope import embed_face, rerank_face
from models_access.embeddings import Embedding, Reranked, Reranking
from models_access.litellm import cost_per_token, litellm_loaded, litellm_module
from models_access.litellm_config import resolve as resolve_alias
from models_access.prices import known as price_known
from models_access.provider import family_of, normalize, provider_of, split
from models_access.reasoning import translate
from models_access.retry import retry
from models_access.streaming import ModelEvent, ToolCallAccumulator, cache_tokens, message_from_events

logger = logging.getLogger("models_access.backend")

AUTH_HINTS = ("api key", "apikey", "invalid token", "unauthorized", "authentication", "no api key")
"""What a provider says when the key is the problem and not the server."""


def is_auth_error(error: Exception) -> bool:
    """Whether the error says that the key is wrong.

    A relay station without a key answers with a 500, and a 500 is worth
    retrying. This one is not: the key will not become good by waiting.
    """
    text = str(error).lower()
    return any(hint in text for hint in AUTH_HINTS)


@cache
def _warn_about_the_price(model: str, message: str) -> None:
    """Say that the price of a model is missing, once and not on every call.

    A model that has no price has no cost: the budget of such a model is
    `agent.token_limit`, and the money never moves.
    """
    logger.warning("Could not calculate cost for model %s: %s", model, message)


def has_price(model: str) -> bool:
    """Whether litellm knows the price of the model.

    A model without a price spends no money: its cost is unknown, not zero.

    The table of the prices is read from the file of litellm, so that the
    answer does not cost the seconds that the import of litellm costs.
    """
    if price_known(model):
        return True
    return _price_from_litellm(model)


@cache
def _price_from_litellm(model: str) -> bool:
    """What litellm says about the price of the model.

    litellm is asked only when it is loaded: the import takes seconds, and the
    money is of no use before the first call.
    """
    if not litellm_loaded():
        return False
    try:
        cost_per_token(model=model, prompt_tokens=0, completion_tokens=0)
        return True
    except Exception:
        return False


def priced_name(model_name: str, litellm_config: str = "") -> str:
    """The name of the model, with the alias of the config file resolved.

    litellm knows the price of the real model, not the price of its alias.
    """
    return resolve_alias(litellm_config, model_name)[0] if litellm_config else model_name


def _cache_control_for(model_name: str, asked: str | bool | None) -> str | None:
    """The cache marks of a model.

    The models of Anthropic keep their prompts: the marks cost nothing there
    and the prompt is read from the cache in the next request. The other
    providers get the marks when the user asks for them.
    """
    if asked is None or asked == "":
        """Nothing is asked: the models of Anthropic keep their prompts."""
        return "default_end" if provider_of(model_name) == "anthropic" else None
    if asked is True:
        """A boolean says that there are marks: the mode of the layer is the one."""
        return "default_end"
    if asked is False:
        """There are no marks: the prompt is never read from the cache."""
        return None
    mode = str(asked).strip()
    if mode not in MODES:
        raise ValueError(f"Invalid mode: {mode}")
    return None if mode == "none" else mode


class LiteLLMBackend:
    """Calls `litellm.completion` and normalizes the response."""

    @cached_property
    def abort_exceptions(self) -> list[type[Exception]]:
        """The errors that no retry can fix."""
        exceptions = litellm_module().exceptions
        return [
            exceptions.UnsupportedParamsError,
            exceptions.NotFoundError,
            exceptions.PermissionDeniedError,
            exceptions.ContextWindowExceededError,
            exceptions.AuthenticationError,
            exceptions.BadRequestError,
            KeyboardInterrupt,
        ]

    def __init__(
        self,
        model_name: str,
        *,
        model_kwargs: dict[str, Any] | None = None,
        set_cache_control: str | bool | None = None,
        litellm_config: str = "",
        reasoning_effort: str = "",
        max_retries: int = 0,
        api_key: str = "",
        api_base: str = "",
    ) -> None:
        """The name may be an alias of the model list of a litellm config file."""
        self.alias = model_name
        """The name the user wrote. The capabilities of a model are said about this name."""
        name, params = resolve_alias(litellm_config, model_name) if litellm_config else (model_name, {})
        merged = params | (model_kwargs or {})
        check_reserved(merged)
        """The parameters of the call belong to the agent: a user may not set them."""
        if api_key:
            merged["api_key"] = api_key
            """The key has a field of its own: it wins over the one of `model_kwargs`."""
        if api_base:
            merged["api_base"] = api_base
            """The address has a field of its own: it wins over the one of `model_kwargs`."""
        self.model_kwargs = merged
        self.model_name = normalize(name, str(merged.get("api_base") or ""))
        """The name litellm is called with: the provider is in front of the model."""
        if reasoning_effort:
            """The thinking budget, in the words of the provider of this model."""
            for key, value in translate(self.model_name, reasoning_effort).items():
                self.model_kwargs.setdefault(key, value)
                """What the user wrote in `model_kwargs` wins over the level."""
        self.set_cache_control = _cache_control_for(self.model_name, set_cache_control)
        """The cache marks of the request. The models of Anthropic cache their
        prompts; the other providers get the marks when the user asks for them."""
        self.max_retries = max_retries
        """How many times a call is tried at most. 0 lets the retry decide."""

    @cached_property
    def priced(self) -> bool:
        """False when the model has no price. The cost of such a model is unknown, not zero.

        The price is looked up when it is asked for: the table of the prices is
        read from the disk, and the money is of no use before the first call.
        """
        return has_price(self.model_name)

    def query(self, messages: list[dict], tools: list[dict] | None = None, **kwargs) -> dict:
        return message_from_events(self.query_stream(messages, tools=tools, **kwargs))

    def embed(self, texts: list[str], **kwargs) -> Embedding:
        """The vectors of the texts: one for every text, in the order of the texts.

        The model is an embedding model: it does not answer, it weighs. The
        texts are the ones of the caller, and the cost of the call travels
        with the vectors.
        """
        name, base = self._embed_target()
        call_kwargs = self.model_kwargs | kwargs
        if base:
            """The Anthropic protocol has no embeddings: the face that has them is the one of the OpenAI protocol."""
            call_kwargs["api_base"] = base
        elif self._protocol() == "anthropic":
            raise ValueError(
                "the Anthropic protocol has no embeddings: "
                "the model is called on the face that speaks the OpenAI protocol"
            )
        response = self._call(
            litellm_module().embedding,
            model=name or self.model_name,
            input=list(texts),
            **call_kwargs,
        )
        items = sorted(
            getattr(response, "data", None) or [],
            key=lambda item: int(self._field(item, "index") or 0),
        )
        vectors = []
        for item in items:
            vector = self._field(item, "embedding")
            vectors.append([float(value) for value in vector] if isinstance(vector, list) else [])
        usage = getattr(response, "usage", None)
        tokens = int(self._field(usage, "prompt_tokens") or 0)
        return Embedding(vectors=vectors, cost=self._cost(tokens), tokens=tokens)

    def rerank(self, query: str, documents: list[str], **kwargs) -> Reranking:
        """The documents, the best first: what a rerank model says of a question.

        The order of the provider is kept: a reranker that says which document
        is the best is saying more than one that says how good each one is.
        """
        name, base = self._rerank_target()
        call_kwargs = self.model_kwargs | kwargs
        if base:
            """The gateway has a rerank on a face of its own: the OpenAI protocol has none."""
            call_kwargs["api_base"] = base
        elif self._protocol() == "anthropic":
            raise ValueError(
                "the Anthropic protocol has no rerank: the model is called on the face that has the rerank"
            )
        response = self._call(
            litellm_module().rerank,
            model=name,
            query=query,
            documents=list(documents),
            **call_kwargs,
        )
        results = []
        for item in getattr(response, "results", None) or []:
            document = self._field(item, "document")
            results.append(
                Reranked(
                    index=int(self._field(item, "index") or 0),
                    score=float(self._field(item, "relevance_score") or 0.0),
                    document=str(self._field(document, "text") or ""),
                )
            )
        tokens = self._rerank_tokens(response)
        return Reranking(results=results, cost=self._cost(tokens), tokens=tokens)

    def _embed_target(self) -> tuple[str, str]:
        """The name and the address of an embedding: the OpenAI protocol, on the face that has it.

        The Anthropic protocol has no embeddings. A model of the DashScope family
        that embeds is called over the OpenAI protocol, on the OpenAI face of its
        gateway: the face of the chat of the gateway is not the face of its
        embedding. An embedding that is somewhere else is left where it is.
        """
        if family_of(self.model_name) != DASHSCOPE:
            return "", ""
        base = embed_face(str(self.model_kwargs.get("api_base") or ""))
        if not base:
            return "", ""
        return f"openai/{split(self.model_name)[1]}", base

    def _protocol(self) -> str:
        """The protocol the model is called with: the name of the model says it, the address does."""
        return provider_of(self.model_name, str(self.model_kwargs.get("api_base") or ""))

    def _rerank_target(self) -> tuple[str, str]:
        """The name and the address of a rerank that is not in the OpenAI protocol.

        A gateway of the DashScope family has a rerank on a face of its own, and
        the vendor of that rerank is the one the family of the name says: the
        family of `qwen3-rerank` says DashScope, whatever the prefix of the name
        says. A rerank that is somewhere else is left where it is.
        """
        base = rerank_face(str(self.model_kwargs.get("api_base") or ""))
        vendor = family_of(self.model_name)
        if not base or vendor != DASHSCOPE:
            return "", ""
        return f"{vendor}/{split(self.model_name)[1]}", base

    def query_stream(self, messages: list[dict], tools: list[dict] | None = None, **kwargs) -> Iterator[ModelEvent]:
        """The answer as it arrives: text, reasoning and tool call fragments."""
        prepared = set_cache_control(
            [{k: v for k, v in message.items() if k not in ("extra", CACHE_BREAKPOINT)} for message in messages],
            mode=self.set_cache_control,
            breakpoints=[index for index, message in enumerate(messages) if message.get(CACHE_BREAKPOINT)],
        )
        call_kwargs = self.model_kwargs | kwargs
        if tools:
            call_kwargs["tools"] = tools
        call_kwargs["stream"] = True
        call_kwargs.setdefault("stream_options", {"include_usage": True})
        yield from self._events(self._open_stream(prepared, call_kwargs))

    def get_template_vars(self) -> dict[str, Any]:
        return {"model_name": self.model_name, **self.model_kwargs}

    def _open_stream(self, messages: list[dict], call_kwargs: dict):
        return self._call(litellm_module().completion, messages=messages, **call_kwargs)

    def _call(self, call, model: str = "", **kwargs):
        """The call of the layer: the retry, and the errors that no retry fixes.

        Every call of a model goes through here — the chat, the embedding and
        the reranking — so that they all fail the same way and wait the same
        way.
        """
        litellm = litellm_module()
        for attempt in retry(logger=logger, abort_exceptions=self.abort_exceptions, attempts=self.max_retries):
            with attempt:
                try:
                    return call(model=model or self.model_name, **kwargs)
                except litellm.exceptions.InternalServerError as e:
                    if is_auth_error(e):
                        """The key is wrong. Retrying only makes the user wait longer."""
                        raise litellm.exceptions.AuthenticationError(
                            str(e), getattr(e, "llm_provider", "") or "", self.model_name
                        ) from e
                    raise
        raise RuntimeError("the retry loop ended without a response")

    def _events(self, response) -> Iterator[ModelEvent]:
        accumulator = ToolCallAccumulator()
        for chunk in response:
            delta = self._delta(chunk)
            if delta is not None:
                reasoning = self._field(delta, "reasoning_content") or self._field(delta, "reasoning")
                if reasoning:
                    yield ModelEvent(type="reasoning", content=reasoning)
                text = self._field(delta, "content")
                if text:
                    yield ModelEvent(type="text", content=text)
                for fragment in self._tool_call_fragments(delta):
                    accumulator.feed(fragment)
                    yield ModelEvent(type="tool_call_delta", raw=fragment)
            usage = self._field(chunk, "usage")
            if usage:
                yield ModelEvent(type="usage", cost=self._stream_cost(usage), raw={"usage": usage})
        for call in accumulator.finish():
            yield ModelEvent(type="tool_call_done", tool_call=call)

    @staticmethod
    def _delta(chunk) -> Any:
        choices = getattr(chunk, "choices", None) or []
        return getattr(choices[0], "delta", None) if choices else None

    @staticmethod
    def _field(obj, name: str):
        value = getattr(obj, name, None)
        if value is None and isinstance(obj, dict):
            value = obj.get(name)
        return value

    @staticmethod
    def _tool_call_fragments(delta) -> list[dict]:
        fragments = []
        for call in getattr(delta, "tool_calls", None) or []:
            if isinstance(call, dict):
                fragments.append(call)
            elif hasattr(call, "model_dump"):
                fragments.append(call.model_dump())
            else:  # pragma: no cover - providers always give one of the two
                function = getattr(call, "function", None)
                fragments.append(
                    {
                        "index": getattr(call, "index", 0),
                        "id": getattr(call, "id", "") or "",
                        "function": {
                            "name": getattr(function, "name", "") or "",
                            "arguments": getattr(function, "arguments", "") or "",
                        },
                    }
                )
        return fragments

    def _stream_cost(self, usage) -> float:
        prompt = int(self._field(usage, "prompt_tokens") or 0)
        completion = int(self._field(usage, "completion_tokens") or 0)
        read, creation = cache_tokens(usage)
        """The tokens of the cache are told apart: they cost another price."""
        return self._cost(prompt, completion, read, creation)

    def _cost(self, prompt: int, completion: int = 0, read: int = 0, creation: int = 0) -> float:
        """What the call costs, by the price of the model.

        A model that has no price costs nothing: the cost of it is unknown,
        not zero.
        """
        try:
            prompt_cost, completion_cost = cost_per_token(
                model=self.model_name,
                prompt_tokens=prompt,
                completion_tokens=completion,
                cache_read_input_tokens=read,
                cache_creation_input_tokens=creation,
            )
            self.priced = True
            """The provider knows the price: the table of the prices did not have it."""
            return float(prompt_cost) + float(completion_cost)
        except Exception as e:
            self.priced = False
            _warn_about_the_price(self.model_name, str(e))
            return 0.0

    def _rerank_tokens(self, response) -> int:
        """The tokens of a reranking: the vendor says them in its own way."""
        meta = getattr(response, "meta", None)
        tokens = self._field(meta, "tokens") if meta is not None else None
        return int(self._field(tokens, "input_tokens") or 0)
