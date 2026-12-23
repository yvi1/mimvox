import sys

import pytest

from support.app_driver import PRIMARY, SHIFT, AppDriver
from support.driver_process import DriverError, DriverProcess

RU_HINT = "Wrong stress? Type + before the stressed vowel: м+ука."
UK_HINT = "Wrong stress? Type + before the stressed vowel: співак+ом."
UK_EXACT_CAPTION = "A + before a vowel changes a word's stress: співак+ом."
HOST_ACTION_LINE = "Or put the caret before the stressed vowel and press {}.".format(
    "Cmd+'" if sys.platform == "darwin" else "Ctrl+'"
)


@pytest.fixture
def app(driver_executable):
    with DriverProcess(driver_executable) as process:
        yield AppDriver(process)


def span(text, letter, nth=0):
    """The byte range of the `nth` occurrence of `letter` in `text`."""
    index = -1
    for _ in range(nth + 1):
        index = text.index(letter, index + 1)
    start = len(text[:index].encode())
    return start, start + len(letter.encode())


def test_the_text_box_starts_empty_focused_and_stored_as_drawn(app):
    box = app.text_box()
    assert (box.stored_text, box.drawn_text, box.selection, box.focused) == ("", "", (0, 0), True)


def test_set_text_puts_the_caret_at_the_end_and_keeps_the_focus(app):
    app.set_text("мука")
    box = app.text_box()
    assert (box.stored_text, box.drawn_text, box.caret, box.focused) == ("мука", "мука", 8, True)


def test_set_selection_puts_the_caret_and_a_selection_on_bytes(app):
    app.set_text("мука")
    app.set_selection(2, 6)
    assert app.text_box().selection == (2, 6)
    app.set_selection(4, 4)
    assert app.text_box().caret == 4


def test_a_selection_inside_a_letter_is_refused(app):
    app.set_text("мука")
    with pytest.raises(DriverError, match="not in the text"):
        app.set_selection(1, 2)


def test_keys_move_the_caret_delete_and_undo(app):
    app.set_text("мука")
    app.key(named="Home", physical="Home")
    app.key(named="Right", physical="ArrowRight")
    assert app.text_box().caret == 2
    app.key(named="Backspace", physical="Backspace")
    assert app.text_box().stored_text == "ука"
    app.undo()
    assert app.text_box().stored_text == "мука"
    app.redo()
    assert app.text_box().stored_text == "ука"


def test_typing_goes_into_the_text_box_one_character_at_a_time(app):
    app.type_text("м+ука")
    assert app.text_box().stored_text == "м+ука"


def test_select_all_and_copy_fill_the_drivers_own_clipboard(app):
    assert app.clipboard() is None
    app.set_text("м+ука")
    app.select_all()
    app.copy()
    assert app.clipboard() == "м+ука"


def test_paste_takes_the_text_from_the_clipboard(app):
    app.paste("вставка")
    assert app.text_box().stored_text == "вставка"


def test_a_click_puts_the_caret_next_to_the_letter_and_gives_the_focus(app):
    app.set_text("мука")
    app.set_focus(on=False)
    assert app.text_box().focused is False
    app.click(*span("мука", "у"))
    box = app.text_box()
    assert box.focused is True
    assert box.caret == 2


def test_a_click_reaches_a_letter_of_a_later_word(app):
    app.set_text("мука мука")
    for nth, caret in [(0, 2), (1, 11)]:
        app.click(*span("мука мука", "у", nth))
        assert app.text_box().caret == caret


def test_a_double_click_selects_the_word(app):
    app.set_text("мука борщ")
    app.double_click(*span("мука борщ", "у"))
    start, end = app.text_box().selection
    assert "мука борщ".encode()[start:end].decode() == "мука"


def test_a_modifier_of_a_click_reaches_the_text_box(app):
    app.set_text("мука мука")
    app.set_selection(0, 0)
    app.click(*span("мука мука", "у", 1), mods=[SHIFT])
    assert app.text_box().selection == (0, 11)


def test_a_click_names_a_range_that_is_no_letter(app):
    app.set_text("мука")
    with pytest.raises(DriverError, match="no letter"):
        app.click(5, 9)


