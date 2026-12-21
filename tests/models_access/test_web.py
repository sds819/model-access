"""The page of the layer: the settings of the model, and what they say."""

import http.client
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from models_access import config, families, web
from models_access.paths import model_home
from models_access.state import set_state, states
from models_access.web import Handler


@pytest.fixture
def page():
    """The page, on a port of its own."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def _get(url: str, language: str = "") -> str:
    request = urllib.request.Request(url)
    if language:
        request.add_header("Accept-Language", language)
    with urllib.request.urlopen(request, timeout=10) as answer:
        return answer.read().decode("utf-8")


def _post(url: str, fields: dict[str, str], origin: str = "", language: str = "") -> tuple[int, str]:
    data = "&".join(f"{key}={value}" for key, value in fields.items()).encode("utf-8")
    request = urllib.request.Request(url, data=data, method="POST")
    if origin:
        request.add_header("Origin", origin)
    if language:
        request.add_header("Accept-Language", language)
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            return answer.status, answer.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8")


def test_the_page_offers_the_settings_of_the_model(page):
    body = _get(page)

    for field in ("provider", "model_name", "api_base", "api_key", "litellm_config", "max_retries", "mode"):
        assert f'name="{field}"' in body


def test_the_page_comes_up_empty(page):
    """The page configures a model of the registry: the form comes up empty."""
    config.write({"model_name": "openai/gpt-4o", "api_base": "https://api.openai.com/v1"})

    body = _get(page)

    assert 'value="gpt-4o"' not in body
    assert 'value="https://api.openai.com/v1"' not in body
    assert '<option value="" selected>' in body


def test_the_key_never_leaves_the_server(page):
    config.write_model("cheap", {"model_name": "deepseek/deepseek-chat", "api_key": "sk-secret-value"})

    body = _get(page)

    assert "sk-secret-value" not in body
    assert "from the settings" in body


def test_the_page_looks_like_the_settings_page_of_the_coder(page):
    """The page of the layer is the same page as the one it took the place of."""
    body = _get(page)

    assert '<main class="page">' in body
    assert 'id="model-form"' in body
    assert 'class="primary"' in body
    assert "light-dark(" in body


def test_the_page_holds_the_form_and_nothing_more(page):
    """The layer has a command of its own for the check-up: the page is the settings."""
    body = _get(page)

    assert "The model layer" not in body
    assert "The check-up" not in body


def test_the_test_button_does_not_hold_the_page(page):
    """The try-out takes seconds: the button asks for it on its own."""
    body = _get(page)

    assert 'id="model-test"' in body
    assert 'fetch("test"' in body


def test_saving_writes_the_model_down(page):
    status, body = _post(
        page,
        {"action": "save", "name": "cheap", "provider": "openai", "model_name": "gpt-4o", "max_retries": "5"},
    )

    assert status == 200
    assert "saved" in body
    assert config.models()["cheap"]["model_name"] == "openai/gpt-4o"
    assert config.models()["cheap"]["max_retries"] == 5


def test_a_model_without_a_name_is_not_saved(page):
    """A model of the registry has a name: without one there is nothing to write."""
    status, body = _post(page, {"action": "save", "model_name": "gpt-4o"})

    assert status == 200
    assert "nothing to save" in body
    assert config.read() == {}


def test_an_empty_key_keeps_the_key_that_is_set(page):
    config.write({"model_name": "openai/gpt-4o", "api_key": "sk-secret-value"})

    _post(page, {"action": "save", "model_name": "gpt-4o", "api_key": ""})

    assert config.read()["api_key"] == "sk-secret-value"


def test_trying_out_writes_nothing(page):
    status, _ = _post(page, {"action": "test", "model_name": "not-a-real-provider/nope"})

    assert status == 200
    assert config.read() == {}


def test_the_try_out_answers_on_its_own(page):
    """The call takes seconds: the page asks for it without waiting for a whole page."""
    status, body = _post(f"{page}/test", {"model_name": "not-a-real-provider/nope"})

    assert status == 200
    assert "model: not-a-real-provider/nope" in body
    assert config.read() == {}


def test_the_try_out_says_what_went_wrong(page):
    """A model that cannot be called is no reason for the page to fall over."""
    status, body = _post(f"{page}/test", {"model_name": "not-a-real-provider/nope"})

    assert status == 200
    assert "error" in body.lower()


def test_the_page_finds_the_key_of_the_user(page, monkeypatch):
    """The page runs in a process of its own: it has to find the key itself."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    model_home().mkdir(parents=True, exist_ok=True)
    (model_home() / ".env").write_text("ANTHROPIC_API_KEY=sk-the-key\n", encoding="utf-8")
    config.write_model("cheap", {"model_name": "anthropic/claude-sonnet-4"})

    body = _get(page)

    assert "sk-the-key" not in body
    assert "ANTHROPIC_API_KEY" in body


