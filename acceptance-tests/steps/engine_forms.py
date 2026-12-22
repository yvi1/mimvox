"""Steps on the text the engine gives each speech model."""

from behave import given, then, when

from support.engine_forms import prepare_for_each_model, unequal_forms
from support.languages import LANGUAGE_CODES


@given("the text's language is {language}")
def text_language_is(context, language):
    context.text_language = LANGUAGE_CODES[language]


@when('the engine prepares "{plus}" and "{acute}" for each speech model')
def engine_prepares_for_each_speech_model(context, plus, acute):
    context.prepared = prepare_for_each_model([plus, acute], context.text_language)


@then("each speech model gets the same text for both")
def each_speech_model_gets_the_same_text(context):
    problems = unequal_forms(context.prepared)
    assert not problems, "\n".join(problems)
