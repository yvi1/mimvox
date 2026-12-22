"""Steps on the Speak screen's language and text box."""

from behave import given, then


@given("the Speak language is {language}")
def speak_language_is(context, language):
    context.speak.choose_language(language)
    shown = context.speak.language()
    assert shown == language, f"Speak shows {shown}, not {language}"


@given('the text box holds "{text}"')
def text_box_holds(context, text):
    context.speak.write(text)
    stored = context.speak.stored_text()
    assert stored == text, f'the text box holds "{stored}", not "{text}"'


# Two exact texts, not a `{state}`, which would also take "greyed out".
@then("the stress button is shown")
def stress_button_is_shown(context):
    assert context.speak.has_stress_button(), "the text box head has no stress button"


@then("the stress button is hidden")
def stress_button_is_hidden(context):
    assert not context.speak.has_stress_button(), "the text box head shows the stress button"


@then('the text box shows "{text}"')
def text_box_shows(context, text):
    shown = context.speak.shown_text()
    assert shown is not None, "the screen has no text box"
    assert shown == text, f'the text box shows "{shown}", not "{text}"'


@then('the stored text is "{text}"')
def stored_text_is(context, text):
    stored = context.speak.stored_text()
    assert stored == text, f'the stored text is "{stored}", not "{text}"'