def test_a_request_from_another_site_is_refused(page):
    status, _ = _post(page, {"action": "save", "model_name": "gpt-4o"}, origin="http://another.test")

    assert status == 403
    assert config.read() == {}


def test_the_page_carries_the_token_that_proves_it(page):
    body = _get(page)

    assert f'name="token" value="{web.TOKEN}"' in body


def test_a_request_of_the_page_is_accepted_wherever_the_page_is_shown(page):
    """A window that has no origin of its own is still the page of the user."""
    status, _ = _post(
        page, {"action": "save", "name": "cheap", "model_name": "gpt-4o", "token": web.TOKEN}, origin="null"
    )

    assert status == 200
    assert config.models()["cheap"]["model_name"] == "gpt-4o"


def test_a_request_with_a_token_that_is_not_the_page_is_refused(page):
    status, _ = _post(page, {"action": "save", "model_name": "gpt-4o", "token": "not-the-token"}, origin="null")

    assert status == 403
    assert config.read() == {}


def test_a_name_that_points_here_is_refused_even_with_the_token_of_the_page(page):
    """A name that points at this machine by a rebound DNS is not the page of the user."""
    port = page.rsplit(":", 1)[1]
    request = urllib.request.Request(page, data=f"model_name=gpt-4o&token={web.TOKEN}".encode(), method="POST")
    request.add_header("Host", f"evil.example.com:{port}")
    request.add_header("Origin", f"http://evil.example.com:{port}")

    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request, timeout=10)

    assert error.value.code == 403
    assert config.read() == {}


def test_a_name_that_points_here_is_refused(page):
    """A name that points at this machine by a rebound DNS is not the page of the user."""
    port = page.rsplit(":", 1)[1]
    request = urllib.request.Request(page, data=b"model_name=gpt-4o", method="POST")
    request.add_header("Host", f"evil.example.com:{port}")
    request.add_header("Origin", f"http://evil.example.com:{port}")

    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request, timeout=10)

    assert error.value.code == 403
    assert config.read() == {}


def test_the_page_may_not_be_framed(page):
    with urllib.request.urlopen(page, timeout=10) as answer:
        headers = answer.headers

    assert headers.get("X-Frame-Options") == "DENY"


def test_a_broken_file_of_the_settings_does_not_stop_the_page(page):
    """The file is written by hand as well: a typo in it must be said, not raised."""
    path = model_home() / "settings.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("model_name: [unclosed\n", encoding="utf-8")

    body = _get(page)

    assert "not valid YAML" in body


def test_a_body_that_cannot_be_read_does_not_stop_the_server(page):
    port = int(page.rsplit(":", 1)[1])
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)

    connection.request("POST", "/", body=b"model_name=gpt-4o", headers={"Content-Length": "abc"})
    answer = connection.getresponse()

    assert answer.status == 200


def test_a_provider_that_is_not_one_of_ours_is_offered(page):
    """A provider that is not one of ours is still the one of the user."""
    config.write_model("local", {"model_name": "ollama/qwen3"})

    body = _get(page)

    assert '<option value="ollama"' in body


def test_the_try_out_carries_the_parameters_of_the_model():
    """The try-out must call the model as the agent calls it."""
    config.write({"model_kwargs": {"temperature": 0.1}})

    assert web._settings({}).model_kwargs == {"temperature": 0.1}


def test_the_page_offers_the_name_of_a_model_of_the_registry(page):
    body = _get(page)

    assert 'name="name"' in body


