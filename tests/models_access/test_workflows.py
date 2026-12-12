"""The workflows of the layer: the tests run before a release, the lint runs in the CI.

A release of a layer that does not work is a broken release: the package is
built only when the tests pass. A layer whose code is not linted rots in a
week.
"""

from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"


def _workflow(name: str) -> str:
    """The workflow of the layer, as it is written down."""
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def test_the_release_runs_the_tests_of_the_layer():
    text = _workflow("release-models.yaml")

    assert "uv sync --locked" in text
    assert "uv run --locked pytest tests/models_access" in text


def test_the_release_runs_the_lint_of_the_layer():
    assert "ruff check src tests" in _workflow("release-models.yaml")
    assert "ruff format --check src tests" in _workflow("release-models.yaml")


def test_the_package_of_the_layer_runs_the_lint():
    assert "ruff check src tests" in _workflow("package-models.yaml")
