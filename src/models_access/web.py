"""The settings of the layer in a browser: the page that keeps them.

The package carries no web framework: the page is served by the standard
library, on the machine of the user. It writes the settings of the model and
it says whether the layer works. A key is never shown: the field of it is a
password, and the report only says whether there is one and where it comes
from.

The layer knows more than one model: the page shows a table of them, and the
form below it changes one of them. The model of the session is the first row
of the table; the other rows are the models of the registry.

The page looks like the settings page of the coding agent: the same glass over
a soft background, the same fields, the same words.
"""

import html
import ipaddress
import json
import secrets
import socket
from functools import cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from string import Template
from urllib.parse import parse_qs

from models_access import config, families
from models_access.check import report_text, test_connection
from models_access.config import delete_model, settings, settings_path, write, write_model
from models_access.diagnose import Settings, effective, status, view
from models_access.env import load_env
from models_access.i18n import TEXT, language_of, text
from models_access.prices import MODES
from models_access.provider import PROVIDERS, provider_of
from models_access.settings import effective_for, hint, join_name, key_hint_text, key_text, safe_error, secret_of, split
from models_access.state import set_state, states
from models_access.switcher import selected as switched_entries

MODE_CHOICES = {
    "chat": "mode_chat",
    "embedding": "mode_embedding_choice",
    "rerank": "mode_rerank_choice",
}

DEFAULT_RETRIES = config.DEFAULTS["max_retries"]
"""The number of retries a model has when nothing is said about it."""

TOKEN = secrets.token_urlsafe(32)
"""The proof that a request comes from the page of this process.

The page is the only thing that knows it: a page of another site cannot read
the page of the user, and a request that carries the token is the page of the
user, whatever origin it says. A browser that shows the page in a window of
its own — a window that has no origin of its own — is still the page of the
user.
"""
"""The words of the modes in the form: what the model does, in one word."""


@cache
def _local_names() -> frozenset[str]:
    """The names of this machine that may reach the page."""
    names = {"localhost"}
    for getter in (socket.gethostname, socket.getfqdn):
        try:
            names.add(getter().lower())
        except OSError:
            """A machine without a name is reached by its address."""
    return frozenset(names)


def _host_of(value: str) -> str:
    """The host of a `Host` header or of an origin, without the port."""
    value = value.strip()
    if value.startswith("["):
        return value[1:].partition("]")[0].lower()
    return value.partition(":")[0].lower()


def _is_local(name: str) -> bool:
    """Whether a host is one of this machine: a loopback address, or a name of it.

    An address of the network is not this machine: the page may listen on one,
    and a machine of the network must not be able to write to the settings of
    the user. A name that is not one of them may point here by a rebound DNS:
    the page of another site, on a name that points at this machine, would then
    write to the settings of the user.
    """
    if not name:
        return False
    if name in _local_names():
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


