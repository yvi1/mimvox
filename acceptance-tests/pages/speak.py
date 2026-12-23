"""The Speak screen: its Style language, its text box and the head above it."""

import re
from dataclasses import dataclass
from itertools import pairwise

from support.app_driver import AppDriver, DrawnText, Element
from support.keyboards import HOST_PLATFORM, UnknownKeyboard, apostrophe_key, resolve, shortcut_key
from support.languages import LANGUAGE_CODES
from support.letters import Span, locate

HEAD = "speak-head"
STRESS_BUTTON = "speak-stress"
TEXT_BOX = "speak-text"
# What the text box's place holds in Book mode.
BOOK_PANEL = "book-panel"
# Style → Language: its row of title, caption and choice. The captions about the language follow it, in its column.
LANGUAGE_ROW = "speak-lang"
LANGUAGE_CHIP = "speak-lang-chip"
MODEL_NAME = "speak-model-chip-name"
# The model that reads with exact Ukrainian stress; its name is not translated.
EXACT_STRESS_MODEL = "HolosTTS"

# The language control names each language in that language, whatever the language of the app.
_OWN_NAMES = {"English": "English", "Russian": "Русский", "Ukrainian": "Українська", "Belarusian": "Беларуская"}
# How the stress button's name starts in English, the driver's app language; the keys follow.
STRESS_NAME = "Stress this vowel"


# The English captions about word stress, whole: the stress hint with any example, and the exact-stress caption.
_STRESS_CAPTION = re.compile(
    r"Wrong stress\? Type \+ before the stressed vowel: \S+\.|A \+ before a vowel changes a word's stress: \S+\."
)


def is_stress_caption(text: str) -> bool:
    return _STRESS_CAPTION.fullmatch(text) is not None


# What a stray or reworded action line would still write: these words of it, or a stress shortcut.
_ACTION_WORDS = "put the caret before the stressed vowel"
_SHORTCUTS = ("Ctrl+'", "Cmd+'")


def action_line(keys: str) -> str:
    """The whole action line in English (design D7): a part of it would let `Shift+Ctrl+'` pass for `Ctrl+'`."""
    return f"Or {_ACTION_WORDS} and press {keys}."


# The guide under Marks. Its sections have no key: a section is what holds its title.
GUIDE = "speak-guide-menu-panel"
_WORD_STRESS = "Word stress"
# What a stray or reworded shortcut line of the guide would still write, or a stress shortcut.
_SHORTCUT_LINE_WORDS = "put or remove the accent"


def word_stress_section(mark: str) -> list[str]:
    """The guide's Word stress section in English without a shortcut: its title, its two lines and their example."""
    return [
        _WORD_STRESS,
        (
            f"Put {mark} before the stressed vowel, or write that vowel as a capital or with an acute accent. "
            "Works in Ukrainian, Russian and Belarusian."
        ),
        "співак+ом · співакОм · співако\u0301м",
        "Exact Ukrainian stress (HolosTTS) sets the stress itself; if a word comes out wrong, a + fixes it.",
    ]


def guide_shortcut_line(keys: str) -> str:
    """The whole line the guide adds in a stress language, in English (design D7)."""
    return (
        f"In the text box, press {keys} to put or remove the accent on a vowel, "
        "also to fix a word that Exact Ukrainian stress got wrong."
    )


def _parent(path: str) -> str:
    return path.rpartition("/")[0]


def stress_button_naming(keys: str) -> str:
    """The stress button's whole name in English: a part of it would let `Shift+Ctrl+'` pass for `Ctrl+'`."""
    return f"{STRESS_NAME} ({keys})"


@dataclass(frozen=True)
class Spoken:
    """One control or group as a screen reader has it."""

    key: str | None
    role: str
    name: str | None


@dataclass(frozen=True)
class GuideLine:
    """One text of the guide: what it says, and what the window draws of it, `None` when nothing of it can be seen."""

    written: str
    drawn: DrawnText | None


