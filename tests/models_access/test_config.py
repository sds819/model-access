"""The settings of the layer: the file that keeps them."""

import os
import threading
from pathlib import Path

import pytest
import yaml

from models_access import config
from models_access.paths import model_home


def _file() -> dict:
    """The file of the settings, as it is on the disk."""
    path = model_home() / "settings.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}


def _write(text: str) -> None:
    """The file of the settings, written by hand."""
    path = model_home() / "settings.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_the_settings_are_written_to_the_file_of_the_layer():
    path = config.write({"model_name": "openai/gpt-4o", "api_base": "https://api.openai.com/v1"})

    assert path == model_home() / "settings.yaml"
    assert _file() == {"model_name": "openai/gpt-4o", "api_base": "https://api.openai.com/v1"}


def test_a_file_that_is_not_there_is_empty():
    assert config.read() == {}


def test_only_the_settings_of_the_layer_are_read():
    """The routing of the purposes belongs to the system that takes the layer."""
    path = model_home() / "settings.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("model_name: openai/gpt-4o\nrouting:\n  main: other/model\n", encoding="utf-8")

    assert config.read() == {"model_name": "openai/gpt-4o"}


def test_a_number_that_is_not_a_number_is_not_a_setting():
    path = model_home() / "settings.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("max_retries: many\n", encoding="utf-8")

    assert config.read() == {}


def test_a_file_that_is_not_valid_yaml_is_no_file():
    """The file is written by hand as well: a typo in it must be said, not raised."""
    path = model_home() / "settings.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("model_name: [unclosed\n", encoding="utf-8")

    assert config.read() == {}
    assert "not valid YAML" in config.problem()


def test_a_file_that_is_valid_yaml_has_no_problem():
    config.write({"model_name": "openai/gpt-4o"})

    assert config.problem() == ""


def test_a_reserved_parameter_of_an_entry_is_not_read():
    """The parameters of the call belong to the caller: the file may not break it."""
    path = model_home() / "settings.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "models:\n  cheap:\n    api_base: https://api.deepseek.com\n    model_kwargs:\n      model: gpt-4o\n",
        encoding="utf-8",
    )

    assert config.models() == {"cheap": {"api_base": "https://api.deepseek.com"}}


def test_an_effort_that_is_not_an_effort_is_not_read():
    path = model_home() / "settings.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("models:\n  cheap:\n    reasoning_effort: huge\n", encoding="utf-8")

    assert config.models() == {}


def test_the_retries_of_zero_are_the_retries_of_zero():
    config.write({"max_retries": 0})

    assert config.settings().max_retries == 0


def test_the_cache_control_is_written_as_a_mode():
    config.write({"set_cache_control": True})

    assert _file()["set_cache_control"] == "default_end"


def test_the_parameters_of_the_call_are_merged():
    config.write({"model_kwargs": {"temperature": 0.5}})
    config.write({"model_kwargs": {"top_p": 0.9}})

    assert config.settings().model_kwargs == {"temperature": 0.5, "top_p": 0.9}


def test_the_address_of_the_session_is_cut_at_the_v1():
    path = model_home() / "settings.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("api_base: https://api.openai.com/v1/chat/completions\n", encoding="utf-8")

    assert config.settings().api_base == "https://api.openai.com/v1"


def test_the_provider_and_the_model_are_put_together():
    config.write({"provider": "openai", "model_name": "gpt-4o"})

    assert _file()["model_name"] == "openai/gpt-4o"


def test_a_name_without_a_provider_keeps_its_own():
    config.write({"provider": "", "model_name": "gpt-4o"})

    assert _file()["model_name"] == "gpt-4o"


def test_an_alias_keeps_its_own_name(tmp_path):
    """The file of the aliases knows the model by that name: the provider does not change it."""
    aliases = tmp_path / "litellm_config.yaml"
    aliases.write_text(
        "model_list:\n  - model_name: my-alias\n    litellm_params:\n      model: openai/gpt-4o\n",
        encoding="utf-8",
    )
    config.write({"provider": "anthropic", "model_name": "my-alias", "litellm_config": str(aliases)})

    assert _file()["model_name"] == "my-alias"


def test_the_address_is_cut_at_the_v1():
    config.write({"api_base": "https://api.nengpa.com/v1/chat/completions"})

    assert _file()["api_base"] == "https://api.nengpa.com/v1"


def test_an_empty_key_takes_the_key_away():
    config.write({"api_key": "sk-secret-value"})

    config.write({"api_key": ""})

    assert "api_key" not in _file()


def test_a_key_that_is_not_given_keeps_the_one_that_is_set():
    config.write({"api_key": "sk-secret-value"})

    config.write({"model_name": "openai/gpt-4o"})

    assert _file()["api_key"] == "sk-secret-value"


def test_a_setting_that_is_the_default_is_not_written():
    """The default may change: the user who never touched it must get the new one."""
    config.write({"max_retries": 3})

    assert "max_retries" not in _file()