STYLE = """
:root {
  color-scheme: light dark;
  --accent: light-dark(#0071e3, #4c9bff);
  --accent-soft: light-dark(rgba(0, 113, 227, 0.12), rgba(76, 155, 255, 0.18));
  --text: light-dark(#1d1d1f, #f2f2f7);
  --muted: light-dark(#6e6e73, #a1a1aa);
  --on-accent: light-dark(#ffffff, #06121f);
  --base: light-dark(#eef1f6, #0d1017);
  --mesh-1: light-dark(rgba(122, 184, 255, 0.55), rgba(58, 116, 255, 0.32));
  --mesh-2: light-dark(rgba(213, 168, 255, 0.5), rgba(150, 84, 255, 0.28));
  --mesh-3: light-dark(rgba(255, 177, 200, 0.5), rgba(255, 88, 140, 0.26));
  --glass: light-dark(rgba(255, 255, 255, 0.55), rgba(28, 32, 42, 0.55));
  --glass-line: light-dark(rgba(255, 255, 255, 0.65), rgba(255, 255, 255, 0.12));
  --edge: light-dark(rgba(0, 0, 0, 0.08), rgba(255, 255, 255, 0.1));
  --field: light-dark(rgba(255, 255, 255, 0.62), rgba(255, 255, 255, 0.08));
  --ok: light-dark(#1d8a3e, #4ade80);
  --err: light-dark(#c8362b, #ff7a70);
  --shadow: 0 10px 30px light-dark(rgba(15, 23, 42, 0.1), rgba(0, 0, 0, 0.45));
  --radius: 12px;
  --radius-lg: 18px;
  --blur: blur(28px) saturate(180%);
  --backdrop:
    radial-gradient(1100px 620px at 8% -12%, var(--mesh-1), transparent 60%),
    radial-gradient(900px 520px at 102% -4%, var(--mesh-2), transparent 60%),
    radial-gradient(900px 640px at 48% 116%, var(--mesh-3), transparent 60%),
    var(--base);
}

* { box-sizing: border-box; }

body {
  margin: 0;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  color: var(--text);
  font: 14px/1.5 ui-sans-serif, -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, sans-serif;
  background: var(--backdrop);
  background-attachment: fixed;
}

h1 { font-size: 20px; letter-spacing: -0.01em; }

.page {
  flex: 1;
  width: 80%;
  margin: 24px auto;
  padding: 24px;
  border-radius: var(--radius-lg);
  background: var(--glass);
  backdrop-filter: var(--blur);
  -webkit-backdrop-filter: var(--blur);
  border: 1px solid var(--glass-line);
  box-shadow: var(--shadow);
}
/* The table wants the width of the page; the fields of the form do not. */
.page form { max-width: 560px; }
.page label { display: block; margin: 12px 0; }
.page label input, .page label select { display: block; width: 100%; margin-top: 4px; }
.source { color: var(--muted); font-size: 12px; }
.note { color: var(--muted); }
.row { display: flex; gap: 8px; align-items: center; }

/* The answer of a try-out goes to a window of its own: the page does not move
   under the reader while the model is called. */
dialog {
  color: var(--text);
  background: var(--glass);
  backdrop-filter: var(--blur);
  -webkit-backdrop-filter: var(--blur);
  border: 1px solid var(--glass-line);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow);
  width: 80%;
  max-width: 640px;
  padding: 18px;
}
dialog::backdrop { background: rgba(0, 0, 0, 0.35); backdrop-filter: blur(6px); }
dialog .row { justify-content: space-between; margin-bottom: 10px; }
dialog .row.actions { justify-content: flex-start; flex-wrap: wrap; }
dialog pre { white-space: pre-wrap; margin: 0; font: inherit; }

input, select, button {
  font: inherit;
  color: var(--text);
  background: var(--field);
  border: 1px solid var(--edge);
  border-radius: var(--radius);
  padding: 7px 10px;
}
input:focus, select:focus, button:focus-visible {
  outline: none;
  border-color: var(--accent);
  box-shadow: 0 0 0 4px var(--accent-soft);
}
button { cursor: pointer; box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06); }
button:hover { border-color: var(--accent); }
button.primary {
  color: var(--on-accent);
  background: linear-gradient(135deg, #0a84ff, #0060df);
  border-color: transparent;
  box-shadow: 0 4px 14px rgba(0, 113, 227, 0.3);
}

code { font-family: ui-monospace, Menlo, monospace; }

table.models { width: 100%; border-collapse: collapse; margin: 12px 0 24px; }
table.models th, table.models td {
  text-align: left;
  padding: 8px 10px;
  border-bottom: 1px solid var(--edge);
  vertical-align: top;
}
table.models th { color: var(--muted); font-weight: 500; font-size: 12px; }
table.models td.actions { white-space: nowrap; }
table.models td.actions button { margin-right: 6px; }
table.models td.address { overflow-wrap: anywhere; }
table.models th button { font-size: 12px; padding: 3px 8px; }
table.models td.state { text-align: center; width: 56px; font-size: 15px; }
table.models td.state.ok { color: var(--ok); }
table.models td.state.bad { color: var(--err); }
table.models td.state.none { color: var(--muted); }
"""

