"""The steps on the Speak screen, against a real driver: each passes when the app agrees and fails when it does not."""

import re
from dataclasses import replace
from types import SimpleNamespace

import pytest

import pages.speak
from pages.speak import SpeakScreen
from steps.speak import (
    action_line_is_shown,
    action_line_names,
    app_language_is_english,
    app_runs_on,
    caret_ends_up_just_after,
    caret_ends_up_just_before,
    caret_is_at_the_end,
    caret_is_just_after,
    caret_is_just_before,
    clipboard_holds,
    engine_is_asked_to_speak,
    exact_ukrainian_stress_is_off,
    exact_ukrainian_stress_is_on,
    keyboard_focus_is_outside_the_text_box,
    keyboard_layout_is,
    letters_are_selected,
    no_action_line_is_shown,
    no_stress_hint_is_shown,
    screen_reader_names_the_stress_button,
    screen_reader_reads_the_text_box_head,
    selection_is,
    speak_is_in_mode,
    speak_language_is,
    speak_text_file_holds,
    stored_text_is,
    stress_button_is_greyed_out,
    stress_button_is_hidden,
    stress_button_is_shown,
    stress_hint_reads,
    text_box_has_the_keyboard_focus,
    text_box_holds,
    text_box_shows,
    tooltip_names,
    user_copies_all_the_text,
    user_generates_speech,
    user_opens_the_guide,
    user_points_at_the_stress_button,
    user_presses_ctrl_with_the_apostrophe_key,
    user_presses_the_stress_button,
    user_presses_the_stress_button_from_the_keyboard,
    user_presses_the_stress_shortcut,
    user_redoes_once,
    user_undoes_once,
    word_stress_section_does_not_name,
    word_stress_section_names,
)
from support.app_driver import AppDriver
from support.driver_process import DriverError, DriverProcess
from support.keyboards import UnknownKeyboard
from support.letters import LocatorError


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


# The stress button does nothing yet: Clear, a button of the same head, stands in to show the press lands.
def test_the_press_step_presses_the_button_on_the_screen(app, monkeypatch):
    monkeypatch.setattr(pages.speak, "STRESS_BUTTON", "speak-clear")
    context = context_of(app)
    text_box_holds(context, "мука")
    user_presses_the_stress_button(context)
    stored_text_is(context, "")


def test_the_press_step_fails_when_there_is_no_stress_button(app):
    context = context_of(app)
    speak_language_is(context, "English")
    with pytest.raises(DriverError, match='cannot press "speak-stress"'):
        user_presses_the_stress_button(context)


# Clear, a button of the same head that the app greys out for an empty box, stands in for the stress button.
def test_the_greyed_out_step_passes_on_a_greyed_out_button_only(app, monkeypatch):
    monkeypatch.setattr(pages.speak, "STRESS_BUTTON", "speak-clear")
    context = context_of(app)
    stress_button_is_greyed_out(context)
    text_box_holds(context, "мука")
    with pytest.raises(AssertionError, match="not greyed out: the app has it enabled"):
        stress_button_is_greyed_out(context)


def test_the_greyed_out_step_fails_when_there_is_no_stress_button(app):
    context = context_of(app)
    speak_language_is(context, "English")
    with pytest.raises(AssertionError, match="head has no stress button"):
        stress_button_is_greyed_out(context)


def aimed_at_muka(app):
    context = context_of(app)
    speak_language_is(context, "Russian")
    text_box_holds(context, "мука")
    caret_is_just_before(context, '"у"', "мука")
    return context


def test_the_keyboard_steps_pass_on_a_stress_put_with_tab_and_space(app):
    context = aimed_at_muka(app)
    user_presses_the_stress_button_from_the_keyboard(context)
    stored_text_is(context, "му́ка")
    text_box_has_the_keyboard_focus(context)


# Each scenario where the shortcut changes nothing differs from these steps in one condition.
def test_the_shortcut_step_stresses_the_vowel_when_nothing_stands_in_its_way(app):
    context = aimed_at_muka(app)
    user_presses_the_stress_shortcut(context)
    stored_text_is(context, "му́ка")
    with pytest.raises(AssertionError, match='the stored text is "му́ка", not "мука"'):
        stored_text_is(context, "мука")


def test_the_focus_step_fails_when_space_is_not_pressed_on_the_stress_button(app):
    context = aimed_at_muka(app)
    app.press_space = lambda: None
    user_presses_the_stress_button_from_the_keyboard(context)
    stored_text_is(context, "мука")
    with pytest.raises(AssertionError, match=r"focus is on \['speak-stress'\], not the text box"):
        text_box_has_the_keyboard_focus(context)


# Marks, a button of the same head, keeps the focus off the text box when Space presses it.
def test_the_focus_step_fails_when_the_press_does_not_give_the_focus_back(app, monkeypatch):
    monkeypatch.setattr(pages.speak, "STRESS_BUTTON", "speak-marks")
    context = context_of(app)
    text_box_holds(context, "мука")
    user_presses_the_stress_button_from_the_keyboard(context)
    assert app.element("speak-mark-laugh") is not None
    with pytest.raises(AssertionError, match="not the text box"):
        text_box_has_the_keyboard_focus(context)


def test_the_keyboard_step_fails_on_a_stress_button_tab_does_not_reach(app):
    context = context_of(app)
    speak_language_is(context, "Russian")
    text_box_holds(context, "взгляд")
    caret_is_just_before(context, '"г"', "взгляд")
    with pytest.raises(DriverError, match="'speak-stress' is not in the focus order"):
        user_presses_the_stress_button_from_the_keyboard(context)


def test_the_keyboard_step_fails_when_tab_leaves_the_focus_in_the_text_box(app):
    context = aimed_at_muka(app)
    app.tab_to = lambda _key: None
    with pytest.raises(AssertionError, match="left the keyboard focus in the text box"):
        user_presses_the_stress_button_from_the_keyboard(context)
    stored_text_is(context, "мука")


# Redo has nothing to redo, so the app has it greyed out.
def test_the_press_step_takes_a_greyed_out_button_and_changes_nothing(app, monkeypatch):
    monkeypatch.setattr(pages.speak, "STRESS_BUTTON", "speak-redo")
    context = context_of(app)
    text_box_holds(context, "мука")
    stress_button_is_greyed_out(context)
    user_presses_the_stress_button(context)
    stored_text_is(context, "мука")


class Redrawn:
    """The real driver, which reports the stress button as drawn another way."""

    def __init__(self, process, **drawn):
        self.process = process
        self.drawn = drawn

    def request(self, command):
        answer = self.process.request(command)
        for element in answer.get("elements", []):
            if element["key"] == "speak-stress":
                element.update(self.drawn)
        return answer


# Each leaves the button in the head with nothing of it on the screen: `visible` is `[x, y, width, height]`.
UNSEEN = {
    "transparent": {"opacity": 0},
    "no width": {"visible": [600, 20, 0, 32]},
    "no height": {"visible": [600, 20, 32, 0]},
}


def stress_button_redrawn(app, caret_before, **drawn):
    context = context_of(app)
    speak_language_is(context, "Russian")
    text_box_holds(context, "взгляд")
    caret_is_just_before(context, caret_before, "взгляд")
    app.process = Redrawn(app.process, **drawn)
    return context


# Before the `я` the button is enabled, before the `г` greyed out.
@pytest.mark.parametrize(
    ("step", "caret_before"),
    [(stress_button_is_shown, '"я"'), (stress_button_is_greyed_out, '"г"')],
    ids=["shown", "greyed out"],
)
@pytest.mark.parametrize("drawn", UNSEEN.values(), ids=UNSEEN)
def test_the_button_steps_fail_on_a_stress_button_nobody_can_see(app, step, caret_before, drawn):
    context = stress_button_redrawn(app, caret_before, **drawn)
    with pytest.raises(AssertionError, match="nothing of the stress button can be seen"):
        step(context)


# A button nobody can see is still there to click and to be read out, so it is not hidden either.
@pytest.mark.parametrize("drawn", UNSEEN.values(), ids=UNSEEN)
def test_the_hidden_step_fails_on_a_stress_button_nobody_can_see(app, drawn):
    context = stress_button_redrawn(app, '"я"', **drawn)
    with pytest.raises(AssertionError, match="head shows the stress button"):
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


def test_the_exact_stress_step_turns_it_on(app):
    app.set_language("uk")
    app.set_exact_stress(on=False)
    context = context_of(app)
    exact_ukrainian_stress_is_on(context)
    assert context.speak.reads_with_exact_stress()


