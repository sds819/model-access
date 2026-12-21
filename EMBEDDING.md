# The models that do not talk

The Chinese version of this note: `EMBEDDING.zh.md`.

The layer calls a model that answers: `litellm.completion`, with the messages of
the agent, with the tools of the session, with the streaming of the answer.
The models that do not answer — the embedding models and the rerank models —
are behind the same door, and the layer opens it.

This is what the layer does with them, and why it does it this way.

## The two calls

```python
from models_access import LiteLLMBackend

backend = LiteLLMBackend("openai/text-embedding-3-small")
vectors = backend.embed(["the layer", "the agent"])
vectors.vectors      # one vector per text, in the order of the texts
vectors.cost         # what the call cost
vectors.tokens       # the tokens of the call

backend = LiteLLMBackend("cohere/rerank-v3.5")
ranking = backend.rerank("what is the layer?", ["a document", "another one"])
ranking.results      # the documents, the best first
ranking.cost
ranking.tokens
```

Three dataclasses, in a module of their own (`embeddings.py`):

| dataclass | what it holds |
|---|---|
| `Embedding` | `vectors: list[list[float]]`, `cost: float`, `tokens: int` |
| `Reranking` | `results: list[Reranked]`, `cost: float`, `tokens: int` |
| `Reranked` | `index: int`, `score: float`, `document: str` |

The vectors are the answer of the provider, in the order of the texts: the
caller must not have to guess which vector belongs to which text. The reranking
is the answer of the provider, the best document first: the order of the
provider is kept, because a reranker that says which document is the best is
saying more than one that says how good each document is.

The cost is booked like the cost of a chat: the tokens of the response are
counted and the price of the model is looked up. A model with no price spends
no money — its cost is unknown, not zero.

## The retry, the key and the address are the ones of the layer

The calls go through the same door as the chat: the same retry, the same errors
that no retry fixes, the same key (the one of the settings, else the one of the
environment of the vendor), the same address (the one of the model, else the one
of the vendor), the same alias file of litellm.

The parameters that the caller sets are the ones of the call: `input` for an
embedding, `query` and `documents` for a reranking. They are reserved, like
`messages` and `tools` are: the agent sets them itself, and a user who writes
them in `model_kwargs` breaks the call in a way that only shows at runtime.

## What a model is: chat, embedding or rerank

The table of the prices says what a model does: every entry has a `mode`. The
layer reads it:

```python
from models_access.prices import mode_of

mode_of("text-embedding-3-small")   # "embedding"
mode_of("rerank-v3.5")              # "rerank"
mode_of("gpt-4o")                   # "chat"
```

A model that is not in the table chats: that is what the layer does with a model
it knows nothing about. The user may say otherwise — the `mode` of an entry of
the registry tells the layer what a model does that the table does not know:

```yaml
# ~/.model-access/settings.yaml
models:
  embedder:
    model_name: openai/qwen3.7-text-embedding-flash
    api_base: https://dashscope.aliyuncs.com/compatible-mode/v1
    mode: embedding
```

The mode of the user wins over the table. A model that is not in the registry
keeps the mode of the session, and a model of the registry that says nothing
keeps the mode of the table.

## The try-out calls the model

The try-out reads the mode too. A model that does not talk is not greeted with
你好: it is asked what it does, and it is really called — an embedding model is
asked for its vectors, a rerank model for its ranks.

```
model: openai/text-embedding-3-small
provider: openai
the model does not answer: it embeds the texts
answer: 1 vectors, 1536 dimensions
latency: 212 ms
cost: 0.000020
```

The tools are not asked of a model that does not talk: there is no tool in an
embedding, and the report does not say that the tools were not checked.

## The families of the layer know the models that do not talk

The built-in table of the families is the floor of the relations. It holds the
families that are certainly right:

| family | vendor |
|---|---|
| `text-embedding-` | openai |
| `embed-` | cohere |
| `rerank-v` | cohere |
| `rerank-english` | cohere |
| `rerank-multilingual` | cohere |

The rerank families of cohere are three and not one: voyage has `rerank-2` and
`rerank-2-lite`, and a family of `rerank-` would send them to cohere. A relation
that is not certain is not in the floor: it belongs in the file of the user, where
it may be changed.

The families of a vendor the layer does not know (`voyage`, `jina`, `bge`) name a
vendor whose key the layer does not look for: the key of such a model has to be
given (`api_key` in the entry of the registry, or `model_kwargs`).

## The gateway books the cost

`ModelGateway` fronts a backend and keeps the track of what it spends. It knows
the two calls, and books what they cost:

```python
gateway = ModelGateway(LiteLLMBackend("openai/text-embedding-3-small"))
vectors = gateway.embed(["a text"])
gateway.total_cost       # what the call cost
gateway.total_tokens_in  # the tokens of the call
```

