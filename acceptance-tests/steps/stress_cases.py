"""Steps on the shared stress cases."""

from behave import given, then, when

from support.shared_case_runs import disagreements, run_app_cases, run_engine_cases, unchecked
from support.shared_cases import load_cases, mismatches


@given("the shared stress cases, which include")
def shared_stress_cases(context):
    context.stress_cases = load_cases()
    problems = mismatches(context.stress_cases, [(row["kind"], row["example"]) for row in context.table])
    assert not problems, "\n".join(problems)


@when("the app and the engine each read every case")
def app_and_engine_read_every_case(context):
    context.case_runs = {"engine": run_engine_cases(), "app": run_app_cases()}
    problems = unchecked(context.case_runs, len(context.stress_cases))
    assert not problems, "\n".join(problems)


@then("both find the same words and the same stressed vowels in every case")
def both_find_the_same_words_and_stressed_vowels(context):
    problems = disagreements(context.case_runs, len(context.stress_cases))
    assert not problems, "\n".join(problems)
