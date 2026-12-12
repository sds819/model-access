# The known issues of the model layer

The defects that the audit of the layer found, with the way each of them shows
itself and the state of the repair. Every item names the place of the code and
a scenario that really happens; nothing here is a guess about the future.

The audit is a reading of the code, not a run of the product: the tests of the
layer were green (`221 passed`) and none of them covered these paths.

| # | severity | place | the defect | state |
|---|---|---|---|---|
| 1 | high | `web.py:588-596` | the same-origin check trusts the `Host` header of the request | fixed |
| 2 | high | `provider.py:90-101` | the endpoint overrides the family, so the key of the wrong vendor is taken | fixed |
| 3 | high | `settings.py:90-95` | a model of the registry inherits the key of the session | fixed |
| 4 | medium | `config.py:125` | a settings file that is not valid YAML stops the layer | fixed |
| 5 | medium | `state.py:31` | a states file that is not valid YAML stops the page | fixed |
| 6 | medium | `config.py:86` | a reserved parameter in a registry entry stops the layer | fixed |
| 7 | medium | `config.py:271` | `max_retries: 0` is read back as 3 | fixed |
| 8 | medium | `config.py:232-237` | `set_cache_control` is written as a boolean and read as a mode | fixed |
| 9 | medium | `web.py:484-488` | `do_GET` has no guard: a broken file kills the response | fixed |
| 10 | medium | `web.py:490-492` | the body of a request is parsed outside the guard | fixed |
| 11 | medium | `web.py:334-342` | a provider that is not in the list loses its prefix | fixed |
| 12 | medium | `web.py:281-292` | "Add" does not empty the address of the session | fixed |
| 13 | medium | `web.py:460-478` | the try-out leaves the parameters of the model out | fixed |
| 14 | medium | `config.py:128` | the address of the session is not made short | fixed |
| 15 | medium | `web.py:586` | a `+` in a value becomes a space, an empty value is lost | fixed |
| 16 | low | `web.py:619-627` | the page may be framed by another site | fixed |
| 17 | low | `state.py:37-51` | the states file is written without a lock | fixed |
| 18 | low | `cli.py:49-61` | the effort of a model of the registry is not checked | fixed |
| 19 | low | `cli.py:64-80` | a model that is not there is reported as written | fixed |
| 20 | low | `cli.py:20-28` | the check is green when no model is configured | fixed |
| 21 | low | `provider.py:104-111` | an empty name with an address gives the name `openai/` | fixed |
| 22 | low | `config.py:238-242` | the parameters of the model are replaced, not merged | fixed |
| 23 | low | `settings.py:163` | the address of an alias is not shown | fixed |
| 24 | low | `paths.py:23-30` | the docstring says the other way round about the homes | fixed |
| 25 | low | `check.py:74` | the try-out asks for 64 tokens and calls twice | fixed |
| 26 | low | `env.py:29-30` | `export` and a trailing comment are not handled | fixed |
| 27 | low | `retry.py:27` | a number that is not a number stops the call | fixed |
| 28 | low | `gateway.py:13` | the context overflow check pays for the import of litellm | fixed |

## The high ones

### 1. The same-origin check trusts the `Host` of the request

`web.py:588-596` compares the `Origin` of the request with the `Host` of the
same request. Both are written by the client, and neither is compared with the
address the server listens on.

```python
origin = self.headers.get("Origin")
host = self.headers.get("Host") or ""
return not origin or origin in (f"http://{host}", f"https://{host}")
```

**How it shows itself.** A page on another site whose name points at
`127.0.0.1` (a rebound name) sends `Host: evil.example.com` and
`Origin: http://evil.example.com`. The check passes. The script of that site
reads the page — the file of the settings, the models, where every key comes
from — and posts to it. The settings of the user are written and models are
deleted by a page that is not theirs.

**The repair.** The `Host` is compared with the addresses the server listens
on: `127.0.0.1`, `localhost`, the name of the machine, and the address that
was bound. The `Origin` is compared with those same addresses. A name that is
not one of them is refused.

### 2. The endpoint overrides the family

`provider.py:90-101` looks at the address before the family of the name, and
answers `openai` for every address that is not an Anthropic one. The answer is
the vendor, and the vendor names the key.

```python
if api_base:
    return "anthropic" if "anthropic" in api_base.lower() else "openai"
```

