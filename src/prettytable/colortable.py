"""Colored table support for PrettyTable.

This module provides a small theming system and a `ColorTable` subclass of
`PrettyTable` that can render table borders and text with ANSI color codes.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .prettytable import PrettyTable

RESET_CODE = "\x1b[0m"


@dataclass(eq=True)
class Theme:
    """Container for ANSI color settings and border characters.

    Attributes:
        default_color: ANSI color code to use for cell text (e.g. "31" or "\x1b[31m").
        vertical_color: ANSI color code for vertical border characters.
        horizontal_color: ANSI color code for horizontal border characters.
        junction_color: ANSI color code for junction characters.
        vertical_char: Character used for vertical borders (defaults to ``|``).
        horizontal_char: Character used for horizontal borders (defaults to ``-``).
        junction_char: Character used for junctions (defaults to ``+``).
    """

    default_color: str = ""
    vertical_color: str = ""
    horizontal_color: str = ""
    junction_color: str = ""
    vertical_char: str = "|"
    horizontal_char: str = "-"
    junction_char: str = "+"

    @staticmethod
    def format_code(code: str) -> str:
        """Normalize color codes.

        - If ``code`` is empty or whitespace, return an empty string.
        - If ``code`` already starts with an escape (``\x1b[`` or ``\033[``),
          normalise to ``\x1b[...m`` and return.
        - If ``code`` is digits or contains ``;`` (e.g. "30;42"), wrap into
          an ANSI escape like ``"\x1b[30;42m"``.
        """
        if not code or not code.strip():
            return ""
        code = code.strip()
        # Accept common escape representations and normalise to \x1b[...m
        # Replace different escape prefixes with the canonical one
        if code.startswith("\x1b[") and code.endswith("m"):
            return code
        if code.startswith("\033[") and code.endswith("m"):
            return code.replace("\033[", "\x1b[")
        if code.startswith("\u001b[") and code.endswith("m"):
            return code.replace("\u001b[", "\x1b[")
        # Otherwise assume a plain numeric code like "31" or "30;42"
        return f"\x1b[{code}m"


class Themes:
    """Registry of built-in themes for ColorTable.

    Use as `Themes.DEFAULT` or `Themes.OCEAN`.
    """

    DEFAULT = Theme()
    # OCEAN: bluish borders and cyan text on default terminals
    OCEAN = Theme(
        default_color="37",
        vertical_color="36",
        horizontal_color="34",
        junction_color="35",
        vertical_char="|",
        horizontal_char="-",
        junction_char="+",
    )


class ColorTable(PrettyTable):
    """A `PrettyTable` that can render colored borders and text using a `Theme`.

    The `theme` argument may be a :class:`Theme` instance. Setting the
    :attr:`theme` property updates the table's border character attributes so
    that subsequent calls to :meth:`get_string` output ANSI escape sequences
    around border characters. A final reset escape is appended to the end of
    the table output to avoid leaking colors to the terminal.
    """

    theme: Theme

    def __init__(self, *args, theme: Optional[Theme] = None, **kwargs):
        self.theme = theme or Themes.DEFAULT
        super().__init__(*args, **kwargs)
        # Apply theme to current instance so the instance state reflects the
        # theme immediately (matching constructor vs setter behaviour).
        self._apply_theme()

    def _colorize(self, char: str, color_code: str, default_code: str) -> str:
        """Return a possibly-colored character embedding resets.

        The returned string has the form: ``{color}{char}{RESET}{default}`` if
        ``color`` is non-empty. If ``color`` is empty the raw character is
        returned.
        """
        color = Theme.format_code(color_code)
        default = Theme.format_code(default_code)
        if not color:
            return char
        # Ensure that after the colored char we restore the default color so
        # surrounding text keeps using ``default_color``.
        return f"{color}{char}{RESET_CODE}{default}"

    def _apply_theme(self) -> None:
        """Apply the current :attr:`theme` to the table's border characters.

        This updates the underlying ``_vertical_char``, ``_horizontal_char``
        and junction attributes so that internal rendering uses the colored
        variants. The original character shapes are preserved; only ANSI
        sequences are wrapped around them.
        """
        # Cache original base characters (without ANSI codes) for equality
        # comparisons and predictable behaviour.
        base_v = self.theme.vertical_char
        base_h = self.theme.horizontal_char
        base_j = self.theme.junction_char

        # Format color and default codes
        default_code = self.theme.default_color
        v_code = self.theme.vertical_color
        h_code = self.theme.horizontal_color
        j_code = self.theme.junction_color

        colored_v = self._colorize(base_v, v_code, default_code)
        colored_h = self._colorize(base_h, h_code, default_code)
        colored_j = self._colorize(base_j, j_code, default_code)

        # Update the underlying attributes used by PrettyTable. We set both
        # the generic attributes and the edge/junction variants so that all
        # rendering paths use the colored symbols.
        self._vertical_char = colored_v
        self._horizontal_char = colored_h
        self._junction_char = colored_j
        self._top_junction_char = colored_j
        self._bottom_junction_char = colored_j
        self._right_junction_char = colored_j
        self._left_junction_char = colored_j
        self._top_right_junction_char = colored_j
        self._top_left_junction_char = colored_j
        self._bottom_right_junction_char = colored_j
        self._bottom_left_junction_char = colored_j

    @property
    def theme(self) -> Theme:
        """Current :class:`Theme` in use for this table."""
        return self.__dict__.get("_theme", Themes.DEFAULT)

    @theme.setter
    def theme(self, value: Theme) -> None:
        self._theme = value
        # If PrettyTable.__init__ hasn't run yet, don't fail; applying the
        # theme will be done by :meth:`__init__` after the base constructor.
        if "_field_names" in self.__dict__:
            self._apply_theme()

    def get_string(self, **kwargs) -> str:
        """Return the table as a string; embed reset code at the end.

        Keyword arguments are forwarded to :meth:`PrettyTable.get_string`.
        """
        # If the caller overrides the border characters via kwargs, prefer
        # those — but wrap them in the theme's colors if present.
        options = {}
        # For each border/junction variant, prepare a possibly-colored value.
        for key, base_char, color_code in (
            ("vertical_char", self.theme.vertical_char, self.theme.vertical_color),
            (
                "horizontal_char",
                self.theme.horizontal_char,
                self.theme.horizontal_color,
            ),
            ("junction_char", self.theme.junction_char, self.theme.junction_color),
            ("top_junction_char", self.theme.junction_char, self.theme.junction_color),
            (
                "bottom_junction_char",
                self.theme.junction_char,
                self.theme.junction_color,
            ),
            ("left_junction_char", self.theme.junction_char, self.theme.junction_color),
            ("right_junction_char", self.theme.junction_char, self.theme.junction_color),
            (
                "top_left_junction_char",
                self.theme.junction_char,
                self.theme.junction_color,
            ),
            (
                "top_right_junction_char",
                self.theme.junction_char,
                self.theme.junction_color,
            ),
            (
                "bottom_left_junction_char",
                self.theme.junction_char,
                self.theme.junction_color,
            ),
            (
                "bottom_right_junction_char",
                self.theme.junction_char,
                self.theme.junction_color,
            ),
        ):
            options[key] = self._colorize(base_char, color_code, self.theme.default_color)

        # Merge provided kwargs (which may override the above) and call super.
        options.update(kwargs)
        s = super().get_string(**options)
        # Ensure we end with a final reset so terminal state is not affected.
        return s + RESET_CODE


__all__ = ["Theme", "Themes", "ColorTable", "RESET_CODE"]