def test_the_table_shows_every_model_of_the_registry(page):
    config.write_model("cheap", {"model_name": "deepseek/deepseek-chat", "api_base": "https://api.deepseek.com"})

    body = _get(page)

    assert '<table class="models">' in body
    assert "cheap" in body
    assert "https://api.deepseek.com" in body


def test_the_model_of_the_session_is_not_in_the_table(page):
    """The page is a page of configuration: the model that is used is the business of the caller."""
    config.write({"model_name": "openai/gpt-4o"})

    body = _get(page)

    assert "openai/gpt-4o" not in body


def test_a_model_of_the_registry_is_written_down(page):
    status, body = _post(
        page,
        {
            "action": "save",
            "name": "cheap",
            "provider": "deepseek",
            "model_name": "deepseek-chat",
            "api_base": "https://api.deepseek.com",
        },
    )

    assert status == 200
    assert "saved" in body
    assert config.models()["cheap"] == {
        "model_name": "deepseek/deepseek-chat",
        "api_base": "https://api.deepseek.com",
    }


def test_a_model_of_the_registry_that_is_renamed_keeps_what_it_was(page):
    """The registry holds the configuration of the models: a name that is changed is changed."""
    config.write_model("cheap", {"model_name": "deepseek/deepseek-chat", "api_key": "sk-cheap-secret"})

    _post(
        page,
        {
            "action": "save",
            "name": "dearer",
            "old_name": "cheap",
            "provider": "deepseek",
            "model_name": "deepseek-chat",
        },
    )

    assert "cheap" not in config.models()
    """The name it had is taken away: the model is not there twice."""
    assert config.models()["dearer"]["api_key"] == "sk-cheap-secret"
    """The model that is renamed keeps what it was, its key above all."""


def test_a_model_of_the_registry_that_keeps_its_name_keeps_its_entry(page):
    config.write_model("cheap", {"model_name": "deepseek/deepseek-chat"})

    _post(
        page,
        {
            "action": "save",
            "name": "cheap",
            "old_name": "cheap",
            "provider": "deepseek",
            "model_name": "deepseek-chat",
        },
    )

    assert list(config.models()) == ["cheap"]
    """A model that is not renamed is not taken away and written again."""


def test_the_page_carries_the_name_that_a_model_had(page):
    """The browser tells the server the name a model had: that is how a rename is one."""
    body = _get(page)

    assert 'id="model-old-name"' in body
    assert "old_name" in body


def test_the_mode_of_a_model_of_the_registry_is_written_down(page):
    status, body = _post(
        page,
        {
            "action": "save",
            "name": "cheap",
            "provider": "openai",
            "model_name": "qwen3.7-text-embedding-flash",
            "mode": "embedding",
        },
    )

    assert status == 200
    assert "saved" in body
    assert config.models()["cheap"]["mode"] == "embedding"


def test_a_model_of_the_registry_keeps_the_key_that_is_set(page):
    config.write_model("cheap", {"api_key": "sk-cheap-secret"})

    _post(page, {"action": "save", "name": "cheap", "model_name": "deepseek-chat"})

    assert config.models()["cheap"]["api_key"] == "sk-cheap-secret"


def test_the_mode_of_a_model_of_the_registry_stays_when_the_form_says_nothing(page):
    """The form of a model that is not changed says nothing about its mode."""
    config.write_model("cheap", {"model_name": "qwen3.7-text-embedding-flash", "mode": "embedding"})

    _post(page, {"action": "save", "name": "cheap", "model_name": "qwen3.7-text-embedding-flash"})

    assert config.models()["cheap"]["mode"] == "embedding"
    """A form without a mode is not a mode that is taken away."""


def test_the_mode_of_a_model_of_the_registry_is_taken_away_when_the_user_says_so(page):
    config.write_model("cheap", {"model_name": "qwen3.7-text-embedding-flash", "mode": "embedding"})

    _post(page, {"action": "save", "name": "cheap", "model_name": "qwen3.7-text-embedding-flash", "mode": ""})

    assert "mode" not in config.models()["cheap"]
    """An empty mode is a choice: the layer decides again what the model does."""


