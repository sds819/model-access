"""The relations of the families: the file of the user, and the ones of the layer."""

import yaml

from models_access import families
from models_access.provider import provider_of


def _file() -> dict:
    """The file of the relations, as it is on the disk."""
    path = families.families_path()
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}


def _write(text: str) -> None:
    """The file of the relations, written by hand."""
    path = families.families_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_the_relations_of_the_file_win_over_the_ones_of_the_layer():
    _write("gpt-: together_ai\n")

    assert provider_of("gpt-4o") == "together_ai"
    assert families.mapping()["gpt-"] == "together_ai"


def test_the_relations_of_the_layer_are_the_floor():
    """A family that the file does not know is still a family of the layer."""
    _write("my-model: groq\n")

    assert provider_of("gpt-4o") == "openai"
    assert provider_of("my-model") == "groq"


def test_a_file_that_is_not_a_table_of_relations_is_no_file():
    _write("- gpt-\n- claude\n")

    assert families.mapping() == families.DEFAULT
    assert provider_of("gpt-4o") == "openai"


def test_a_file_that_cannot_be_read_is_no_file():
    _write("gpt-: [openai\n")

    assert families.mapping() == families.DEFAULT


def test_the_update_adds_the_relations_of_the_layer_and_keeps_the_ones_of_the_file():
    _write("gpt-: together_ai\nmy-model: groq\n")

    families.update()

    assert _file()["gpt-"] == "together_ai"
    """The relation of the user keeps its value."""
    assert _file()["my-model"] == "groq"
    assert _file()["claude"] == "anthropic"
    """The relation of the layer comes in."""


def test_the_update_takes_nothing_away():
    _write("my-model: groq\n")

    families.update()

    assert set(_file()) == set(families.DEFAULT) | {"my-model"}


def test_a_relation_written_by_hand_is_used():
    families.save("my-model", "groq")

    assert _file()["my-model"] == "groq"
    assert provider_of("my-model") == "groq"
    """The relation of the user is the one that is found first."""


def test_a_relation_that_is_changed_keeps_its_value():
    families.save("gpt-", "together_ai")

    families.update()

    assert provider_of("gpt-4o") == "together_ai"
    """The relation of the user keeps its value when the layer is brought in."""


def test_a_relation_that_is_taken_away_does_not_come_back():
    families.delete("minimax")

    assert "minimax" not in families.mapping()
    assert provider_of("minimax-m2") == ""
    """The family says nothing now: the layer does not guess."""


def test_a_relation_that_is_taken_away_comes_back_with_the_update():
    families.delete("minimax")

    families.update()

    assert families.mapping()["minimax"] == "minimax"
    assert provider_of("minimax-m2") == "minimax"


def test_a_relation_of_the_user_that_is_taken_away_is_gone():
    families.save("my-model", "groq")

    families.delete("my-model")

    assert "my-model" not in families.read()
    assert "my-model" not in families.mapping()


def test_the_relations_of_the_layer_are_the_ones_of_the_package():
    assert families.DEFAULT["gpt-"] == "openai"
    assert families.DEFAULT["claude"] == "anthropic"
    assert families.DEFAULT["minimax"] == "minimax"