def test_the_exact_stress_step_fails_when_the_app_keeps_it_off(app):
    app.set_language("uk")
    app.set_exact_stress(on=False)
    app.set_exact_stress = lambda *, on: None
    with pytest.raises(AssertionError, match="exact Ukrainian stress is not on"):
        exact_ukrainian_stress_is_on(context_of(app))


# The saved choice is on by default: what counts is that Speak reads with it, which it does only for Ukrainian.
def test_the_exact_stress_step_fails_in_another_language(app):
    app.set_language("ru")
    with pytest.raises(AssertionError, match="exact Ukrainian stress is not on"):
        exact_ukrainian_stress_is_on(context_of(app))


# The expected place is the text before the caret, written out by hand, so it does not come from the locator.
@pytest.mark.parametrize(
    ("stored", "letter", "word", "before"),
    [
        ("мука", '"у"', "мука", "м"),
        ("співаком", 'last "о"', "співаком", "співак"),
        ("Фено́ме́н", 'first "е"', "Фено́ме́н", "Ф"),
        ("а̀втомо̀того́нщих", "fourth vowel", "а̀втомо̀того́нщих", "а̀втомо̀т"),
        ("пла̀щ‑пала́тка", '"а̀"', "пла̀щ‑пала́тка", "пл"),
        ("мо́л++око", 'first "о"', "око", "мо́л++"),
        ("м+ука", '"+"', "м+ука", "м"),
        ("Лист від МінОборони.", '"і"', "МінОборони", "Лист від М"),
    ],
)
def test_the_caret_is_put_just_before_the_letter(app, stored, letter, word, before):
    context = context_of(app)
    text_box_holds(context, stored)
    caret_is_just_before(context, letter, word)
    assert app.text_box().caret == len(before.encode())


@pytest.mark.parametrize(
    ("stored", "letter", "word", "before"),
    [("мука", '"у"', "мука", "му"), ("му́ка", '"у́"', "му́ка", "му́")],
)
def test_the_caret_is_put_just_after_the_letter(app, stored, letter, word, before):
    context = context_of(app)
    text_box_holds(context, stored)
    caret_is_just_after(context, letter, word)
    assert app.text_box().caret == len(before.encode())


def test_the_caret_is_put_at_the_end_of_the_text(app):
    context = context_of(app)
    text_box_holds(context, "мука")
    app.set_selection(0, 0)
    caret_is_at_the_end(context)
    assert app.text_box().caret == len("мука".encode())


@pytest.mark.parametrize(
    ("stored", "letter", "word", "before", "selected"),
    [
        ("мука", '"у"', "мука", "м", "у"),
        ("му́ка", '"у́"', "му́ка", "м", "у́"),
        ("мука", '"му"', "мука", "", "му"),
    ],
)
def test_the_letters_are_selected(app, stored, letter, word, before, selected):
    context = context_of(app)
    text_box_holds(context, stored)
    letters_are_selected(context, letter, word)
    start = len(before.encode())
    assert app.text_box().selection == (start, start + len(selected.encode()))


@pytest.mark.parametrize(
    "step",
    [
        lambda context: caret_is_just_before(context, '"у"', "мука"),
        lambda context: caret_is_just_after(context, '"у"', "мука"),
        caret_is_at_the_end,
        lambda context: letters_are_selected(context, '"у"', "мука"),
    ],
    ids=["before", "after", "end", "selected"],
)
def test_the_selection_steps_fail_when_the_app_does_not_move(app, step):
    context = context_of(app)
    text_box_holds(context, "мука")
    app.set_selection(0, 0)
    app.set_selection = lambda _start, _end: None
    with pytest.raises(AssertionError, match=r"the app has bytes 0\.\.0 selected"):
        step(context)


def test_the_selection_step_fails_when_the_app_keeps_only_a_caret(app):
    context = context_of(app)
    text_box_holds(context, "мука")
    put = app.set_selection
    app.set_selection = lambda _start, end: put(end, end)
    with pytest.raises(AssertionError, match=r"bytes 4\.\.4 selected, not 2\.\.4"):
        letters_are_selected(context, '"у"', "мука")


def test_the_selection_steps_fail_on_a_letter_the_text_does_not_have(app):
    context = context_of(app)
    text_box_holds(context, "мука")
    with pytest.raises(LocatorError, match='no "г" in "мука"'):
        caret_is_just_before(context, '"г"', "мука")


# "му́ка" in bytes: м 0..2, у 2..4, its acute 4..6, к 6..8, а 8..10.
def holding(app, start, end):
    context = context_of(app)
    text_box_holds(context, "му́ка")
    app.set_selection(start, end)
    return context


@pytest.mark.parametrize(("start", "end"), [(2, 6), (6, 2)], ids=["forwards", "backwards"])
def test_the_selection_is_passes_on_the_letters_whichever_way_they_were_selected(app, start, end):
    selection_is(holding(app, start, end), '"у́"', "му́ка")


@pytest.mark.parametrize(
    ("start", "end"),
    [(2, 4), (4, 6), (6, 8), (0, 6), (6, 6)],
    ids=["without the accent", "the accent alone", "the next letter", "one letter more", "only a caret"],
)
def test_the_selection_is_fails_on_any_other_selection(app, start, end):
    context = holding(app, start, end)
    with pytest.raises(AssertionError, match=rf"bytes {start}\.\.{end} selected, not 2\.\.6"):
        selection_is(context, '"у́"', "му́ка")


@pytest.mark.parametrize(("step", "at"), [(caret_ends_up_just_before, 2), (caret_ends_up_just_after, 6)])
def test_the_caret_ends_up_steps_pass_on_a_caret_there(app, step, at):
    step(holding(app, at, at), '"у́"', "му́ка")


# Byte 4 is between the vowel and its accent; 2..6 starts and ends where the two carets belong, but is no caret.
@pytest.mark.parametrize(("step", "at"), [(caret_ends_up_just_before, 2), (caret_ends_up_just_after, 6)])
@pytest.mark.parametrize(("start", "end"), [(0, 0), (4, 4), (8, 8), (2, 6), (6, 2)])
def test_the_caret_ends_up_steps_fail_anywhere_else(app, step, at, start, end):
    context = holding(app, start, end)
    held = rf"bytes {min(start, end)}\.\.{max(start, end)} selected, not {at}\.\.{at}"
    with pytest.raises(AssertionError, match=held):
        step(context, '"у́"', "му́ка")


@pytest.mark.parametrize("step", [selection_is, caret_ends_up_just_before, caret_ends_up_just_after])
def test_the_end_state_steps_fail_when_the_text_has_no_such_letter(app, step):
    context = context_of(app)
    text_box_holds(context, "мука")
    with pytest.raises(LocatorError, match='no "у́" in "мука"'):
        step(context, '"у́"', "мука")


@pytest.mark.parametrize("focused", [True, False])
def test_the_copy_steps_pass_on_the_whole_stored_text(app, focused):
    context = context_of(app)
    text_box_holds(context, "Настоящая м+ука.")
    app.set_focus(on=focused)
    user_copies_all_the_text(context)
    clipboard_holds(context, "Настоящая м+ука.")


def test_the_copy_step_fails_when_not_all_the_text_gets_selected(app):
    context = context_of(app)
    text_box_holds(context, "мука")
    app.set_selection(0, 0)
    app.select_all = lambda: None
    with pytest.raises(AssertionError, match=r"bytes 0\.\.0 selected, not 0\.\.8"):
        user_copies_all_the_text(context)


def test_the_clipboard_step_fails_on_an_empty_clipboard(app):
    context = context_of(app)
    text_box_holds(context, "мука")
    app.copy = lambda: None
    user_copies_all_the_text(context)
    with pytest.raises(AssertionError, match="the clipboard is empty"):
        clipboard_holds(context, "мука")


# The text box holds what is expected, the clipboard does not: only the clipboard counts.
def test_the_clipboard_step_fails_on_another_text(app):
    context = context_of(app)
    text_box_holds(context, "му́ка")
    app.set_clipboard("мука")
    with pytest.raises(AssertionError, match='the clipboard holds "мука", not "му́ка"'):
        clipboard_holds(context, "му́ка")


def test_the_speech_steps_pass_on_the_text_sent_and_saved(app):
    context = context_of(app)
    speak_language_is(context, "Russian")
    text_box_holds(context, "Настоящая м+ука.")
    user_generates_speech(context)
    engine_is_asked_to_speak(context, "Настоящая м+ука.")
    speak_text_file_holds(context, "Настоящая м+ука.")


