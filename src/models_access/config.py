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

import os
import threading
from pathlib import Path
from typing import Any

import yaml

from models_access.cache_control import MODES as CACHE_MODES
from models_access.call import check_reserved
from models_access.diagnose import Settings
from models_access.paths import model_home
from models_access.prices import MODES
from models_access.reasoning import EFFORTS
from models_access.settings import api_base_of, join_name
from models_access.verbosity import VERBOSITIES
from models_access.yaml_file import yaml_error as _yaml_error

FILE_NAME = "settings.yaml"
"""The name of the file of the settings, in the home of the layer."""

LOCK = threading.Lock()
"""The writing of the file: the page and the command may write at the same time."""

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
    "mode",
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
    "mode",
)
"""The settings of one model of the registry: the fields of a model, but the verbosity.

The verbosity is how much a model says. It goes into the system prompt of the
session, so it belongs to the session and not to a model.

The mode is what the model does: it chats, it embeds, it reranks. The layer
knows the mode of the models of litellm; the mode of the others is said here.
"""

DEFAULTS = {"max_retries": 3}
"""The settings that have a default. A setting that is the default is not written.

The default may change, and a user who never touched the setting must get the
new one.
"""


def settings_path() -> Path:
    """The file of the settings of the layer."""
    return model_home() / FILE_NAME


def _entry(given: Any, strict: bool = True) -> dict[str, Any]:
    """One model of the registry: the fields of a model, in the shape the layer wants.

    A field that is not one of them is not read. An empty string is a value: it
    says that the model has no address or no key of its own. A reserved
    parameter is not a parameter: it is dropped, and the rest of the entry is
    kept.

    A strict entry raises on a value the layer cannot use: the caller that
    writes a model is told that its value is wrong. A lenient entry drops that
    one field and keeps the rest: the file of the user is read as far as it
    can be, and the model that is in it is not lost because of one typo.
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
                    if strict:
                        raise
                    continue
                entry[field] = {key: value for key, value in item.items() if key not in ("api_key", "api_base")}
                for key in ("api_key", "api_base"):
                    """The key and the address of a model have fields of their own:
                    a key that hides in the parameters is not lost."""
                    value = item.get(key)
                    if isinstance(value, str) and value.strip() and not entry.get(key):
                        entry[key] = api_base_of(value.strip()) if key == "api_base" else value.strip()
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
                    if strict:
                        raise ValueError(
                            f"unknown reasoning_effort '{item.strip()}'. Use one of: {', '.join(EFFORTS)}."
                        )
                    continue
                    """One field is wrong: the model itself is not lost."""
                entry[field] = item.strip()
            continue
        if field == "mode":
            if isinstance(item, str) and item.strip():
                if item.strip() not in MODES:
                    if strict:
                        raise ValueError(f"unknown mode '{item.strip()}'. Use one of: {', '.join(MODES)}.")
                    continue
                    """One field is wrong: the model itself is not lost."""
                entry[field] = item.strip()
            continue
        if field == "set_cache_control":
            mode = _mode(item)
            if mode is None:
                if strict and item not in (None, False, ""):
                    raise ValueError(f"unknown set_cache_control '{item}'. Use one of: {', '.join(CACHE_MODES)}.")
                continue
            entry[field] = mode
            continue
        if not isinstance(item, str):
            continue
        entry[field] = api_base_of(item) if field == "api_base" else item.strip()
    return entry


def _mode(value: Any) -> str | None:
    """The mode of the cache control of a value: a mode, or nothing.

    A boolean is the old way of saying it: `true` is the mode of the layer,
    `false` says that there is no mark at all.
    """
    if value is True:
        return "default_end"
    if value is False:
        return "none"
    if value is None:
        return None
    text = str(value).strip()
    return text if text in CACHE_MODES else None


def _registry(value: Any) -> dict[str, dict[str, Any]]:
    """The registry of the models: every model by name, with the fields it knows.

    An entry that is not valid keeps the fields that are valid: the model of
    the user is not lost because one of its fields is wrong.
    """
    if not isinstance(value, dict):
        return {}
    registry = {}
    for name, item in value.items():
        key = str(name).strip()
        entry = _entry(item, strict=False)
        if key and entry:
            registry[key] = entry
    return registry


def _document() -> tuple[dict[str, Any], str]:
    """The file as it is on the disk, and what is wrong with it.

    The whole document, nothing filtered: the fields the layer does not know
    stay as they are, so that a file that is written by hand keeps what the
    hand put in it.
    """
    path = settings_path()
    if not path.exists():
        return {}, ""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return {}, "the file of the settings is not UTF-8: it is not read"
    except yaml.YAMLError as error:
        return {}, f"the file of the settings is not valid YAML: {_yaml_error(error)}"
    except OSError as error:
        return {}, f"the file of the settings cannot be read: {error}"
    if not isinstance(data, dict):
        return {}, ""
    return data, ""


def read() -> dict[str, Any]:
    """The settings that are written down. A file that is not there is empty.

    Only the settings of the layer are read, and only the ones that make
    sense: a number that is not a number is not a setting. A file that cannot
    be parsed is no file: the layer says what is wrong with it in `problem`.
    """
    data, _ = _document()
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
    if "reasoning_effort" in values:
        effort = values["reasoning_effort"]
        if not isinstance(effort, str) or effort.strip() not in EFFORTS:
            """One field is wrong: the file is read as far as it can be."""
            values.pop("reasoning_effort")
    if "set_cache_control" in values:
        mode = _mode(values["set_cache_control"])
        if mode is None:
            values.pop("set_cache_control")
        else:
            values["set_cache_control"] = mode
    if "mode" in values:
        said = str(values["mode"] or "").strip()
        if said not in MODES:
            """One field is wrong: the file is read as far as it can be."""
            values.pop("mode")
        else:
            values["mode"] = said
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

    Nothing of the file is repeated: the line that is broken may hold a key.
    """
    data, error = _document()
    if error:
        return error
    notes: list[str] = []
    effort = data.get("reasoning_effort")
    if isinstance(effort, str) and effort.strip() and effort.strip() not in EFFORTS:
        notes.append(f"the reasoning effort '{effort.strip()}' is not one of: {', '.join(EFFORTS)}")
    cache = data.get("set_cache_control")
    if isinstance(cache, str) and cache.strip() and cache.strip() not in CACHE_MODES:
        notes.append(f"the cache control '{cache.strip()}' is not one of: {', '.join(CACHE_MODES)}")
    said = data.get("mode")
    if isinstance(said, str) and said.strip() and said.strip() not in MODES:
        notes.append(f"the mode '{said.strip()}' is not one of: {', '.join(MODES)}")
    registry = data.get("models")
    if isinstance(registry, dict):
        for name, entry in registry.items():
            if not isinstance(entry, dict):
                continue
            effort = entry.get("reasoning_effort")
            if isinstance(effort, str) and effort.strip() and effort.strip() not in EFFORTS:
                notes.append(f"the reasoning effort of the model '{name}' is not one of: {', '.join(EFFORTS)}")
            mode = entry.get("mode")
            if isinstance(mode, str) and mode.strip() and mode.strip() not in MODES:
                notes.append(f"the mode of the model '{name}' is not one of: {', '.join(MODES)}")
    return "; ".join(notes)


