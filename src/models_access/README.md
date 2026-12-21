# The model layer

The part of the coding agent that knows which vendor a model belongs to, where
its key comes from, and how to call it. It stands on its own: it does not
import the coding agent, so any other system may take it.

```bash
pip install model-access
```

The distribution is `model-access`, the import name is `models_access`.

```python
from models_access import LiteLLMBackend, effective_of, provider_of
```

`provider_of` names the vendor, `effective_of` resolves the name, the address
and the key of a model, `LiteLLMBackend` calls it. `litellm` is imported on
demand: importing this package does not pay for it.

## What it does

| it | how |
|---|---|
| **names the vendor** | the name of a model says its provider (`openai/gpt-4o`), the address of a vendor says its vendor (`api.deepseek.com` is DeepSeek), the family of the name says the rest (`MiniMax-M2.7` → `minimax`), and a relay says the protocol |
| **finds the key** | the shell of the user first, then `~/.model-access/.env`, and last the relay of cc-switch |
| **resolves the settings** | the registry of the models wins over the model of the session, the session wins over the file of the aliases, the environment fills the last gap; a secret is not inherited by another vendor |
| **calls the model** | `LiteLLMBackend` calls it, with retries, with cache control, with the streaming of the answer |
| **keeps the settings** | one file of its own, `~/.model-access/settings.yaml`, that every system that takes the package reads |
| **says whether it works** | `model-access check` gives the versions, the keys, the files, and tries the model out |
| **shows the settings in a browser** | `model-access web`: a table of the models, a form below it, and a try-out that is a real talk |

## What is in it

| module | what it knows |
|---|---|
| `provider` | which vendor a model belongs to, which key and which endpoint it uses |
| `litellm_config` | the file of the aliases of litellm |
| `switcher` | the relay that cc-switch has selected |
| `env` | the keys of the models, from the files of the user and from cc-switch |
| `settings` | the name, the address, the key and the parameters of a model |
| `config` | the file of the settings of the layer, and who writes it |
| `families` | the file of the families of the models, and the vendor of each one |
| `i18n` | the words of the page, in the language the browser asks for |
| `backends` | the call to the model, its retries and its cache control |
| `embeddings` | the answers of the models that do not talk: the vectors, the ranks |
| `call` | the parameters of a call, and the ones the caller keeps |
| `streaming` | the events of an answer that arrives in pieces |
| `gateway` | the bookkeeping of the calls of one model |
| `check` | the try-out of a model: does it answer, does it call the tools |
| `diagnose` | the state of the layer, for the systems that took it alone |
| `state` | the answer of the last try-out of every model |
| `web` | the page that writes the settings |
| `cli` | the command of the layer: `model-access` |

## Is it usable here?

The package comes with a command that says:

```bash
model-access check                 # the versions, the keys, the files
model-access check --model gpt-4o  # and what that model resolves to
model-access check --aliases a.yaml  # and whether the alias file is read
model-access check --test          # and whether it answers
model-access check --json          # the same, for a script
model-access model                 # the models the layer knows
model-access model cheap --api-base https://api.deepseek.com --api-key sk-xxx
model-access model cheap --delete
model-access web                   # the page that writes the settings
```

`python -m models_access` is the same command.

A key is never shown: the report says whether there is one, where it comes
from, and the last four characters of it. The exit code is not zero when the
model cannot be called, so a script can ask.

### `model-access check`

The diagnosis of the layer, in one table:

- the versions: the layer, python, litellm;
- the vendors the layer knows, and the keys that the environment holds — the
  name of the variable only, never its value;
- the model of the session: its name, its provider, its address, whether it has
  a key and where that key comes from;
- the file of the aliases: whether it is there, whether it is valid YAML, and
  the aliases that are in it;
- the relay of cc-switch, when it has selected one;
- the models of the registry, each with its own state.

With `--test` the layer calls the model twice — it says **你好** to it, and it
asks it to call a tool — and reports the answer, the latency and the cost.
`--json` prints the same report for a script.

### `model-access model`

The registry of the models, and the change of one of them:

```bash
model-access model                                   # the list
model-access model cheap --model-name deepseek/deepseek-chat --api-base https://api.deepseek.com
model-access model cheap --delete                    # take it away
```