def test_the_generate_step_fails_when_the_engine_is_asked_nothing(app):
    context = context_of(app)
    text_box_holds(context, "мука")
    app.generate = lambda: None
    with pytest.raises(AssertionError, match="asked the engine to speak nothing"):
        user_generates_speech(context)


# The app greys out Generate for an empty box.
def test_the_generate_step_fails_on_an_empty_text_box(app):
    context = context_of(app)
    with pytest.raises(AssertionError, match="asked the engine to speak nothing"):
        user_generates_speech(context)


def test_the_engine_step_fails_without_generate(app):
    context = context_of(app)
    text_box_holds(context, "мука")
    with pytest.raises(AssertionError, match=r"asked to speak \[\], not \['мука'\]"):
        engine_is_asked_to_speak(context, "мука")


def test_the_engine_step_fails_on_another_text(app):
    context = context_of(app)
    text_box_holds(context, "мука")
    user_generates_speech(context)
    with pytest.raises(AssertionError, match=r"asked to speak \['мука'\], not \['му́ка'\]"):
        engine_is_asked_to_speak(context, "му́ка")


def test_the_engine_step_fails_on_a_second_request(app):
    context = context_of(app)
    text_box_holds(context, "мука")
    user_generates_speech(context)
    user_generates_speech(context)
    with pytest.raises(AssertionError, match=r"\['мука', 'мука'\], not \['мука'\]"):
        engine_is_asked_to_speak(context, "мука")


def test_the_saved_text_step_fails_when_there_is_no_file(app):
    with pytest.raises(AssertionError, match=r"there is no speak-text\.txt"):
        speak_text_file_holds(context_of(app), "мука")


def test_the_saved_text_step_fails_on_another_text(app):
    context = context_of(app)
    text_box_holds(context, "мука")
    with pytest.raises(AssertionError, match=r'speak-text\.txt holds "мука", not "му́ка"'):
        speak_text_file_holds(context, "му́ка")


@pytest.mark.parametrize(("platform", "keys"), [("Windows", "Ctrl+'"), ("Linux", "Ctrl+'"), ("macOS", "Cmd+'")])
def test_the_platform_step_leaves_the_app_naming_that_platforms_keys(app, platform, keys):
    context = context_of(app)
    speak_language_is(context, "Russian")
    # From the other platform's keys, so the step cannot pass on what the app already says.
    app.set_platform("linux" if platform == "macOS" else "macos")
    app_runs_on(context, platform)
    assert context.speak.stress_button().label == f"Stress this vowel ({keys})"
    assert context.speak.platform == platform


@pytest.mark.parametrize(("platform", "other"), [("macOS", "linux"), ("Linux", "macos"), ("Windows", "macos")])
def test_the_platform_step_fails_when_the_app_keeps_another_platform(app, platform, other):
    context = context_of(app)
    speak_language_is(context, "Russian")
    app.set_platform(other)
    app.set_platform = lambda _platform: None
    with pytest.raises(AssertionError, match=r"the app does not name its shortcut"):
        app_runs_on(context, platform)


# The specs name the platform before the Speak language, while the English screen has no button to name the keys.
@pytest.mark.parametrize(("platform", "keys"), [("Windows", "Ctrl+'"), ("Linux", "Ctrl+'"), ("macOS", "Cmd+'")])
def test_the_platform_step_needs_no_speak_language(app, platform, keys):
    context = context_of(app)
    app.set_platform("linux" if platform == "macOS" else "macos")
    app_runs_on(context, platform)
    speak_language_is(context, "Russian")
    assert context.speak.stress_button().label == f"Stress this vowel ({keys})"


def test_the_platform_step_passes_on_a_screen_with_no_text_box_head(app):
    context = context_of(app)
    app.set_mode("book")
    app_runs_on(context, "macOS")
    assert context.speak.platform == "macOS"


def test_the_layout_step_chooses_the_layout_of_the_users_keyboard(app):
    context = context_of(app)
    speak_language_is(context, "Russian")
    app_runs_on(context, "macOS")
    keyboard_layout_is(context, "Belarusian")
    assert (context.speak.platform, context.speak.layout) == ("macOS", "Belarusian")


@pytest.mark.parametrize(
    ("platform", "layout"), [("Linux", "Klingon"), ("macOS", "English US International")], ids=["layout", "pair"]
)
def test_the_layout_step_refuses_a_keyboard_the_table_lacks(app, platform, layout):
    context = context_of(app)
    speak_language_is(context, "Russian")
    app_runs_on(context, platform)
    with pytest.raises(UnknownKeyboard):
        keyboard_layout_is(context, layout)
    assert context.speak.layout == "English US"


# What a window reports for the shortcut's modifier on each platform.
PRIMARY_MODS = {
    "Windows": frozenset({"cmd", "ctrl"}),
    "Linux": frozenset({"cmd", "ctrl"}),
    "macOS": frozenset({"cmd", "logo"}),
}


def keyboard_outside_the_text_box(app, platform, layout):
    """With the focus outside the text box, the window itself gets the press, so the test can see what arrived."""
    context = context_of(app)
    speak_language_is(context, "Russian")
    app_runs_on(context, platform)
    keyboard_layout_is(context, layout)
    app.set_focus(on=False)
    return context


@pytest.mark.parametrize(
    ("platform", "layout", "event"),
    [
        ("Windows", "English US", r"Command('\'')"),
        ("Linux", "Russian", r"Command('\'')"),
        ("Windows", "Ukrainian", r"Command('\'')"),
        ("macOS", "English US", r"Command('\'')"),
        ("macOS", "Russian", "Command('э')"),
        ("macOS", "Ukrainian", "Command('є')"),
        ("macOS", "Belarusian", "Command('э')"),
        ("Linux", "German", r"Command('\'')"),
    ],
)
def test_the_shortcut_step_sends_the_layouts_press_as_a_window_does(app, platform, layout, event):
    context = keyboard_outside_the_text_box(app, platform, layout)
    user_presses_the_stress_shortcut(context)
    seen = app.window_key()
    assert seen is not None
    assert (seen.key, seen.physical_key) == (event, "Quote")
    assert seen.event_mods == seen.held_mods == PRIMARY_MODS[platform]


class Sent:
    """The real driver, which notes each command it is sent."""

    def __init__(self, process):
        self.process = process
        self.commands = []

    def request(self, command):
        self.commands.append(command)
        return self.process.request(command)


# Ctrl+' is a dead key there: the window has no logical event to hand on.
def test_the_shortcut_step_sends_a_dead_key_as_a_physical_press_alone(app):
    context = keyboard_outside_the_text_box(app, "Windows", "English US International")
    app.process = sent = Sent(app.process)
    user_presses_the_stress_shortcut(context)
    assert sent.commands == [{"cmd": "physical", "key": "Quote", "mods": ["primary"]}]
    assert app.window_key() is None


def test_without_keyboard_steps_the_shortcut_step_uses_a_us_keyboard(app):
    context = context_of(app)
    app.set_focus(on=False)
    user_presses_the_stress_shortcut(context)
    seen = app.window_key()
    assert seen is not None
    assert (seen.key, seen.physical_key) == (r"Command('\'')", "Quote")
    assert seen.event_mods == seen.held_mods == PRIMARY_MODS[context.speak.platform]


def test_the_outside_focus_step_takes_the_keyboard_from_the_text_box_and_keeps_the_caret(app):
    context = aimed_at_muka(app)
    keyboard_focus_is_outside_the_text_box(context)
    assert not context.speak.text_box_has_focus()
    assert app.text_box().caret == len("м".encode())


def test_the_outside_focus_step_fails_when_the_text_box_keeps_the_focus(app):
    context = context_of(app)
    app.set_focus = lambda *, on: None
    with pytest.raises(AssertionError, match="still has the keyboard focus"):
        keyboard_focus_is_outside_the_text_box(context)


def test_the_apostrophe_step_presses_the_french_four_key_with_ctrl(app):
    context = keyboard_outside_the_text_box(app, "Windows", "French")
    user_presses_ctrl_with_the_apostrophe_key(context)
    seen = app.window_key()
    assert seen is not None
    assert (seen.key, seen.physical_key) == (r"Command('\'')", "Digit4")
    assert seen.event_mods == seen.held_mods == PRIMARY_MODS["Windows"]


# The specs have this gesture on Windows only: with macOS's Control an apostrophe arrives as text, not as a command.
@pytest.mark.parametrize("platform", ["Linux", "macOS"])
def test_the_apostrophe_step_refuses_another_platform_than_windows(app, platform):
    context = keyboard_outside_the_text_box(app, platform, "French")
    with pytest.raises(UnknownKeyboard, match=f"on Windows only, not on {platform}"):
        user_presses_ctrl_with_the_apostrophe_key(context)
    assert app.window_key() is None