def test_the_mode_of_the_session_is_not_the_mode_of_another_model(page):
    """The mode of a model of the registry does not fall on the model of the session."""
    config.write({"model_name": "openai/gpt-4o", "mode": "chat"})

    _post(page, {"action": "save", "name": "cheap", "model_name": "qwen3.7-text-embedding-flash", "mode": "embedding"})

    assert config.read()["mode"] == "chat"
    """The session keeps the mode it has: the mode of another model is not its mode."""


def test_the_mode_of_a_model_of_the_registry_is_taken_away_when_the_user_says_so(page):
    config.write_model("cheap", {"model_name": "openai/gpt-4o", "mode": "chat"})

    _post(page, {"action": "save", "name": "cheap", "model_name": "openai/gpt-4o", "mode": ""})

    assert "mode" not in config.models()["cheap"]
    """The user says that the layer decides again what the model does."""


def test_the_page_sends_a_mode_only_when_the_user_chose_one(page):
    """The mode of one model is not the mode of another one: the browser knows it."""
    body = _get(page)

    assert "modeLoaded" in body
    assert 'addEventListener("submit"' in body


def test_the_page_leaves_the_mode_to_the_user(page):
    """The name of a model says nothing: the user says what the model does."""
    config.write({"model_name": "openai/qwen3.7-text-embedding-flash"})

    body = _get(page)

    assert '<option value="" selected>the layer decides</option>' in body
    assert '<option value="embedding">' in body
    assert '<option value="rerank">' in body


def test_the_page_shows_the_mode_that_is_written_down(page):
    """The mode of a model of the registry is in its row: the form takes it from there."""
    config.write_model("cheap", {"model_name": "openai/qwen3.7-text-embedding-flash", "mode": "embedding"})

    body = _get(page)

    assert 'data-mode="embedding"' in body


def test_the_page_offers_the_retries_of_the_layer(page):
    """Three retries when nothing is said about the number of them."""
    body = _get(page)

    assert 'name="max_retries" type="number" min="0" max="20" value="3"' in body
    assert 'const defaultRetries = "3";' in body


def test_the_retries_of_a_model_of_the_registry_are_the_ones_of_the_layer(page):
    config.write_model("cheap", {"model_name": "deepseek/deepseek-chat"})
    config.write_model("other", {"model_name": "deepseek/deepseek-reasoner", "max_retries": 5})

    body = _get(page)

    assert 'data-retries="3"' in body
    assert 'data-retries="5"' in body


def test_a_model_of_the_registry_is_taken_away(page):
    config.write_model("cheap", {"api_key": "sk-cheap-secret"})

    status, _ = _post(page, {"action": "delete", "name": "cheap"})

    assert status == 200
    assert config.models() == {}


def test_the_key_of_a_model_of_the_registry_never_leaves_the_server(page):
    config.write_model("cheap", {"api_key": "sk-cheap-secret"})

    body = _get(page)

    assert "sk-cheap-secret" not in body


def test_the_try_out_of_a_row_uses_the_model_that_is_written_down(page):
    config.write_model("cheap", {"model_name": "not-a-real-provider/nope"})

    status, body = _post(f"{page}/test-row", {"name": "cheap"})

    assert status == 200
    assert "model: not-a-real-provider/nope" in body


def test_the_try_out_of_a_row_writes_nothing(page):
    config.write_model("cheap", {"model_name": "not-a-real-provider/nope"})

    _post(f"{page}/test-row", {"name": "cheap"})

    assert config.models()["cheap"] == {"model_name": "not-a-real-provider/nope"}


def test_the_list_offers_the_adding_and_the_deleting_of_a_model(page):
    """A model of the registry is added and taken away from the list of them."""
    config.write_model("cheap", {"model_name": "deepseek/deepseek-chat"})

    body = _get(page)

    assert 'id="model-add"' in body
    assert "removeModel(this.closest('tr'))" in body


def test_the_page_is_wide_enough_for_the_list(page):
    """The table of the models wraps at a narrow page: the page takes the width of the window."""
    body = _get(page)

    assert "width: 80%" in body


