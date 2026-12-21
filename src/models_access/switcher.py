"""The provider that cc-switch has selected.

cc-switch switches the relay of a client: it writes what it has selected
into the files of Claude Code (`~/.claude/settings.json`) and of Codex
(`~/.codex/config.toml`). The coding agent reads the same files, so the
relay is configured in one place.

The values of cc-switch are the last resort: the shell of the user and the
file of the layer (`~/.model-access/.env`) all win over them.
"""

import json
import os
from pathlib import Path

from models_access.provider import join

CLAUDE_SETTINGS = Path("~/.claude/settings.json")
CODEX_CONFIG = Path("~/.codex/config.toml")
CODEX_AUTH = Path("~/.codex/auth.json")
"""The files cc-switch writes."""

MODEL_VAR = "MSWEA_MODEL_NAME"
"""The environment variable that holds the name of the model."""

CC_SWITCH_HOME = Path("~/.cc-switch")
"""The home of cc-switch: the place where it keeps what it has selected."""


def _json(path: Path) -> dict:
    """A JSON file of another program: a file that is not there is no entry."""
    try:
        data = json.loads(path.expanduser().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _toml(path: Path) -> dict:
    """A TOML file of another program: a file that is not there is no entry."""
    try:
        import tomllib
    except ModuleNotFoundError:  # python 3.10
        try:
            import tomli as tomllib
        except ModuleNotFoundError:
            return {}
            """A python without a TOML parser reads nothing."""
    try:
        data = tomllib.loads(path.expanduser().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _claude_env() -> dict:
    """The environment that cc-switch wrote for Claude Code."""
    env = _json(CLAUDE_SETTINGS).get("env") or {}
    return env if isinstance(env, dict) else {}


def _codex_provider(config: dict) -> dict:
    """The provider of Codex that cc-switch has selected."""
    providers = config.get("model_providers") or {}
    if not isinstance(providers, dict):
        return {}
    provider = providers.get(str(config.get("model_provider") or "")) or {}
    return provider if isinstance(provider, dict) else {}


def claude() -> dict[str, str]:
    """What cc-switch wrote for Claude Code: the endpoint and the key."""
    env = _claude_env()
    return {
        "ANTHROPIC_BASE_URL": str(env.get("ANTHROPIC_BASE_URL") or ""),
        "ANTHROPIC_API_KEY": str(env.get("ANTHROPIC_AUTH_TOKEN") or env.get("ANTHROPIC_API_KEY") or ""),
    }


def codex() -> dict[str, str]:
    """What cc-switch wrote for Codex: the endpoint and the key.

    Codex keeps the key of the relay in a file of its own (`~/.codex/auth.json`);
    cc-switch may also write it into the configuration.
    """
    provider = _codex_provider(_toml(CODEX_CONFIG))
    return {
        "OPENAI_API_BASE": str(provider.get("base_url") or ""),
        "OPENAI_API_KEY": str(
            provider.get("experimental_bearer_token") or _json(CODEX_AUTH).get("OPENAI_API_KEY") or ""
        ),
    }


def model_name() -> str:
    """The model of the entry that cc-switch has selected.

    The entry of Claude Code comes first: its relay speaks the Anthropic
    protocol, the one the agent speaks. The entry of Codex is the one of the
    relays that speak the OpenAI protocol.
    """
    env = _claude_env()
    if env.get("ANTHROPIC_BASE_URL") and env.get("ANTHROPIC_MODEL"):
        return join("anthropic", str(env["ANTHROPIC_MODEL"]))
    config = _toml(CODEX_CONFIG)
    if _codex_provider(config).get("base_url") and config.get("model"):
        return join("openai", str(config["model"]))
    return ""


def entries() -> dict[str, str]:
    """The values of cc-switch, in the names the coding agent knows."""
    return {name: value for name, value in {**claude(), **codex()}.items() if value}


def installed() -> bool:
    """Whether cc-switch is on this machine."""
    return CC_SWITCH_HOME.expanduser().is_dir()


def claude_model() -> str:
    """The model that cc-switch has selected for Claude Code."""
    model = str(_claude_env().get("ANTHROPIC_MODEL") or "")
    return join("anthropic", model) if model else ""


def codex_model() -> str:
    """The model that cc-switch has selected for Codex.

    Codex speaks the OpenAI protocol: the relay of it is an OpenAI one.
    """
    model = str(_toml(CODEX_CONFIG).get("model") or "")
    return join("openai", model) if model else ""


def selected() -> list[dict[str, str]]:
    """The entries that cc-switch has selected: the one of Claude Code, and the one of Codex.

    An entry says the client it comes from, the model, the address and the key.
    The key is a secret: it is never shown, only where it comes from.

    cc-switch is not on this machine: it has selected nothing.
    """
    if not installed():
        return []
    entries = []
    for client, model, values in (
        ("anthropic", claude_model(), claude()),
        ("codex", codex_model(), codex()),
    ):
        base = values.get("ANTHROPIC_BASE_URL" if client == "anthropic" else "OPENAI_API_BASE") or ""
        key = values.get("ANTHROPIC_API_KEY" if client == "anthropic" else "OPENAI_API_KEY") or ""
        if not base and not model:
            """This client has no relay: cc-switch has selected nothing for it."""
            continue
        entries.append({"client": client, "model_name": model, "api_base": base, "api_key": key})
    return entries


def apply() -> None:
    """Put the values of cc-switch into the environment.

    The ones that are already there win: the shell of the user comes
    first, then the file of the user, and only then cc-switch.
    """
    for name, value in entries().items():
        os.environ.setdefault(name, value)
    selected = model_name()
    if selected:
        os.environ.setdefault(MODEL_VAR, selected)
        """The model of the entry that is selected, unless the user has named one."""
