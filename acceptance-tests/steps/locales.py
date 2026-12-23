"""Steps on the app's locale files."""

from behave import given, then, when

from support.locale_texts import locale_files, stress_text_problems


@given("the 16 locales of the app")
def locales_of_the_app(context):
    context.locale_files = locale_files()


@when("the stress texts of each locale are checked")
def stress_texts_of_each_locale_are_checked(context):
    context.stress_text_problems = stress_text_problems(context.locale_files)


@then("every locale has each stress text with the English text's placeholders")
def every_locale_has_each_stress_text(context):
    assert not context.stress_text_problems, "\n".join(context.stress_text_problems)
