"""The settings of the layer: the file that keeps them.

The layer keeps the settings of a model in a file of its own: the name, the
address, the key, the file of the aliases and the parameters of the call. The
file belongs to the layer, so every system that takes the package finds the
same settings. The coding agent reads it as one more layer of its own
configuration; it does not have to know the format, because the format is
here.

Only the settings of the access layer live here. What a system does with a
model — the routing of the purposes, what a model takes — belongs to that
system and stays in its own files.
"""

from pathlib import Path
from typing import Any

import yaml

from models_access.call import check_reserved
from models_access.diagnose import Settings
from models_access.paths import model_home
from models_access.reasoning import EFFORTS
from models_access.settings import api_base_of, join_name
from models_access.verbosity import VERBOSITIES

FILE_NAME = "settings.yaml"
"""The name of the file of the settings, in the home of the layer."""

FIELDS = (
    "model_name",
    "api_base",
    "api_key",
    "litellm_config",
    "max_retries",
    "reasoning_effort",
    "verbosity",
    "set_cache_control",
    "model_kwargs",
    "models",
)
"""The settings of the layer. A field that is not one of them is not read."""

ENTRY_FIELDS = (
    "model_name",
    "api_base",
    "api_key",
    "litellm_config",
    "model_kwargs",
    "reasoning_effort",
    "max_retries",
    "set_cache_control",
)
"""The settings of one model of the registry: the fields of a model, but the verbosity.

The verbosity is how much a model says. It goes into the system prompt of the
session, so it belongs to the session and not to a model.
"""

DEFAULTS = {"max_retries": 3}
"""The settings that have a default. A setting that is the default is not written.

The default may change, and a user who never touched the setting must get the
new one.
"""


def settings_path() -> Path:
    """The file of the settings of the layer."""
    return model_home() / FILE_NAME


def _entry(given: Any) -> dict[str, Any]:
    """One model of the registry: the fields of a model, in the shape the layer wants.

    A field that is not one of them is not read. An empty string is a value: it
    says that the model has no address or no key of its own. A reserved
    parameter is not a parameter: it is dropped, and the rest of the entry is
    kept.
    """
    if not isinstance(given, dict):
        return {}
    entry: dict[str, Any] = {}
    for field in ENTRY_FIELDS:
        item = given.get(field)
        if field == "model_kwargs":
            if isinstance(item, dict):
                try:
                    check_reserved(item)
                except ValueError:
                    """The parameters of the call belong to the caller: they are not read."""
                    continue
                entry[field] = {key: value for key, value in item.items() if key not in ("api_key", "api_base")}
            continue
        if field == "max_retries":
            if item is None or not str(item).strip():
                continue
            try:
                entry[field] = int(item)
            except (TypeError, ValueError):
                pass
            continue
        if field == "reasoning_effort":
            if isinstance(item, str) and item.strip():
                if item.strip() not in EFFORTS:
                    raise ValueError(f"unknown reasoning_effort '{item.strip()}'. Use one of: {', '.join(EFFORTS)}.")
                entry[field] = item.strip()
            continue
        if not isinstance(item, str):
            continue
        entry[field] = api_base_of(item) if field == "api_base" else item.strip()
    return entry


def _registry(value: Any) -> dict[str, dict[str, Any]]:
    """The registry of the models: every model by name, with the fields it knows.

    An entry that is not valid is not read: the rest of the file is.
    """
    if not isinstance(value, dict):
        return {}
    registry = {}
    for name, item in value.items():
        key = str(name).strip()
        try:
            entry = _entry(item)
        except ValueError:
            """An entry that is broken does not stop the reading of the file."""
            continue
        if key and entry:
            registry[key] = entry
    return registry


def read() -> dict[str, Any]:
    """The settings that are written down. A file that is not there is empty.

    Only the settings of the layer are read, and only the ones that make
    sense: a number that is not a number is not a setting. A file that cannot
    be parsed is no file: the layer says what is wrong with it in `problem`.
    """
    path = settings_path()
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return {}
    except OSError:
        return {}
    if not isinstance(data, dict):
        return {}
    values = {key: value for key, value in data.items() if key in FIELDS}
    if "max_retries" in values:
        try:
            values["max_retries"] = int(values["max_retries"])
        except (TypeError, ValueError):
            values.pop("max_retries")
    if "api_base" in values and isinstance(values["api_base"], str):
        values["api_base"] = api_base_of(values["api_base"])
    if "model_kwargs" in values:
        if not isinstance(values["model_kwargs"], dict):
            values.pop("model_kwargs")
        else:
            try:
                check_reserved(values["model_kwargs"])
            except ValueError:
                """The parameters of the call belong to the caller: the file may not break it."""
                values.pop("model_kwargs")
    if values.get("set_cache_control") is True:
        """A file that was written before the mode was a mode of its own."""
        values["set_cache_control"] = "default_end"
    registry = _registry(values.get("models"))
    if registry:
        values["models"] = registry
    else:
        values.pop("models", None)
    return values


