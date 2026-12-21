"""The language of the page: the one the browser asks for.

The page is written in English and in Chinese. The browser says which of them
it reads: the first language it knows is the one the page is in. A browser
that asks for neither gets English.
"""

LANGUAGES = ("en", "zh")
"""The languages the page is written in."""

TEXT = {
    "title": {"en": "model-access — settings", "zh": "model-access — 设置"},
    "models": {"en": "Models", "zh": "模型"},
    "settings": {"en": "Settings", "zh": "设置"},
    "intro_1": {
        "en": "The settings are written to the configuration file of the layer (",
        "zh": "设置写在层自己的配置文件里（",
    },
    "intro_2": {
        "en": "). The coding agent reads them from there. A key is never shown: only whether there is one, "
        "and where it comes from. The state of a model is the answer of the last try-out: green when it "
        "answered, red when it did not, gray when nobody tried it out.",
        "zh": "）。编码代理从那里读它们。密钥从不显示：只说有没有、来自哪里。模型的状态是上次试跑的回答："
        "答了是绿色，没答是红色，没人试过是灰色。",
    },
    "head_name": {"en": "Name", "zh": "名字"},
    "head_model": {"en": "Model", "zh": "模型"},
    "head_address": {"en": "Address", "zh": "地址"},
    "head_key": {"en": "Key", "zh": "密钥"},
    "head_state": {"en": "State", "zh": "状态"},
    "add": {"en": "Add", "zh": "新增"},
    "edit": {"en": "Edit", "zh": "编辑"},
    "delete": {"en": "Delete", "zh": "删除"},
    "test": {"en": "Test", "zh": "试跑"},
    "save": {"en": "Save", "zh": "保存"},
    "close": {"en": "Close", "zh": "关闭"},
    "update": {"en": "Update to the latest", "zh": "更新到最新"},
    "label_registry": {"en": "Name in the registry", "zh": "注册表里的名字"},
    "placeholder_registry": {"en": "the name the routing uses", "zh": "路由用的名字"},
    "hint_registry": {
        "en": "the name of a model of the registry. A name that is not written down yet is a new model.",
        "zh": "注册表里一个模型的名字。还没有写下来的名字是注册表里的新模型。",
    },
    "label_provider": {"en": "Provider", "zh": "厂商"},
    "hint_provider": {
        "en": "the provider of the model; the backend puts it in front of the name",
        "zh": "模型的厂商；后端会把它放在名字前面",
    },
    "label_model": {"en": "Model name", "zh": "模型名"},
    "hint_model": {
        "en": "the name of the model on its own, without the provider",
        "zh": "模型自己的名字，不带厂商",
    },
    "label_base": {"en": "API base", "zh": "API 地址"},
    "label_key": {"en": "API key", "zh": "API 密钥"},
    "placeholder_key": {"en": "the key that is set", "zh": "已设置的密钥"},
    "hint_key": {"en": "an empty field keeps the key that is set", "zh": "空字段保留已设置的密钥"},
    "label_retries": {"en": "Max retries", "zh": "最多重试"},
    "label_mode": {"en": "Mode", "zh": "模式"},
    "hint_mode": {
        "en": "what the model does: it chats, it embeds, it reranks",
        "zh": "模型做什么：聊天、嵌入、重排",
    },
    "mode_chat": {"en": "it chats", "zh": "聊天"},
    "mode_embedding_choice": {"en": "it embeds", "zh": "嵌入"},
    "mode_rerank_choice": {"en": "it reranks", "zh": "重排"},
    "mode_layer": {"en": "the layer decides", "zh": "由层来判断"},
    "label_aliases": {"en": "Aliases", "zh": "别名文件"},
    "placeholder_aliases": {"en": "the file of the aliases", "zh": "别名文件"},
    "hint_aliases": {"en": "the file of the aliases of the models", "zh": "模型的别名文件"},
    "note_rest": {
        "en": "The rest of the model — the reasoning, the verbosity, the cache control — is written in "
        "the configuration file. An empty field is not a value: the setting that is written down stays. "
        "A setting is taken away in the configuration file.",
        "zh": "模型的其余部分——推理强度、输出详略、缓存控制——写在配置文件里。空字段不是一个值：写下来的"
        "设置保持原样。设置只能在配置文件里去掉。",
    },
    "note_test": {
        "en": "The test tries the settings of this form out. It writes nothing, and the key it uses is "
        "the one that is set.",
        "zh": "试跑用的是这个表单里的设置。它不写任何东西，用的密钥就是已设置的那个。",
    },
    "none": {"en": "(none)", "zh": "（无）"},
    "families_hint": {
        "en": "the families of the models, and the vendor of each one",
        "zh": "模型的家族，以及各自的厂商",
    },
    "title_add": {"en": "add a model to the registry", "zh": "往注册表里加一个模型"},
    "js_testing": {"en": "testing...", "zh": "试跑中……"},
    "js_error": {"en": "error: ", "zh": "错误："},
    "js_new_model": {
        "en": "a new model: give it a name and save it",
        "zh": "新模型：给它起个名字再保存",
    },
    "title_families": {"en": "Family relations", "zh": "家族关系"},
    "families_1": {
        "en": "The family is the beginning of the name of a model; it says the vendor. The relations of "
        "the file of the layer (",
        "zh": "家族是模型名字的开头，它说明厂商。层自己文件里的关系（",
    },
    "families_2": {
        "en": ") win over the ones that come with it, and the ones that come with it are the floor: a "
        "relation is never taken away. A relation that is taken away is written down with no vendor, and "
        "it comes back with Update to the latest.",
        "zh": "）赢过随包带来的那些，而随包带来的那些是兜底：一条关系都不会被删掉。被删掉的关系会写成"
        "没有厂商，它随着「更新到最新」回来。",
    },
    "head_family": {"en": "Family", "zh": "家族"},
    "head_vendor": {"en": "Vendor", "zh": "厂商"},
    "head_from": {"en": "From", "zh": "来自"},
    "placeholder_family": {"en": "the family, e.g. qwen", "zh": "家族，例如 qwen"},
    "from_file": {"en": "file", "zh": "文件"},
    "from_builtin": {"en": "built-in", "zh": "内置"},
    "msg_saved": {"en": "saved: {path}", "zh": "已保存：{path}"},
    "msg_updated": {"en": "updated: {path}", "zh": "已更新：{path}"},
    "msg_taken": {"en": "taken away: {path}", "zh": "已删除：{path}"},
    "msg_family_saved": {
        "en": "saved: {family} is a {vendor} ({path})",
        "zh": "已保存：{family} 属于 {vendor}（{path}）",
    },
    "msg_family_taken": {"en": "taken away: {family} ({path})", "zh": "已删除：{family}（{path}）"},
    "msg_no_family": {"en": "nothing to save: the family has no name", "zh": "没有保存：家族没有名字"},
    "msg_no_model": {
        "en": "nothing to save: the model '{name}' has no fields",
        "zh": "没有保存：模型「{name}」没有字段",
    },
    "msg_no_name": {
        "en": "nothing to save: the model has no name in the registry",
        "zh": "没有保存：模型在注册表里没有名字",
    },
    "msg_no_test": {
        "en": "nothing to try out: the form has no model",
        "zh": "没有试跑：表单里没有模型",
    },
    "msg_no_take": {"en": "nothing to take away: the family has no name", "zh": "没有删除：家族没有名字"},
    "msg_no_vendor": {
        "en": "nothing to save: '{vendor}' is not a vendor of the layer",
        "zh": "没有保存：「{vendor}」不是层里的厂商",
    },
    "msg_error": {"en": "error: {error}", "zh": "错误：{error}"},
    "not_set": {"en": "not set", "zh": "未设置"},
    "the_settings": {"en": "the settings", "zh": "设置"},
    "the_environment": {"en": "the environment", "zh": "环境"},
    "cc_switch": {"en": "cc-switch", "zh": "cc-switch"},
    # The program that switches the relay of a client: its rows are read only.
    "is_set": {"en": "set", "zh": "已设置"},
    "from": {"en": "from", "zh": "来自"},
    "model": {"en": "model", "zh": "模型"},
    "provider": {"en": "provider", "zh": "厂商"},
    "api_base": {"en": "api base", "zh": "api 地址"},
    "api_key": {"en": "api key", "zh": "api 密钥"},
    "query": {"en": "query", "zh": "提问"},
    "error": {"en": "error", "zh": "错误"},
    "answer": {"en": "answer", "zh": "回答"},
    "latency": {"en": "latency", "zh": "耗时"},
    "cost": {"en": "cost", "zh": "花费"},
    "tools": {"en": "tools", "zh": "工具"},
    "tools_ok": {"en": "the model calls the tools", "zh": "模型会调用工具"},
    "tools_not_checked": {"en": "not checked", "zh": "没有检查"},
    "no_answer": {"en": "(the model did not answer)", "zh": "（模型没有回答）"},
    "does_not_answer": {"en": "the model does not answer", "zh": "模型不会回答"},
    "answer_vectors": {"en": "{count} vectors, {size} dimensions", "zh": "{count} 个向量，每个 {size} 维"},
    "answer_rerank": {"en": "{count} documents, the best one first", "zh": "{count} 篇文档，最好的在前"},
    "mode_embedding": {"en": "it embeds the texts", "zh": "它把文本变成向量"},
    "mode_rerank": {"en": "it ranks the documents", "zh": "它给文档排序"},
    "mode_other": {"en": "it is a {mode} model", "zh": "它是一个 {mode} 模型"},
    "aliases_file": {"en": "aliases file", "zh": "别名文件"},
}
"""The words of the page: every language the page is written in."""


def language_of(header: str) -> str:
    """The language of the reader: the first one the browser asks for.

    The browser sends the languages it reads, the best one first. A language
    the page is not written in is passed over, and a browser that asks for
    none of them gets English.
    """
    choices: list[tuple[float, str]] = []
    for part in header.split(","):
        code, _, params = part.strip().partition(";")
        weight = 1.0
        for param in params.split(";"):
            name, _, value = param.partition("=")
            if name.strip() == "q":
                try:
                    weight = float(value)
                except ValueError:
                    weight = 0.0
        choices.append((weight, code.strip().lower()))
    for _, code in sorted(choices, reverse=True):
        if code.split("-")[0] in LANGUAGES:
            return code.split("-")[0]
    return "en"


def text(key: str, language: str = "en") -> str:
    """The words of the page, in the language of the reader.

    A word that is not translated falls back to English, and a word that is not
    there at all shows its own name.
    """
    words = TEXT.get(key) or {}
    return words.get(language) or words.get("en") or key