PAGE = Template(
    """<!doctype html>
<html lang="$lang">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>$t_title</title>
<style>$style</style>
</head>
<body>
<main class="page">
  <h1>$t_models</h1>
  <p class="note">$t_intro_1<code id="config-path">$path</code>$t_intro_2</p>
  <p class="note" id="config-problem">$problem</p>

  <div class="row">
    <button type="button" id="families-open">$t_title_families</button>
    <span class="note">$t_families_hint</span>
  </div>

  <table class="models">
    <thead>
      <tr><th>$t_head_name</th><th>$t_head_model</th><th>$t_head_address</th><th>$t_head_key</th><th>$t_head_state</th>
        <th><button type="button" id="model-add" title="$t_title_add">$t_add</button></th></tr>
    </thead>
    <tbody>$rows</tbody>
  </table>

  <h1>$t_settings</h1>
  <form id="model-form" method="post">
    <input type="hidden" name="token" value="$token">
    <input type="hidden" id="model-old-name" name="old_name" value="">
    <label>$t_label_registry
      <input id="model-entry" name="name" value="" placeholder="$t_placeholder_registry">
      <small class="source">$t_hint_registry</small>
    </label>
    <label>$t_label_provider
      <select id="model-provider" name="provider">$providers</select>
      <small class="source">$t_hint_provider</small>
    </label>
    <label>$t_label_model
      <input id="model-name" name="model_name" value="$model" placeholder="gpt-4o">
      <small class="source">$t_hint_model</small>
    </label>
    <label>$t_label_mode
      <select id="model-mode" name="mode">$modes</select>
      <small class="source">$t_hint_mode</small>
    </label>
    <label>$t_label_base
      <input id="api-base" name="api_base" value="$api_base" placeholder="https://api.deepseek.com">
    </label>
    <label>$t_label_key
      <input id="api-key" name="api_key" type="password" value="" placeholder="$t_placeholder_key">
      <small id="model-key-source" class="source">$key</small>
      <small class="source">$t_hint_key</small>
    </label>
    <label>$t_label_retries
      <input id="max-retries" name="max_retries" type="number" min="0" max="20" value="$max_retries">
    </label>
    <label>$t_label_aliases
      <input id="aliases" name="litellm_config" value="$aliases" placeholder="$t_placeholder_aliases">
      <small class="source">$t_hint_aliases</small>
    </label>
    <p class="note">$t_note_rest</p>
    <div class="row">
      <button type="submit" class="primary" name="action" value="save">$t_save</button>
      <button type="button" id="model-test">$t_test</button>
      <span id="config-message" class="note">$message</span>
    </div>
    <p class="note">$t_note_test</p>
  </form>
</main>

<dialog id="model-dialog">
  <div class="row">
    <strong>$t_test</strong>
    <button type="button" id="model-dialog-close">$t_close</button>
  </div>
  <pre id="model-dialog-text"></pre>
</dialog>

<dialog id="families-dialog">
  <div class="row">
    <strong>$t_title_families</strong>
    <button type="button" id="families-close">$t_close</button>
  </div>
  <p class="note">$t_families_1<code>$families_path</code>$t_families_2</p>
  <form id="families-form" method="post">
    <input type="hidden" name="token" value="$token">
    <table class="models">
      <thead>
        <tr><th>$t_head_family</th><th>$t_head_vendor</th><th>$t_head_from</th><th></th></tr>
      </thead>
      <tbody>$families_rows</tbody>
    </table>
    <div class="row actions">
      <input id="family-name" name="family" value="" placeholder="$t_placeholder_family">
      <select id="family-provider" name="family_provider">$family_providers</select>
      <button type="submit" name="action" value="families-save">$t_save</button>
      <button type="submit" name="action" value="families-update">$t_update</button>
      <span class="note">$families_message</span>
    </div>
  </form>
</dialog>

<script>
/* The token of the page: the proof that a request comes from it. The requests
   that the page makes itself carry it; a page of another site cannot. */
const pageToken = "$token";

/* The number of retries a model has when nothing is said about it. */
const defaultRetries = "$default_retries";

/* The answer of a try-out has a window of its own: the table does not grow
   under it, and the page does not move while the model is called. */
function showResult(text) {
  document.getElementById("model-dialog-text").textContent = text;
  document.getElementById("model-dialog").showModal();
}

/* The state of a model: green when it answered, red when it did not, gray
   when nobody tried it out. The layer keeps the states; the page paints them. */
async function refreshStates() {
  const answer = await fetch("states");
  const known = await answer.json();
  for (const row of document.querySelectorAll("tbody tr")) {
    const cell = row.querySelector(".state");
    const ok = known[row.dataset.state];
    if (ok === undefined) {
      cell.textContent = "-";
      cell.className = "state none";
    } else {
      cell.textContent = ok ? "✔" : "×";
      cell.className = "state " + (ok ? "ok" : "bad");
    }
  }
}

document.getElementById("model-dialog-close").addEventListener("click", () => {
  document.getElementById("model-dialog").close();
});

/* The try-out calls the model: it takes seconds. The page asks for it on its
   own, so the browser waits for the answer and not for a whole page. */
document.getElementById("model-test").addEventListener("click", async () => {
  const form = document.getElementById("model-form");
  showResult("$t_js_testing");
  try {
    const answer = await fetch("test", {method: "POST", body: new URLSearchParams(new FormData(form))});
    showResult(await answer.text());
  } catch (error) {
    showResult("$t_js_error" + error);
  }
  refreshStates();
});

/* A new model: the form is emptied, so that a name can be written in it. */
document.getElementById("model-add").addEventListener("click", () => {
  const form = document.getElementById("model-form");
  form.reset();
  const field = (id, value) => { document.getElementById(id).value = value; };
  field("model-entry", "");
  field("model-old-name", "");
  field("model-name", "");
  field("model-provider", "");
  loadMode("");
  field("api-base", "");
  field("api-key", "");
  field("aliases", "");
  field("max-retries", defaultRetries);
  document.getElementById("config-message").textContent = "$t_js_new_model";
  document.getElementById("model-entry").focus();
  form.scrollIntoView({behavior: "smooth", block: "nearest"});
});

/* The mode belongs to a model: the mode of one model is not the mode of
   another one. The form shows the mode that is written down for the model it
   is about, and it sends a mode only when the user chose one for that model. */
const modeSelect = () => document.getElementById("model-mode");
const modeRows = new Map();
document.querySelectorAll("table.models tbody tr").forEach((row) => modeRows.set(row.dataset.name, row.dataset.mode));

let modeLoaded = "$mode_written";

function loadMode(value) {
  modeLoaded = value || "";
  modeSelect().value = modeLoaded;
}

document.getElementById("model-entry").addEventListener("input", () => {
  const name = document.getElementById("model-entry").value.trim();
  loadMode(modeRows.has(name) ? modeRows.get(name) : "");
});

document.getElementById("model-form").addEventListener("submit", () => {
  const select = modeSelect();
  if (select.value === modeLoaded) {
    /* An unchanged field is not a value: the mode that is written down stays. */
    select.name = "";
    select.disabled = true;
  }
});

/* A row of the table is a model: its own name, its own address, its own key. */
function fillForm(row) {
  const field = (id, value) => { document.getElementById(id).value = value; };
  field("model-entry", row.dataset.name);
  field("model-old-name", row.dataset.name);
  field("model-provider", row.dataset.provider);
  field("model-name", row.dataset.model);
  loadMode(row.dataset.mode);
  field("api-base", row.dataset.base);
  field("aliases", row.dataset.aliases);
  field("max-retries", row.dataset.retries);
  field("api-key", "");
}

async function testRow(row) {
  showResult("$t_js_testing");
  try {
    const answer = await fetch("test-row", {
      method: "POST",
      body: new URLSearchParams({name: row.dataset.name, token: pageToken}),
    });
    showResult(await answer.text());
  } catch (error) {
    showResult("$t_js_error" + error);
  }
  refreshStates();
}

async function removeModel(row) {
  await fetch("", {
    method: "POST",
    body: new URLSearchParams({action: "delete", name: row.dataset.name, token: pageToken}),
  });
  location.reload();
}

/* The relations of the families have a window of their own: the table of the
   models does not move under the reader. The query keeps the window open after
   a write: the page comes back, and the window is wanted again. */
function showFamilies() {
  history.replaceState(null, "", "?families=1");
  document.getElementById("families-dialog").showModal();
}

document.getElementById("families-open").addEventListener("click", showFamilies);

document.getElementById("families-close").addEventListener("click", () => {
  document.getElementById("families-dialog").close();
  history.replaceState(null, "", location.pathname);
});

/* A row of the relations is a family and its vendor: the form is filled in
   with them, so that the relation can be changed. */
function fillFamilies(row) {
  document.getElementById("family-name").value = row.dataset.family;
  document.getElementById("family-provider").value = row.dataset.vendor;
}

/* A relation is taken away: the one of the file is gone, and the one of the
   layer does not come back on its own. */
async function removeFamily(row) {
  await fetch("", {
    method: "POST",
    body: new URLSearchParams({action: "families-delete", family: row.dataset.family, token: pageToken}),
  });
  location.reload();
}

if (new URLSearchParams(location.search).get("families")) {
  document.getElementById("families-dialog").showModal();
}
</script>
</body>
</html>
"""
)


