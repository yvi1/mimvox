"""The keyboard-layout table of design D8: what a window sends for the apostrophe key under the primary modifier."""

import pytest

from support.app_driver import PRIMARY
from support.keyboards import LAYOUTS, PLATFORMS, KeyPress, UnknownKeyboard, apostrophe_key, shortcut_key

# The platform and layout of each row of the spec's table, "The shortcut works on each keyboard layout".
SPEC_ROWS = [
    ("Windows", "English US"),
    ("Windows", "English US International"),
    ("Linux", "Russian"),
    ("Windows", "Ukrainian"),
    ("macOS", "English US"),
    ("macOS", "Russian"),
    ("macOS", "Ukrainian"),
    ("macOS", "Belarusian"),
    ("Linux", "German"),
]


@pytest.mark.parametrize(("platform", "layout"), SPEC_ROWS)
def test_every_row_of_the_spec_has_the_apostrophe_key_in_its_place(platform, layout):
    assert shortcut_key(platform, layout).physical == "Quote"


@pytest.mark.parametrize("platform", ["Windows", "Linux", "macOS"])
def test_a_us_keyboard_sends_the_apostrophe(platform):
    press = shortcut_key(platform, "English US")
    assert (press.command, press.base) == ("'", "'")


def test_us_international_on_windows_sends_no_logical_event():
    press = shortcut_key("Windows", "English US International")
    assert (press.physical, press.command) == ("Quote", None)


@pytest.mark.parametrize(
    ("layout", "letter"),
    [("Russian", "э"), ("Belarusian", "э"), ("Ukrainian", "є")],
)
def test_the_cyrillic_layouts_send_the_us_apostrophe_off_macos_and_their_letter_on_macos(layout, letter):
    for platform in ("Windows", "Linux"):
        press = shortcut_key(platform, layout)
        assert (press.command, press.base) == ("'", letter)
    press = shortcut_key("macOS", layout)
    assert (press.command, press.base) == (letter, letter)


def test_german_sends_a_umlaut_on_macos_and_the_apostrophe_elsewhere():
    assert shortcut_key("macOS", "German").command == "ä"
    assert shortcut_key("Linux", "German").command == "'"
    assert shortcut_key("Windows", "German").command == "'"


def test_the_french_apostrophe_is_on_the_digit_four_key():
    press = apostrophe_key("Windows", "French")
    assert (press.physical, press.command, press.base) == ("Digit4", "'", "'")
    assert shortcut_key("Windows", "French").physical == "Quote"
    assert shortcut_key("Windows", "French").base == "ù"


def test_a_us_keyboard_types_its_apostrophe_on_the_shortcut_key():
    assert apostrophe_key("Linux", "English US") == shortcut_key("Linux", "English US")


def test_platform_and_layout_names_ignore_case_and_spaces():
    assert shortcut_key("MACOS", "english us") == shortcut_key("macOS", "English US")
    assert shortcut_key("macos", "ENGLISH  US") == shortcut_key("macOS", "English US")


@pytest.mark.parametrize(
    ("platform", "layout"),
    [("BeOS", "English US"), ("Linux", "Klingon"), ("Linux", "English US International")],
)
def test_a_platform_or_layout_the_table_lacks_is_refused(platform, layout):
    with pytest.raises(UnknownKeyboard):
        shortcut_key(platform, layout)


def test_the_table_has_every_platform_for_every_layout_but_us_international_off_windows():
    for layout in LAYOUTS:
        for platform in PLATFORMS:
            if layout == "English US International" and platform != "Windows":
                with pytest.raises(UnknownKeyboard):
                    shortcut_key(platform, layout)
            else:
                shortcut_key(platform, layout)


class Recorder:
    def __init__(self):
        self.calls = []

    def window_press(self, **arguments):
        self.calls.append(("window_press", arguments))

    def physical_press(self, key, mods=()):
        self.calls.append(("physical_press", key, list(mods)))


def test_a_press_with_a_logical_event_is_sent_as_the_window_delivers_it():
    app = Recorder()
    shortcut_key("Linux", "Russian").send(app)
    assert app.calls == [("window_press", {"command": "'", "mods": [PRIMARY], "physical": "Quote", "base": "э"})]


def test_a_press_with_no_logical_event_is_sent_as_a_physical_press_alone():
    app = Recorder()
    shortcut_key("Windows", "English US International").send(app)
    assert app.calls == [("physical_press", "Quote", [PRIMARY])]


def test_a_press_can_carry_other_modifiers():
    app = Recorder()
    KeyPress("Quote", "'", "'").send(app, mods=("primary", "shift"))
    assert app.calls[0][1]["mods"] == ["primary", "shift"]
