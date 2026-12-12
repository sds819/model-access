"""Where the model layer keeps its files.

The layer stands on its own: it does not import the coding agent, so any
other system may take it. Its files live in a home of their own,
`~/.model-access`, and `MSWEA_MODEL_HOME` names that home.

The layer reads in its own home, and nowhere else. The home of the coding
agent (`~/.coderagent`, or `MSWEA_CODER_HOME`) is another system's: the
layer reads nothing there, not even the keys of the user. The coding agent
borrows the path for its own files, and that is all it is here.
"""

import os
from pathlib import Path


def config_home() -> Path:
    """Root of the coder agent's user-level data. Overridable via `MSWEA_CODER_HOME`.

    The path is named for the coding agent, which borrows it for its own
    files. The layer reads nothing there: the file of another system is
    none of its business.
    """
    home = os.getenv("MSWEA_CODER_HOME")
    return Path(home).expanduser() if home else Path.home() / ".coderagent"


def model_home() -> Path:
    """Root of the data of the model layer. Overridable via `MSWEA_MODEL_HOME`.

    The home of the layer is the home of the layer: the home of the coding
    agent is never the home of the layer, not even when it is named. The layer
    writes nothing in the home of another system, and reads nothing there.

    The name of the home is a path of the user: `~` is the home of the user,
    and a path that is not there is not the home of the layer either.
    """
    home = os.getenv("MSWEA_MODEL_HOME")
    return Path(home).expanduser() if home else Path.home() / ".model-access"