def test_the_apostrophe_step_refuses_a_layout_whose_apostrophe_key_the_table_lacks(app):
    context = context_of(app)
    speak_language_is(context, "Russian")
    app_runs_on(context, "Windows")
    keyboard_layout_is(context, "German")
    with pytest.raises(UnknownKeyboard, match="where German types an apostrophe"):
        user_presses_ctrl_with_the_apostrophe_key(context)


# Controls for the rows without a target vowel: at a vowel nearby the same steps must report the press.
@pytest.mark.parametrize(
    ("text", "place", "stressed"),
    [
        ("взгляд", lambda c: caret_is_just_before(c, '"я"', "взгляд"), "взгля́д"),
        ("мука", lambda c: letters_are_selected(c, '"у"', "мука"), "му́ка"),
        ("о", lambda c: caret_is_just_before(c, '"о"', "о"), "о́"),
    ],
    ids=["another caret", "one vowel selected", "a small letter"],
)
def test_the_unchanged_steps_fail_where_there_is_a_target_vowel(app, text, place, stressed):
    context = context_of(app)
    speak_language_is(context, "Russian")
    text_box_holds(context, text)
    place(context)
    with pytest.raises(AssertionError, match="not greyed out: the app has it enabled"):
        stress_button_is_greyed_out(context)
    user_presses_the_stress_button(context)
    with pytest.raises(AssertionError, match=f'the stored text is "{stressed}", not "{text}"'):
        stored_text_is(context, text)


def test_the_unchanged_text_step_fails_when_the_shortcut_finds_a_target_vowel(app):
    context = context_of(app)
    speak_language_is(context, "Russian")
    text_box_holds(context, "взгляд")
    caret_is_just_before(context, '"я"', "взгляд")
    user_presses_the_stress_shortcut(context)
    with pytest.raises(AssertionError, match='the stored text is "взгля́д", not "взгляд"'):
        stored_text_is(context, "взгляд")


def test_the_undo_and_redo_steps_take_a_stress_back_and_put_it_again(app):
    context = aimed_at_muka(app)
    user_presses_the_stress_button(context)
    user_undoes_once(context)
    stored_text_is(context, "мука")
    user_redoes_once(context)
    stored_text_is(context, "му́ка")


# A step that did nothing would leave a later check of the text or the caret passing.
def test_the_undo_step_fails_when_there_is_nothing_to_undo(app):
    context = aimed_at_muka(app)
    with pytest.raises(AssertionError, match='Undo left the text "мука" as it was'):
        user_undoes_once(context)


def test_the_redo_step_fails_when_there_is_nothing_to_redo(app):
    context = aimed_at_muka(app)
    user_presses_the_stress_button(context)
    with pytest.raises(AssertionError, match='Redo left the text "му́ка" as it was'):
        user_redoes_once(context)


@pytest.mark.parametrize(
    ("step", "name"), [(user_undoes_once, "Undo"), (user_redoes_once, "Redo")], ids=["undo", "redo"]
)
def test_the_undo_and_redo_steps_fail_when_the_focus_is_outside_the_text_box(app, step, name):
    context = aimed_at_muka(app)
    user_presses_the_stress_button(context)
    if step is user_redoes_once:
        user_undoes_once(context)
    keyboard_focus_is_outside_the_text_box(context)
    with pytest.raises(AssertionError, match=f"{name} left the text"):
        step(context)


# The text box is empty, as in the tooltip's scenario, so the button is greyed out.
def pointing_on(app, platform):
    context = context_of(app)
    speak_language_is(context, "Russian")
    context.speak.run_on(platform)
    return context


@pytest.mark.parametrize(
    ("platform", "keys", "other_keys"),
    [("Windows", "Ctrl+'", "Cmd+'"), ("Linux", "Ctrl+'", "Cmd+'"), ("macOS", "Cmd+'", "Ctrl+'")],
)
def test_the_tooltip_step_reads_the_keys_of_the_platform(app, platform, keys, other_keys):
    context = pointing_on(app, platform)
    user_points_at_the_stress_button(context)
    tooltip_names(context, keys)
    with pytest.raises(AssertionError, match="does not name"):
        tooltip_names(context, other_keys)


def test_the_tooltip_step_fails_when_nothing_is_pointed_at(app):
    with pytest.raises(AssertionError, match="no tooltip is on show"):
        tooltip_names(pointing_on(app, "Linux"), "Ctrl+'")


def test_the_tooltip_step_fails_on_the_tooltip_of_another_button(app):
    context = pointing_on(app, "Linux")
    user_points_at_the_stress_button(context)
    app.hover("speak-clear")
    with pytest.raises(AssertionError, match="is not the stress button's"):
        tooltip_names(context, "Ctrl+'")


class Renamed:
    """The real driver, which reports the stress button and its tooltip as naming other keys."""

    def __init__(self, process, keys):
        self.process = process
        self.name = f"Stress this vowel ({keys})"

    def request(self, command):
        answer = self.process.request(command)
        for element in answer.get("elements", []):
            if element["key"] == "speak-stress":
                element.update(label=self.name, help=self.name)
        if command["cmd"] == "tooltip" and answer["text"] is not None:
            answer["text"] = self.name
        return answer


# The app takes neither Shift nor Alt with the shortcut, though each chord here ends in the platform's keys.
OTHER_CHORDS = [
    (platform, keys, f"{extra}+{keys}")
    for platform, keys in [("Windows", "Ctrl+'"), ("Linux", "Ctrl+'"), ("macOS", "Cmd+'")]
    for extra in ("Shift", "Alt")
]


@pytest.mark.parametrize(("platform", "keys", "chord"), OTHER_CHORDS)
def test_the_tooltip_step_fails_on_a_chord_with_one_more_modifier(app, platform, keys, chord):
    context = pointing_on(app, platform)
    user_points_at_the_stress_button(context)
    app.process = Renamed(app.process, chord)
    with pytest.raises(AssertionError, match="does not name"):
        tooltip_names(context, keys)


@pytest.mark.parametrize(("platform", "keys", "chord"), OTHER_CHORDS)
def test_the_platform_step_fails_on_a_chord_with_one_more_modifier(app, platform, keys, chord):
    context = context_of(app)
    speak_language_is(context, "Russian")
    app.process = Renamed(app.process, chord)
    with pytest.raises(AssertionError, match="does not name its shortcut"):
        app_runs_on(context, platform)


def test_the_pointing_step_fails_when_there_is_no_stress_button(app):
    context = context_of(app)
    speak_language_is(context, "English")
    with pytest.raises(DriverError, match='no element "speak-stress" to point at'):
        user_points_at_the_stress_button(context)


def test_the_screen_reader_steps_pass_on_the_greyed_out_stress_button(app):
    context = context_of(app)
    speak_language_is(context, "Russian")
    screen_reader_reads_the_text_box_head(context)
    screen_reader_names_the_stress_button(context)


def test_the_naming_step_fails_when_the_head_has_no_stress_button(app):
    context = context_of(app)
    speak_language_is(context, "English")
    screen_reader_reads_the_text_box_head(context)
    with pytest.raises(AssertionError, match="finds no stress button in the text box head"):
        screen_reader_names_the_stress_button(context)


# Clear, a button, and the Text/Book switch, a group, stand in for a stress button that is read out wrongly.
@pytest.mark.parametrize(
    ("stand_in", "failure"),
    [("speak-clear", "calls the stress button 'Clear the text'"), ("speak-mode", "for a group")],
)
def test_the_naming_step_fails_on_a_button_read_out_as_something_else(app, monkeypatch, stand_in, failure):
    monkeypatch.setattr(pages.speak, "STRESS_BUTTON", stand_in)
    context = context_of(app)
    screen_reader_reads_the_text_box_head(context)
    with pytest.raises(AssertionError, match=failure):
        screen_reader_names_the_stress_button(context)


def test_the_reading_step_fails_when_the_screen_has_no_text_box_head(app):
    app.set_mode("book")
    with pytest.raises(AssertionError, match="no text box head"):
        screen_reader_reads_the_text_box_head(context_of(app))


@pytest.mark.parametrize("before", ["en", "uk"])
def test_the_app_language_step_leaves_the_screen_in_english(app, before):
    app.set_app_language(before)
    context = context_of(app)
    app_language_is_english(context)
    assert context.speak.language_heading() == ["Language", "What the text is written in"]


