# The models that do not talk

The Chinese version of this note: `EMBEDDING.zh.md`.

The layer calls a model that answers: `litellm.completion`, with the messages of
the agent, with the tools of the session, with the streaming of the answer.
The models that do not answer — the embedding models and the rerank models —
are behind the same door, and the layer does not open it.

This is what is added, and why it is added the way it is.

## What the layer does today

The layer resolves a model before it calls it, and that half works for every
model of the table of the prices:

- the name says the vendor (`openai/text-embedding-3-small`), the family of the
  name says it (`text-embedding-` → openai, once the family is in the file), the
  address of a vendor says it (`api.cohere.com` → cohere);
- the key comes from the settings, from the environment of the vendor, from the
  file of the layer;
- the price is known: the table of the prices that comes with litellm holds 171
  embedding models and 41 rerank models, with their mode and their price.

What is missing is the call itself. The layer knows `litellm.completion` and
nothing else:

```python
# backends.py
return litellm.completion(model=self.model_name, messages=messages, **call_kwargs)
```

`litellm.embedding` and `litellm.rerank` are not wrapped, and `LiteLLMBackend`
has no method that reaches them. An embedding model may be written in the
registry of the layer and shown in its page, but the layer cannot call it: the
caller has to reach for litellm itself, and then it has to find the key and the
address by hand.

The try-out makes the gap visible. `model-access check --test` says 你好 to the
model and asks it to call a tool; an embedding model answers neither, and the
report says that the model did not answer, without saying why.

## What is added

### 1. Two calls on the backend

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

Two dataclasses, in a module of their own (`embeddings.py`):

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

### 2. The retry, the key and the address are the ones of the layer

The calls go through the same door as the chat: the same retry, the same errors
that no retry fixes, the same key (the one of the settings, else the one of the
environment of the vendor), the same address (the one of the model, else the one
of the vendor), the same alias file of litellm.

The retry of the chat lives inside `_open_stream`, which is about a stream. It
is lifted into a helper that both use, so that an error that no retry fixes is
given at once for a chat and for an embedding alike.

The parameters that the caller sets are the ones of the call: `input` for an
embedding, `query` and `documents` for a reranking. They are reserved, like
`messages` and `tools` are: the agent sets them itself, and a user who writes
them in `model_kwargs` breaks the call in a way that only shows at runtime.

### 3. What a model is: chat, embedding or rerank

The table of the prices says what a model does: every entry has a `mode`. The
layer reads it:

```python
from models_access.prices import mode_of

mode_of("text-embedding-3-small")   # "embedding"
mode_of("rerank-v3.5")              # "rerank"
mode_of("gpt-4o")                   # "chat"
```

A model that is not in the table chats: that is what the layer does with a model
it knows nothing about.

The try-out reads it too. A model that does not talk is not tried out with a
greeting: the report says what it is, and it is red.

```
model: openai/text-embedding-3-small
provider: openai
the model does not answer: it embeds the texts
```

### 4. The families of the layer know the models that do not talk

The built-in table of the families is the floor of the relations. It gains the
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

### 5. The gateway books the cost

`ModelGateway` fronts a backend and keeps the track of what it spends. It gains
the two calls, and books what they cost:

```python
gateway = ModelGateway(LiteLLMBackend("openai/text-embedding-3-small"))
vectors = gateway.embed(["a text"])
gateway.total_cost       # what the call cost
gateway.total_tokens_in  # the tokens of the call
```

## What is not changed

- **The registry is one registry.** An embedding model is a model of it, with
  its own address and its own key: nothing new to learn.
- **The page writes the settings.** It does not call embeddings and does not
  show vectors: a vector is many numbers, and the page is a page of settings.
- **The try-out stays a talk.** It says hello to a model and asks it for a
  tool. A model that does not talk says so, and it is red: the state of a model
  is the answer of the last try-out, and the try-out of an embedding model
  fails.
- **The command does not change.** `model-access check --model
  text-embedding-3-small` says what it says today: the name, the vendor, the
  address, the key. The call is made by the code that takes the package.

## The tests

- `embed()` returns one vector per text, in the order of the texts, and the
  cost of the call.
- `rerank()` returns the documents of the provider, the best first, with the
  index and the score of each of them.
- The key of the vendor is used, and the key of another vendor is not.
- The parameters of the caller are refused: `input`, `query`, `documents`.
- The retry of the layer is the retry of the chat: an error that no retry fixes
  is given at once.
- `mode_of()` says what a model does, and a model that is not in the table
  chats.
- The try-out of an embedding model says that it does not answer, and does not
  call it.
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
- **Why does the try-out fail on an embedding model?** Because the try-out asks
  a question and waits for an answer, and an embedding model has none to give.
  The report says what the model is instead of pretending that it failed.