def _providers(selected: str, current: Settings, language: str) -> str:
    """The providers to choose from: the ones of the layer, and the ones that are in use.

    A provider that is not one of ours is still the one of the user: the field
    of the form must not lose it when a model is edited and saved.
    """
    names = {*PROVIDERS, selected}
    for entry_name, entry in (current.models or {}).items():
        names.add(split(str((entry or {}).get("model_name") or entry_name))[0])
    options = [f'<option value="">{text("none", language)}</option>']
    options += [
        f'<option value="{html.escape(name)}"{" selected" if name == selected else ""}>{html.escape(name)}</option>'
        for name in sorted(name for name in names if name)
    ]
    return "".join(options)


def _modes(selected: str, language: str) -> str:
    """The modes of a model: what it does, or what the layer thinks it does."""
    options = [
        f'<option value=""{" selected" if not selected else ""}>{text("mode_layer", language)}</option>'
    ]
    options += [
        f'<option value="{mode}"{" selected" if mode == selected else ""}>'
        f"{html.escape(text(MODE_CHOICES[mode], language))}</option>"
        for mode in MODES
    ]
    return "".join(options)


def _retries(given: object) -> str:
    """The number of retries of a model: what is written down, or the default."""
    if given is None or not str(given).strip():
        return str(DEFAULT_RETRIES)
    return str(given)


def _written_mode(current: Settings, form: dict[str, str]) -> str:
    """The mode that is written down for the model of the form.

    A model of the registry has a mode of its own; the model of the session has
    the mode of the session. A model that says nothing has no mode: the layer
    decides what it does, and the user may say it in the form.
    """
    name = form.get("name", "").strip()
    if name:
        entry = (current.models or {}).get(name) or {}
        return str(entry.get("mode") or "").strip()
    return str(current.mode or "").strip()


def _family_providers() -> str:
    """The vendors a family may belong to: the ones of the layer."""
    return "".join(f'<option value="{name}">{name}</option>' for name in sorted(PROVIDERS))


def _families_rows(language: str) -> str:
    """The relations of the families: what the layer uses, and where it comes from.

    A relation of the file of the user comes first: it is the one that is
    used, and the ones that come with the layer are the floor.
    """
    own = families.read()
    return "".join(
        f'<tr data-family="{html.escape(prefix)}" data-vendor="{html.escape(vendor)}">'
        f"<td><code>{html.escape(prefix)}</code></td><td>{html.escape(vendor)}</td>"
        f"<td>{text('from_file' if prefix in own else 'from_builtin', language)}</td>"
        '<td class="actions">'
        f'<button type="button" onclick="fillFamilies(this.closest(\'tr\'))">{text("edit", language)}</button>'
        f'<button type="button" onclick="removeFamily(this.closest(\'tr\'))">{text("delete", language)}</button>'
        "</td></tr>"
        for prefix, vendor in families.mapping().items()
    )


def _number(value: str) -> int | None:
    """A number of the form, when it is one."""
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def _state(value: bool | None) -> str:
    """The state of a model: green when it answered, red when it did not, gray when nobody tried."""
    if value is None:
        return '<td class="state none">-</td>'
    return f'<td class="state {"ok" if value else "bad"}">{"✔" if value else "×"}</td>'


