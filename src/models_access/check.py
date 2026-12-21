"""The try-out of the model: does it answer, does it call the tools.

The try-out never writes anything: it says whether the settings work, and the
writing is a step of its own. A configuration that does not work yet is worth
writing down, to be fixed later.
"""

import time
from typing import Any

import yaml

from models_access.i18n import text
from models_access.litellm_config import locate
from models_access.prices import CHAT, EMBEDDING, RERANK, mode_of
from models_access.provider import env_var
from models_access.settings import hint, key_of, key_source, key_text, provider_of, safe_error
from models_access.yaml_file import yaml_error as _yaml_error

GREETING = "你好"
"""The word the layer says to the model: a real talk, not a ping in the dark."""

BUDGET = 512
"""The tokens of a try-out: enough for a model that thinks to answer at all."""

DOCUMENTS = ("你好", "再见")
"""The documents of the try-out of a reranking model: two of them, and the best one first."""

MODE_WORDS = {"embedding": "mode_embedding", "rerank": "mode_rerank"}
"""What a model does, in the words of the layer."""


def mode_text(mode: str, language: str = "en") -> str:
    """What a model does, said in the language of the reader."""
    return text(MODE_WORDS.get(mode, "mode_other"), language).format(mode=mode)


def check_litellm_config(path: str, name: str = "") -> dict[str, Any]:
    """The file of the aliases: does it exist, does it parse, what is in it."""
    if not path:
        return {"ok": True, "path": "", "aliases": [], "error": ""}
    file = locate(path)
    if not file.is_file():
        return {"ok": False, "path": str(file), "aliases": [], "error": "the file does not exist"}
    try:
        data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    except UnicodeDecodeError:
        return {"ok": False, "path": str(file), "aliases": [], "error": "the file is not UTF-8"}
    except yaml.YAMLError as error:
        return {
            "ok": False,
            "path": str(file),
            "aliases": [],
            "error": f"the file is not valid YAML: {_yaml_error(error)}",
        }
    if not isinstance(data, dict) or not isinstance(data.get("model_list"), list):
        return {"ok": False, "path": str(file), "aliases": [], "error": "the file has no model_list"}
    aliases = [
        entry.get("model_name") for entry in data["model_list"] if isinstance(entry, dict) and entry.get("model_name")
    ]
    if name and name not in aliases:
        return {
            "ok": False,
            "path": str(file),
            "aliases": aliases,
            "error": f"'{name}' is not one of the aliases of this file",
        }
    return {"ok": True, "path": str(file), "aliases": aliases, "error": ""}


def check_tools(backend, secret: str = "") -> dict[str, Any]:
    """The model has to call the tools, or the agent cannot work at all."""
    tools = [
        {
            "type": "function",
            "function": {
                "name": "ping",
                "description": "Answer with a ping.",
                "parameters": {"type": "object", "properties": {}},
            },
        }
    ]
    try:
        message = backend.query([{"role": "user", "content": "Call the ping tool."}], tools=tools, max_tokens=BUDGET)
    except Exception as error:
        """The error of a vendor may hold the key: it is not shown."""
        return {"ok": False, "error": safe_error(error, secret)}
    calls = message.get("tool_calls") or []
    return {
        "ok": bool(calls),
        "error": "" if calls else "the model did not call the tool",
        "calls": len(calls),
    }


def greet(backend) -> dict[str, Any]:
    """Say hello to the model and take its answer: a real talk, not a ping."""
    return backend.query([{"role": "user", "content": GREETING}], max_tokens=BUDGET)


def _talk(report: dict[str, Any], backend, key: str) -> None:
    """The try-out of a model that talks: it says hello, and it is asked for a tool."""
    message = greet(backend)
    extra = message.get("extra") or {}
    content = str(message.get("content", "")).strip()
    """A model that says nothing did not answer: the state of it is a red one."""
    report.update(
        {
            "ok": bool(content),
            "content": content[:200],
            "cost": float(extra.get("cost") or 0.0),
            "tools": check_tools(backend, key),
        }
    )


def _embed(report: dict[str, Any], backend) -> None:
    """The try-out of a model that embeds: it weighs the texts, and says nothing."""
    answer = backend.embed([GREETING])
    report.update(
        {
            "ok": bool(answer.vectors),
            "vectors": len(answer.vectors),
            "dimensions": len(answer.vectors[0]) if answer.vectors else 0,
            "cost": answer.cost,
            "tokens": answer.tokens,
        }
    )