def test_a_setting_that_is_not_the_default_is_written():
    config.write({"max_retries": 0})

    assert _file()["max_retries"] == 0


def test_the_settings_of_the_file_are_the_settings_of_the_layer():
    config.write({"model_name": "openai/gpt-4o", "api_key": "sk-secret-value", "max_retries": 5})

    settings = config.settings()

    assert settings.model_name == "openai/gpt-4o"
    assert settings.api_key == "sk-secret-value"
    assert settings.max_retries == 5


def test_a_file_that_is_not_there_gives_the_default_of_the_layer():
    assert config.settings().max_retries == 3


def test_the_settings_live_in_the_home_of_the_layer(monkeypatch):
    """The layer stands on its own: its files live in a home of their own."""
    monkeypatch.delenv("MSWEA_CODER_HOME", raising=False)
    monkeypatch.delenv("MSWEA_MODEL_HOME", raising=False)

    assert config.settings_path() == Path.home() / ".model-access" / "settings.yaml"


def test_the_home_of_the_layer_may_be_named(monkeypatch, tmp_path):
    monkeypatch.setenv("MSWEA_MODEL_HOME", str(tmp_path / "layer"))

    assert config.settings_path() == tmp_path / "layer" / "settings.yaml"


def test_the_home_of_the_coder_is_not_the_home_of_the_layer(monkeypatch, tmp_path):
    """The layer writes nothing in the home of another system."""
    monkeypatch.delenv("MSWEA_MODEL_HOME", raising=False)
    monkeypatch.setenv("MSWEA_CODER_HOME", str(tmp_path / "coder"))

    assert config.settings_path() == Path.home() / ".model-access" / "settings.yaml"


def test_the_layer_writes_nothing_in_the_home_of_the_coder(monkeypatch, tmp_path):
    """One switch does not move everything of the user to one place."""
    coder = tmp_path / "coder"
    coder.mkdir()
    monkeypatch.setenv("MSWEA_CODER_HOME", str(coder))
    monkeypatch.setenv("MSWEA_MODEL_HOME", str(tmp_path / "model"))

    config.write_model("cheap", {"api_key": "sk-cheap"})

    assert list(coder.iterdir()) == []
    assert (tmp_path / "model" / "settings.yaml").exists()


def test_a_model_of_the_registry_is_written_down():
    config.write_model("cheap", {"api_key": "sk-cheap", "api_base": "https://api.deepseek.com"})

    assert config.models() == {"cheap": {"api_key": "sk-cheap", "api_base": "https://api.deepseek.com"}}


def test_a_model_that_is_not_given_keeps_what_it_has():
    config.write_model("cheap", {"api_key": "sk-cheap"})

    config.write_model("cheap", {"max_retries": 5})

    assert config.models()["cheap"] == {"api_key": "sk-cheap", "max_retries": 5}


def test_an_empty_field_takes_the_field_away():
    """The model has no address of its own: it does not take the one of the session."""
    config.write_model("cheap", {"api_key": "sk-cheap", "api_base": "https://api.deepseek.com"})

    config.write_model("cheap", {"api_base": ""})

    assert config.models()["cheap"] == {"api_key": "sk-cheap", "api_base": ""}


def test_a_model_is_taken_away():
    config.write_model("cheap", {"api_key": "sk-cheap"})

    config.delete_model("cheap")

    assert config.models() == {}
    assert "models" not in _file()


def test_writing_the_model_of_the_session_keeps_the_registry():
    """The file of the layer is its own: the registry is not lost when the model changes."""
    config.write_model("cheap", {"api_key": "sk-cheap"})

    config.write({"model_name": "openai/gpt-4o"})

    assert config.models() == {"cheap": {"api_key": "sk-cheap"}}
    assert _file()["model_name"] == "openai/gpt-4o"


def test_a_field_that_is_not_one_of_the_model_is_not_read():
    path = model_home() / "settings.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("models:\n  cheap:\n    api_key: sk-cheap\n    routing: main\n", encoding="utf-8")

    assert config.models() == {"cheap": {"api_key": "sk-cheap"}}


def test_a_model_that_is_not_a_mapping_is_not_a_model():
    path = model_home() / "settings.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("models:\n  cheap: sk-cheap\n", encoding="utf-8")

    assert config.models() == {}


def test_the_address_of_a_model_is_cut_at_the_v1():
    config.write_model("cheap", {"api_base": "https://api.deepseek.com/v1/chat/completions"})

    assert config.models()["cheap"]["api_base"] == "https://api.deepseek.com/v1"


def test_a_number_that_is_not_a_number_is_not_a_setting():
    config.write_model("cheap", {"max_retries": "many"})

    assert config.models() == {}


def test_the_key_is_not_in_the_message_of_a_broken_file():
    """The line that is broken may hold a key: the layer does not repeat it."""
    _write("model_name: openai/gpt-4o\napi_key: 'sk-SUPERSECRETKEY123\n")

    problem = config.problem()

    assert "sk-SUPERSECRETKEY123" not in problem
    assert "not valid YAML" in problem


