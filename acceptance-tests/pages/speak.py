"""The Speak screen: its Style language, its text box and the head above it."""

from support.app_driver import AppDriver
from support.languages import LANGUAGE_CODES

HEAD = "speak-head"
STRESS_BUTTON = "speak-stress"

# The language control names each language in that language, whatever the language of the app.
_OWN_NAMES = {"English": "English", "Russian": "Русский", "Ukrainian": "Українська", "Belarusian": "Беларуская"}


class SpeakScreen:
    def __init__(self, app: AppDriver) -> None:
        self.app = app

    def choose_language(self, language: str) -> None:
        """Sets Style → Language to a language the specs name, such as `Russian`."""
        self.app.set_language(LANGUAGE_CODES[language])

    def language(self) -> str | None:
        """The language Style → Language shows, by the name the specs use; else what the control says."""
        chip = self.app.element("speak-lang-chip-name")
        shown = chip.text if chip else None
        return next((name for name, own in _OWN_NAMES.items() if own == shown), shown)

    def write(self, text: str) -> None:
        """Makes `text` what the text box holds."""
        self.app.set_text(text)

    def head_buttons(self) -> set[str]:
        """The keys of the buttons in the text box head, greyed out or not; none when the screen has no head."""
        return {e.key for e in self.app.elements(within=HEAD) if e.role == "button" and e.key}

    def has_stress_button(self) -> bool:
        buttons = self.head_buttons()
        assert buttons, "the screen has no text box head"
        return STRESS_BUTTON in buttons

    def stored_text(self) -> str:
        """The text the app holds for the text box."""
        return self.app.text_box().stored_text

    def shown_text(self) -> str | None:
        """The text the app draws in the text box, or `None` when the screen has no text box."""
        return self.app.text_box().drawn_text