def test_the_app_language_step_fails_when_the_app_keeps_another_language(app):
    app.set_app_language("uk")
    app.set_app_language = lambda _code: None
    with pytest.raises(AssertionError, match="Style → Language is headed \\['Мова', 'Якою мовою написано текст'\\]"):
        app_language_is_english(context_of(app))


@pytest.mark.parametrize(("mode", "before"), [("Text", "book"), ("Book", "text")])
def test_the_mode_step_leaves_speak_in_that_mode(app, mode, before):
    app.set_mode(before)
    context = context_of(app)
    speak_is_in_mode(context, mode)
    assert context.speak.mode() == mode


@pytest.mark.parametrize(("mode", "before", "shown"), [("Text", "book", "Book"), ("Book", "text", "Text")])
def test_the_mode_step_fails_when_speak_stays_in_the_other_mode(app, mode, before, shown):
    app.set_mode(before)
    app.set_mode = lambda _mode: None
    with pytest.raises(AssertionError, match=f"Speak is in {shown} mode, not {mode} mode"):
        speak_is_in_mode(context_of(app), mode)


def test_the_mode_step_refuses_a_mode_speak_does_not_have(app):
    with pytest.raises(AssertionError, match="Speak has no Audio mode"):
        speak_is_in_mode(context_of(app), "Audio")


def test_the_exact_stress_off_step_turns_it_off(app):
    app.set_language("uk")
    context = context_of(app)
    assert context.speak.reads_with_exact_stress()
    exact_ukrainian_stress_is_off(context)
    assert not context.speak.reads_with_exact_stress()


def test_the_exact_stress_off_step_fails_when_the_app_keeps_it_on(app):
    app.set_language("uk")
    app.set_exact_stress = lambda *, on: None
    with pytest.raises(AssertionError, match="exact Ukrainian stress is still on"):
        exact_ukrainian_stress_is_off(context_of(app))


@pytest.mark.parametrize("language", ["Russian", "Belarusian"])
def test_the_exact_stress_off_step_passes_where_there_is_no_exact_stress(app, language):
    context = context_of(app)
    speak_language_is(context, language)
    exact_ukrainian_stress_is_off(context)


RU_HINT = "Wrong stress? Type + before the stressed vowel: м+ука."
UK_HINT = "Wrong stress? Type + before the stressed vowel: співак+ом."
EXACT_CAPTION = "A + before a vowel changes a word's stress: співак+ом."


def speaking(app, language, mode="Text", *, exact=False):
    context = context_of(app)
    speak_language_is(context, language)
    (exact_ukrainian_stress_is_on if exact else exact_ukrainian_stress_is_off)(context)
    speak_is_in_mode(context, mode)
    return context


@pytest.mark.parametrize(
    ("language", "mode", "exact", "caption"),
    [
        ("Russian", "Text", False, RU_HINT),
        ("Russian", "Book", False, RU_HINT),
        ("Ukrainian", "Text", False, UK_HINT),
        ("Ukrainian", "Text", True, EXACT_CAPTION),
    ],
)
def test_the_hint_step_passes_on_the_caption_under_the_language(app, language, mode, exact, caption):
    stress_hint_reads(speaking(app, language, mode, exact=exact), caption)


# Parts of the caption, another language's example and the other caption: each is close to what is drawn.
@pytest.mark.parametrize(
    "caption",
    [
        "Wrong stress? Type + before the stressed vowel: ",
        "Type + before the stressed vowel: співак+ом.",
        "Wrong stress? Type + before the stressed vowel: співак+ом",
        RU_HINT,
        EXACT_CAPTION,
    ],
    ids=["no example", "no question", "no full stop", "another example", "the exact-stress caption"],
)
def test_the_hint_step_fails_on_a_text_the_caption_does_not_read(app, caption):
    context = speaking(app, "Ukrainian")
    with pytest.raises(AssertionError, match="the stress hint does not read"):
        stress_hint_reads(context, caption)


def test_the_hint_step_fails_when_no_caption_is_drawn(app):
    context = speaking(app, "English")
    with pytest.raises(AssertionError, match=r"under Style → Language the app writes \[\]"):
        stress_hint_reads(context, RU_HINT)


# The hint is in the element tree and in the app, but nobody can read it.
def test_the_hint_step_fails_on_a_caption_the_window_does_not_draw(app):
    context = speaking(app, "Russian")
    app.drawn_texts = list
    with pytest.raises(AssertionError, match=r"under Style → Language the app writes \[\]"):
        stress_hint_reads(context, RU_HINT)


def altered_captions(app, alter):
    """The real driver's drawn texts, with `alter` applied to those under Style → Language that read `RU_HINT`."""
    drawn = app.drawn_texts
    app.drawn_texts = lambda: [alter(t) if t.text == RU_HINT else t for t in drawn()]


def test_the_hint_step_fails_on_a_caption_cut_short(app):
    context = speaking(app, "Russian")
    altered_captions(app, lambda t: replace(t, elided=True))
    with pytest.raises(AssertionError, match="is cut short"):
        stress_hint_reads(context, RU_HINT)


class Followed:
    """The real driver, which reports one more caption right under the one that reads `RU_HINT`, or `above` the row of
    Style → Language."""

    def __init__(self, process, caption, *, above=False):
        self.process = process
        self.caption = caption
        self.above = above

    def request(self, command):
        answer = self.process.request(command)
        if command["cmd"] == "elements":
            elements = answer["elements"]
            at = next((i for i, e in enumerate(elements) if e["text"] == RU_HINT), None)
            if at is not None:
                extra = {**elements[at], "path": f"{elements[at]['path']}-next", "text": self.caption}
                row = next(i for i, e in enumerate(elements) if e["key"] == "speak-lang")
                elements.insert(row if self.above else at + 1, extra)
        if command["cmd"] == "drawn_texts":
            for drawn in [t for t in answer["texts"] if t["text"] == RU_HINT]:
                answer["texts"].append({**drawn, "path": f"{drawn['path']}-next", "text": self.caption})
        return answer


@pytest.mark.parametrize("above", [False, True], ids=["under the hint", "above the language row"])
@pytest.mark.parametrize("second", [RU_HINT, UK_HINT, EXACT_CAPTION], ids=["twice", "another example", "exact"])
def test_the_hint_step_fails_on_a_second_stress_caption(app, second, above):
    context = speaking(app, "Russian")
    app.process = Followed(app.process, second, above=above)
    with pytest.raises(AssertionError, match="a second stress caption"):
        stress_hint_reads(context, RU_HINT)


# The action line will follow the hint in the same style.
def test_the_hint_step_takes_another_caption_after_the_hint(app):
    context = speaking(app, "Russian")
    before = len(context.speak.language_captions())
    app.process = Followed(app.process, "Or put the caret before the stressed vowel and press Ctrl+'.")
    stress_hint_reads(context, RU_HINT)
    assert len(context.speak.language_captions()) == before + 1


@pytest.mark.parametrize("mode", ["Text", "Book"])
def test_the_no_hint_step_passes_in_a_language_without_stress_marks(app, mode):
    no_stress_hint_is_shown(speaking(app, "English", mode))


@pytest.mark.parametrize(
    ("language", "mode", "exact", "caption"),
    [
        ("Russian", "Text", False, RU_HINT),
        ("Russian", "Book", False, RU_HINT),
        ("Ukrainian", "Text", False, UK_HINT),
        ("Ukrainian", "Text", True, EXACT_CAPTION),
    ],
)
def test_the_no_hint_step_fails_on_a_stress_caption(app, language, mode, exact, caption):
    context = speaking(app, language, mode, exact=exact)
    # The list is left open: the action line may follow the caption.
    with pytest.raises(AssertionError, match=re.escape(f"Style → Language writes [{caption!r}")):
        no_stress_hint_is_shown(context)


# Under the language no plain caption belongs there, whatever it says.
def test_the_no_hint_step_fails_on_a_hint_worded_another_way(app):
    context = speaking(app, "Russian")
    altered_captions(app, lambda t: replace(t, text="Type + before a vowel."))
    with pytest.raises(AssertionError, match=r"writes \['Type \+ before a vowel\.'"):
        no_stress_hint_is_shown(context)


@pytest.mark.parametrize("caption", [RU_HINT, EXACT_CAPTION], ids=["hint", "exact"])
def test_the_no_hint_step_fails_on_a_stress_caption_elsewhere_on_the_screen(app, caption):
    context = speaking(app, "English")
    drawn = app.drawn_texts
    app.drawn_texts = lambda: [*drawn(), replace(drawn()[0], path="root/elsewhere", text=caption)]
    with pytest.raises(AssertionError, match="the window writes a stress caption"):
        no_stress_hint_is_shown(context)


