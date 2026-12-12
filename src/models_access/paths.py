"""Where the model layer keeps its files, and where the coding agent keeps its own.

The layer stands on its own: it does not import the coding agent, so any
other system may take it. Its files live in a home of their own,
`~/.model-access`, and `MSWEA_MODEL_HOME` names that home.

The home of the coding agent (`~/.coderagent`, or `MSWEA_CODER_HOME`) is a
different thing: it holds the sessions, the skills and the configuration of
the agent. The layer keeps its files in its own home, always: one switch does
not move everything of the user to one place, and the layer does not write in
the home of another system. It reads there, though: the keys of the user are
there, and the layer looks for them.
"""

import os
from pathlib import Path


def config_home() -> Path:
    """Root of the coder agent's user-level data. Overridable via `MSWEA_CODER_HOME`."""
    home = os.getenv("MSWEA_CODER_HOME")
    return Path(home) if home else Path.home() / ".coderagent"


def model_home() -> Path:
    """Root of the data of the model layer. Overridable via `MSWEA_MODEL_HOME`.

    The home of the layer is the home of the layer: the home of the coding
    agent is never the home of the layer, not even when it is named. The layer
    writes nothing in the home of another system.
    """
    home = os.getenv("MSWEA_MODEL_HOME")
    return Path(home) if home else Path.home() / ".model-access"