def _row(fields: dict, language: str) -> str:
    """One row of the table: a model, its address, its key, and what one can do with it.

    A row that is not editable is the row of another program: the layer shows
    what it has selected, and it does not write the files of it.
    """
    editable = fields.get("editable", True)
    label = f"<code>{html.escape(fields['label'])}</code>"
    if fields.get("marker"):
        label += f' <span class="source">{html.escape(fields["marker"])}</span>'
    edit = (
        f'<button type="button" onclick="fillForm(this.closest(\'tr\'))">{text("edit", language)}</button>'
        if editable
        else ""
    )
    delete = (
        f'<button type="button" onclick="removeModel(this.closest(\'tr\'))">{text("delete", language)}</button>'
        if editable and fields["name"]
        else ""
    )
    return (
        f'<tr data-name="{html.escape(fields["name"])}" data-model="{html.escape(fields["model"])}"'
        f' data-provider="{html.escape(fields["provider"])}" data-base="{html.escape(fields["base"])}"'
        f' data-aliases="{html.escape(fields["aliases"])}" data-retries="{html.escape(fields["retries"])}"'
        f' data-mode="{html.escape(fields["mode"])}"'
        f' data-state="{html.escape(fields["state_key"])}">'
        f"<td>{label}</td>"
        f"<td>{html.escape(fields['shown'])}</td>"
        f'<td class="address">{html.escape(fields["address"]) or text("none", language)}</td>'
        f'<td title="{html.escape(fields["key"])}">{html.escape(fields["key_short"])}</td>'
        f"{_state(fields['state'])}"
        '<td class="actions">'
        f"{edit}"
        f'<button type="button" onclick="testRow(this.closest(\'tr\'))">{text("test", language)}</button>'
        f"{delete}"
        "</td></tr>"
    )


def _switcher_key(key: str, language: str) -> tuple[str, str]:
    """The key of an entry of cc-switch: whether it is set, and where it comes from."""
    if not key:
        return text("not_set", language), text("not_set", language)
    shown = f"{text('is_set', language)} ({hint(key)})"
    return f"{shown} {text('from', language)} {text('cc_switch', language)}", shown


def _switcher_row(entry: dict[str, str], language: str) -> str:
    """One row of cc-switch: the relay it has selected, and the client it is of.

    The row says where the parameters come from: the layer shows what
    cc-switch has selected, and it does not write the files of it.
    """
    client = str(entry.get("client") or "")
    model = str(entry.get("model_name") or "")
    provider, name = split(model)
    key = str(entry.get("api_key") or "")
    full, short = _switcher_key(key, language)
    return _row(
        {
            "name": f"cc-switch:{client}",
            "label": text("cc_switch", language),
            "marker": client,
            "shown": model,
            "model": name,
            "provider": provider,
            "base": str(entry.get("api_base") or ""),
            "address": str(entry.get("api_base") or ""),
            "aliases": "",
            "retries": "",
            "mode": "",
            "key": full,
            "key_short": short,
            "state": states().get(f"cc-switch:{client}"),
            "state_key": f"cc-switch:{client}",
            "editable": False,
        },
        language,
    )


def _switched_entry(name: str) -> dict[str, str]:
    """The entry of cc-switch that a row of the table is about."""
    if not name.startswith("cc-switch:"):
        return {}
    client = name.split(":", 1)[1]
    for entry in switched_entries():
        if str(entry.get("client") or "") == client:
            return entry
    return {}


def _configured(current: Settings) -> bool:
    """Whether the layer has a model of the session that is written down.

    The page is a page of configuration: a session model that is not written
    down is no model at all, and the table has nothing to say of it.
    """
    return bool(
        str(current.model_name or "").strip()
        or str(current.api_base or "").strip()
        or str(current.api_key or "").strip()
    )


def _rows(current: Settings, language: str) -> str:
    """The table of the models: the model of the session first, then the ones of the registry.

    The row of the session comes only when the session has a model that is
    written down: the page is a page of configuration, and a model that is not
    configured is no model. A row of the registry carries the fields of its
    entry: what is written down, not what it inherits, so that saving it does
    not write more than the user wrote. The rows of cc-switch carry what it
    has selected: they are read only.
    """
    provider, name = split(current.model_name)
    session = view(current.model_name, effective(current), "session")
    known = states()
    rows = []
    if _configured(current):
        label = str(current.model_name or "") or str(session.get("model_name") or "")
        rows.append(
            _row(
                {
                    "name": "",
                    "label": label,
                    "shown": label,
                    "model": name,
                    "provider": provider,
                    "base": current.api_base,
                    "address": str(session.get("api_base") or ""),
                    "aliases": current.litellm_config,
                    "retries": str(current.max_retries),
                    "mode": current.mode,
                    "key": key_text(session, language),
                    "key_short": key_hint_text(session, language),
                    "state": known.get(current.model_name),
                    "state_key": current.model_name,
                },
                language,
            )
        )
    rows += [_switcher_row(entry, language) for entry in switched_entries()]
    for entry_name in sorted(current.models or {}):
        entry = current.models[entry_name] or {}
        entry_provider, entry_model = split(str(entry.get("model_name") or entry_name))
        found = view(entry_name, effective_for(entry_name, current, entry), "registry")
        rows.append(
            _row(
                {
                    "name": entry_name,
                    "label": entry_name,
                    "shown": str(found.get("model_name") or entry_name),
                    "model": entry_model,
                    "provider": entry_provider,
                    "base": str(entry.get("api_base") or ""),
                    "address": str(found.get("api_base") or ""),
                    "aliases": str(entry.get("litellm_config") or ""),
                    "retries": _retries(entry.get("max_retries")),
                    "mode": str(entry.get("mode") or ""),
                    "key": key_text(found, language),
                    "key_short": key_hint_text(found, language),
                    "state": known.get(entry_name),
                    "state_key": entry_name,
                },
                language,
            )
        )
    return "".join(rows)