The flags are `--model-name`, `--api-base`, `--api-key`, `--litellm-config`,
`--reasoning-effort` and `--max-retries`. A field that is not given keeps the
one that is set.

## The page: `model-access web`

The settings of the layer in a browser, on the machine of the user. The package
carries no web framework: the page is served by the standard library, and it
writes the settings file of the layer.

```bash
model-access web                       # http://127.0.0.1:8766
model-access web --host 0.0.0.0        # listen somewhere else
model-access web --port 9000           # another port
```

The command prints the address of the page and waits. `Ctrl+C` stops it.

The page is written in English and in Chinese. The browser says which of the
two it reads — the `Accept-Language` header — and the page is written in that
one: the fields, the buttons, the table and the messages of it.

**Keep it on `127.0.0.1`.** The page writes a key to a file: a machine that is
not yours must not reach it. The page itself refuses a request that comes from
another site (`403`), and a request whose host is not this machine — a name
that points here by a rebound DNS, or an address of the network — is refused as
well. None of that replaces a bound address that only your own machine may
open.

The page carries a token, and the requests of the page carry it too: it is the
proof that a request comes from the page of the user and not from a page of
another site. A browser that shows the page in a window of its own — a window
that has no origin to say — is still the page of the user, and its requests
are accepted.

### What the page shows

A table of the models that are configured, and a form below it.

The rows are the models of the registry: every row shows the name, the model it
stands for, the address, the key and the **state**.

The model that is used when the caller names none is not in the table: the page
is a page of configuration, and which model is active is the business of the
caller that asks for it. That model is configured in the file of the settings,
and the page does not write it.

The state is the answer of the last try-out of that model: green ✔ when it
answered, red × when it did not, gray - when nobody tried it out. The states
live in `~/.model-access/states.yaml`, so the page of tomorrow still knows how
the model answered today.

The key is never shown: the column says whether there is one and where it
comes from (`settings` or the environment of the vendor).

**cc-switch** is a program of the user that switches the relay of a client: it
writes what it has selected into the files of Claude Code and of Codex. When
cc-switch is on the machine, its selection is in the table too: one row for the
relay of Claude Code and one for the relay of Codex, each of them marked with
the client it is of. Those rows are read only — the layer shows what cc-switch
has selected and does not write the files of it. The try-out of such a row
goes to the relay that cc-switch has selected.

### How the page is configured

Every model is configured by the form below the table. The fields:

| field | what it means |
|---|---|
| **Name in the registry** | the name the routing uses. A name that is not written down yet is a new model of the registry. A name that is changed renames the model: the name it had is taken away. |
| **Provider** | the vendor of the model. The backend puts it in front of the name: `openai` + `gpt-4o` is `openai/gpt-4o`. |
| **Model name** | the name of the model on its own, without the provider. A name that is in the file of the aliases keeps its own name, aliases do not carry a provider. |
| **API base** | the address of the endpoint: `https://api.deepseek.com`, or a relay of your own. |
| **API key** | the key of the model. The field is a password field and comes up empty: an empty field keeps the key that is set, and the page says where the key comes from. A key belongs to its vendor: when the model of the form is of another vendor, the key of the previous vendor is taken away. |
| **Mode** | what the model does: it chats, it embeds, or it reranks. The mode that is written down comes up in the field; when nothing is written down, the layer decides what the model does, and the user may say it here. |
| **Max retries** | how many times a call is tried. The field comes up with 3, the default of the layer. |
| **Aliases** | the file of the aliases of litellm: a file that names models that are not the ones of the vendor. |

The form comes up empty: the page is about a model that is not written down
yet, or about the model of a row the user has chosen to change.

The buttons:

| button | what it does |
|---|---|
| **Save** | writes the model down, in `~/.model-access/settings.yaml`, under the name in the registry. Nothing else is touched: a setting that is not in the form keeps its value. A model without a name is not written: the page says that there is nothing to save. |
| **Test** | tries the model of the form out. It writes no setting, but it does write the state of the model. |
| **Add** | empties the form, so that a new model can be written in it. The retries come up with the three of the layer, and the mode comes up with what the layer decides. |
| **Edit** | fills the form with that row, so that a model can be changed. The name the model had comes with it, so that a name that is changed renames the model instead of copying it. |
| **Delete** | takes a model of the registry away. The rows of cc-switch cannot be deleted: the layer does not write the files of cc-switch. |
| **Family relations** | opens a window with the relations of the families: the beginning of the name of a model says its vendor. A relation may be written, changed or taken away there, and the relations that come with the layer may be brought in — nothing is taken away. |

