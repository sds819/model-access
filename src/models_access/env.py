"""The keys of the models, from the file of the layer and from cc-switch.

The layer stands on its own: it does not import the coding agent, and it
reads in its own home only. The file of the layer is `~/.model-access/.env`;
the file of another system is none of its business, and the layer does not
open it.

The order is the one of the layer: the shell of the user comes first, then
the file of the layer, and last cc-switch — the program that switches the
relay of a client. What cc-switch has selected fills the gaps and overwrites
nothing.
"""

import os
from pathlib import Path

from models_access.paths import model_home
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
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        """A file that begins with a byte order mark is a file of the user:
        the mark is not a part of the name of the first variable."""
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
        if value and value[0] in "\"'":
            """A quoted value keeps everything up to the quote that ends it."""
            quote = value[0]
            end = value.find(quote, 1)
            value = value[1:end] if end > 0 else value[1:].strip()
        else:
            value = value.split(" #", 1)[0].strip()
        values[name] = value
    return values


def load_env() -> None:
    """Put the keys of the models into the environment."""
    for name, value in _entries(model_home() / ".env").items():
        if value:
            os.environ.setdefault(name, value)
    apply_switcher()