def _given(form: dict[str, str]) -> dict[str, str]:
    """The fields of the form that say something.

    An empty field is not a value: the setting that is written down stays.
    The page never takes a setting away with an empty field — the file of the
    settings is where a setting is taken away.
    """
    return {key: value for key, value in form.items() if str(value).strip()}


def _model_of(form: dict[str, str], saved: Settings) -> str:
    """The name of the model that the form says."""
    name = form.get("model_name", "").strip()
    if not name:
        return saved.model_name
    aliases = form.get("litellm_config", "").strip() or saved.litellm_config
    return join_name(form.get("provider", "").strip(), name, aliases)


def _another_vendor(given: str, base: str, saved: Settings) -> bool:
    """Whether the model of the form belongs to another vendor than the saved one.

    A secret belongs to its vendor: the key of the session does not follow the
    model to another vendor, and the key of an entry does not either. A vendor
    that is not known is not another vendor: the layer does not guess.
    """
    old = provider_of(saved.model_name, saved.api_base)
    new = provider_of(given, base)
    return bool(old) and bool(new) and old != new


def _entry(form: dict[str, str], saved: Settings, source: str = "") -> dict:
    """The fields of a model of the registry, as the form says them.

    An empty field is not a value: the field that is written down stays.
    A key belongs to its vendor: the key of a model of another vendor is not kept.

    The source is the name the model had when the form was filled in: a model
    that is renamed keeps what it was — its key above all — and is written down
    under its new name.
    """
    name = form.get("name", "").strip()
    entry = dict((saved.models or {}).get(source or name) or {})
    old_name = str(entry.get("model_name") or name)
    old_base = str(entry.get("api_base") or "")
    old_key = str(entry.get("api_key") or "")
    model = form.get("model_name", "").strip()
    aliases = form.get("litellm_config", "").strip() or saved.litellm_config
    provider = form.get("provider", "").strip()
    if model:
        entry["model_name"] = join_name(provider, model, aliases)
    for field in ("api_base", "api_key"):
        value = form.get(field, "").strip()
        if value:
            entry[field] = value
    if form.get("litellm_config", "").strip():
        entry["litellm_config"] = form["litellm_config"].strip()
    if "mode" in form:
        """The mode of the model of the form: the user chose one, or chose that the layer decides.

        A form without a mode says nothing about it: the mode that is written down stays.
        The mode of one model is not the mode of another one.
        """
        entry["mode"] = form["mode"].strip()
    retries = _number(form.get("max_retries", ""))
    if retries is not None:
        entry["max_retries"] = retries
    given = str(entry.get("model_name") or name)
    if old_key and entry.get("api_key") == old_key:
        old = provider_of(old_name, old_base)
        new = provider_of(given, str(entry.get("api_base") or ""))
        if old and new and old != new:
            """The model is of another vendor now: the key of the old vendor is not its key."""
            entry["api_key"] = ""
    return entry


def _settings(form: dict[str, str]) -> Settings:
    """The settings of the form on top of the settings that are written down.

    An empty field is not a value: the setting that is written down stays.
    The parameters of the model are carried along: the try-out must call the
    model as the agent calls it. The key of the session does not follow the
    model to another vendor: a secret belongs to its vendor.
    """
    saved = settings()
    aliases = form.get("litellm_config", "").strip() or saved.litellm_config
    retries = _number(form.get("max_retries", ""))
    base = form.get("api_base", "").strip() or saved.api_base
    given = _model_of(form, saved)
    key = form.get("api_key", "").strip()
    if not key:
        key = "" if _another_vendor(given, base, saved) else saved.api_key
    return Settings(
        model_name=given,
        model_kwargs=dict(saved.model_kwargs),
        api_base=base,
        api_key=key,
        litellm_config=aliases,
        reasoning_effort=saved.reasoning_effort,
        max_retries=saved.max_retries if retries is None else retries,
        set_cache_control=saved.set_cache_control,
        mode=form.get("mode", "").strip() or saved.mode,
        models=saved.models,
    )