A try-out is a real talk: the layer says **你好** to the model, and the answer
comes in a window of its own, with the latency and the cost of the call. The
word that was said is in the window too. A model that answers nothing is a red
one.

The rest of a model — the reasoning effort, the verbosity, the cache control,
the parameters of the call — is written in the configuration file, not in the
form:

```yaml
# ~/.model-access/settings.yaml
model_name: anthropic/MiniMax-M2.7   # the model that is used when the caller names none
api_base: https://api.nengpa.com/anthropic
api_key: sk-xxx
reasoning_effort: high   # minimal | low | medium | high
verbosity: medium        # low | medium | high
max_retries: 3
litellm_config: ~/aliases.yaml
set_cache_control: default_end
models:                  # the models of the registry: what the page writes
  cheap:
    model_name: deepseek/deepseek-chat
    api_base: https://api.deepseek.com
    mode: chat
```

A file that is not valid YAML is not a file: the layer reads it as empty and
says what is wrong with it (`model-access check` says it, and the page says it
at the top). A field that is not one of the settings is not read.

### Where the page writes

The settings of the layer live in a home of their own:

```
~/.model-access/settings.yaml        # or $MSWEA_MODEL_HOME/settings.yaml
~/.model-access/states.yaml          # the answer of the last try-out of every model
~/.model-access/families.yaml        # the families of the models, and the vendor of each one
~/.model-access/.env                 # the keys of the models
```

That home is the home of the layer, always: `$MSWEA_CODER_HOME` names the home
of the coding agent, and the layer writes nothing there — and reads nothing
there either. One switch does not move everything of the user to one place.
The page shows the file it writes at the top of the page.

## Where the keys come from

The layer runs in a process of its own, so it looks for the keys itself:

```bash
~/.model-access/.env   # the file of the layer
```

and last cc-switch, the program that switches the relay of a client: what it
has selected fills the gaps. The shell of the user comes first — a key that is
already in the environment is never overwritten.

The layer reads in its own home, and nowhere else: the file of another system
is none of its business. A key that the user keeps in `~/.coderagent/.env` is
not found by the layer — the coding agent reads it for itself.