def _under(node: dict) -> list[dict]:
    """The nodes inside `node` of the accessibility tree, in reading order."""
    return [found for child in node.get("children", []) for found in (child, *_under(child))]


class SpeakScreen:
    def __init__(self, app: AppDriver) -> None:
        self.app = app
        # The user's keyboard: a US one on the machine's platform until a step names another.
        self.platform = HOST_PLATFORM
        self.layout = "English US"

    def run_on(self, platform: str) -> None:
        """Runs the app as on `Windows`, `Linux` or `macOS`; the user's keyboard is then on that platform."""
        self.platform, _ = resolve(platform, "English US")
        self.app.set_platform(self.platform.lower())

    def use_layout(self, layout: str) -> None:
        """Chooses the keyboard layout. The app has no setting for it: it shows only in what a key press sends."""
        _, self.layout = resolve(self.platform, layout)

    def choose_language(self, language: str) -> None:
        """Sets Style → Language to a language the specs name, such as `Russian`."""
        self.app.set_language(LANGUAGE_CODES[language])

    def language(self) -> str | None:
        """The language Style → Language shows, by the name the specs use; else what the control says."""
        chip = self.app.element("speak-lang-chip-name")
        shown = chip.text if chip else None
        return next((name for name, own in _OWN_NAMES.items() if own == shown), shown)

    def use_english(self) -> None:
        """Sets the language of the app's own texts to English."""
        self.app.set_app_language("en")

    def _language_row(self, elements: list[Element]) -> Element:
        row = next((e for e in elements if e.key == LANGUAGE_ROW), None)
        assert row is not None, "the screen has no Style → Language"
        return row

    def language_heading(self) -> list[str]:
        """What is drawn as the title and caption of Style → Language, beside its choice."""
        row = self._language_row(self.app.elements()).path
        chip = f"{row}/{LANGUAGE_CHIP}/"
        return [t.text for t in self.app.drawn_texts() if t.path.startswith(f"{row}/") and not t.path.startswith(chip)]

    def language_captions(self) -> list[DrawnText]:
        """The captions drawn in the column of Style → Language, top to bottom, not what its boxes say."""
        return self._drawn_lines(self._language_column(self.app.elements()))

    def captions_under_language(self) -> list[DrawnText]:
        """Those of `language_captions` that come after the row of Style → Language."""
        return self._drawn_lines(self._under_language_row(self.app.elements()))

    def _drawn_lines(self, elements: list[Element]) -> list[DrawnText]:
        """What the window draws of the lines of text among `elements` that the user can scroll to and see."""
        return [line for e in elements if e.role == "text" and (line := self._read(e)) is not None]

    def _read(self, element: Element) -> DrawnText | None:
        """What the window draws of `element` once the user has scrolled to it, or `None` when none of it is seen."""
        self.app.reveal(element.path)
        now = next((e for e in self.app.elements() if e.path == element.path), None)
        if now is None or not now.can_be_seen:
            return None
        return next((t for t in self.app.drawn_texts() if t.path == element.path), None)

    def stress_captions(self) -> list[str]:
        """Every caption about word stress the window draws, wherever it is."""
        return [t.text for t in self.app.drawn_texts() if is_stress_caption(t.text)]

    def stress_keys(self) -> str:
        """The keys of the stress shortcut as the app names them on the user's platform."""
        return "Cmd+'" if self.platform == "macOS" else "Ctrl+'"

    def _language_column(self, elements: list[Element]) -> list[Element]:
        """What stands in the column of Style → Language, top to bottom, its boxes included."""
        column = _parent(self._language_row(elements).path)
        return [e for e in elements if _parent(e.path) == column]

    def _under_language_row(self, elements: list[Element]) -> list[Element]:
        column = self._language_column(elements)
        return column[column.index(self._language_row(elements)) + 1 :]

    def line_after_stress_caption(self) -> DrawnText | None:
        """The caption drawn right after a stress caption that reads whole under Style → Language, or `None`."""
        for above, below in pairwise(self._under_language_row(self.app.elements())):
            if any(t.readable and is_stress_caption(t.text) for t in self._drawn_lines([above])):
                return next(iter(self._drawn_lines([below])), None)
        return None

    def action_line_mentions(self) -> list[str]:
        """Every text of the window, drawn or only laid out, that words the action line or names a stress shortcut."""
        texts = {t.path: t.text for t in self.app.drawn_texts()}
        for element in self.app.elements():
            if element.text:
                texts.setdefault(element.path, element.text)
        return [t for t in texts.values() if _ACTION_WORDS in t.lower() or any(keys in t for keys in _SHORTCUTS)]

    def other_language_lines(self) -> list[str]:
        """The lines of Style → Language, seen or not, that are neither the stress hint nor the exact-stress caption."""
        lines = self._language_column(self.app.elements())
        return [e.text or "" for e in lines if e.role == "text" and not is_stress_caption(e.text or "")]

    def open_guide(self) -> None:
        """Clicks Marks, then its item for the guide."""
        self.app.open_guide()

    def guide_is_shown(self) -> bool:
        panel = self.app.element(GUIDE)
        return panel is not None and panel.can_be_seen

    def word_stress_lines(self) -> list[GuideLine]:
        """The texts of the guide's Word stress section, its title first, top to bottom."""
        elements = [e for e in self.app.elements(within=GUIDE) if e.role == "text"]
        titles = [e.path for e in elements if e.text == _WORD_STRESS]
        assert len(titles) == 1, f"the guide on the screen has {len(titles)} Word stress sections"
        section = _parent(titles[0])
        return [GuideLine(e.text or "", self._read(e)) for e in elements if e.path.startswith(f"{section}/")]

    def guide_shortcut_mentions(self, keys: str) -> list[str]:
        """Every text of the guide, seen or not, that words its shortcut line or names `keys` or a stress shortcut."""
        marks = (_SHORTCUT_LINE_WORDS, keys, *_SHORTCUTS)
        return [t for t in self.app.texts(within=GUIDE) if any(mark in t for mark in marks)]

    def choose_mode(self, mode: str) -> None:
        """Switches Speak to `Text` or `Book` mode."""
        self.app.set_mode(mode.lower())

    def mode(self) -> str | None:
        """The mode the screen is in, by what it shows: the text box or the book; `None` for neither or both."""
        keys = {e.key for e in self.app.elements() if e.can_be_seen}
        shown = [mode for mode, key in (("Text", TEXT_BOX), ("Book", BOOK_PANEL)) if key in keys]
        return shown[0] if len(shown) == 1 else None

    def turn_on_exact_stress(self) -> None:
        self.app.set_exact_stress(on=True)

    def turn_off_exact_stress(self) -> None:
        self.app.set_exact_stress(on=False)

    def reads_with_exact_stress(self) -> bool:
        """Whether Style → Model names the exact-stress model, so the setting is on and applies to this language."""
        model = self.app.element(MODEL_NAME)
        return model is not None and model.text == EXACT_STRESS_MODEL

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

    def offers_stress_button(self) -> bool:
        """Whether the screen has the stress button; unlike `has_stress_button`, it needs no text box head."""
        return STRESS_BUTTON in self.head_buttons()

    def stress_button(self) -> Element:
        """The stress button of the text box head, as the user has it."""
        button = next((e for e in self.app.elements(within=HEAD) if e.key == STRESS_BUTTON), None)
        assert button is not None, "the text box head has no stress button"
        return button

    def press_stress_button(self) -> None:
        """Clicks the stress button where it is drawn; a greyed-out one takes the click and does nothing."""
        self.app.press_button(STRESS_BUTTON)

    def point_at_stress_button(self) -> None:
        """Rests the pointer on the stress button, greyed out or not, long enough for a tooltip."""
        self.app.hover(STRESS_BUTTON)

    def tooltip(self) -> str | None:
        """The tooltip the window shows now, or `None`."""
        return self.app.tooltip()

    def read_head_aloud(self) -> list[Spoken]:
        """What a screen reader finds in the text box head, in reading order."""
        root = self.app.accessibility_tree()
        head = next((node for node in (root, *_under(root)) if node.get("key") == HEAD), None)
        assert head is not None, "a screen reader finds no text box head"
        return [Spoken(node.get("key"), node["role"], node.get("name")) for node in _under(head)]

    def stress_button_in(self, reading: list[Spoken]) -> Spoken | None:
        return next((spoken for spoken in reading if spoken.key == STRESS_BUTTON), None)

    def press_stress_shortcut(self) -> None:
        """Holds the platform's shortcut key and presses the key where a US keyboard has the apostrophe."""
        shortcut_key(self.platform, self.layout).send(self.app)

    def press_ctrl_with_apostrophe_key(self) -> None:
        """Holds Ctrl and presses the key that types an apostrophe on the layout, on Windows, as the specs have it."""
        if self.platform != "Windows":
            msg = f"the table has Ctrl with the apostrophe key on Windows only, not on {self.platform}"
            raise UnknownKeyboard(msg)
        apostrophe_key(self.platform, self.layout).send(self.app)

    def leave_text_box(self) -> None:
        """Clicks on plain content of the screen, outside the text box."""
        self.app.set_focus(on=False)

    def undo(self) -> None:
        """Presses the Undo shortcut once, where the keyboard focus is."""
        self.app.undo()

    def redo(self) -> None:
        """Presses the Redo shortcut once, where the keyboard focus is."""
        self.app.redo()

    def tab_to_stress_button(self) -> None:
        """Presses Tab from where the focus is until the stress button has it; a greyed-out one never gets it."""
        self.app.tab_to(STRESS_BUTTON)

    def press_space(self) -> None:
        """Presses the Space key on what has the focus."""
        self.app.press_space()

    def focus(self) -> list[str]:
        """What has the keyboard focus, by key or else by place; empty when nothing has it."""
        return [e.key or e.path for e in self.app.elements() if e.focused]

    def text_box_has_focus(self) -> bool:
        return TEXT_BOX in self.focus()

    def stored_text(self) -> str:
        """The text the app holds for the text box."""
        return self.app.text_box().stored_text

    def shown_text(self) -> str | None:
        """The text the app draws in the text box, or `None` when the screen has no text box."""
        return self.app.text_box().drawn_text

    def shown_text_is_readable(self) -> bool:
        """Whether all the text box draws can be read; an empty one has nothing to read."""
        if not self.shown_text():
            return True
        line = self._read(next(e for e in self.app.elements() if e.key == TEXT_BOX))
        return line is not None and line.readable

    def find_letters(self, letter: str, word: str) -> Span:
        """Where `letter` of `word` stands in the text the app holds, as the specs name them."""
        return locate(self.stored_text(), letter, word)

    def end_of_text(self) -> int:
        return len(self.stored_text().encode())

    def select(self, start: int, end: int) -> None:
        """Selects these bytes of the text; with `start == end`, puts the caret there."""
        self.app.set_selection(start, end)

    def selection(self) -> tuple[int, int]:
        """The bytes the app has selected in the text box."""
        return self.app.text_box().selection

    def copy_all(self) -> None:
        """Goes into the text box, selects all of it and copies it."""
        self.app.set_focus(on=True)
        self.app.select_all()
        self.app.copy()

    def clipboard(self) -> str | None:
        return self.app.clipboard()

    def generate(self) -> None:
        self.app.generate()

    def asked_to_speak(self) -> list[str]:
        """The texts the engine has been asked to speak, oldest first."""
        return self.app.asked_to_speak()

    def saved_text(self) -> str | None:
        """What `speak-text.txt` holds, or `None` when there is no such file."""
        return self.app.speak_text_file()