# An apostrophe is on `Quote` on a US keyboard and on `Digit4` on a French one: only the physical code tells them apart.
@pytest.mark.parametrize("physical", ["Quote", "Digit4"])
def test_a_logical_key_with_its_physical_key_reaches_the_window_with_both(app, physical):
    app.set_focus(on=False)
    assert app.window_key() is None
    app.key(command="'", mods=[PRIMARY], physical=physical)
    seen = app.window_key()
    assert seen is not None
    assert (seen.key, seen.physical_key) == (r"Command('\'')", physical)
    assert seen.held_mods == HOST_PRIMARY


# The stress shortcut is the one thing the app does with a physical press alone.
def test_a_physical_press_with_no_logical_event_reaches_the_text_box(app):
    app.set_language("ru")
    app.set_text("мука")
    app.set_selection(2, 2)
    app.physical_press("Quote", [PRIMARY])
    assert app.text_box().stored_text == "му́ка"


def test_a_layout_key_the_driver_does_not_know_is_refused(app):
    with pytest.raises(DriverError, match="no physical key"):
        app.physical_press("Hyperspace")


def test_a_button_is_pressed_by_its_key(app):
    app.set_text("мука")
    app.press_button("speak-clear")
    assert app.text_box().stored_text == ""


def test_a_button_that_does_not_exist_cannot_be_pressed(app):
    with pytest.raises(DriverError, match='cannot press "speak-stress"'):
        app.press_button("speak-stress")


# Outside the sandbox: a release lookup on GitHub, the desktop's file dialog and its file manager.
@pytest.mark.parametrize("key", ["version-button", "speak-open-file", "reveal1"])
def test_a_button_outside_the_scope_of_a_run_is_not_pressed(app, key):
    with pytest.raises(DriverError, match=f'"{key}" is outside the driver\'s scope'):
        app.press_button(key)


@pytest.mark.parametrize(
    "press",
    [
        pytest.param(AppDriver.press_space, id="space"),
        pytest.param(lambda app: app.key(named="Enter", physical="Enter"), id="enter"),
        pytest.param(lambda app: app.type_text(" "), id="typed-space"),
    ],
)
def test_the_keyboard_does_not_press_a_button_outside_the_scope(app, press):
    app.tab_to("version-button")
    with pytest.raises(DriverError, match='"version-button" is outside the driver\'s scope'):
        press(app)


# An arrow presses the neighbour in a group of tabs, so it would leave the Speak screen.
def test_an_arrow_does_not_press_a_tab_outside_the_scope(app):
    app.tab_to("Speak")
    with pytest.raises(DriverError, match='"Speak" is outside the driver\'s scope'):
        app.key(named="Right", physical="ArrowRight")
    assert app.element("speak-text") is not None


def test_tab_and_escape_still_work_on_an_element_outside_the_scope(app):
    app.tab_to("version-button")
    app.key(named="Escape", physical="Escape")
    app.tab_to("speak-marks")
    app.press_space()
    assert app.element("speak-mark-laugh") is not None


def test_a_button_is_enabled_when_the_app_enables_it(app):
    undo = app.element("speak-undo")
    assert (undo.enabled, undo.disabled) == (False, True)
    assert undo.opacity < 1
    app.type_text("м")
    undo = app.element("speak-undo")
    assert (undo.enabled, undo.disabled, undo.opacity) == (True, False, 1)


def test_a_tooltip_is_shown_only_once_the_pointer_has_rested_on_the_element(app):
    app.set_text("мука")
    assert app.tooltip() is None
    app.hover("speak-clear")
    assert app.tooltip() == "Clear the text"


def test_the_tooltip_follows_the_element_the_pointer_rests_on(app):
    app.set_text("мука")
    app.hover("speak-clear")
    clear = app.tooltip()
    app.hover("speak-refresh")
    assert clear == "Clear the text"
    assert app.tooltip() == "Reload from the outputs folder (files added or removed on disk)"


def test_the_accessibility_tree_names_a_button_as_a_screen_reader_has_it(app):
    nodes = [app.accessibility_tree()]
    for node in nodes:
        nodes.extend(node.get("children", []))
    clear = next(node for node in nodes if node.get("key") == "speak-clear")
    assert (clear["role"], clear["name"], clear["states"]) == ("button", "Clear the text", ["disabled"])


def test_an_element_that_is_not_there_is_none(app):
    assert app.element("speak-stress") is None


def test_marks_inserts_an_enabled_mark_at_the_caret_and_refuses_a_greyed_out_one(app):
    app.set_language("ru")
    app.set_text("мука")
    app.set_selection(2, 2)
    app.insert_mark("laugh")
    assert app.text_box().stored_text == "м [laugh] ука"
    with pytest.raises(DriverError, match="greyed out"):
        app.insert_mark("whisper")


