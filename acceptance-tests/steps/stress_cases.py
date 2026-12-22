"""Steps on the shared stress cases."""

from behave import given

from support.shared_cases import load_cases, mismatches


@given("the shared stress cases, which include")
def shared_stress_cases(context):
    context.stress_cases = load_cases()
    problems = mismatches(context.stress_cases, [(row["kind"], row["example"]) for row in context.table])
    assert not problems, "\n".join(problems)
