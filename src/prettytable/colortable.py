"""Colored table support for PrettyTable.

This module provides :class:`ColorTable`, a subclass of
:class:`~prettytable.PrettyTable` that renders borders, junctions,
and default text with ANSI colour codes.  Colours are configured via
the :class:`Theme` dataclass and a small :class:`Themes` registry of
built-in presets.

Example usage::

    from prettytable.colortable import ColorTable, Themes

    table = ColorTable(theme=Themes.OCEAN)
    table.field_names = ["Name", "Value"]
    table.add_row(["pi", 3.14])
    print(table)
"""
from __future__ import annotations

from typing import Any

from .prettytable import PrettyTable

# ANSI reset sequence
RESET_CODE: str = "\x1b[0m"


class Theme:
    """Container for colour and border-character settings used by :class:`ColorTable`.

    Each ``*_color`` parameter accepts one of:

    * A plain ANSI parameter string such as ``"31"`` (red) – it will be
      wrapped into ``\\x1b[31m`` automatically.
    * A full escape sequence already starting with ``\\x1b[`` – passed through
      unchanged.
    * An empty / blank string – treated as *no colour*.

    Parameters
    ----------
    default_color:
        ANSI code applied to normal cell text.
    vertical_color:
        ANSI code applied to the vertical border character.
    horizontal_color:
        ANSI code applied to the horizontal border character.
    junction_color:
        ANSI code applied to the junction (corner / cross) character.
    vertical_char:
        The character used for vertical borders (default ``"|"``).
    horizontal_char:
        The character used for horizontal borders (default ``"-"``).
    junction_char:
        The character used for junctions (default ``"+"``).
    """

    def __init__(
        self,
        default_color: str = "",
        vertical_color: str = "",
        horizontal_color: str = "",
        junction_color: str = "",
        vertical_char: str = "|",
        horizontal_char: str = "-",
        junction_char: str = "+",
    ) -> None:
        self.default_color: str = self.format_code(default_color)
        self.vertical_color: str = self.format_code(vertical_color)
        self.horizontal_color: str = self.format_code(horizontal_color)
        self.junction_color: str = self.format_code(junction_color)
        self.vertical_char: str = vertical_char
        self.horizontal_char: str = horizontal_char
        self.junction_char: str = junction_char

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def format_code(code: str) -> str:
        """Normalise an ANSI colour code string.

        * ``""`` or whitespace-only → ``""``
        * A plain number like ``"34"`` or ``"30;42"`` → ``"\\x1b[34m"``
        * Already prefixed with ``\\x1b[`` → returned unchanged.

        Parameters
        ----------
        code:
            Raw colour code string.

        Returns
        -------
        str
            Normalised ANSI escape sequence, or ``""`` if *code* is blank.
        """
        if not code or not code.strip():
            return ""
        # Normalise various Python escape representations to actual ESC char
        code = code.replace("\033", "\x1b").replace("\u001b", "\x1b")
        if code.startswith("\x1b["):
            return code
        return f"\x1b[{code}m"

    # ------------------------------------------------------------------
    # Rich comparison support (used by tests)
    # ------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Theme):
            return NotImplemented
        return self.__dict__ == other.__dict__

    def __repr__(self) -> str:
        fields = ", ".join(f"{k}={v!r}" for k, v in self.__dict__.items())
        return f"Theme({fields})"


class Themes:
    """Registry of built-in :class:`Theme` presets."""

    DEFAULT: Theme = Theme()
    """No colour – plain ASCII borders (identical to regular PrettyTable)."""

    OCEAN: Theme = Theme(
        default_color="96",
        vertical_color="34",
        horizontal_color="34",
        junction_color="36",
    )
    """Cool blue / cyan colour scheme."""


class ColorTable(PrettyTable):
    """A :class:`~prettytable.PrettyTable` subclass that supports ANSI-coloured output.

    All standard ``PrettyTable`` arguments are accepted.  In addition:

    Parameters
    ----------
    theme:
        A :class:`Theme` instance that controls border colours and characters.
        Defaults to :attr:`Themes.DEFAULT` (no colour).
    **kwargs:
        Forwarded to :class:`~prettytable.PrettyTable`.
    """

    def __init__(self, field_names: Any = None, **kwargs: Any) -> None:
        self._theme: Theme = kwargs.pop("theme", Themes.DEFAULT)
        super().__init__(field_names=field_names, **kwargs)
        self._apply_theme()

    # ------------------------------------------------------------------
    # Theme property
    # ------------------------------------------------------------------

    @property
    def theme(self) -> Theme:
        """Return the current :class:`Theme`."""
        return self._theme

    @theme.setter
    def theme(self, value: Theme) -> None:
        """Set a new :class:`Theme` and re-apply it to border characters."""
        self._theme = value
        self._apply_theme()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _apply_theme(self) -> None:
        """Push the current theme's colours/characters into PrettyTable attrs."""
        t = self._theme

        def _wrap(char: str, color: str) -> str:
            if color:
                return f"{color}{char}{RESET_CODE}"
            return char

        self._vertical_char = _wrap(t.vertical_char, t.vertical_color)
        self._horizontal_char = _wrap(t.horizontal_char, t.horizontal_color)
        self._junction_char = _wrap(t.junction_char, t.junction_color)

    # ------------------------------------------------------------------
    # Overridden output
    # ------------------------------------------------------------------

    def get_string(self, **kwargs: Any) -> str:
        """Return the table as a string, appending an ANSI reset code.

        All keyword arguments are forwarded to
        :meth:`~prettytable.PrettyTable.get_string`.

        Returns
        -------
        str
            The rendered table string with an ANSI reset appended.
        """
        result = super().get_string(**kwargs)
        return result + RESET_CODE