def test_the_guide_opens_under_marks(app):
    app.set_language("ru")
    assert app.element("speak-guide-menu-panel") is None
    app.open_guide()
    assert app.element("speak-guide-menu-panel") is not None
    assert "Word stress" in app.texts(within="speak-guide-menu-panel")


def test_the_speak_language_changes_the_stress_caption(app):
    app.set_text("мука")
    app.set_language("ru")
    assert RU_HINT in app.texts()
    app.set_language("en")
    assert not [t for t in app.texts() if "stress" in t.lower()]


def test_exact_ukrainian_stress_changes_the_caption(app):
    def captions():
        """What the window writes about stress, but for the action line, which may follow either caption."""
        return [t for t in app.texts() if "stress" in t.lower() and t != HOST_ACTION_LINE]

    app.set_language("uk")
    assert captions() == [UK_EXACT_CAPTION]
    app.set_exact_stress(on=False)
    assert captions() == [UK_HINT]


def test_the_drawn_texts_are_what_the_window_writes(app):
    app.set_language("ru")
    drawn = {d.path: d for d in app.drawn_texts()}
    hint = next(e for e in app.elements() if e.text == RU_HINT)
    assert (drawn[hint.path].text, drawn[hint.path].elided) == (RU_HINT, False)
    app.set_language("en")
    assert RU_HINT not in [d.text for d in app.drawn_texts()]


def drawn_hint(app):
    return next(t for t in app.drawn_texts() if t.text == UK_HINT)


def ukrainian_hint_in_view(app):
    """Ukrainian without exact stress: the side column is then taller than the window, so it scrolls."""
    app.set_language("uk")
    app.set_exact_stress(on=False)


def test_a_caption_in_view_is_readable(app):
    ukrainian_hint_in_view(app)
    assert drawn_hint(app).readable


# 111 points leave about half of the caption under the column's top edge; 140 leave none of it.
@pytest.mark.parametrize("points", [111, 140], ids=["partly", "wholly"])
def test_a_caption_scrolled_out_of_view_is_not_readable(app, points):
    ukrainian_hint_in_view(app)
    app.wheel("side", -points)
    assert not drawn_hint(app).readable


def test_the_app_language_changes_the_apps_own_texts(app):
    app.set_language("ru")
    assert "Language" in app.texts()
    app.set_app_language("uk")
    assert "Мова" in app.texts()
    app.set_app_language("en")
    assert "Language" in app.texts()


def test_book_mode_shows_the_book_panel_and_text_mode_the_text_box(app):
    assert app.element("book-panel") is None
    app.set_mode("book")
    assert app.element("book-panel") is not None
    app.set_mode("text")
    assert app.element("speak-text") is not None


def test_a_bad_mode_is_refused(app):
    with pytest.raises(DriverError, match="needs"):
        app.set_mode("both")


def stress_tooltip(app):
    app.hover("speak-stress")
    return app.tooltip()


@pytest.mark.parametrize(
    ("platform", "keys", "other", "other_keys"),
    [
        ("macos", "Cmd+'", "linux", "Ctrl+'"),
        ("linux", "Ctrl+'", "macos", "Cmd+'"),
        ("windows", "Ctrl+'", "macos", "Cmd+'"),
    ],
)
def test_the_app_names_the_stress_shortcut_of_the_platform(app, platform, keys, other, other_keys):
    app.set_language("ru")
    app.set_platform(other)
    assert stress_tooltip(app) == f"Stress this vowel ({other_keys})"
    app.set_platform(platform)
    assert stress_tooltip(app) == f"Stress this vowel ({keys})"


@pytest.mark.parametrize("platform", ["freebsd", "macOS", ""])
def test_a_platform_the_app_does_not_know_is_refused_and_changes_nothing(app, platform):
    app.set_language("ru")
    app.set_platform("macos")
    with pytest.raises(DriverError, match="no platform"):
        app.set_platform(platform)
    assert stress_tooltip(app) == "Stress this vowel (Cmd+')"


def test_tab_leaves_the_text_box_and_space_presses_what_has_the_focus(app):
    app.key(named="Tab", mods=[SHIFT], physical="Tab")
    assert app.text_box().focused is False
    app.tab_to("speak-marks", backwards=True)
    app.press_space()
    assert app.element("speak-mark-laugh") is not None


def test_tab_to_an_element_outside_the_focus_order_fails_after_one_round(app):
    with pytest.raises(DriverError, match="'speak-stress' is not in the focus order"):
        app.tab_to("speak-stress")