@pytest.fixture
def cc_switch(tmp_path, monkeypatch):
    """A home with cc-switch in it: it has selected a relay for both clients."""
    home = tmp_path / "switcher"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    (home / ".cc-switch").mkdir()
    (home / ".claude").mkdir()
    (home / ".claude" / "settings.json").write_text(
        json.dumps(
            {
                "env": {
                    "ANTHROPIC_BASE_URL": "https://relay.test/anthropic",
                    "ANTHROPIC_AUTH_TOKEN": "sk-the-key",
                    "ANTHROPIC_MODEL": "MiniMax-M2.7",
                }
            }
        ),
        encoding="utf-8",
    )
    (home / ".codex").mkdir()
    (home / ".codex" / "config.toml").write_text(
        'model = "gpt-5"\nmodel_provider = "custom"\n\n[model_providers.custom]\n'
        'base_url = "https://relay.test/v1"\nexperimental_bearer_token = "sk-the-key"\n',
        encoding="utf-8",
    )
    return home


def test_the_page_shows_the_rows_of_cc_switch(page, cc_switch):
    """The parameters that cc-switch has selected are in the list, and they say which client."""
    body = _get(page)

    assert 'data-name="cc-switch:anthropic"' in body
    assert 'data-name="cc-switch:codex"' in body
    assert '<span class="source">anthropic</span>' in body
    assert '<span class="source">codex</span>' in body


def test_the_rows_of_cc_switch_carry_what_it_has_selected(page, cc_switch):
    body = _get(page)

    assert "anthropic/MiniMax-M2.7" in body
    assert "https://relay.test/anthropic" in body
    assert "openai/gpt-5" in body
    assert "https://relay.test/v1" in body


def test_the_key_of_cc_switch_never_leaves_the_server(page, cc_switch):
    body = _get(page)

    assert "sk-the-key" not in body


def test_the_rows_of_cc_switch_are_read_only(page, cc_switch):
    """The layer shows what cc-switch has selected: it does not write the files of it."""
    body = _get(page)

    row = body[body.index('data-name="cc-switch:anthropic"') :]
    row = row[: row.index("</tr>")]
    assert "fillForm" not in row
    assert "removeModel" not in row
    assert "testRow" in row


def test_the_page_has_no_row_of_cc_switch_when_it_is_not_installed(page):
    body = _get(page)

    assert "cc-switch:" not in body


def test_the_page_has_no_row_of_the_session(page):
    """The page is a page of configuration: the model that is used is the business of the caller."""
    config.write({"model_name": "openai/gpt-4o"})

    body = _get(page)

    assert 'data-name=""' not in body
    assert "openai/gpt-4o" not in body


def test_the_try_out_of_a_row_of_cc_switch_goes_to_the_relay_it_has_selected(page, cc_switch):
    status, body = _post(f"{page}/test-row", {"name": "cc-switch:anthropic"})

    assert status == 200
    assert "model: anthropic/MiniMax-M2.7" in body


def test_the_answer_of_the_test_has_a_window_of_its_own(page):
    """The answer of a try-out must not make the table grow under the reader."""
    body = _get(page)

    assert 'id="model-dialog"' in body
    assert "showResult" in body
    assert 'class="result"' not in body


def test_the_state_of_a_model_is_shown_in_the_table(page):
    """A model that answered is green, one that did not is red, one nobody tried is gray."""
    config.write_model("cheap", {"model_name": "deepseek/deepseek-chat"})
    config.write_model("other", {"model_name": "deepseek/deepseek-reasoner"})
    set_state("cheap", True)
    set_state("other", False)

    body = _get(page)

    assert '<td class="state ok">✔</td>' in body
    assert '<td class="state bad">×</td>' in body


def test_a_model_that_was_never_tried_out_has_no_state(page):
    config.write_model("cheap", {"model_name": "deepseek/deepseek-chat"})

    body = _get(page)

    assert '<td class="state none">-</td>' in body
    assert '<td class="state ok">✔</td>' not in body


def test_the_try_out_writes_the_state_of_the_model_down(page):
    """The model did not answer: the table says so, and it says so tomorrow too."""
    config.write_model("cheap", {"model_name": "not-a-real-provider/nope"})

    _post(f"{page}/test-row", {"name": "cheap"})

    assert states() == {"cheap": False}