## What is not changed

- **The registry is one registry.** An embedding model is a model of it, with
  its own address and its own key: nothing new to learn. The `mode` of an
  entry is one field more.
- **The page writes the settings.** It does not call embeddings and does not
  show vectors: a vector is many numbers, and the page is a page of settings.
  The page does offer the mode of a model, in the form of the model.
- **The try-out is a real call.** It says hello to a model that talks, and it
  asks an embedding model for its vectors. The state of a model is the answer
  of the last try-out: an embedding model that gave its vectors is green.

## The mode of a model belongs to that model

The mode is a field of a model, not of the page: the mode of one model is
never the mode of another one.

The browser sends a mode only when the user chose one for the model the form
is about. A form that says nothing about the mode keeps the mode that is
written down; a form that says that the layer decides takes it away. The
session model keeps its own mode: the mode of a model of the registry never
falls on it.

## The rerank of a gateway that speaks the OpenAI protocol

`rerank()` goes through litellm, and litellm knows a few providers of a
rerank: cohere, voyage, jina, together, and the others of its own list. A
relay that speaks the OpenAI protocol is not one of them: litellm answers
`Unsupported provider: openai`.

A gateway of the DashScope family has a rerank of its own, on a face of its
own: the face that speaks the OpenAI protocol is for the chat and for the
embeddings, and the face of the rerank is for the rerank. The layer knows the
two faces, and it sends the rerank of that family to the face that has it:

| the address of the model | the address of the rerank |
|---|---|
| `https://gateway.example.com/compatible-mode/v1` | `https://gateway.example.com/compatible-api/v1` |

The vendor of that rerank is the one the family of the name says: the family
of `qwen3-rerank` says DashScope, whatever the prefix of the name says. The
prefix says the protocol of a relay; the family says the vendor of the model
itself.

The rerank of a gateway goes through litellm like every other call: the same
key, the same retry, the same cost. A rerank that is somewhere else is left
where it is: the rerank of Cohere goes to Cohere, on the address the user
wrote.

## The face that speaks the Anthropic protocol has no embeddings

The Anthropic protocol has neither an embedding nor a rerank: litellm answers
`Unmapped LLM provider for this endpoint` before it sends anything. A gateway
of the DashScope family that speaks that protocol to the coding agent keeps
its embeddings on the face that speaks the OpenAI protocol: the face of the
chat of a gateway is not the face of its embedding.

| the address of the model | the address of the embedding |
|---|---|
| `https://gateway.example.com/apps/anthropic` | `https://gateway.example.com/compatible-mode/v1` |

The embedding of such a model is called over the OpenAI protocol, on that
face, with the key of the entry: only the address and the protocol change, the
key and the name of the model do not. The rerank of such a model goes to the
face of the rerank, as it goes for every gateway of that family.

An embedding of a protocol that has no embeddings is refused in the words of
the layer, and not in the words of litellm: `the Anthropic protocol has no
embeddings: the model is called on the face that speaks the OpenAI protocol`.
The same is said of a rerank.

## The tests

- `embed()` returns one vector per text, in the order of the texts, and the
  cost of the call.
- `rerank()` returns the documents of the provider, the best first, with the
  index and the score of each of them.
- The rerank of a gateway of the DashScope family goes to the face that has
  it, and the rerank of another vendor stays where it is.
- The embedding of a gateway that speaks the Anthropic protocol goes to the
  face that speaks the OpenAI protocol, and an embedding or a rerank over the
  Anthropic protocol is refused in the words of the layer.
- The key of the vendor is used, and the key of another vendor is not.
- The parameters of the caller are refused: `input`, `query`, `documents`.
- The retry of the layer is the retry of the chat: an error that no retry fixes
  is given at once.
- `mode_of()` says what a model does, a model that is not in the table chats,
  and the mode of the user wins over the table.
- The try-out of an embedding model calls it, and the report says how many
  vectors there are.
- The families of the layer know the families of the embedding models.

## The questions and the answers

- **Why not a class of its own for the embedding models?** The name, the
  address, the key and the price of a model are the same for a model that
  answers and a model that embeds. A second class would be a second set of rules
  for the same thing.
- **Why a dataclass and not the answer of litellm?** The answer of litellm is a
  model of the protocol of the vendor: the layer does not hand it out, it hands
  out what a caller of a model needs — the vectors, the documents, the cost.
- **Why is the cost in the answer and not in an event?** The events of the layer
  are the streaming of a chat. There is no stream in an embedding: the vectors
  arrive at once, and the cost is known when they do.
- **Why does the try-out call a model that does not answer?** Because the
  try-out is a real call: the question of an embedding model is what it weighs,
  and the question of a rerank model is what it ranks. A try-out that did not
  call the model would say nothing of it.