# With nothing of Style → Language drawn, "no hint" would say nothing about the app.
def test_the_no_hint_step_fails_on_a_window_that_draws_nothing(app):
    context = speaking(app, "English")
    app.drawn_texts = list
    with pytest.raises(AssertionError, match="Style → Language is not drawn"):
        no_stress_hint_is_shown(context)


def test_the_no_hint_step_fails_on_a_screen_without_the_language_choice(app, monkeypatch):
    context = speaking(app, "English")
    monkeypatch.setattr(pages.speak, "LANGUAGE_ROW", "no-such-row")
    with pytest.raises(AssertionError, match="the screen has no Style → Language"):
        no_stress_hint_is_shown(context)


class PartlyShown:
    """The real driver, which reports the drawn text that starts with `start` as `alter` has it, however far the user
    scrolls."""

    def __init__(self, process, start, alter):
        self.process = process
        self.start = start
        self.alter = alter

    def request(self, command):
        answer = self.process.request(command)
        if command["cmd"] == "drawn_texts":
            for drawn in answer["texts"]:
                if drawn["text"].startswith(self.start):
                    drawn.update(self.alter(*drawn["box"]))
        return answer


def lower_half_clipped(x0, y0, x1, y1):
    return {"clip": [x0, y0, x1, (y0 + y1) / 2]}


# Each leaves a part of the text unread: the clips leave only so much of its box, or the text is larger than it.
PARTLY_SHOWN = {
    "lower half clipped": lower_half_clipped,
    "right half clipped": lambda x0, y0, x1, y1: {"clip": [x0, y0, (x0 + x1) / 2, y1]},
    "one point left": lambda x0, y0, _x1, _y1: {"clip": [x0, y0, x0 + 1, y0 + 1]},
    "wider than its box": lambda x0, y0, x1, y1: {"ink": [2 * (x1 - x0), y1 - y0]},
    "taller than its box": lambda x0, y0, x1, y1: {"ink": [x1 - x0, 2 * (y1 - y0)]},
}


@pytest.mark.parametrize("alter", PARTLY_SHOWN.values(), ids=PARTLY_SHOWN)
def test_the_hint_step_fails_on_a_hint_only_partly_shown(app, alter):
    context = speaking(app, "Russian")
    app.process = PartlyShown(app.process, "Wrong stress?", alter)
    with pytest.raises(AssertionError, match=r"the stress hint .* is cut short"):
        stress_hint_reads(context, RU_HINT)


@pytest.mark.parametrize(
    ("start", "message"),
    [("Or put the caret", "the action line .* is cut short"), ("Wrong stress?", "does not stand right after")],
    ids=["the line", "the hint before it"],
)
def test_the_action_line_step_fails_on_a_caption_only_partly_shown(app, start, message):
    context = context_of(app)
    app_runs_on(context, "Windows")
    speak_language_is(context, "Russian")
    app.process = PartlyShown(app.process, start, lower_half_clipped)
    with pytest.raises(AssertionError, match=message):
        action_line_names(context, "Ctrl+'")


@pytest.mark.parametrize(
    ("language", "step", "expected", "start"),
    [
        ("Ukrainian", word_stress_section_names, ("+", "Ctrl+'"), "In the text box"),
        ("English", word_stress_section_does_not_name, ("Ctrl+'",), "Put + before"),
    ],
    ids=["names", "does not name"],
)
def test_the_guide_steps_fail_on_a_line_only_partly_shown(app, language, step, expected, start):
    context = reading_the_guide(app, language)
    app.process = PartlyShown(app.process, start, lower_half_clipped)
    with pytest.raises(AssertionError, match="cuts these lines short"):
        step(context, *expected)


@pytest.mark.parametrize("alter", PARTLY_SHOWN.values(), ids=PARTLY_SHOWN)
def test_shows_fails_on_a_text_only_partly_shown(app, alter):
    context = context_of(app)
    text_box_holds(context, "мука")
    app.process = PartlyShown(app.process, "мука", alter)
    with pytest.raises(AssertionError, match="the text box shows only a part of"):
        text_box_shows(context, "мука")


# Ukrainian without exact stress makes the side column scroll: 111 points cut the hint in half, 140 take it all out.
@pytest.mark.parametrize("points", [111, 140], ids=["partly", "wholly"])
@pytest.mark.parametrize(
    ("step", "expected"),
    [(stress_hint_reads, UK_HINT), (action_line_names, "Ctrl+'")],
    ids=["hint", "action line"],
)
def test_the_caption_steps_scroll_to_a_caption_out_of_view(app, step, expected, points):
    context = context_of(app)
    app_runs_on(context, "Windows")
    speak_language_is(context, "Ukrainian")
    exact_ukrainian_stress_is_off(context)
    app.wheel("side", -points)
    step(context, expected)
    assert next(t for t in app.drawn_texts() if t.text == UK_HINT).readable


def action_line_saying(keys):
    return f"Or put the caret before the stressed vowel and press {keys}."


class RowUnderTheCaptions:
    """The real driver, which reports the row of Style → Language under the app's two captions, not above them."""

    def __init__(self, process):
        self.process = process

    def request(self, command):
        answer = self.process.request(command)
        if command["cmd"] != "elements":
            return answer
        row = next(e for e in answer["elements"] if e["key"] == "speak-lang")
        others = [e for e in answer["elements"] if e is not row]
        captions = ("Wrong stress?", "Or put the caret")
        last = max(i for i, e in enumerate(others) if (e["text"] or "").startswith(captions))
        return {**answer, "elements": [*others[: last + 1], row, *others[last + 1 :]]}


@pytest.mark.parametrize(
    ("step", "expected", "message"),
    [
        (stress_hint_reads, RU_HINT, "the stress hint does not read"),
        (action_line_names, "Ctrl+'", "does not stand right after the stress caption"),
    ],
    ids=["hint", "action line"],
)
def test_the_caption_steps_fail_on_captions_above_the_language_row(app, step, expected, message):
    context = context_of(app)
    app_runs_on(context, "Windows")
    speak_language_is(context, "Russian")
    app.process = RowUnderTheCaptions(app.process)
    with pytest.raises(AssertionError, match=message):
        step(context, expected)


class HintRedrawn:
    """The real driver, which reports the hint that reads `RU_HINT` as drawn another way; `drawn=False`: not at all."""

    def __init__(self, process, *, drawn=True, **element):
        self.process = process
        self.drawn = drawn
        self.element = element

    def request(self, command):
        answer = self.process.request(command)
        if command["cmd"] == "drawn_texts" and not self.drawn:
            return {**answer, "texts": [t for t in answer["texts"] if t["text"] != RU_HINT]}
        for element in answer.get("elements", []):
            if element["text"] == RU_HINT:
                element.update(self.element)
        return answer


@pytest.mark.parametrize(
    "how",
    [{"drawn": False}, {"visible": [600, 20, 0, 0]}, {"opacity": 0}],
    ids=["not drawn", "out of sight", "transparent"],
)
def test_the_action_line_step_fails_after_a_hint_nobody_can_see(app, how):
    context = context_of(app)
    app_runs_on(context, "Windows")
    speak_language_is(context, "Russian")
    app.process = HintRedrawn(app.process, **how)
    with pytest.raises(AssertionError, match="does not stand right after the stress caption"):
        action_line_names(context, "Ctrl+'")