def _rerank(report: dict[str, Any], backend) -> None:
    """The try-out of a model that reranks: it ranks the documents, and says nothing."""
    answer = backend.rerank(GREETING, list(DOCUMENTS))
    report.update(
        {
            "ok": bool(answer.results),
            "documents": len(answer.results),
            "best": answer.results[0].document if answer.results else "",
            "cost": answer.cost,
            "tokens": answer.tokens,
        }
    )


def test_connection(effective: dict, backend=None) -> dict[str, Any]:
    """See whether the settings work: the file, the call and the tools."""
    from models_access.backends import LiteLLMBackend

    name = effective["model_name"]
    kwargs = effective["model_kwargs"]
    base = str(kwargs.get("api_base") or "")
    provider = effective.get("provider") or provider_of(name, base)
    key = key_of(effective)
    """The key of the environment counts too: the call below uses it."""
    mode = mode_of(name, effective.get("mode") or "")
    report: dict[str, Any] = {
        "ok": False,
        "mode": mode,
        "query": GREETING,
        "resolved": {
            "model_name": name,
            "provider": provider,
            "alias": effective.get("alias", ""),
            "api_base": base,
            "api_key_set": bool(key),
            "api_key_hint": hint(key),
            "key_source": key_source(str(kwargs.get("api_key") or ""), provider),
            "key_env": env_var(provider),
        },
        "file": check_litellm_config(effective.get("litellm_config", ""), effective.get("requested", "")),
    }
    """A wrong key should fail right away, not after ten tries."""
    if mode != CHAT:
        """A model that does not answer is not greeted: it is asked what it does."""
        report["does_not_answer"] = mode
    started = time.time()
    try:
        backend = backend or LiteLLMBackend(
            name,
            model_kwargs=kwargs,
            reasoning_effort=effective.get("reasoning_effort", ""),
            set_cache_control=effective.get("set_cache_control", "") or None,
            max_retries=1,
        )
        if mode == EMBEDDING:
            _embed(report, backend)
        elif mode == RERANK:
            _rerank(report, backend)
        else:
            _talk(report, backend, key)
    except Exception as error:
        """The error of a vendor may hold the key: it is not shown."""
        report["error"] = safe_error(error, key)
        return report
    report["latency_ms"] = int((time.time() - started) * 1000)
    return report


def _answer_of(report: dict, language: str = "en") -> str:
    """What a model that does not talk says: the vectors it gave, or the ranks."""
    if report.get("mode") == RERANK:
        return text("answer_rerank", language).format(
            count=report.get("documents", 0), best=str(report.get("best") or "")
        )
    return text("answer_vectors", language).format(
        count=report.get("vectors", 0), size=report.get("dimensions", 0)
    )


def report_text(report: dict, language: str = "en") -> str:
    """The report of a try-out, as the terminal and the interface show it."""
    resolved = report.get("resolved") or {}
    lines = [
        f"{text('model', language)}: {resolved.get('model_name', '')}",
        f"{text('provider', language)}: {resolved.get('provider', '') or text('none', language)}",
        f"{text('api_base', language)}: {resolved.get('api_base', '') or text('none', language)}",
        f"{text('api_key', language)}: {key_text(resolved, language)}",
        f"{text('query', language)}: {report.get('query') or GREETING}",
    ]
    if report.get("does_not_answer"):
        """The model is not greeted: it is asked what it does."""
        lines.append(f"{text('does_not_answer', language)}: {mode_text(report['does_not_answer'], language)}")
    if report.get("error"):
        lines.append(f"{text('error', language)}: {report['error']}")
        return "\n".join(lines)
    if report.get("does_not_answer"):
        """A model that does not talk has no answer: it has vectors or ranks."""
        lines.append(f"{text('answer', language)}: {_answer_of(report, language)}")
        lines.append(f"{text('latency', language)}: {report.get('latency_ms', 0)} ms")
        lines.append(f"{text('cost', language)}: {report.get('cost', 0.0):.6f}")
        return "\n".join(lines)
    answer = str(report.get("content") or "").strip()
    lines.append(f"{text('answer', language)}: {answer or text('no_answer', language)}")
    lines.append(f"{text('latency', language)}: {report.get('latency_ms', 0)} ms")
    lines.append(f"{text('cost', language)}: {report.get('cost', 0.0):.6f}")
    tools = report.get("tools") or {}
    lines.append(
        f"{text('tools', language)}: {text('tools_ok', language)}"
        if tools.get("ok")
        else f"{text('tools', language)}: {tools.get('error', '') or text('tools_not_checked', language)}"
    )
    aliases = report.get("file") or {}
    if not aliases.get("ok", True):
        lines.append(f"{text('aliases_file', language)}: {aliases.get('error', '')}")
    return "\n".join(lines)
