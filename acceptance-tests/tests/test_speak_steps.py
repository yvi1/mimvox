"""The steps on the Speak screen, against a real driver: each passes when the app agrees and fails when it does not."""

from types import SimpleNamespace

import pytest

import pages.speak
from pages.speak import SpeakScreen
from steps.speak import (
    speak_language_is,
    stored_text_is,
    stress_button_is_hidden,
    stress_button_is_shown,
    text_box_holds,
    text_box_shows,
)
from support.app_driver import AppDriver
from support.driver_process import DriverProcess


@pytest.fixture
def app(driver_executable):
    with DriverProcess(driver_executable) as process:
        yield AppDriver(process)


def context_of(app):
    return SimpleNamespace(speak=SpeakScreen(app))


@pytest.mark.parametrize("language", ["Russian", "Ukrainian", "Belarusian", "English"])
def test_the_language_step_leaves_the_screen_in_that_language(app, language):
    context = context_of(app)
    speak_language_is(context, language)
    assert context.speak.language() == language


def test_the_language_step_fails_when_the_screen_keeps_another_language(app):
    app.set_language = lambda _code: None
    with pytest.raises(AssertionError, match="shows English, not Russian"):
        speak_language_is(context_of(app), "Russian")


def test_the_text_step_fails_when_the_app_does_not_take_the_text(app):
    app.set_text = lambda _text: None
    with pytest.raises(AssertionError, match='holds "", not "мука"'):
        text_box_holds(context_of(app), "мука")


# Marks is a button the head already has: as a stand-in for the stress button, it tries both steps on the real screen.
def test_the_button_steps_find_a_button_the_head_has(app, monkeypatch):
    monkeypatch.setattr(pages.speak, "STRESS_BUTTON", "speak-marks")
    context = context_of(app)
    stress_button_is_shown(context)
    with pytest.raises(AssertionError, match="head shows the stress button"):
        stress_button_is_hidden(context)


# A button the app has outside the head: the specs ask for the stress button in the head.
def test_a_button_outside_the_head_is_not_the_stress_button(app, monkeypatch):
    monkeypatch.setattr(pages.speak, "STRESS_BUTTON", "generate")
    context = context_of(app)
    assert app.element("generate") is not None
    with pytest.raises(AssertionError, match="head has no stress button"):
        stress_button_is_shown(context)
    stress_button_is_hidden(context)


@pytest.mark.parametrize("step", [stress_button_is_shown, stress_button_is_hidden])
def test_the_button_steps_fail_when_the_screen_has_no_text_box_head(app, step):
    app.set_mode("book")
    with pytest.raises(AssertionError, match="no text box head"):
        step(context_of(app))


@pytest.mark.parametrize("stored", ["м+ука", "му́ка", "замОк"])
def test_shows_and_stored_text_pass_on_what_the_text_box_holds(app, stored):
    context = context_of(app)
    text_box_holds(context, stored)
    text_box_shows(context, stored)
    stored_text_is(context, stored)


@pytest.mark.parametrize("step", [text_box_shows, stored_text_is])
def test_a_typed_plus_is_not_an_accent(app, step):
    context = context_of(app)
    text_box_holds(context, "м+ука")
    with pytest.raises(AssertionError, match=r'"м\+ука", not "му́ка"'):
        step(context, "му́ка")


# Book mode keeps the text and draws no text box: only the step on what is drawn may fail.
def test_shows_reads_the_screen_and_stored_text_reads_the_app(app):
    context = context_of(app)
    text_box_holds(context, "мука")
    app.set_mode("book")
    stored_text_is(context, "мука")
    with pytest.raises(AssertionError, match="no text box"):
        text_box_shows(context, "мука")