class EndlessFocus:
    """A window whose focus moves to a new element at every Tab."""

    def __init__(self):
        self.presses = 0

    def request(self, command):
        if command["cmd"] == "key":
            self.presses += 1
            return {"ok": True}
        element = dict.fromkeys(("key", "role", "label", "help", "text", "disabled", "opacity"))
        element.update(path=f"root/{self.presses}", focusable=True, focused=True, visible=[0, 0, 0, 0])
        return {"ok": True, "elements": [element]}


def test_tab_to_gives_up_after_a_bounded_number_of_presses():
    window = EndlessFocus()
    with pytest.raises(DriverError, match="after 100 presses of Tab"):
        AppDriver(window).tab_to("speak-marks")
    assert window.presses == 100


def test_generate_asks_the_engine_and_the_text_is_saved(app):
    app.set_language("ru")
    app.set_text("м+ука")
    assert app.asked_to_speak() == []
    app.generate()
    assert app.asked_to_speak() == ["м+ука"]
    assert app.speak_text_file() == "м+ука"
    app.set_text("")
    assert app.speak_text_file() is None


def test_an_unknown_command_is_an_error(app):
    with pytest.raises(DriverError, match="unknown command"):
        app._ask("fly")


def test_a_keyboard_edit_is_in_the_file_the_driver_reads_right_after_it(app):
    app.set_text("мука")
    app.key(named="Backspace", physical="Backspace")
    assert app.text_box().stored_text == "мук"
    assert app.speak_text_file() == "мук"


@pytest.mark.parametrize("focused", [True, False])
def test_the_windows_own_shortcut_acts_wherever_the_focus_is(app, focused):
    app.set_text("мука")
    app.set_focus(on=focused)
    app.key(named="Enter", mods=[PRIMARY], physical="Enter")
    assert app.asked_to_speak() == ["мука"]


# What a window reports for the primary key on the machine the driver runs on, and on each platform a scenario names.
HOST_PRIMARY = frozenset({"cmd", "logo"} if sys.platform == "darwin" else {"cmd", "ctrl"})
PLATFORM_PRIMARY = {
    "linux": frozenset({"cmd", "ctrl"}),
    "windows": frozenset({"cmd", "ctrl"}),
    "macos": frozenset({"cmd", "logo"}),
}


@pytest.mark.parametrize("platform", PLATFORM_PRIMARY)
def test_the_primary_key_is_held_as_the_platform_holds_it(app, platform):
    app.set_platform(platform)
    app.set_focus(on=False)
    app.key(command="x", mods=[PRIMARY], physical="KeyX")
    seen = app.window_key()
    assert seen is not None
    assert seen.held_mods == PLATFORM_PRIMARY[platform]
    # Rune's own editor commands follow the machine's key platform, so the logical event does as well.
    assert seen.event_mods == HOST_PRIMARY


@pytest.mark.parametrize("platform", PLATFORM_PRIMARY)
def test_a_window_press_has_the_platforms_modifiers_on_its_logical_event_too(app, platform):
    app.set_platform(platform)
    app.set_focus(on=False)
    app.window_press(physical="Quote", command="э", base="э", mods=[PRIMARY])
    seen = app.window_key()
    assert seen is not None
    assert (seen.key, seen.physical_key) == ("Command('э')", "Quote")
    assert seen.event_mods == seen.held_mods == PLATFORM_PRIMARY[platform]


def test_a_plain_key_after_a_chord_has_no_modifier_held(app):
    app.set_focus(on=False)
    app.key(command="x", mods=[PRIMARY, SHIFT], physical="KeyX")
    app.key(text="x", physical="KeyX")
    seen = app.window_key()
    assert seen is not None
    assert (seen.event_mods, seen.held_mods) == (frozenset(), frozenset())


def test_a_click_after_a_chord_is_a_plain_click(app):
    app.set_text("мука мука")
    app.redo()
    app.click(*span("мука мука", "у"))
    assert app.text_box().selection == (2, 2)


@pytest.mark.parametrize("platform", PLATFORM_PRIMARY)
def test_the_editors_own_commands_work_on_every_platform_a_scenario_names(app, platform):
    app.set_platform(platform)
    app.set_text("м+ука")
    app.select_all()
    app.copy()
    assert app.clipboard() == "м+ука"
    app.paste("щи")
    assert app.text_box().stored_text == "щи"