The key of a model is the key of its provider in the environment
(`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, … — `PROVIDERS` has the whole list),
unless the caller gives one. The endpoint comes from `OPENAI_API_BASE` or
`ANTHROPIC_BASE_URL` when nothing else says where to go.

## The settings of the layer

The layer owns that file: `models_access.config` reads it and writes it. The
coding agent reads it as one more layer of its own configuration, so a model
that is written down here is the model the agent calls.

| setting | what it is |
|---|---|
| `model_name` | the model of the session, with its provider |
| `api_base` | the address of the endpoint |
| `api_key` | the key of the model |
| `litellm_config` | the file of the aliases |
| `max_retries` | how many times a call is tried (default 3) |
| `reasoning_effort` | how much the model thinks: `minimal`, `low`, `medium`, `high` |
| `verbosity` | how much the model says: `low`, `medium`, `high` |
| `set_cache_control` | the mode of the cache control: `default_end` marks the messages that are worth keeping, `none` says that the prompt is never read from the cache |
| `model_kwargs` | the parameters of the call that are not reserved |
| `mode` | what the model does: `chat`, `embedding`, `rerank` |
| `models` | the registry of the models |

A setting that is the default is not written: the default may change, and a
user who never touched the setting must get the new one. A key that is not
given keeps the one that is set, an empty key takes it away.

```python
from models_access.config import read, settings, write

write({"model_name": "openai/gpt-4o", "api_base": "https://api.openai.com/v1"})
read()  # the settings that are written down
settings()  # the same, as the access layer takes them
```

## The registry of the models

The layer knows more than one model. A model of the registry is a model with
its own address and its own key, and it is written in the same file:

```yaml
# ~/.model-access/settings.yaml
model_name: anthropic/MiniMax-M2.7
api_base: https://api.nengpa.com/anthropic
api_key: sk-xxx

models:
  openai/gpt-4o-mini:
    api_base: https://api.openai.com/v1
    api_key: sk-yyy
  cheap:
    model_name: deepseek/deepseek-chat
    api_key: sk-zzz
  embedder:
    model_name: openai/qwen3.7-text-embedding-flash
    api_base: https://dashscope.aliyuncs.com/compatible-mode/v1
    mode: embedding
```

The key of an entry is the name the routing uses. An entry that names a
`model_name` stands for that model; an entry that does not is the model of its
own key. A field that is not written is the one of the session, so a model
that does not need an address of its own keeps the one of the session.

The `mode` of an entry says what the model does: it chats, it embeds, it
reranks. The layer reads it from the table of the prices of litellm; a model
that is not in that table is said by the user.

**A gateway has one key for every model it serves.** An entry of the registry
that has no key of its own takes the key of the gateway that serves it, when
another entry of the same gateway has one. The face of a gateway is not the
gateway: the chat of a gateway and its embeddings are the same gateway, and
they have the same key.

**An entry wins over the model of the session, the session wins over the file
of the aliases, and the environment fills the last gap.** A model that is not
in the registry is not touched at all: it keeps the address and the key of the
session, as it always did.

```python
from models_access.config import delete_model, models, write_model

write_model("cheap", {"api_base": "https://api.deepseek.com", "api_key": "sk-zzz"})
models()  # the registry, as it is written down
delete_model("cheap")
```

The coding agent has a second home for the registry: `model.models` in
`~/.coderagent/config.yaml`. Both count, and the one of the layer wins, like
every other layer of the configuration of the agent.

The page of the layer writes the file: `model-access web`.

## Name the vendor, find the key

```python
from models_access import env_var, provider_of

provider_of("gpt-4o")  # "openai"
provider_of("MiniMax-M2.7")  # "minimax": the family of the name says it
provider_of("gpt-4o", "https://relay.test/v1")  # "openai": a relay speaks the OpenAI protocol
provider_of("deepseek-chat", "https://api.deepseek.com/v1")  # "deepseek": the address is its own
env_var("openai")  # "OPENAI_API_KEY"
```

The address says the protocol, not the vendor: a relay speaks the OpenAI
protocol for every vendor, and its key is the key of the relay. The address of
a vendor is the vendor, and that one has a key of its own.

## The families of the models

The family of a model is the beginning of its name: `gpt-` says OpenAI,
`claude` says Anthropic. The relations live in a file of the layer, and the
user may write his own there:

```yaml
# ~/.model-access/families.yaml
gpt-: openai
my-model: groq
```

The relations of the file win over the ones that come with the layer, and the
ones that come with the layer are the floor: a relation is never taken away.
The page writes that file: **Family relations** opens the window of the
relations, a relation may be written, changed or taken away there, and
*Update to the latest* brings in the relations of the new layer — the relations
of the file keep their value, and none is taken away.

A relation that is taken away is written down with no vendor (`minimax:`): the
family says nothing, and the layer does not guess the vendor of it. The update
brings it back.

## Call a model

```python
from models_access import LiteLLMBackend

backend = LiteLLMBackend("gpt-4o")
answer = backend.query([{"role": "user", "content": "hello"}])

answer["content"]
```

The answer arrives in pieces when it is asked for:

```python
for event in backend.query_stream([{"role": "user", "content": "hello"}]):
    if event.type == "text":
        print(event.content, end="")
```

`event.type` is one of `text`, `reasoning`, `tool_call_delta`, `tool_call_done`,
`usage`, `error`. `query()` folds the stream back into one assistant message:
the `content`, the `tool_calls`, and the `extra` that counts the cost and the
tokens.

The parameters of the call belong to the caller of the model: `model`,
`messages`, `tools`, `stream` and `stream_options` may not be put into
`model_kwargs` — the package refuses them.

## Call a model that does not talk

The embedding models and the rerank models are called the same way: the same
name, the same key, the same retry.

```python
from models_access import LiteLLMBackend

backend = LiteLLMBackend("openai/text-embedding-3-small")
vectors = backend.embed(["the layer", "the agent"])

vectors.vectors  # one vector per text, in the order of the texts
vectors.cost  # what the call cost
vectors.tokens  # the tokens of the call

backend = LiteLLMBackend("cohere/rerank-v3.5")
ranking = backend.rerank("what is the layer?", ["a document", "another one"])

ranking.results  # the documents, the best first
ranking.results[0].index  # where the document was in the list that was given
ranking.results[0].score  # what the provider says of it
```

`ModelGateway` fronts both calls and books what they cost:

```python
from models_access import LiteLLMBackend, ModelGateway

gateway = ModelGateway(LiteLLMBackend("openai/text-embedding-3-small"))
gateway.embed(["a text"])
gateway.total_cost
```

What a model does is said by the table of the prices that comes with litellm:

```python
from models_access.prices import mode_of

mode_of("text-embedding-3-small")  # "embedding"
mode_of("rerank-v3.5")  # "rerank"
mode_of("gpt-4o")  # "chat"
```

A model that is not in the table chats: that is what the layer does with a
model it knows nothing about. The user may say otherwise — the `mode` of the
registry tells the layer what a model does that the table does not know:

```python
mode_of("openai/qwen3.7-text-embedding-flash", "embedding")  # "embedding"
```

The try-out of a model that does not answer is a real call all the same: an
embedding model is asked for its vectors, a rerank model for its ranks.

The parameters of these calls belong to the caller as well: `input`, `query`
and `documents` may not be put into `model_kwargs`.

The whole story of these models is in `EMBEDDING.md` and `EMBEDDING.zh.md`, in
the repository of the layer.

## Feed it your own settings

`effective_of` takes a model that says seven things. It does not have to be the
configuration of the coding agent:

```python
from dataclasses import dataclass, field

from models_access import effective_of


@dataclass
class MyModel:
    model_name: str = "gpt-4o"
    model_kwargs: dict = field(default_factory=dict)
    api_key: str = ""
    api_base: str = ""
    litellm_config: str = ""
    reasoning_effort: str = ""
    max_retries: int = 0


effective_of(MyModel(), {})
```

What comes back is the model to talk to and the kwargs to talk with: the name
the alias file resolved to, the provider, the endpoint, the key and the
parameters.

## The aliases of a file

```python
from models_access import deployments, locate, resolve_alias

deployments("aliases.yaml")  # the entries of the file, by their alias
resolve_alias("aliases.yaml", "mine")  # the real model and the parameters of that alias
```

A relative path is looked for in the home of the layer (`~/.model-access`, or
`MSWEA_MODEL_HOME`) first, and in the working directory last. The layer looks
nowhere else: the file of another system is none of its business.

## The relay of cc-switch

```python
from models_access import switcher

switcher.model_name()  # the model of the entry that is selected
switcher.entries()  # the endpoint and the key, in the names of the agent
switcher.selected()  # what it has selected, for each client
switcher.installed()  # whether cc-switch is on this machine
switcher.apply()  # put them in the environment of this process
```

`apply()` does not overwrite what the shell of the user already has. The page
shows `selected()` in its table: one row for the client of Claude Code and one
for the client of Codex.

## The state of the layer

`status()` is the diagnosis that the command and the page show: the versions,
the vendors, the keys that are set, the alias file, the relay, and the models
the layer knows — the model of the session first, then the ones of the
registry. It never holds the value of a key.

```python
from models_access import status

status()
```

The coding agent shows the same diagnosis on its `/settings` page, read from
the configuration that the agent really uses. That page does not write the
settings of a model any more: the page of the layer does.

The diagnosis says the state of every model as well: whether it answered the
last time it was tried out. The state is not a setting and does not live in the
file of the settings: it is the answer of the last call, and it changes on its
own.

```python
from models_access.state import set_state, state_of, states

set_state("cheap", True)  # the model answered
state_of("cheap")  # "ok"
states()  # every model that was tried out
```

The license is MIT: it is in `LICENSE.md` of the package.

## Where it comes from

The layer descends from [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent),
the minimal AI software engineering agent of the SWE-agent team (Princeton &
Stanford NLP), starting from the branch at
https://github.com/sds819/mini-swe-agent. What came along with it is the
exceptions of the flow, the cache control marks and the retries of the calls to a
model, together with the `MSWEA_` environment variable names. The layer itself —
the settings, the environment of the keys, the gateway, the backends, the
streaming, the diagnostics and the page — was written for this project.

The license is MIT: it is in `LICENSE.md` of the package; the notice of mini-swe-agent, from which parts of the layer are derived, is in `THIRD_PARTY_LICENSES/mini-swe-agent-LICENSE` of the package.
