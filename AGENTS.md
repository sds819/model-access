# The model layer

- The model layer (`model-access`, imported as `models_access`) is the part of the
  coding agent that knows which vendor a model belongs to, where its key comes from,
  and how it is called.
- It stands on its own: it does not import `coderagent`, and any other system may
  take it. A test keeps that true (`tests/models_access/test_standalone.py`).
- The coding agent is one of its consumers, not its owner. The dependency goes one
  way only: `coderagent` → `models_access`.
- It has a version of its own (`src/models_access/version.py`) and its own release
  (`.github/workflows/release-models.yaml`): the page of the workflow runs it by
  hand, and a request of the release (`.github/release.request`) runs it on the
  branch. The run is on the branch and not on the tag, because the environment
  of PyPI lets only a branch deploy into it.
- Its wheel is checked in CI (`.github/workflows/package-models.yaml`): the wheel
  is built, installed in a clean environment, and the tests run against it.
- It brings a command of its own (`model-access check`, `model-access web`): the
  diagnosis of the layer, for the systems that took it alone.
- The settings of a model live in the file of the layer (`~/.model-access/settings.yaml`).
  The layer owns that file and its page (`model-access web`) writes it.
- The keys of the models are in the environment, and the layer looks for them itself
  (`models_access.env`): the shell of the user first, then `~/.model-access/.env`,
  and last cc-switch. The layer reads in its own home only: the file of another
  system is none of its business.
- The project embraces polymorphism: Every individual class should be simple, but we
  offer alternatives.
- Every use case should start with the command of the layer, that picks one model and
  says whether it can be reached.

## Environment

- The versions of the dependencies are pinned in `uv.lock`. Install them with
  `uv sync --locked` and run everything in that environment: `uv run --locked pytest ...`,
  the same for `ruff` and `uv build`.
- A change of `pyproject.toml` needs a new lock file: run `uv lock` and commit it.
  `--locked` fails when the two disagree, so a stale lock is a broken build, not a surprise.

## Style guide

1. Target python 3.10 or higher
2. Use python with type annotations. Use `list` instead of `List`.
3. Use `pathlib` instead of `os.path`. Use `Path.read_text()` over `with ...open()` constructs.
4. Use `typer` to add interfaces
5. Keep code comments to a minimum and only highlight particularly logically challenging things
6. Do not append to the README unless specifically requested
7. Use `jinja` for formatting templates
8. Use `dataclass` for keeping track config
9. Do not catch exceptions unless explicitly told to.
10. Write concise, short, minimal code.
11. In most cases, avoid initializing variables just to pass them to a function. Instead just pass the expression to the function directly.
12. Not every exception has to be caught. Exceptions are a good way to show problems to a user.
13. This repository rewards minimal code. Try to be as concise as possible.

Here's an example for rule 11:

```python
# bad
a = func()
Class(a)

# good
Class(func())
```

## Test style

1. Use `pytest`, not `unittest`.
2. <IMPORTANT>Do not mock/patch anything that you're not explicitly asked to do</IMPORTANT>
3. Avoid writing trivial tests. Every test should test for at least one, preferably multiple points of failure
4. Avoid splitting up code in multiple lines like this: `a=func()\n assert a=b`. Instead, just do `assert func() == b`
5. The first argument to `pytest.mark.parametrize` should be a tuple (not a string! not a list!), the second argument must be a list (not a tuple!).

Here's an example for rule 4:

```python
# bad
result = func()
assert result == b

# good
assert func() == b
```

## Commit messages

Use the following format for commit messages:

- `ci: description` for all testing related changes, and changes to github workflows etc.
- `dev: description` for development related changes, including updates to the cursor or claude rules
- `fix(component): description` for bug fixes
- `feat(component): description` for new features
- `enh(component): description` for enhancements
- `docs: description` for documentation
- `ref(component): description` for refactoring
- `chore: description` for maintenance tasks (pre-commit hooks, imports, etc.)

Generally, the description should focus on the intent of the changes, not the implementation details.

## Reviewing

While preparing the commit message, flag critical issues that should be addressed before committing. Do not flag style issues or minor changes.

Flag the following:

- Anything that might raise an unhandled exception in an unintentional manner
- Anything that looks logically wrong or inconsistent
- Breaking changes to protocols/interfaces without corresponding updates to implementations

Flag the following style issue as minor:

- Imports not at top of file

## Components

Use these component names in parentheses for `fix`, `feat`, `enh`, and `ref` commits:

- `models` - The layer itself: the routing, the backends, the settings, the registry
- `check` - The diagnosis of the layer and the try-out of a model
- `web` - The page that writes the settings of the layer
- `cli` - The command of the layer
