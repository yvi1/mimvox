"""The Speak screen: its Style language and its text box."""

from support.app_driver import AppDriver
from support.languages import LANGUAGE_CODES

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

    def stored_text(self) -> str:
        """The text the app holds for the text box."""
        return self.app.text_box().stored_text

    def shown_text(self) -> str | None:
        """The text the app draws in the text box, or `None` when the screen has no text box."""
        return self.app.text_box().drawn_text
