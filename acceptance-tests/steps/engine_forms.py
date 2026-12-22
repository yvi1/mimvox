"""Steps on the text the engine gives each speech model."""

from behave import given

from support.languages import LANGUAGE_CODES


@given("the text's language is {language}")
def text_language_is(context, language):
    context.text_language = LANGUAGE_CODES[language]
