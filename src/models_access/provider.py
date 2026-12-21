"""The provider of a model: which one it is, and which key it uses.

One rule, one place. The name of a model may carry the provider
(`openai/MiniMax-M2.7`, `openai:MiniMax-M2.7`) or not (`MiniMax-M2.7`).
When it does not, the address of the endpoint says the protocol, and the
family of the model says the provider. What is still unknown stays as it is:
the name of the user is never rewritten behind their back.
"""

import os
import re
from urllib.parse import urlsplit

from models_access.families import DEFAULT
from models_access.families import mapping as relations

PROVIDERS = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
    "groq": "GROQ_API_KEY",
    "mistral": "MISTRAL_API_KEY",
    "xai": "XAI_API_KEY",
    "together_ai": "TOGETHERAI_API_KEY",
    "fireworks_ai": "FIREWORKS_API_KEY",
    "azure": "AZURE_API_KEY",
    "cohere": "COHERE_API_KEY",
    "moonshot": "MOONSHOT_API_KEY",
    "nvidia_nim": "NVIDIA_NIM_API_KEY",
    "perplexity": "PERPLEXITYAI_API_KEY",
    "dashscope": "DASHSCOPE_API_KEY",
    "minimax": "MINIMAX_API_KEY",
}
"""The provider of a model and the environment variable of its key."""

BASE_VARS = {
    "anthropic": "ANTHROPIC_BASE_URL",
    "openai": "OPENAI_API_BASE",
}
"""The provider and the environment variable of its endpoint.

Only the two protocols that the switchers of a client speak: the Anthropic
one and the OpenAI one, which every relay speaks.
"""

FAMILIES = DEFAULT
"""The families of the models: the family of a name says its vendor.

The relations of the user are in the file of the layer: they win over these
ones, and these ones are the floor.
"""


def split(name: str) -> tuple[str, str]:
    """The provider and the model of a name.

    A slash always counts. A colon counts only when what is in front of it is
    a known provider: `ft:gpt-4o:acme` is one name.
    """
    head, sep, tail = name.partition("/")
    if sep:
        return head.lower(), tail
    head, sep, tail = name.partition(":")
    if sep and head.lower() in PROVIDERS:
        return head.lower(), tail
    return "", name


def join(provider: str, model: str) -> str:
    """The name of a model with the provider in front of it.

    The provider that is chosen wins over the one that is written in the name:
    the page has two fields, and the backend puts them together. A name that
    says nothing about its provider keeps its own.
    """
    name = model.strip()
    if not name or not provider.strip():
        return name
    return f"{provider.strip().lower()}/{split(name)[1]}"


def _family_of(model: str) -> str:
    """The vendor that the family of the name says."""
    for prefix, vendor in relations().items():
        if model.lower().startswith(prefix):
            return vendor
    return ""


def family_of(name: str) -> str:
    """The vendor that the family of the name says, whatever the prefix says.

    The prefix of a name says the protocol of a relay; the family says the
    vendor of the model itself.
    """
    return _family_of(split(name)[1])


def _vendor_of(api_base: str) -> str:
    """The vendor whose own endpoint the address is.

    The name of the vendor in the name of the host: `api.deepseek.com` is
    DeepSeek, `api.nengpa.com` is a relay that says nothing. The dots are gone
    before the search, so that `api.x.ai` is xAI.

    The name of a vendor may have an underscore in it (`together_ai`), and a
    host does not: the parts of the host are compared with the name as well,
    so that `api.together.xyz` is Together and not a relay.
    """
    host = urlsplit(api_base).netloc.lower()
    flat = host.replace(".", "")
    for provider in PROVIDERS:
        if provider in flat:
            return provider
    labels = [part for part in re.split(r"[.\-]", host) if part]
    for provider in PROVIDERS:
        name = provider.replace("_", "")
        for label in labels:
            if len(label) < 4:
                continue
            """A part that is too short is a part of many names: it says nothing."""
            if name.startswith(label) or label.startswith(name):
                return provider
    return ""


def is_relay(api_base: str) -> bool:
    """Whether the address is a relay: it speaks the protocol for every vendor.

    A relay has one key for every model it serves; the vendor of a model has a
    key of its own.
    """
    return bool(api_base.strip()) and not _vendor_of(api_base)


def provider_of(name: str, api_base: str = "") -> str:
    """The provider of a model: the name says it, the endpoint does, the family does.

    An address says the protocol, not the vendor: a relay speaks the OpenAI
    protocol for every vendor, and the key of a relay is the key of the relay.
    The address of a vendor says the vendor, and that one has a key of its own.
    """
    provider, model = split(name)
    if provider:
        return provider
    if api_base:
        vendor = _vendor_of(api_base)
        if vendor:
            """The endpoint of the vendor itself: the vendor of the model."""
            return vendor
        """A relay: the Anthropic protocol, or the OpenAI protocol every relay speaks."""
        return "anthropic" if "anthropic" in api_base.lower() else "openai"
    return _family_of(model)


def normalize(name: str, api_base: str = "") -> str:
    """The name litellm is called with: the provider in front of the model.

    A name that says nothing about its provider stays as it is, and so does a
    name that says nothing at all: a provider in front of nothing is nothing.
    """
    provider, model = split(name)
    if not model:
        return name
    provider = provider or provider_of(name, api_base)
    return f"{provider}/{model}" if provider else name


def env_var(provider: str) -> str:
    """The environment variable of the key of a provider."""
    return PROVIDERS.get(provider, "")


def env_key(name: str, api_base: str = "") -> str:
    """The key the environment has for this model."""
    return os.getenv(env_var(provider_of(name, api_base)), "")


def env_base(name: str, api_base: str = "") -> str:
    """The endpoint the environment has for this model.

    It is where the agent talks to when the configuration does not say:
    the address of the relay that cc-switch has selected lives there. A name
    of a known family, whose vendor has no key of its own, is served by the
    OpenAI protocol, that every relay speaks.
    """
    provider = provider_of(name, api_base)
    base = os.getenv(BASE_VARS.get(provider, ""), "")
    if base or split(name)[0]:
        """The provider has an endpoint of its own, or the name says which one to use."""
        return base
    if not provider:
        """A name nobody knows stays as it is: there is nothing to guess."""
        return ""
    if os.getenv(env_var(provider), ""):
        """The vendor has a key of its own: it is spoken to directly."""
        return ""
    return os.getenv(BASE_VARS["openai"], "")