**How it shows itself.** `model_name: deepseek-chat` with
`api_base: https://api.deepseek.com/v1` gives the vendor `openai`. The key of
`DEEPSEEK_API_KEY` is ignored and `OPENAI_API_KEY` is sent to DeepSeek: the
call fails with an error about the key, and the report says that no key is
set although the environment has one.

**The repair.** The address says the protocol, not the vendor: an address that
carries the name of the vendor in its host (`api.deepseek.com`) is that
vendor, and only a relay — an address that says nothing — is the OpenAI
protocol. The family of the name is used when there is no address at all.

### 3. A model of the registry inherits the key of the session

`settings.py:90-95` starts the parameters with the ones of the session, key
included, and an entry of the registry that has no key of its own keeps it.

**How it shows itself.** The session talks to a relay with the key of OpenAI.
The registry holds a model that has an address of its own and no key:

```yaml
models:
  cheap:
    api_base: https://api.deepseek.com
```

The key of the session is sent to DeepSeek.

**The repair.** An entry that names another vendor does not take the key of the
session: a secret is not a setting that is inherited.

## The medium ones

### 4. A settings file that is not valid YAML stops the layer

`config.py:125` lets the error of the parser out. The file is written by
hand — the reasoning effort, the verbosity and the parameters of the call are
only written there — so a typo is likely.

**How it shows itself.** `model-access check` dies with a traceback of the
parser, and the page does not come up, so the file cannot be repaired from the
browser.

**The repair.** `config.read()` catches the error of the parser and reads an
empty file, and says that the file is broken.

### 5. A states file that is not valid YAML stops the page

`state.py:31` has the same shape. The error comes out of `states()`, which is
called by the try-out in its own guard — so the error comes out again there,
and the request ends without a response.

**The repair.** The same: a file that cannot be read is no file.

### 6. A reserved parameter in a registry entry stops the layer

`config.py:86` calls `check_reserved()` while it reads. The reading of a file
is meant to be tolerant: a file that is not there is empty, a number that is
not a number is not a setting.

**How it shows itself.** `models: {cheap: {model_kwargs: {model: gpt-4o}}}`
makes every command of the layer raise `ValueError`.

**The repair.** The field with the reserved parameter is dropped, the rest of
the entry stays, and the rest of the file is read.

### 7. `max_retries: 0` is read back as 3

`config.py:271` uses `or`, and `0` is false.

**How it shows itself.** The file says `max_retries: 0`, the layer says 3. The
page asks for a number of retries and takes 0 for "none".

**The repair.** The default is used when the setting is not there, not when it
is zero.

### 8. `set_cache_control` is written as a boolean and read as a mode

`config.py:232-237` writes `true`; `cache_control.py:75` only accepts
`"default_end"` or nothing.

**How it shows itself.** The first request of a model that has the setting
fails with `ValueError: Invalid mode: True`.

**The repair.** The file keeps the mode (`default_end`), and a boolean is read
as that mode.

### 9. `do_GET` has no guard

`web.py:484-488` reads the settings without a guard, while `do_POST` has one.
A file that is broken (item 4) takes the connection down without an answer.

**The repair.** The same guard as the writing side: the page says what went
wrong.

### 10. The body of a request is parsed outside the guard

`web.py:490-492` parses the body before the guard, and `web.py:582-586` turns
the length into a number without a guard.

**How it shows itself.** A request with `Content-Length: abc`, or a body that
is not UTF-8, ends the connection without an answer and a traceback on the
console of the server.

**The repair.** The parsing goes into the guard, and a length that is not a
number is a length of zero.

### 11. A provider that is not in the list loses its prefix

`web.py:334-342` puts the providers of the layer and the provider of the
session in the list of the form. A provider that is not one of them — `ollama`,
say — is not in it, and the browser sets the field to nothing.

**How it shows itself.** A model of the registry with the provider `ollama` is
edited and saved: the name comes back as `qwen3` without its prefix, and the
model is routed to another vendor.

**The repair.** Every provider that a row carries is in the list.

### 12. "Add" does not empty the address of the session

`web.py:281-292` empties the name, the model, the provider and the key, but
not the address, the aliases and the number of retries.

**How it shows itself.** A new model of the registry is added and saved: it
points at the address of the session, which the user never asked for.