def models() -> dict[str, dict[str, Any]]:
    """The registry of the models, as it is written down."""
    return dict(read().get("models") or {})


def _merged_registry(raw: Any, normalized: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The registry of the file: the fields of the user, and the fields the layer knows.

    A field the layer does not know stays as it is: the model of the user is
    not lost because the layer does not use that field.
    """
    if not isinstance(raw, dict):
        return {name: dict(entry) for name, entry in normalized.items()}
    merged: dict[str, dict[str, Any]] = {}
    for name, entry in raw.items():
        key = str(name).strip()
        if not key:
            continue
        fields = dict(entry) if isinstance(entry, dict) else {}
        fields.update(normalized.get(key) or {})
        merged[key] = fields
    for key, entry in normalized.items():
        merged.setdefault(key, dict(entry))
    return merged


def _write_models(data: dict[str, Any], given: Any) -> None:
    """The models of the registry: the ones of the payload are merged into the ones that are set.

    A model that is not given keeps what it has. An empty model is taken away.
    The parameters of the call are merged, not replaced: the entry keeps the
    ones it had.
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
        old = registry.get(key) if isinstance(registry.get(key), dict) else {}
        given_entry = value if isinstance(value, dict) else {}
        entry = {**old, **_entry(given_entry)}
        if "mode" in given_entry and not str(given_entry.get("mode") or "").strip():
            """The mode is given, and it is empty: the layer decides again what the model does.

            The mode of the settings of the session is taken away the same way.
            """
            entry.pop("mode", None)
        if old.get("api_key") and "api_key" not in given_entry:
            """The field of its own wins over the old place of `model_kwargs`."""
            entry["api_key"] = old["api_key"]
        if not entry.get("api_key"):
            """An empty key is no key: the model has no key of its own."""
            entry.pop("api_key", None)
        kwargs = {**(old.get("model_kwargs") or {}), **(entry.get("model_kwargs") or {})}
        if kwargs:
            entry["model_kwargs"] = kwargs
        else:
            entry.pop("model_kwargs", None)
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

    The file is written under a lock and put in place whole: the page and the
    command may write at the same time, and a reader never sees half a file.
    A file that cannot be read is not written over: the user keeps what they
    have.
    """
    with LOCK:
        return _write_settings(payload)


def _write_settings(payload: dict) -> Path:
    """The settings of the layer, written down, under the lock of the file."""
    data, error = _document()
    if error:
        """A file that cannot be read is not written over."""
        raise ValueError(error)
    known = read()
    for field, value in known.items():
        if field == "models":
            continue
        data[field] = value
    """The fields the layer manages are the ones it has normalized."""
    registry = _merged_registry(data.get("models"), known.get("models") or {})
    if registry:
        data["models"] = registry
    else:
        data.pop("models", None)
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
        if cache is True:
            """The mode of the cache: the layer knows one, and it is written as it is."""
            data["set_cache_control"] = "default_end"
        elif isinstance(cache, str) and cache.strip():
            if cache.strip() not in CACHE_MODES:
                raise ValueError(f"unknown set_cache_control '{cache}'. Use one of: {', '.join(CACHE_MODES)}.")
            data["set_cache_control"] = cache.strip()
        else:
            data.pop("set_cache_control", None)
    said = payload.get("mode")
    if isinstance(said, str):
        if said.strip():
            if said.strip() not in MODES:
                raise ValueError(f"unknown mode '{said.strip()}'. Use one of: {', '.join(MODES)}.")
            data["mode"] = said.strip()
        else:
            data.pop("mode", None)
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
    _write(path, yaml.safe_dump(data, sort_keys=False, allow_unicode=True))
    return path


def _write(path: Path, text: str) -> None:
    """The file is written aside and put in place: a crash does not truncate it.

    The file holds the keys of the models: only the user may read it.
    """
    aside = path.with_suffix(path.suffix + ".tmp")
    aside.write_text(text, encoding="utf-8")
    aside.chmod(0o600)
    os.replace(aside, path)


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
        mode=str(data.get("mode") or ""),
        models=dict(data.get("models") or {}),
    )
