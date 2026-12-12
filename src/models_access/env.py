"""The keys of the models, from the files of the user and from cc-switch.

The layer stands on its own: it does not import the coding agent. It does know
where the coding agent keeps its files, though, and a user who put a key
there expects the layer to find it.

The order is the one of the coding agent: the shell of the user comes first,
then the files of the user, and last cc-switch — the program that switches the
relay of a client. What cc-switch has selected fills the gaps and overwrites
nothing.
"""

import os
from pathlib import Path

from models_access.paths import config_home, model_home
from models_access.switcher import apply as apply_switcher


def _entries(path: Path) -> dict[str, str]:
    """The name and the value of every line of a file of the environment.

    A line is `NAME=value`, with the `export` of a shell in front of it if
    there is one. A comment at the end of a value is a comment: a value that
    is quoted keeps everything, for a key may hold a `#`.
    """
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.strip()
        if name.startswith("export "):
            name = name[len("export ") :].strip()
        if not name.replace("_", "").isalnum():
            """A name that is not a name of a variable is not a variable."""
            continue
        value = value.strip()
        if value and value[0] not in "\"'":
            value = value.split(" #", 1)[0].strip()
        values[name] = value.strip('"').strip("'")
    return values


def load_env() -> None:
    """Put the keys of the models into the environment."""
    for path in (model_home() / ".env", config_home() / ".env"):
        for name, value in _entries(path).items():
            if value:
                os.environ.setdefault(name, value)
    apply_switcher()