class ActionLines:
    """The real driver, which reports these lines, and no action line of the app's own, under Style → Language.

    They stand right after the stress caption, or at the end of the column when there is none or `last` is set.
    `drawn` and `element` alter what is reported of them; `drawn=None` leaves them laid out and not drawn.
    """

    def __init__(self, process, *lines, last=False, drawn=(), element=()):
        self.process = process
        self.lines = lines
        self.last = last
        self.drawn = None if drawn is None else dict(drawn)
        self.element = dict(element)

    def request(self, command):
        answer = self.process.request(command)
        if command["cmd"] not in ("elements", "drawn_texts"):
            return answer
        elements = self.process.request({"cmd": "elements"})["elements"]
        row = next(e["path"] for e in elements if e["key"] == "speak-lang")
        column = row.rpartition("/")[0]
        paths = [f"{column}/#action{n}" for n in range(len(self.lines))]
        own = {e["path"] for e in elements if (e["text"] or "").startswith("Or put the caret")}
        if command["cmd"] == "drawn_texts":
            texts = [t for t in answer["texts"] if t["path"] not in own]
            if self.drawn is not None:
                real = next(t for t in answer["texts"] if t["path"] == f"{row}/#0/#1")
                for path, line in zip(paths, self.lines, strict=True):
                    texts.append({**real, "path": path, "text": line, **self.drawn})
            return {**answer, "texts": texts}
        kept = [e for e in answer["elements"] if e["path"] not in own]
        children = [i for i, e in enumerate(kept) if e["path"].rpartition("/")[0] == column]
        caption = next((i for i in children if pages.speak.is_stress_caption(kept[i]["text"] or "")), None)
        at = len(kept) if self.last or caption is None else caption + 1
        template = next(e for e in kept if e["path"] == f"{row}/#0/#1")
        added = [
            {**template, "path": path, "text": line, **self.element}
            for path, line in zip(paths, self.lines, strict=True)
        ]
        return {**answer, "elements": [*kept[:at], *added, *kept[at:]]}


def with_action_lines(context, *lines, **how):
    context.speak.app.process = ActionLines(context.speak.app.process, *lines, **how)
    return context


@pytest.mark.parametrize(("platform", "keys"), [("Windows", "Ctrl+'"), ("Linux", "Ctrl+'"), ("macOS", "Cmd+'")])
def test_the_action_line_steps_pass_on_the_line_of_the_platform(app, platform, keys):
    context = context_of(app)
    app_runs_on(context, platform)
    speak_language_is(context, "Russian")
    with_action_lines(context, action_line_saying(keys))
    action_line_names(context, keys)
    action_line_is_shown(context)


def test_the_action_line_steps_pass_after_the_exact_stress_caption(app):
    context = speaking(app, "Ukrainian", exact=True)
    with_action_lines(context, action_line_saying(context.speak.stress_keys()))
    action_line_is_shown(context)


# Each differs from the complete line: in the chord, in a part of the sentence, or in being worded another way.
WRONG_LINES = {
    "Shift too": action_line_saying("Shift+Ctrl+'"),
    "Alt too": action_line_saying("Alt+Ctrl+'"),
    "the other platform's keys": action_line_saying("Cmd+'"),
    "no full stop": action_line_saying("Ctrl+'").removesuffix("."),
    "no opening": "Press Ctrl+'.",
    "more after it": action_line_saying("Ctrl+'") + " Or Cmd+'.",
}


@pytest.mark.parametrize("line", WRONG_LINES.values(), ids=WRONG_LINES)
def test_the_action_line_step_fails_on_a_line_that_is_not_the_whole_one(app, line):
    context = context_of(app)
    app_runs_on(context, "Windows")
    speak_language_is(context, "Russian")
    with_action_lines(context, line)
    with pytest.raises(AssertionError, match="does not stand right after the stress caption"):
        action_line_names(context, "Ctrl+'")


# `is shown` names no keys: it takes those of the platform the app runs on.
def test_the_shown_step_fails_on_the_keys_of_another_platform(app):
    context = context_of(app)
    app_runs_on(context, "macOS")
    speak_language_is(context, "Russian")
    with_action_lines(context, action_line_saying("Ctrl+'"))
    with pytest.raises(AssertionError, match="does not stand right after"):
        action_line_is_shown(context)


# Not there, under the voice's note instead of right after the hint, laid out but not drawn, or drawn out of sight.
MISPLACED = {
    "missing": ((), {}),
    "at the end of the column": ((action_line_saying("Ctrl+'"),), {"last": True}),
    "not drawn": ((action_line_saying("Ctrl+'"),), {"drawn": None}),
    "out of sight": ((action_line_saying("Ctrl+'"),), {"element": {"visible": [600, 20, 0, 0]}}),
}


@pytest.mark.parametrize(("lines", "how"), MISPLACED.values(), ids=MISPLACED)
def test_the_action_line_step_fails_on_a_line_that_is_not_right_after_the_hint(app, lines, how):
    context = context_of(app)
    app_runs_on(context, "Windows")
    speak_language_is(context, "Russian")
    with_action_lines(context, *lines, **how)
    with pytest.raises(AssertionError, match="does not stand right after"):
        action_line_names(context, "Ctrl+'")


def test_the_action_line_step_fails_on_a_line_cut_short(app):
    context = context_of(app)
    app_runs_on(context, "Windows")
    speak_language_is(context, "Russian")
    with_action_lines(context, action_line_saying("Ctrl+'"), drawn={"elided": True})
    with pytest.raises(AssertionError, match="is cut short"):
        action_line_names(context, "Ctrl+'")


@pytest.mark.parametrize("keys", ["Ctrl+'", "Cmd+'"])
def test_the_action_line_step_fails_on_a_second_action_line(app, keys):
    context = context_of(app)
    app_runs_on(context, "Windows")
    speak_language_is(context, "Russian")
    with_action_lines(context, action_line_saying("Ctrl+'"), action_line_saying(keys))
    with pytest.raises(AssertionError, match="writes another action line"):
        action_line_names(context, "Ctrl+'")


@pytest.mark.parametrize(("language", "mode"), [("Russian", "Book"), ("English", "Text")])
def test_the_no_action_line_step_passes_where_there_is_no_stress_action(app, language, mode):
    context = context_of(app)
    speak_language_is(context, language)
    speak_is_in_mode(context, mode)
    no_action_line_is_shown(context)


# A line under the language, whatever it says of the action.
STRAY_LINES = {
    "the line": action_line_saying("Ctrl+'"),
    "another chord": action_line_saying("Shift+Cmd+'"),
    "no keys": "Or put the caret before the stressed vowel.",
    "the keys alone": "Ctrl+'",
    "other words": "Or use the button above.",
}


@pytest.mark.parametrize("line", STRAY_LINES.values(), ids=STRAY_LINES)
@pytest.mark.parametrize(("language", "mode"), [("Russian", "Book"), ("English", "Text")])
def test_the_no_action_line_step_fails_on_a_line_under_the_language(app, language, mode, line):
    context = context_of(app)
    speak_language_is(context, language)
    speak_is_in_mode(context, mode)
    with_action_lines(context, line)
    with pytest.raises(AssertionError, match=r"writes (an action line|more than the stress caption)"):
        no_action_line_is_shown(context)


@pytest.mark.parametrize("how", [{"drawn": None}, {"element": {"visible": [0, 0, 0, 0]}}], ids=["not drawn", "unseen"])
def test_the_no_action_line_step_fails_on_a_line_that_is_only_laid_out(app, how):
    context = speaking(app, "Russian", "Book")
    with_action_lines(context, action_line_saying("Ctrl+'"), **how)
    with pytest.raises(AssertionError, match="writes an action line"):
        no_action_line_is_shown(context)


@pytest.mark.parametrize("text", [action_line_saying("Ctrl+'"), "Press Cmd+'."], ids=["line", "keys"])
def test_the_no_action_line_step_fails_on_a_line_elsewhere_on_the_screen(app, text):
    context = speaking(app, "Russian", "Book")
    drawn = app.drawn_texts
    app.drawn_texts = lambda: [*drawn(), replace(drawn()[0], path="root/elsewhere", text=text)]
    with pytest.raises(AssertionError, match="writes an action line"):
        no_action_line_is_shown(context)


def test_the_no_action_line_step_fails_on_a_window_that_draws_nothing(app):
    context = speaking(app, "English")
    app.drawn_texts = list
    with pytest.raises(AssertionError, match="Style → Language is not drawn"):
        no_action_line_is_shown(context)


def shortcut_line(keys):
    return (
        f"In the text box, press {keys} to put or remove the accent on a vowel, "
        "also to fix a word that Exact Ukrainian stress got wrong."
    )