def test_writes_that_come_at_the_same_time_are_all_written_down():
    """The page and the command may write at the same time: nothing is lost."""

    def write(index: int) -> None:
        config.write_model(f"m{index}", {"api_key": f"sk-{index}"})

    threads = [threading.Thread(target=write, args=(index,)) for index in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(config.models()) == [f"m{index}" for index in range(8)]


def test_a_model_with_a_wrong_field_is_not_lost():
    """One field is wrong: the model of the user stays in the file."""
    _write(
        "models:\n  cheap:\n    api_key: sk-cheap\n    reasoning_effort: huge\n    routing: main\n",
    )

    config.write({"model_name": "openai/gpt-4o"})

    assert _file()["models"]["cheap"]["api_key"] == "sk-cheap"
    assert _file()["models"]["cheap"]["routing"] == "main"
    assert "reasoning effort of the model 'cheap'" in config.problem()


def test_a_file_that_is_not_utf8_is_not_a_crash():
    """A file that another editor has written is not read, and not written over."""
    path = model_home() / "settings.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes("model_name: openai/gpt-4o\n# 中文\n".encode("gbk"))

    assert config.read() == {}
    assert "not UTF-8" in config.problem()
    with pytest.raises(ValueError):
        config.write({"model_name": "openai/gpt-4o"})
    assert path.read_bytes().decode("gbk").startswith("model_name")


def test_the_effort_of_the_file_is_checked():
    """A typo in the effort is said, not used."""
    _write("reasoning_effort: huge\n")

    assert "reasoning_effort" not in config.read()
    assert "reasoning effort 'huge'" in config.problem()


def test_the_cache_control_of_the_file_is_a_mode():
    _write("set_cache_control: default_start\n")

    assert "set_cache_control" not in config.read()
    assert "cache control 'default_start'" in config.problem()


def test_no_cache_control_at_all_is_a_mode():
    """`false` says that there is no mark: the layer knows that mode."""
    _write("set_cache_control: false\n")

    assert config.read()["set_cache_control"] == "none"


def test_the_parameters_of_a_model_are_merged():
    """The entry keeps the parameters it had."""
    config.write_model("cheap", {"model_kwargs": {"temperature": 0.1}})

    config.write_model("cheap", {"model_kwargs": {"top_p": 0.9}})

    assert config.models()["cheap"]["model_kwargs"] == {"temperature": 0.1, "top_p": 0.9}


def test_the_home_of_the_layer_may_be_named_with_a_tilde(monkeypatch):
    """`~` is the home of the user: the layer is not a directory called `~`."""
    monkeypatch.setenv("MSWEA_MODEL_HOME", "~/models")

    assert model_home() == Path.home() / "models"


def test_the_key_of_a_model_of_the_registry_is_not_lost():
    """A key that hides in the parameters has a field of its own: it is not dropped."""
    config.write_model("cheap", {"model_kwargs": {"api_key": "sk-cheap", "temperature": 0.2}})

    assert config.models()["cheap"]["api_key"] == "sk-cheap"
    assert config.models()["cheap"]["model_kwargs"] == {"temperature": 0.2}


def test_the_key_of_a_model_of_the_registry_wins_over_the_one_in_the_parameters():
    config.write_model("cheap", {"api_key": "sk-cheap"})

    config.write_model("cheap", {"model_kwargs": {"api_key": "sk-other"}})

    assert config.models()["cheap"]["api_key"] == "sk-cheap"


def test_the_mode_of_a_model_of_the_registry_is_written_down():
    """A model the table of the prices does not know may be an embedding model."""
    config.write_model("cheap", {"model_name": "openai/qwen3.7-text-embedding-flash", "mode": "embedding"})

    assert config.models()["cheap"]["mode"] == "embedding"
    assert config.settings().models["cheap"]["mode"] == "embedding"


def test_a_mode_that_is_not_a_mode_is_not_read():
    _write("models:\n  cheap:\n    mode: speaks\n")

    assert config.models() == {}
    assert "mode of the model 'cheap' is not one of" in config.problem()


def test_a_mode_that_is_not_a_mode_is_not_written():
    with pytest.raises(ValueError, match="unknown mode 'speaks'"):
        config.write_model("cheap", {"mode": "speaks"})


def test_the_mode_of_the_session_is_written_down():
    config.write({"model_name": "openai/qwen3.7-text-embedding-flash", "mode": "embedding"})

    assert _file()["mode"] == "embedding"
    assert config.settings().mode == "embedding"


@pytest.mark.skipif(os.name == "nt", reason="the mode of a file is a thing of POSIX")
def test_only_the_user_may_read_the_file_of_the_settings():
    """The file holds the keys of the models: nobody else may read it."""
    path = config.write({"api_key": "secret"})

    assert path.stat().st_mode & 0o077 == 0
