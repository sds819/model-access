"""The keys of the models: the file of the layer, and cc-switch."""

import json
import os

import pytest

from models_access import switcher
from models_access.env import load_env
from models_access.paths import config_home, model_home


@pytest.fixture(autouse=True)
def _the_home_of_the_layer(tmp_path, monkeypatch):
    """The layer has a home of its own, apart from the one of the coder."""
    monkeypatch.setenv("MSWEA_MODEL_HOME", str(tmp_path / "model"))


@pytest.fixture(autouse=True)
def _no_key_in_the_shell(monkeypatch):
    """The shell of the user may have a key: the tests do not."""
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "MSWEA_MODEL_NAME"):
        monkeypatch.delenv(name, raising=False)


def test_the_key_of_the_file_of_the_layer_is_in_the_environment():
    model_home().mkdir(parents=True, exist_ok=True)
    (model_home() / ".env").write_text("ANTHROPIC_API_KEY=sk-the-key\n", encoding="utf-8")

    load_env()

    assert os.environ["ANTHROPIC_API_KEY"] == "sk-the-key"


def test_the_key_of_the_file_of_the_coder_is_not_read():
    """The layer reads in its own home only: the file of another system is not its business."""
    config_home().mkdir(parents=True, exist_ok=True)
    (config_home() / ".env").write_text("ANTHROPIC_API_KEY=sk-the-key-of-the-coder\n", encoding="utf-8")

    load_env()

    assert "ANTHROPIC_API_KEY" not in os.environ


def test_the_relay_of_cc_switch_is_in_the_environment(monkeypatch, tmp_path):
    """What cc-switch has selected fills the gaps of the environment."""
    settings = tmp_path / "settings.json"
    settings.write_text(
        json.dumps({"env": {"ANTHROPIC_AUTH_TOKEN": "sk-the-relay", "ANTHROPIC_BASE_URL": "https://relay.test"}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(switcher, "CLAUDE_SETTINGS", settings)

    load_env()

    assert os.environ["ANTHROPIC_API_KEY"] == "sk-the-relay"
    assert os.environ["ANTHROPIC_BASE_URL"] == "https://relay.test"


def test_the_shell_of_the_user_wins_over_the_files(monkeypatch):
    """The key that is already in the environment is the one of the user."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-the-shell")
    model_home().mkdir(parents=True, exist_ok=True)
    (model_home() / ".env").write_text("ANTHROPIC_API_KEY=sk-the-file\n", encoding="utf-8")

    load_env()

    assert os.environ["ANTHROPIC_API_KEY"] == "sk-the-shell"


def test_a_file_that_is_not_there_is_no_key():
    load_env()

    assert "ANTHROPIC_API_KEY" not in os.environ


def test_a_file_with_a_mark_of_the_order_of_the_bytes_keeps_its_first_key(monkeypatch):
    """The mark that a text editor writes is not a part of the name of a variable."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    model_home().mkdir(parents=True, exist_ok=True)
    (model_home() / ".env").write_bytes("\ufeffANTHROPIC_API_KEY=sk-the-key\n".encode("utf-8"))

    load_env()

    assert os.environ["ANTHROPIC_API_KEY"] == "sk-the-key"


def test_the_export_of_a_shell_is_read(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    model_home().mkdir(parents=True, exist_ok=True)
    (model_home() / ".env").write_text("export ANTHROPIC_API_KEY=sk-the-key\n", encoding="utf-8")

    load_env()

    assert os.environ["ANTHROPIC_API_KEY"] == "sk-the-key"


def test_a_comment_at_the_end_of_a_value_is_a_comment(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    model_home().mkdir(parents=True, exist_ok=True)
    (model_home() / ".env").write_text("ANTHROPIC_API_KEY=sk-the-key # the key\n", encoding="utf-8")

    load_env()

    assert os.environ["ANTHROPIC_API_KEY"] == "sk-the-key"


def test_a_quoted_value_keeps_everything(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    model_home().mkdir(parents=True, exist_ok=True)
    (model_home() / ".env").write_text('ANTHROPIC_API_KEY="sk-the-key # not a comment"\n', encoding="utf-8")

    load_env()

    assert os.environ["ANTHROPIC_API_KEY"] == "sk-the-key # not a comment"


def test_a_quoted_value_with_a_comment_after_it_keeps_the_value():
    """The comment is after the quote: the value ends with the quote."""
    model_home().mkdir(parents=True, exist_ok=True)
    (model_home() / ".env").write_text("ANTHROPIC_API_KEY='sk-the-key' # the key\n", encoding="utf-8")

    load_env()

    assert os.environ["ANTHROPIC_API_KEY"] == "sk-the-key"


def test_a_file_of_cc_switch_that_is_not_an_object_is_no_entry(tmp_path, monkeypatch):
    """A file that is not what it should be stops nothing."""
    settings = tmp_path / "settings.json"
    settings.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(switcher, "CLAUDE_SETTINGS", settings)

    load_env()

    assert "ANTHROPIC_API_KEY" not in os.environ