def problem() -> str:
    """What is wrong with the file of the settings, if anything is.

    The file is written by hand as well: the effort, the verbosity and the
    parameters of the call live there. A typo in it must be said, not raised.
    """
    path = settings_path()
    if not path.exists():
        return ""
    try:
        yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        return f"the file of the settings is not valid YAML: {error}"
    except OSError as error:
        return f"the file of the settings cannot be read: {error}"
    return ""


def models() -> dict[str, dict[str, Any]]:
    """The registry of the models, as it is written down."""
    return dict(read().get("models") or {})


def _write_models(data: dict[str, Any], given: Any) -> None:
    """The models of the registry: the ones of the payload are merged into the ones that are set.

    A model that is not given keeps what it has. An empty model is taken away.
    """
    if not isinstance(given, dict):
        return
    registry = data.get("models") if isinstance(data.get("models"), dict) else {}
    for name, value in given.items():
        key = str(name).strip()
        if not key:
            continue
        if value is None:
            registry.pop(key, None)
            continue
        entry = {**registry.get(key, {}), **_entry(value)}
        if entry:
            registry[key] = entry
        else:
            registry.pop(key, None)
    if registry:
        data["models"] = registry
    else:
        data.pop("models", None)


def write(payload: dict) -> Path:
    """The settings of the layer, written down.

    Only what the payload says is touched: a key that is not given keeps the
    one that is set, an empty key takes it away. A setting that is the default
    is not written at all.
    """
    data = read()
    aliases = payload.get("litellm_config")
    alias_path = (
        aliases.strip() if isinstance(aliases, str) and aliases.strip() else str(data.get("litellm_config") or "")
    )
    if isinstance(aliases, str):
        if aliases.strip():
            data["litellm_config"] = aliases.strip()
        else:
            data.pop("litellm_config", None)
    name = payload.get("model_name")
    if isinstance(name, str):
        provider = payload.get("provider")
        joined = join_name(provider if isinstance(provider, str) else "", name, alias_path)
        if joined:
            data["model_name"] = joined
        else:
            data.pop("model_name", None)
    base = payload.get("api_base")
    if isinstance(base, str):
        if base.strip():
            data["api_base"] = api_base_of(base)
        else:
            data.pop("api_base", None)
    key = payload.get("api_key")
    if isinstance(key, str):
        if key.strip():
            data["api_key"] = key.strip()
        else:
            data.pop("api_key", None)
    retries = payload.get("max_retries")
    if retries is not None and str(retries).strip():
        try:
            value = int(retries)
        except (TypeError, ValueError):
            value = None
        if value is not None:
            if value == DEFAULTS["max_retries"]:
                data.pop("max_retries", None)
            else:
                data["max_retries"] = value
    for field, allowed in (("reasoning_effort", EFFORTS), ("verbosity", VERBOSITIES)):
        value = payload.get(field)
        if isinstance(value, str):
            if value.strip():
                if value.strip() not in allowed:
                    raise ValueError(f"unknown {field} '{value}'. Use one of: {', '.join(allowed)}.")
                data[field] = value.strip()
            else:
                data.pop(field, None)
    cache = payload.get("set_cache_control")
    if cache is not None:
        if cache:
            """The mode of the cache: the layer knows one, and it is written as it is."""
            data["set_cache_control"] = "default_end" if cache is True else str(cache)
        else:
            data.pop("set_cache_control", None)
    kwargs = payload.get("model_kwargs")
    if isinstance(kwargs, dict):
        check_reserved(kwargs)
        """The parameters of the call belong to the caller: the file may not break it."""
        merged = dict(data.get("model_kwargs") or {})
        merged.update({key: value for key, value in kwargs.items() if key not in ("api_key", "api_base")})
        data["model_kwargs"] = merged
    _write_models(data, payload.get("models"))

    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return path


def write_model(name: str, payload: dict) -> Path:
    """One model of the registry, written down. The fields that are not given keep theirs."""
    return write({"models": {name: payload}})


def delete_model(name: str) -> Path:
    """One model of the registry, taken away."""
    return write({"models": {name: None}})


def settings() -> Settings:
    """The settings of the file, as the access layer takes them."""
    data = read()
    retries = data.get("max_retries")
    return Settings(
        model_name=str(data.get("model_name") or ""),
        model_kwargs=dict(data.get("model_kwargs") or {}),
        api_key=str(data.get("api_key") or ""),
        api_base=str(data.get("api_base") or ""),
        litellm_config=str(data.get("litellm_config") or ""),
        reasoning_effort=str(data.get("reasoning_effort") or ""),
        max_retries=int(retries) if retries is not None else DEFAULTS["max_retries"],
        set_cache_control=str(data.get("set_cache_control") or ""),
        models=dict(data.get("models") or {}),
    )
