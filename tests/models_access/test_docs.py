"""The README of the layer says what the code does.

The README is the door of the package: a reader on PyPI has nothing else.
A line that says something else than the code is a lie that is read by
everybody who installs it.
"""

from pathlib import Path

README = Path(__file__).resolve().parents[2] / "src" / "models_access" / "README.md"


def _readme() -> str:
    """The README of the package, as it is written down."""
    return README.read_text(encoding="utf-8")


def test_the_readme_says_how_many_calls_a_try_out_makes():
    """The try-out says hello and asks for a tool: that is two calls."""
    assert "calls the model twice" in _readme()


def test_the_readme_says_that_the_cache_control_is_a_mode():
    """`none` is a mode too: the README may not say that it is a flag."""
    assert "| `set_cache_control` | the mode of the cache control" in _readme()


def test_the_readme_says_what_a_model_does_is_a_setting():
    """A model that embeds is a model of the registry, with a mode of its own."""
    assert "| `mode` | what the model does" in _readme()


def test_the_readme_points_at_the_license_of_the_package():
    """On PyPI there is no file next to the README: the license is in the package."""
    assert "LICENSE.md" in _readme().splitlines()[-1]