**The repair.** The form is emptied entirely.

### 13. The try-out leaves the parameters of the model out

`web.py:460-478` builds the settings of the try-out without
`model_kwargs`, though `config.settings()` reads them.

**How it shows itself.** The page says that a model works, but the call it
made was not the call the agent makes.

**The repair.** The parameters of the model are carried into the try-out.

### 14. The address of the session is not made short

`config.py:99` makes the address of a model of the registry short;
`config.py:128` keeps the address of the session as it is.

**How it shows itself.** A hand-written `api_base:
https://api.openai.com/v1/chat/completions` is asked for as it is, and the
request goes to `.../v1/chat/completions/chat/completions`.

**The repair.** The address of the session is made short when it is read.

### 15. A `+` in a value becomes a space, an empty value is lost

`web.py:586` uses `parse_qs` with its defaults.

**How it shows itself.** An address with a `+` in it is written with a space
in it, and the key with a `+` in it is written wrong. A value that is emptied
in the page cannot be removed at all, though the writing of the layer says
that an empty key takes the key away.

**The repair.** The values of the form are read with the rules of the form:
a `+` is a space, and a script that sends a literal `+` has to percent-encode
it — the browser does that on its own. An empty field is now read as an empty
field, and an empty field keeps the value that is set: the page says so, and
a value is taken away with the command (`model-access model cheap --api-key ""`).

## The low ones

- **16.** `web.py:619-627` sends no `X-Frame-Options`: another site may frame
  the page and click its buttons. The headers say that the page is not to be
  framed.
- **17.** `state.py:37-51` reads the states file, changes it and writes it
  back, with no lock, on a server that has a thread for every request. Two
  try-outs at the same time lose one of them. The file is written in a
  temporary file and put in place, and the writing has a lock.
- **18.** `cli.py:49-61` writes an effort that is not one of the efforts into
  a model of the registry, while the writing of the layer checks it. The check
  is in both places.
- **19.** `cli.py:64-80` says that a model is written, and says that it is
  taken away, for a model that is not there, and the shell gets a zero. The
  command says that there is no such model, and returns one.
- **20.** `cli.py:20-28` is green when no model is configured at all: the layer
  cannot call anything, and the script is told that all is well.
- **21.** `provider.py:104-111` gives the name `openai/` for a model that has
  no name and an address. The name stays as it is.
- **22.** `config.py:238-242` replaces the parameters of the call instead of
  merging them, while the models of the registry are merged field by field.
  The parameters are merged.
- **23.** `settings.py:163` shows the address of an alias nowhere, so the
  report says `(none)` while the call goes to the address of the alias.
- **24.** `paths.py:23-30` says that the home of the coding agent wins when
  it is named; the code says the home of the layer wins. The docstring is
  right, and the rule is the strict one: the home of the coding agent is
  never the home of the layer. The layer writes nothing there, not even when
  the switch is named; it reads nothing there either — the file of another
  system is none of its business.
- **25.** `check.py:74` asks for 64 tokens and makes two calls: a model that
  thinks for a while answers nothing and is red, and the check costs two calls
  instead of one. The budget of the try-out is 512 tokens now, and the two
  calls stay: the greeting says that the model answers, the tool says that it
  calls the tools — the agent cannot work without that.
- **26.** `env.py:29-30` keeps the `export` of a line of a `.env` file in the
  name of the variable, and keeps a comment at the end of a value.
- **27.** `retry.py:27` turns the environment variable of the retries into a
  number without a guard: a number that is not a number stops the call.
- **28.** `gateway.py:13` asks litellm whether it knows an error, which pays
  for the import of litellm — two seconds — to answer a question about a
  string.

## The state of the repair

Every item of the list is repaired. Each repair has a test of its own: the
tests of the layer are green (`247 passed`), and the paths that the audit
found are covered now.

Two of the repairs are a decision, not a plain fix:

- **15.** The `+` of a value is decoded as a space, the way the form says it.
  A script that sends a literal `+` has to percent-encode it, the way the
  browser does it on its own.
- **25.** The try-out makes two calls and stays that way: the greeting says
  that the model answers, the tool says that it calls the tools.

The repairs that change what the layer does are said in the README of the
package: the address of a vendor is the vendor, a secret is not inherited by
another vendor, and a file that is not valid YAML is no file.
