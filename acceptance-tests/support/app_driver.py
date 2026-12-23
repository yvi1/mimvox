"""The Python client of the headless app driver's JSON protocol (design D8): what a user does and sees in Speak.

A command answers once the app has settled. A failed command raises `DriverError` with the driver's own message; an
observation never raises for something that is not there, it says so (`None`, an empty list).

Letters are named by byte ranges of the stored text; `support.letters` turns "the "у" of "мука"" into them.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from support.driver_process import DriverError, DriverProcess

if TYPE_CHECKING:
    from collections.abc import Iterable

PRIMARY = "primary"
SHIFT = "shift"
ALT = "alt"
CTRL = "ctrl"
# Well above the focusable elements of the window, so only a focus that never comes round gets there.
TAB_LIMIT = 100
# How far the layout's rounding, in points, may put a text past the edge of its box or of the view.
_ROUNDING = 0.5


@dataclass(frozen=True)
class TextBox:
    """The Speak text box as the user has it."""

    stored_text: str
    drawn_text: str | None
    selection: tuple[int, int]
    focused: bool

    @property
    def caret(self) -> int | None:
        return self.selection[0] if self.selection[0] == self.selection[1] else None


@dataclass(frozen=True)
class Element:
    """One live element of the window: a button, a text, the text box."""

    key: str | None
    path: str
    role: str
    label: str | None
    help: str | None
    text: str | None
    focusable: bool
    focused: bool
    # What a screen reader is told; `None` for an element the accessibility tree does not have.
    disabled: bool | None
    # How solid it is drawn: 1 unless it, or what holds it, is faded.
    opacity: float
    # `[x, y, width, height]`: what the clips around it leave of it.
    visible: tuple[float, float, float, float]

    @property
    def can_be_seen(self) -> bool:
        _, _, width, height = self.visible
        return width > 0 and height > 0 and self.opacity > 0

    @property
    def enabled(self) -> bool:
        """A control that is greyed out is not focusable."""
        return self.focusable


@dataclass(frozen=True)
class DrawnText:
    """One text the window draws, by the path of its element; `elided` when it is cut with an ellipsis."""

    path: str
    text: str
    elided: bool
    # `[width, height]` of the whole text as laid out.
    ink: tuple[float, float]
    # `[x0, y0, x1, y1]` in window points: the box it draws in, and what the clips and the window leave in view.
    box: tuple[float, float, float, float]
    clip: tuple[float, float, float, float]

    @property
    def readable(self) -> bool:
        """Whether all of it can be read now: whole, inside its box, and none of the box outside the view."""
        x0, y0, x1, y1 = self.box
        left, top, right, bottom = self.clip
        width, height = self.ink
        fits = width <= x1 - x0 + _ROUNDING and height <= y1 - y0 + _ROUNDING
        in_view = x0 >= left - _ROUNDING and y0 >= top - _ROUNDING
        in_view = in_view and x1 <= right + _ROUNDING and y1 <= bottom + _ROUNDING
        return fits and in_view and not self.elided


@dataclass(frozen=True)
class WindowKey:
    """The last key that reached the window's own key handler, and what the app saw with it: the physical key's code
    (`None` for a key with no physical origin) and the modifiers."""

    key: str
    physical_key: str | None
    event_mods: frozenset[str]
    held_mods: frozenset[str]


class AppDriver:
    """Commands and observations, one method each. `process` is a started `DriverProcess`."""

    def __init__(self, process: DriverProcess) -> None:
        self.process = process

    def _ask(self, name: str, /, **arguments: object) -> dict:
        answer = self.process.request({**arguments, "cmd": name})
        if answer.get("ok") is not True:
            msg = f"{name}: {answer.get('error', answer)}"
            raise DriverError(msg)
        return answer

    # Setting the app up

    def set_text(self, text: str) -> None:
        self._ask("set_text", text=text)

    def set_language(self, code: str) -> None:
        """The Speak language, by its code: `ru`, `uk`, `be`, `en`."""
        self._ask("set_language", code=code)

    def set_exact_stress(self, *, on: bool) -> None:
        self._ask("set_exact_stress", on=on)

    def set_mode(self, mode: str) -> None:
        """`text` or `book`."""
        self._ask("set_mode", mode=mode)

    def set_app_language(self, code: str) -> None:
        """The language of the app's own texts. The driver starts in English."""
        self._ask("set_app_language", code=code)

    def set_platform(self, platform: str) -> None:
        """`linux`, `windows` or `macos`: the app's own platform value, so it decides how the app names its shortcuts
        and which keys the primary modifier holds for its handlers (Ctrl on Linux and Windows, Cmd on macOS)."""
        self._ask("set_platform", platform=platform)

    def set_selection(self, start: int, end: int) -> None:
        """Puts the caret or the selection on bytes of the stored text."""
        self._ask("set_selection", start=start, end=end)

    def set_focus(self, *, on: bool) -> None:
        """Gives the text box the keyboard focus, or clicks on plain content so that it has none."""
        self._ask("set_focus", on=on)

    def set_clipboard(self, text: str) -> None:
        self._ask("set_clipboard", text=text)

    # What the user does

    def key(
        self,
        *,
        text: str | None = None,
        command: str | None = None,
        named: str | None = None,
        mods: Iterable[str] = (),
        physical: str | None = None,
        base: str | None = None,
    ) -> None:
        """One key as a window sends it: the logical event (`text`, `command` or `named`) with its physical key."""
        given = {"text": text, "command": command, "named": named, "physical": physical, "base": base}
        self._ask("key", mods=list(mods), **{name: value for name, value in given.items() if value is not None})

    def window_press(self, *, physical: str, command: str, base: str, mods: Iterable[str] = ()) -> None:
        """A shortcut's press and release as a window delivers them: the physical key with its logical command, both
        with the modifiers of the app's platform."""
        self._ask("key", physical=physical, command=command, base=base, mods=list(mods), window=True)

    def physical_press(self, key: str, mods: Iterable[str] = ()) -> None:
        """A physical key pressed and released with no logical event, as a dead key leaves it."""
        self._ask("physical", key=key, mods=list(mods))

    def type_text(self, text: str) -> None:
        self._ask("type", text=text)

    def click(self, start: int, end: int, *, clicks: int = 1, mods: Iterable[str] = ()) -> None:
        """Clicks the letter at bytes `start:end` of the stored text, a little before its middle."""
        self._ask("click", start=start, end=end, clicks=clicks, mods=list(mods))

    def double_click(self, start: int, end: int) -> None:
        self.click(start, end, clicks=2)

    def press_button(self, key: str) -> None:
        """Presses the element with this key, where its centre is."""
        self._ask("press", key=key)

    def hover(self, key: str) -> None:
        """Rests the pointer on the element with this key for longer than the tooltip's delay."""
        self._ask("hover", key=key)

    def tab(self) -> None:
        self.key(named="Tab", physical="Tab")

    def tab_to(self, key: str, *, backwards: bool = False) -> None:
        """Presses Tab (Shift+Tab when `backwards`) until the element with this key has the focus.

        Fails when the focus returns to where it has already been, or after `TAB_LIMIT` presses.
        """
        seen: set[tuple[str, ...]] = set()
        focused = [e for e in self.elements() if e.focused]
        while all(e.key != key for e in focused):
            stop = tuple(e.path for e in focused)
            if stop in seen:
                msg = f"{key!r} is not in the focus order"
                raise DriverError(msg)
            if len(seen) == TAB_LIMIT:
                msg = f"no focus on {key!r} after {TAB_LIMIT} presses of Tab"
                raise DriverError(msg)
            seen.add(stop)
            self.key(named="Tab", mods=[SHIFT] if backwards else [], physical="Tab")
            focused = [e for e in self.elements() if e.focused]

    def press_space(self) -> None:
        self.key(text=" ", physical="Space")

    def insert_mark(self, mark: str) -> None:
        """Opens Marks if it is closed and presses the item of `mark`, which must not be greyed out."""
        self._ask("insert_mark", mark=mark)

    def open_guide(self) -> None:
        self._ask("open_guide")

    def reveal(self, path: str) -> None:
        """Scrolls as a user would until the text at `path` is in view, as far as the window scrolls."""
        self._ask("reveal", path=path)

    def wheel(self, key: str, dy: float) -> None:
        """Turns the wheel over the element with this key; a positive `dy` moves the content down."""
        self._ask("wheel", key=key, dy=dy)

    def select_all(self) -> None:
        self.key(command="a", mods=[PRIMARY], physical="KeyA")

    def copy(self) -> None:
        self.key(command="c", mods=[PRIMARY], physical="KeyC")

    def paste(self, text: str) -> None:
        """Puts `text` on the driver's clipboard and presses the paste shortcut."""
        self.set_clipboard(text)
        self.key(command="v", mods=[PRIMARY], physical="KeyV")

    def undo(self) -> None:
        self.key(command="z", mods=[PRIMARY], physical="KeyZ")

    def redo(self) -> None:
        self.key(command="z", mods=[PRIMARY, SHIFT], physical="KeyZ")

    def generate(self) -> None:
        """Presses Generate and waits for the fake engine to finish the speech."""
        self._ask("generate")

    # What the user sees

    def text_box(self) -> TextBox:
        answer = self._ask("observe")
        selection = answer["selection"]
        return TextBox(
            stored_text=answer["stored_text"],
            drawn_text=answer["drawn_text"],
            selection=(selection["start"], selection["end"]),
            focused=answer["focused"],
        )

    def elements(self, within: str | None = None) -> list[Element]:
        """Every live element, or those at and under the one with key `within`."""
        arguments = {} if within is None else {"within": within}
        return [
            Element(
                key=e["key"],
                path=e["path"],
                role=e["role"],
                label=e["label"],
                help=e["help"],
                text=e["text"],
                focusable=e["focusable"],
                focused=e["focused"],
                disabled=e["disabled"],
                opacity=e["opacity"],
                visible=tuple(e["visible"]),
            )
            for e in self._ask("elements", **arguments)["elements"]
        ]

    def element(self, key: str) -> Element | None:
        return next((e for e in self.elements() if e.key == key), None)

    def texts(self, within: str | None = None) -> list[str]:
        """What the window writes: the text of every text element."""
        return [e.text for e in self.elements(within) if e.text]

    def drawn_texts(self) -> list[DrawnText]:
        """Every text the window draws, the text box's included."""
        return [
            DrawnText(t["path"], t["text"], t["elided"], tuple(t["ink"]), tuple(t["box"]), tuple(t["clip"]))
            for t in self._ask("drawn_texts")["texts"]
        ]

    def window_key(self) -> WindowKey | None:
        """The last key the focused control left to the window (focus outside the text box), or `None` if none came."""
        key = self._ask("window_key")["window_key"]
        if key is None:
            return None
        return WindowKey(key["key"], key["physical_key"], frozenset(key["event_mods"]), frozenset(key["held_mods"]))

    def tooltip(self) -> str | None:
        """The tooltip the window shows now, or `None`. It is not an element of the tree, and it differs from `help`."""
        return self._ask("tooltip")["text"]

    def accessibility_tree(self) -> dict:
        """What a screen reader is given: the root node, each with its `role`, its `key`, `name`, `states` and
        `children` where it has them. It is not the element tree of `elements`."""
        return self._ask("accessibility")["tree"]

    def clipboard(self) -> str | None:
        return self._ask("clipboard")["text"]

    def speak_text_file(self) -> str | None:
        """`speak-text.txt` of the driver's data folder after a bounded wait for the background write."""
        return self._ask("speak_text_file")["text"]

    def asked_to_speak(self) -> list[str]:
        """The text of each `tts.generate` the fake engine got."""
        requests = self._ask("engine_requests")["requests"]
        return [r["params"]["text"] for r in requests if r["method"] == "tts.generate"]