def test_the_states_of_the_models_are_given_to_the_browser(page):
    config.write_model("cheap", {"model_name": "deepseek/deepseek-chat"})
    set_state("cheap", True)

    body = _get(f"{page}/states")

    assert body == '{"cheap": true}'


def test_the_page_says_that_a_model_without_a_field_is_not_saved(page):
    """A name alone is not a model: the page does not say that it saved one."""
    status, body = _post(page, {"name": "newone", "model_name": "", "api_base": ""})

    assert status == 200
    assert "nothing to save" in body
    assert "newone" not in config.models()


def test_an_empty_field_does_not_take_the_setting_away(page):
    """The page never takes a setting away: an empty field is not a value."""
    config.write({"model_name": "openai/gpt-4o", "api_base": "https://api.openai.com/v1"})

    status, _ = _post(page, {"name": "", "model_name": "", "api_base": "", "api_key": ""})

    assert status == 200
    assert config.settings().model_name == "openai/gpt-4o"
    assert config.settings().api_base == "https://api.openai.com/v1"


def test_the_try_out_of_another_vendor_does_not_use_the_key_of_the_session():
    """A secret belongs to its vendor: the key of the session is not the key of another one."""
    config.write({"model_name": "openai/gpt-4o", "api_key": "sk-openai-secret"})

    current = web._settings({"provider": "deepseek", "model_name": "deepseek-chat"})

    assert current.api_key == ""


def test_the_key_of_the_session_is_kept_when_the_model_stays_of_its_vendor():
    config.write({"model_name": "openai/gpt-4o", "api_key": "sk-openai-secret"})

    current = web._settings({"provider": "openai", "model_name": "gpt-4o-mini"})

    assert current.api_key == "sk-openai-secret"


def test_the_key_of_a_model_of_the_registry_is_taken_away_when_the_vendor_changes(page):
    config.write_model("cheap", {"model_name": "openai/gpt-4o", "api_key": "sk-openai-secret"})

    _post(page, {"action": "save", "name": "cheap", "provider": "deepseek", "model_name": "deepseek-chat"})

    assert "api_key" not in config.models()["cheap"]


def test_the_key_that_is_written_is_kept_when_the_vendor_changes(page):
    """A key that the user writes is the key of the new vendor."""
    config.write_model("cheap", {"model_name": "openai/gpt-4o", "api_key": "sk-openai-secret"})

    _post(
        page,
        {
            "action": "save",
            "name": "cheap",
            "provider": "deepseek",
            "model_name": "deepseek-chat",
            "api_key": "sk-deepseek",
        },
    )

    assert config.models()["cheap"]["api_key"] == "sk-deepseek"


def test_a_machine_of_the_network_may_not_write_to_the_page(page):
    """The page may listen on the network: only this machine writes to it."""
    port = page.rsplit(":", 1)[1]
    request = urllib.request.Request(page, data=b"model_name=gpt-4o", method="POST")
    request.add_header("Host", f"192.168.1.10:{port}")
    request.add_header("Origin", f"http://192.168.1.10:{port}")

    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request, timeout=10)

    assert error.value.code == 403
    assert config.read() == {}


