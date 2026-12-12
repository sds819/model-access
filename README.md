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

## Where the keys come from

The layer runs in a process of its own, so it looks for the keys itself: the
shell of the user first, then `~/.model-access/.env` and `~/.coderagent/.env`,
and last cc-switch. A layer that stands on its own finds the keys without the
coding agent.

## The settings

The settings of a model live in `~/.model-access/settings.yaml`. The layer
owns that file and its page (`model-access web`) writes it.

## The layout of this repository

```
src/models_access/   # the layer: the package that is published
tests/models_access/ # the tests of the layer, against the published wheel
```

The package is built from its own directory:

```bash
uv build src/models_access
```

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
workflow `Release the model layer to PyPI` (`.github/workflows/release-models.yaml`).
It publishes through OIDC: PyPI trusts this repository, no token is stored
here.

## The license

MIT. See `LICENSE.md`.
