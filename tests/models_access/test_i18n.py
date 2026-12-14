"""The language of the page: the one the browser asks for."""

from models_access.i18n import LANGUAGES, TEXT, language_of, text


def test_the_browser_asks_for_the_language_it_reads():
    assert language_of("zh-CN,zh;q=0.9,en;q=0.8") == "zh"
    assert language_of("en-US,en;q=0.9") == "en"
    assert language_of("zh") == "zh"


def test_the_best_language_of_the_browser_wins():
    """The browser may put the language it likes first, or in the weights."""
    assert language_of("en;q=0.5,zh-CN;q=0.9") == "zh"
    assert language_of("fr;q=1.0,zh-CN;q=0.8") == "zh"
    """A language the page is not written in is passed over."""


def test_a_browser_that_asks_for_no_language_gets_english():
    assert language_of("") == "en"
    assert language_of("fr-FR,fr;q=0.9") == "en"


def test_every_word_of_the_page_is_in_every_language():
    for key, words in TEXT.items():
        for language in LANGUAGES:
            assert words.get(language), f"the word '{key}' is not in {language}"


def test_a_word_that_is_not_there_shows_its_own_name():
    assert text("no_such_word") == "no_such_word"


def test_a_word_falls_back_to_english():
    assert text("models", "fr") == "Models"