class Handler(BaseHTTPRequestHandler):
    """The page: the settings of the model, and the state of the layer."""

    def do_GET(self) -> None:
        try:
            if self._route() == "/states":
                self._send(200, json.dumps(states()).encode(), "application/json")
                return
            self._page({}, "")
        except Exception as error:
            """The page says what went wrong: a traceback is no help to a user."""
            self._error({}, error)

    def do_POST(self) -> None:
        """Save the settings, or try them out. Trying writes nothing."""
        form: dict[str, str] = {}
        try:
            form = self._form()
            if not self._ours() or not (self._same_origin() or self._has_token(form)):
                self._send(403, self._refused().encode())
                return
            route = self._route()
            if route == "/test":
                self._try_out(form)
                return
            if route == "/test-row":
                self._try_out_row(form)
                return
            self._post(form)
        except Exception as error:
            """The page says what went wrong: a traceback is no help to a user."""
            self._error(form, error)

    def _route(self) -> str:
        """The path of the request, without the query."""
        return self.path.split("?")[0].rstrip("/") or "/"

    def _language(self) -> str:
        """The language of the reader: the one the browser asks for."""
        return language_of(self.headers.get("Accept-Language", "") or "")

    def _error(self, form: dict[str, str], error: Exception) -> None:
        """The page with the error on it, or the error alone when even that fails."""
        try:
            self._page(form, text("msg_error", self._language()).format(error=safe_error(error, self._secret())))
        except (BrokenPipeError, ConnectionAbortedError):
            """The browser is gone: there is nobody left to tell."""
        except Exception:
            self._send(500, f"error: {safe_error(error)}".encode())

    def _secret(self) -> str:
        """The key of the session: the error of the page may not show it."""
        try:
            return secret_of(settings())
        except Exception:
            """A file of settings that cannot be read has no key to hide."""
            return ""

    def _post(self, form: dict[str, str]) -> None:
        """The work of the page: write the settings down, or try them out."""
        language = self._language()
        if form.get("action") == "families-update":
            """The relations that come with the layer, in the file of the user:
            a relation of the file keeps its value, and nothing is taken away."""
            self._page({}, "", text("msg_updated", language).format(path=families.update()))
            return
        if form.get("action") == "families-save":
            self._page({}, "", self._save_family(form, language))
            return
        if form.get("action") == "families-delete":
            self._page({}, "", self._delete_family(form, language))
            return
        if form.get("action") == "test":
            self._try_out(form)
            return
        if form.get("action") == "delete":
            path = delete_model(form.get("name", "").strip())
            self._page({}, text("msg_taken", language).format(path=path))
            return
        name = form.get("name", "").strip()
        source = form.get("old_name", "").strip()
        if name:
            """A name in the registry: the model is one of the models of the layer."""
            entry = _entry(form, settings(), source)
            if not entry:
                """A model without a field is not a model: the page says so."""
                self._page({}, text("msg_no_model", language).format(name=name))
                return
            path = write_model(name, entry)
            if source and source != name:
                """The model was renamed: the name it had is taken away.

                The registry holds the configuration of the models; the name of
                a model is the label of it, and a label that is changed is
                changed — not copied under a second name.
                """
                delete_model(source)
            self._page({}, text("msg_saved", language).format(path=path))
            return
        saved = settings()
        payload = _given(form)
        payload.pop("old_name", None)
        """The name a model had is not a setting of the model of the session."""
        if "mode" in form:
            """The user chose a mode for the model of the session: it is written down.

            An empty mode is a choice too: the layer decides again what the model does.
            """
            payload["mode"] = form["mode"].strip()
        base = form.get("api_base", "").strip() or saved.api_base
        if "api_key" not in payload and _another_vendor(_model_of(form, saved), base, saved):
            """A secret belongs to its vendor: the key of the previous vendor is taken away."""
            payload["api_key"] = ""
        path = write(payload)
        self._page({}, text("msg_saved", language).format(path=path))

    def _save_family(self, form: dict[str, str], language: str) -> str:
        """One relation, written by the user: a new one, or one that is changed.

        A vendor that is not one of the layer is not a vendor: the layer does
        not guess.
        """
        prefix = form.get("family", "").strip()
        vendor = form.get("family_provider", "").strip()
        if not prefix:
            return text("msg_no_family", language)
        if vendor not in PROVIDERS:
            return text("msg_no_vendor", language).format(vendor=vendor)
        path = families.save(prefix, vendor)
        return text("msg_family_saved", language).format(family=prefix, vendor=vendor, path=path)

    def _delete_family(self, form: dict[str, str], language: str) -> str:
        """One relation, taken away by the user."""
        prefix = form.get("family", "").strip()
        if not prefix:
            return text("msg_no_take", language)
        return text("msg_family_taken", language).format(family=prefix, path=families.delete(prefix))

    def _try_out(self, form: dict[str, str]) -> None:
        """The try-out of the model, on its own: the report of it, as text.

        The call takes seconds. The page asks for it without waiting for the
        whole page, so the browser does not give up on it. The state of the
        model is written down, so that the table says whether it answered.
        """
        load_env()
        saved = settings()
        name = form.get("name", "").strip()
        current = _settings(form)
        key = name or current.model_name
        try:
            resolved = effective_for(name, saved, _entry(form, saved)) if name else effective(current)
            report = test_connection(resolved)
            set_state(key, bool(report.get("ok")))
            answer = report_text(report, self._language())
        except Exception as error:
            set_state(key, False)
            answer = text("msg_error", self._language()).format(error=safe_error(error, secret_of(current)))
        self._send(200, answer.encode(), "text/plain; charset=utf-8")

    def _try_out_row(self, form: dict[str, str]) -> None:
        """The try-out of a model of the table, as it is written down."""
        load_env()
        saved = settings()
        name = form.get("name", "").strip()
        entry = (saved.models or {}).get(name) or {}
        key = name or saved.model_name
        try:
            switched = _switched_entry(name)
            if switched:
                """A row of cc-switch: the call goes to the relay it has selected."""
                resolved = effective_for(
                    name,
                    saved,
                    {
                        "model_name": switched.get("model_name") or "",
                        "api_base": switched.get("api_base") or "",
                        "api_key": switched.get("api_key") or "",
                    },
                )
            else:
                resolved = effective_for(name, saved, entry) if name else effective(saved)
            report = test_connection(resolved)
            set_state(key, bool(report.get("ok")))
            answer = report_text(report, self._language())
        except Exception as error:
            set_state(key, False)
            answer = text("msg_error", self._language()).format(error=safe_error(error, secret_of(saved)))
        self._send(200, answer.encode(), "text/plain; charset=utf-8")

    def _form(self) -> dict[str, str]:
        """The fields of the form, as they are sent.

        A length that is not a number is no length, and a body that is not
        readable is no body: the answer of the page is better than a traceback.
        """
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except (TypeError, ValueError):
            length = 0
        body = self.rfile.read(length).decode("utf-8", errors="replace") if length > 0 else ""
        return {key: values[0] for key, values in parse_qs(body, keep_blank_values=True).items()}

    def _bound_host(self) -> str:
        """The address the page listens on: a request that names it is ours."""
        address = getattr(self.server, "server_address", None) or ()
        host = str(address[0]).lower() if address else ""
        return "" if host in ("", "0.0.0.0", "::") else host

    def _has_token(self, form: dict[str, str]) -> bool:
        """Whether the request carries the token of the page of this process.

        The page is the only thing that knows the token: a page of another site
        cannot read the page of the user. A request that carries it is the
        page of the user, whatever origin it says — a browser that shows the
        page in a window of its own has no origin to say.
        """
        return secrets.compare_digest(str(form.get("token") or ""), TOKEN)

    def _refused(self) -> str:
        """What a refused request is told: the page of another site, and what it said."""
        return (
            "the page does not take requests from another site"
            f" (host: {self.headers.get('Host') or '-'}, origin: {self.headers.get('Origin') or '-'})"
        )

    def _ours(self) -> bool:
        """Whether the request names this machine: the host of it is one of ours.

        A name that points here by a rebound DNS is not the page of the user,
        whatever origin it says and whatever token it carries.
        """
        name = _host_of(self.headers.get("Host") or "")
        return _is_local(name) or name == self._bound_host()

    def _same_origin(self) -> bool:
        """Whether the request comes from this page.

        The page writes a key to a file: a page of another site must not be
        able to send it there. The origin of the request is compared with the
        host of it: the page of the user and the page of another site do not
        have the same origin.
        """
        host = self.headers.get("Host") or ""
        origin = self.headers.get("Origin")
        if not origin:
            return True
        return origin in (f"http://{host}", f"https://{host}")

    def _page(self, form: dict[str, str], message: str, families_message: str = "") -> None:
        """The page: the form, filled in, with the key it uses."""
        load_env()
        """The keys of the models are in the environment of the user: the page finds them."""
        language = self._language()
        current = _settings(form)
        provider, name = split(current.model_name)
        report = status(current)
        words = {f"t_{key}": text(key, language) for key in TEXT}
        body = PAGE.safe_substitute(
            lang=language,
            style=STYLE,
            token=TOKEN,
            path=html.escape(str(settings_path())),
            message=html.escape(message),
            problem=html.escape(config.problem()),
            rows=_rows(current, language),
            providers=_providers(provider, current, language),
            modes=_modes(_written_mode(current, form), language),
            mode_written=_written_mode(current, form),
            default_retries=str(DEFAULT_RETRIES),
            model=html.escape(name),
            api_base=html.escape(current.api_base),
            key=html.escape(key_text(report["model"], language)),
            aliases=html.escape(current.litellm_config),
            max_retries=html.escape(str(current.max_retries)),
            families_rows=_families_rows(language),
            families_path=html.escape(str(families.families_path())),
            family_providers=_family_providers(),
            families_message=html.escape(families_message),
            **words,
        ).encode("utf-8")
        self._send(200, body)

    def _send(self, code: int, body: bytes, content_type: str = "text/html; charset=utf-8") -> None:
        try:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Frame-Options", "DENY")
            """The page writes the settings of the user: no other site frames it."""
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
            """The page carries the token of this process: a kept page is a page of another one."""
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionAbortedError):
            """The browser is gone: there is nobody left to answer."""

    def log_message(self, format: str, *args) -> None:
        """The page is quiet: the settings are what the visitor came for."""


def address_of(server) -> str:
    """The address of the page: the one that is bound, not the one that was asked for.

    A port of zero is a port that the system chooses: the address that is
    printed is the one a browser may open.
    """
    host, port = server.server_address[:2]
    return f"http://{host}:{port}"


def serve(host: str = "127.0.0.1", port: int = 8766) -> None:
    """The page, until the user stops it."""
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"model-access: {address_of(server)}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("model-access: stopped")
    finally:
        server.server_close()
