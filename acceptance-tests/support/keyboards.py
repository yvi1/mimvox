"""The keyboard-layout table of design D8: what a window sends for a key under the primary modifier.

Off macOS a window turns a command chord on a key that types a non-ASCII letter into the US character of that physical
key (`remap_non_ascii_command`): Ctrl+Э arrives as the command of the US apostrophe. On macOS there is no remap and
Cmd+Э arrives as `Command('э')`. On the US-International layout of Windows, Ctrl+' is a dead key and no logical event
arrives at all.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import TYPE_CHECKING

from support.app_driver import PRIMARY

if TYPE_CHECKING:
    from collections.abc import Iterable

    from support.app_driver import AppDriver

APOSTROPHE = "'"
PLATFORMS = ("Windows", "Linux", "macOS")
# The platform of the machine the suite runs on, which the driver's app starts with.
HOST_PLATFORM = {"win32": "Windows", "darwin": "macOS"}.get(sys.platform, "Linux")
# The character each layout puts on the physical key `Quote`, with no modifier.
LAYOUTS = {
    "English US": APOSTROPHE,
    "English US International": APOSTROPHE,
    "Russian": "э",
    "Ukrainian": "є",
    "Belarusian": "э",
    "German": "ä",
    "French": "ù",
}
_US_INTERNATIONAL = ("Windows", "English US International")


class UnknownKeyboard(KeyError):
    """The table has no such platform and layout."""


@dataclass(frozen=True)
class KeyPress:
    """A physical key, the logical event the window sends for it (`None`: no event), and its character on the layout."""

    physical: str
    command: str | None
    base: str | None

    def send(self, app: AppDriver, mods: Iterable[str] = (PRIMARY,)) -> None:
        """Presses the key the way the window does, with `mods` held."""
        if self.command is None:
            app.physical_press(self.physical, list(mods))
        else:
            app.window_press(command=self.command, mods=list(mods), physical=self.physical, base=self.base)


def _name(table: dict[str, object] | tuple[str, ...], name: str, what: str) -> str:
    wanted = " ".join(name.lower().split())
    for known in table:
        if known.lower() == wanted:
            return known
    msg = f"no {what} {name!r}; the table has {', '.join(table)}"
    raise UnknownKeyboard(msg)


def resolve(platform: str, layout: str) -> tuple[str, str]:
    """The table's own spelling of a platform and layout; `UnknownKeyboard` when it lacks them."""
    platform, layout = _name(PLATFORMS, platform, "platform"), _name(LAYOUTS, layout, "layout")
    if layout == "English US International" and platform != _US_INTERNATIONAL[0]:
        msg = f"no {layout} on {platform}; the table has it on {_US_INTERNATIONAL[0]} only"
        raise UnknownKeyboard(msg)
    return platform, layout


def shortcut_key(platform: str, layout: str) -> KeyPress:
    """The press of the stress shortcut: the key `Quote`, whatever the layout types on it."""
    platform, layout = resolve(platform, layout)
    base = LAYOUTS[layout]
    if (platform, layout) == _US_INTERNATIONAL:
        return KeyPress("Quote", None, None)
    return KeyPress("Quote", base if platform == "macOS" else APOSTROPHE, base)


def apostrophe_key(platform: str, layout: str) -> KeyPress:
    """The press of the key that types an apostrophe: `Quote` on a US keyboard, `Digit4` on a French one."""
    platform, layout = resolve(platform, layout)
    if layout == "French":
        return KeyPress("Digit4", APOSTROPHE, APOSTROPHE)
    if layout == "English US":
        return shortcut_key(platform, layout)
    msg = f"the table does not say where {layout} types an apostrophe"
    raise UnknownKeyboard(msg)
