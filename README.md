# model-access

The model layer of the coding agent, on its own: which vendor a model belongs
to, where its key comes from, and how it is called. It stands on its own — it
does not import the coding agent — so any other system may take it.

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

- **names the vendor**: the name of a model says its provider (`openai/gpt-4o`),
  the address of a vendor says its vendor (`api.deepseek.com` is DeepSeek), the
  family of the name says the rest (`MiniMax-M2.7` → `minimax`), and a relay
  says the protocol
- **finds the key**: the shell of the user first, then `~/.model-access/.env`,
  and last the relay of cc-switch
- **resolves the settings**: the registry of the models wins over the model of
  the session, the session wins over the file of the aliases, the environment
  fills the last gap; a secret is not inherited by another vendor
- **calls the model**: `LiteLLMBackend` calls it, with retries, with cache
  control, with the streaming of the answer
- **keeps the settings**: one file of its own, `~/.model-access/settings.yaml`,
  that every system that takes the package reads
- **says whether it works**: `model-access check` gives the versions, the keys,
  the files, and tries the model out
- **shows the settings in a browser**: `model-access web` — a table of the
  models, a form below it, and a try-out that is a real talk

The full description of the layer lives in `src/models_access/README.md`, the
one that goes to PyPI.

## The command

```bash
model-access check                 # the versions, the keys, the files
model-access check --model gpt-4o  # and what that model resolves to
model-access check --test          # and whether it answers
model-access check --json          # the same, for a script
model-access model                 # the models the layer knows
model-access web                   # the page that writes the settings
```

`python -m models_access` is the same command.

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

**Keep it on `127.0.0.1`.** The page writes a key to a file: a machine that is
not yours must not reach it. The page refuses a request that comes from
another site (`403`), and a request whose host is not this machine is refused
as well. None of that replaces a bound address that only your own machine may
open.

The page carries a token, and the requests of the page carry it too: it is the
proof that a request comes from the page of the user and not from a page of
another site. A browser that shows the page in a window of its own — a window
that has no origin to say — is still the page of the user.

The page shows a table of the models that are configured — the models of the
registry, and the models that cc-switch has selected — with a form below it.
The form comes up empty: it is for a model that is not written down yet, or
for the model of a row the user has chosen to change. The fields of the form
are the name in the registry, the provider, the model name, the mode, the API
base, the API key, the number of retries and the file of the aliases. The mode
is the user's to say — it chats, it embeds, or it reranks — and the layer
decides when nothing is said. The retries come up with the three of the layer.
**Save** writes the model down, **Test** tries it out and writes nothing but
the state, **Add** empties the form for a new model, **Edit** fills it with a
row, **Delete** takes a model away. A name that is changed renames the model:
the name it had is taken away, and what the model was stays. A key is never
shown: the field is a password field and comes up empty, and the page says
where the key comes from.

When cc-switch is on the machine, what it has selected is in the table too: one
row for the relay of Claude Code and one for the relay of Codex, each of them
marked with the client it is of. Those rows are read only, and the try-out of
one of them goes to the relay that cc-switch has selected.

The whole story of the page, and of every field of it, is in
`src/models_access/README.md`.

## Where the keys come from

The layer runs in a process of its own, so it looks for the keys itself: the
shell of the user first, then `~/.model-access/.env`, and last cc-switch. The
layer reads in its own home, and nowhere else: a layer that stands on its own
finds the keys without the coding agent, and without the files of another
system.

## The settings

The settings of a model live in `~/.model-access/settings.yaml`. The layer
owns that file, and its page (`model-access web`) writes the models of the
registry into it.

## The layout of this repository

```
src/models_access/   # the layer: the package that is published
tests/models_access/ # the tests of the layer, against the published wheel
```

The package is built from its own directory:

```bash
uv build src/models_access
```

## The known issues

The defects that the audit of the layer found, and the state of the repair of
each of them: `KNOWN_ISSUES.md`.

## The models that do not talk

The embedding models and the rerank models are called the same way as the
others: the same key, the same address, the same retry. What the layer does
with them, and why it does it this way: `EMBEDDING.md`, and `EMBEDDING.zh.md`
in Chinese.

## The work on it

The root `pyproject.toml` is the workspace: it installs the layer from the tree
next to it (`src/models_access`) and the tools of the day.

```bash
uv sync --locked
uv run pytest tests/models_access
uv run ruff check src tests
```

The tests run against the **installed** package, not against the source tree:
the point of the layer is that it can be taken away, and a test that needs the
source tree proves nothing about the wheel.

## The release

`model-access` has a version of its own (`src/models_access/version.py`), it
does not follow the version of the coding agent. Bump that file, then run the
workflow `Release the model layer to PyPI` (`.github/workflows/release-models.yaml`)
— by hand from its page, or by a request of the release:

```bash
echo 0.9.0 > .github/release.request
git commit -am "chore(models): the layer is 0.9.0" && git push
```

The file of the request names the version, and the build refuses a request that
the file of the layer does not agree with. The run is on the branch and not on
the tag, because the environment of PyPI lets only a branch deploy into it.
It publishes through OIDC: PyPI trusts this repository, no token is stored
here.

## The license

MIT. See `LICENSE.md`.

The layer descends from [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent),
the minimal AI software engineering agent of the SWE-agent team, starting from the
branch at https://github.com/sds819/mini-swe-agent. What came along with it is the
exceptions of the flow, the cache control marks and the retries of the calls to a
model, together with the `MSWEA_` environment variable names; the layer itself —
the settings, the gateway, the backends, the streaming, the diagnostics and the
page — was written for this project. Upstream is MIT-licensed and its copyright
notice is retained in
[src/models_access/THIRD_PARTY_LICENSES/mini-swe-agent-LICENSE](src/models_access/THIRD_PARTY_LICENSES/mini-swe-agent-LICENSE).