class GuideLines:
    """The real driver, which reports these lines in the guide, and no shortcut line of the app's own.

    They stand at the end of the Word stress section, or right under its title when `first` is set; those of `elsewhere`
    stand in a section of their own. `drawn` and `element` alter what is reported of all of them; `drawn=None` leaves
    them laid out and not drawn.
    """

    def __init__(self, process, *lines, elsewhere=(), first=False, drawn=(), element=()):
        self.process = process
        self.lines = lines
        self.elsewhere = tuple(elsewhere)
        self.first = first
        self.drawn = None if drawn is None else dict(drawn)
        self.element = dict(element)

    def request(self, command):
        answer = self.process.request(command)
        if command["cmd"] not in ("elements", "drawn_texts"):
            return answer
        elements = self.process.request({"cmd": "elements"})["elements"]
        title = next((e for e in elements if e["text"] == "Word stress"), None)
        if title is None:
            return answer
        section = title["path"].rpartition("/")[0]
        other = f"{section.rpartition('/')[0]}/#added"
        lines = [*self.lines, *self.elsewhere]
        paths = [f"{section}/#added{n}" for n in range(len(self.lines))]
        paths += [f"{other}/#added{n}" for n in range(len(self.elsewhere))]
        own = {e["path"] for e in elements if (e["text"] or "").startswith("In the text box, press")}
        if command["cmd"] == "drawn_texts":
            texts = [t for t in answer["texts"] if t["path"] not in own]
            if self.drawn is not None:
                real = next(t for t in answer["texts"] if t["path"] == title["path"])
                for path, line in zip(paths, lines, strict=True):
                    texts.append({**real, "path": path, "text": line, **self.drawn})
            return {**answer, "texts": texts}
        kept = [e for e in answer["elements"] if e["path"] not in own]
        held = [i for i, e in enumerate(kept) if e["path"].startswith(f"{section}/")]
        if not held:
            return answer
        at = held[0] + 1 if self.first else held[-1] + 1
        added = [{**title, "path": path, "text": line, **self.element} for path, line in zip(paths, lines, strict=True)]
        inside, outside = added[: len(self.lines)], added[len(self.lines) :]
        return {**answer, "elements": [*kept[:at], *inside, *kept[at:], *outside]}


def reading_the_guide(app, language, platform="Windows"):
    context = context_of(app)
    app_runs_on(context, platform)
    speak_language_is(context, language)
    user_opens_the_guide(context)
    return context


def with_guide_lines(context, *lines, **how):
    context.speak.app.process = GuideLines(context.speak.app.process, *lines, **how)
    return context


@pytest.mark.parametrize("language", ["Ukrainian", "English"])
def test_the_guide_step_opens_the_guide(app, language):
    context = context_of(app)
    speak_language_is(context, language)
    assert not context.speak.guide_is_shown()
    user_opens_the_guide(context)
    assert context.speak.guide_is_shown()


def test_the_guide_step_fails_when_the_guide_does_not_open(app):
    app.open_guide = lambda: None
    with pytest.raises(AssertionError, match="the guide under Marks is not on the screen"):
        user_opens_the_guide(context_of(app))


@pytest.mark.parametrize(("platform", "keys"), [("Windows", "Ctrl+'"), ("Linux", "Ctrl+'"), ("macOS", "Cmd+'")])
def test_the_guide_naming_step_passes_on_the_line_of_the_platform(app, platform, keys):
    context = reading_the_guide(app, "Ukrainian", platform)
    with_guide_lines(context, shortcut_line(keys))
    word_stress_section_names(context, "+", keys)


# Each differs from the complete line: in the chord, or in a part of the sentence.
WRONG_GUIDE_LINES = {
    "Shift too": shortcut_line("Shift+Ctrl+'"),
    "Alt too": shortcut_line("Alt+Ctrl+'"),
    "the other platform's keys": shortcut_line("Cmd+'"),
    "no full stop": shortcut_line("Ctrl+'").removesuffix("."),
    "nothing on Exact stress": "In the text box, press Ctrl+' to put or remove the accent on a vowel.",
    "more after it": shortcut_line("Ctrl+'") + " Or Cmd+'.",
}

# Not there, above the old lines, outside the section, twice, laid out but not drawn, drawn out of sight, or cut short.
MISPLACED_GUIDE_LINES = {
    "missing": ((), {}),
    "above the old lines": ((shortcut_line("Ctrl+'"),), {"first": True}),
    "outside the section": ((), {"elsewhere": (shortcut_line("Ctrl+'"),)}),
    "twice": ((shortcut_line("Ctrl+'"), shortcut_line("Ctrl+'")), {}),
    "not drawn": ((shortcut_line("Ctrl+'"),), {"drawn": None}),
    "out of sight": ((shortcut_line("Ctrl+'"),), {"element": {"visible": [600, 20, 0, 0]}}),
}


@pytest.mark.parametrize(
    ("lines", "how"),
    [*(((line,), {}) for line in WRONG_GUIDE_LINES.values()), *MISPLACED_GUIDE_LINES.values()],
    ids=[*WRONG_GUIDE_LINES, *MISPLACED_GUIDE_LINES],
)
def test_the_guide_naming_step_fails_without_the_whole_line_in_its_place(app, lines, how):
    context = reading_the_guide(app, "Ukrainian")
    with_guide_lines(context, *lines, **how)
    with pytest.raises(AssertionError, match="does not draw its lines"):
        word_stress_section_names(context, "+", "Ctrl+'")


def test_the_guide_naming_step_fails_on_a_line_cut_short(app):
    context = reading_the_guide(app, "Ukrainian")
    with_guide_lines(context, shortcut_line("Ctrl+'"), drawn={"elided": True})
    with pytest.raises(AssertionError, match="cuts these lines short"):
        word_stress_section_names(context, "+", "Ctrl+'")


def test_the_guide_naming_step_fails_on_the_shortcut_outside_the_section_too(app):
    context = reading_the_guide(app, "Ukrainian")
    with_guide_lines(context, shortcut_line("Ctrl+'"), elsewhere=("Press Ctrl+'.",))
    with pytest.raises(AssertionError, match="in more than its one line"):
        word_stress_section_names(context, "+", "Ctrl+'")


@pytest.mark.parametrize("number", [1, 3], ids=["the first", "the second"])
def test_the_guide_naming_step_fails_when_an_old_line_has_changed(app, number):
    context = reading_the_guide(app, "Ukrainian")
    with_guide_lines(context, shortcut_line("Ctrl+'"))
    old = pages.speak.word_stress_section("+")[number]
    drawn = context.speak.app.drawn_texts
    context.speak.app.drawn_texts = lambda: [replace(t, text="Reworded.") if t.text == old else t for t in drawn()]
    with pytest.raises(AssertionError, match="does not draw its lines"):
        word_stress_section_names(context, "+", "Ctrl+'")


def test_the_no_shortcut_step_passes_in_a_language_without_stress_marks(app):
    word_stress_section_does_not_name(reading_the_guide(app, "English"), "Ctrl+'")


NAMING_LINES = {
    "the line": shortcut_line("Ctrl+'"),
    "another chord": shortcut_line("Shift+Ctrl+'"),
    "the other platform's keys": shortcut_line("Cmd+'"),
    "the keys alone": "Ctrl+'",
    "no keys": "In the text box, you can put or remove the accent on a vowel.",
}


@pytest.mark.parametrize("outside", [False, True], ids=["in the section", "elsewhere in the guide"])
@pytest.mark.parametrize("line", NAMING_LINES.values(), ids=NAMING_LINES)
def test_the_no_shortcut_step_fails_on_a_guide_that_names_the_shortcut(app, line, outside):
    context = reading_the_guide(app, "English")
    with_guide_lines(context, *(() if outside else (line,)), elsewhere=(line,) if outside else ())
    with pytest.raises(AssertionError, match="the guide names a stress shortcut"):
        word_stress_section_does_not_name(context, "Ctrl+'")


@pytest.mark.parametrize(
    "how",
    [{"drawn": None}, {"element": {"visible": [0, 0, 0, 0]}}],
    ids=["not drawn", "unseen"],
)
def test_the_no_shortcut_step_fails_on_a_line_that_is_only_laid_out(app, how):
    context = reading_the_guide(app, "English")
    with_guide_lines(context, shortcut_line("Ctrl+'"), **how)
    with pytest.raises(AssertionError, match="the guide names a stress shortcut"):
        word_stress_section_does_not_name(context, "Ctrl+'")


def test_the_no_shortcut_step_fails_on_another_line_in_the_section(app):
    context = reading_the_guide(app, "English")
    with_guide_lines(context, "Or use the button above the text.")
    with pytest.raises(AssertionError, match="does not draw its lines"):
        word_stress_section_does_not_name(context, "Ctrl+'")


def test_the_no_shortcut_step_fails_on_a_section_that_is_not_drawn(app):
    context = reading_the_guide(app, "English")
    app.drawn_texts = list
    with pytest.raises(AssertionError, match="does not draw its lines"):
        word_stress_section_does_not_name(context, "Ctrl+'")


def test_the_no_shortcut_step_fails_when_the_guide_is_not_open(app):
    context = context_of(app)
    speak_language_is(context, "English")
    with pytest.raises(AssertionError, match="has 0 Word stress sections"):
        word_stress_section_does_not_name(context, "Ctrl+'")