def test_the_address_of_the_page_is_the_one_that_is_bound():
    """A port that the system chose is the port that is printed."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    try:
        assert web.address_of(server) == f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.server_close()


def test_the_page_offers_the_relations_of_the_families(page):
    body = _get(page)

    assert 'id="families-open"' in body
    assert 'id="families-dialog"' in body
    assert 'name="family"' in body
    assert 'name="family_provider"' in body


def test_the_window_of_the_families_shows_the_relations_of_the_layer(page):
    body = _get(page)

    assert "<code>gpt-</code>" in body
    assert "built-in" in body
    """A relation that comes with the layer is marked as such."""


def test_saving_a_relation_writes_it_down(page):
    status, body = _post(page, {"action": "families-save", "family": "my-model", "family_provider": "groq"})

    assert status == 200
    assert "saved" in body
    assert families.read()["my-model"] == "groq"


def test_a_relation_that_is_changed_keeps_its_value(page):
    families.save("gpt-", "openai")

    _post(page, {"action": "families-save", "family": "gpt-", "family_provider": "together_ai"})

    assert families.read()["gpt-"] == "together_ai"


def test_a_relation_that_is_taken_away_is_gone(page):
    families.save("my-model", "groq")

    status, body = _post(page, {"action": "families-delete", "family": "my-model"})

    assert status == 200
    assert "taken away" in body
    assert "my-model" not in families.read()


def test_a_vendor_that_is_not_one_of_the_layer_is_not_saved(page):
    status, body = _post(page, {"action": "families-save", "family": "my-model", "family_provider": "nowhere"})

    assert status == 200
    assert "not a vendor" in body
    assert families.read() == {}


def test_the_update_brings_the_relations_of_the_layer_and_keeps_the_ones_of_the_user(page):
    families.save("gpt-", "together_ai")

    status, body = _post(page, {"action": "families-update"})

    assert status == 200
    assert "updated" in body
    assert families.read()["gpt-"] == "together_ai"
    """The relation of the user keeps its value."""
    assert families.read()["claude"] == "anthropic"
    """The relation of the layer comes in, and nothing is taken away."""


def test_the_page_is_in_english_when_the_browser_asks_for_it(page):
    body = _get(page, "en-US,en;q=0.9")

    assert '<html lang="en">' in body
    assert "<h1>Settings</h1>" in body
    assert "Family relations" in body


def test_the_page_is_in_chinese_when_the_browser_asks_for_it(page):
    """The browser says which language it reads: the page is written in that one."""
    body = _get(page, "zh-CN,zh;q=0.9,en;q=0.8")

    assert '<html lang="zh">' in body
    assert "<h1>设置</h1>" in body
    assert "<h1>模型</h1>" in body
    assert "家族关系" in body
    assert "更新到最新" in body


def test_the_whole_page_is_in_the_language_of_the_browser(page):
    """Not the title alone: the fields, the buttons and the table are in it too."""
    body = _get(page, "zh-CN")

    for word in ("名字", "厂商", "密钥", "状态", "保存", "试跑", "新增", "编辑", "删除", "关闭"):
        assert word in body
    assert "the name the routing uses" not in body


def test_a_browser_that_asks_for_neither_gets_english(page):
    body = _get(page, "fr-FR,fr;q=0.9")

    assert '<html lang="en">' in body
    assert "<h1>Settings</h1>" in body


def test_the_message_of_the_page_is_in_the_language_of_the_browser(page):
    status, body = _post(page, {"action": "save", "name": "cheap", "model_name": "gpt-4o"}, language="zh-CN")

    assert status == 200
    assert "已保存" in body
    assert config.models()["cheap"]["model_name"] == "gpt-4o"


def test_the_message_of_the_relations_is_in_the_language_of_the_browser(page):
    status, body = _post(
        page, {"action": "families-save", "family": "my-model", "family_provider": "groq"}, language="zh-CN"
    )

    assert status == 200
    assert "已保存" in body
    assert families.read()["my-model"] == "groq"


def test_the_try_out_says_it_in_the_language_of_the_browser(page):
    status, body = _post(f"{page}/test", {"model_name": "not-a-real-provider/nope"}, language="zh-CN")

    assert status == 200
    assert "模型: not-a-real-provider/nope" in body


def test_the_key_of_the_table_is_in_the_language_of_the_browser(page):
    config.write({"model_name": "openai/gpt-4o", "api_key": "sk-secret-value"})

    body = _get(page, "zh-CN")

    assert "sk-secret-value" not in body
    assert "已设置" in body
    assert "来自" in body


def test_the_try_out_says_that_a_model_that_does_not_answer_does_not(page):
    """A model that embeds is not greeted: the page says what it is."""
    status, body = _post(f"{page}/test", {"model_name": "openai/text-embedding-3-small"})

    assert status == 200
    assert "the model does not answer" in body
    assert states() == {"openai/text-embedding-3-small": False}


def test_the_try_out_says_it_in_the_language_of_the_browser(page):
    status, body = _post(f"{page}/test", {"model_name": "openai/text-embedding-3-small"}, language="zh-CN")

    assert status == 200
    assert "模型不会回答" in body
