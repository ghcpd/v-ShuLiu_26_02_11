"""ANSI color code support for PrettyTable.

This module provides the ColorTable class and associated utilities for rendering
tables with ANSI color codes for borders, junctions, and default text colors,
while maintaining full backward compatibility with the base PrettyTable class.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from prettytable import PrettyTable


# ANSI color reset code
RESET_CODE: str = "\x1b[0m"


@dataclass
class Theme:
    """A color theme for ColorTable.

    Attributes:
        default_color: ANSI color code (or empty string) for default text.
        vertical_color: ANSI color code (or empty string) for vertical border chars.
        horizontal_color: ANSI color code (or empty string) for horizontal border chars.
        junction_color: ANSI color code (or empty string) for junction chars.
        vertical_char: Character used for vertical borders (default: "|").
        horizontal_char: Character used for horizontal borders (default: "-").
        junction_char: Character used for junctions (default: "+").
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
        """Convert a color code to ANSI escape sequence format.

        Handles:
        - Plain number strings (e.g., "34" → "\\x1b[34m")
        - Already-formatted ANSI codes (pass through)
        - Blank/whitespace input (return "")

        Args:
            code: A color code string.

        Returns:
            Formatted ANSI escape sequence or empty string.
        """
        # Strip whitespace
        code = code.strip()

        # Empty string
        if not code:
            return ""

        # Already formatted (starts with escape character)
        if code.startswith(("\x1b[", "\033[")):
            # Normalize both forms of escape to \x1b[
            code = code.replace("\033[", "\x1b[")
            return code

        # Plain format like "34" or "30;42" - add the wrapping
        return f"\x1b[{code}m"


class Themes:
    """Registry of predefined color themes for ColorTable."""

    DEFAULT: Theme = Theme()
    """No colors (default theme)."""

    OCEAN: Theme = Theme(
        default_color="38;5;14",
        vertical_color="38;5;18",
        horizontal_color="38;5;18",
        junction_color="38;5;18",
    )
    """Ocean-themed table with cyan/navy colors."""


class ColorTable(PrettyTable):
    """A PrettyTable subclass that supports ANSI color codes for borders.

    This class extends PrettyTable with the ability to apply a color theme
    that colorizes borders, junctions, and default text while maintaining
    full backward compatibility with the base class.

    Example:
        >>> table = ColorTable(theme=Themes.OCEAN)
        >>> table.field_names = ["Name", "Color"]
        >>> table.add_row(["Ocean", "Blue"])
        >>> print(table.get_string())
    """

    def __init__(self, field_names=None, **kwargs) -> None:
        """Initialize a ColorTable.

        Accepts all PrettyTable keyword arguments plus:

        Args:
            field_names: List of field names for the table.
            theme: A Theme instance to apply to the table (optional).
            **kwargs: Additional arguments passed to PrettyTable.
        """
        # Extract theme before passing to parent
        theme = kwargs.pop("theme", None)
        super().__init__(field_names=field_names, **kwargs)
        self._theme: Optional[Theme] = None
        if theme is not None:
            self.theme = theme

    @property
    def theme(self) -> Optional[Theme]:
        """Get the current color theme.

        Returns:
            The current Theme or None if no theme is applied.
        """
        return self._theme

    @theme.setter
    def theme(self, theme: Optional[Theme]) -> None:
        """Set the color theme and apply it to the table.

        Args:
            theme: A Theme instance to apply, or None to clear.
        """
        self._theme = theme
        self._apply_theme()

    def _apply_theme(self) -> None:
        """Apply the current theme to border characters.

        This wraps border characters with their corresponding color codes
        from the theme.
        """
        if self._theme is None:
            return

        # Helper to wrap a character with color
        def wrap_char(char: str, color: str) -> str:
            if not color:
                return char
            formatted = Theme.format_code(color)
            return formatted + char + RESET_CODE

        # Apply colors to border characters
        self._vertical_char = wrap_char(
            self._theme.vertical_char, self._theme.vertical_color
        )
        self._horizontal_char = wrap_char(
            self._theme.horizontal_char, self._theme.horizontal_color
        )
        self._junction_char = wrap_char(
            self._theme.junction_char, self._theme.junction_color
        )

        # Apply to all junction variants (for fancy borders)
        junction_variants = [
            "_top_junction_char",
            "_bottom_junction_char",
            "_right_junction_char",
            "_left_junction_char",
            "_top_right_junction_char",
            "_top_left_junction_char",
            "_bottom_right_junction_char",
            "_bottom_left_junction_char",
        ]
        for attr in junction_variants:
            if hasattr(self, attr):
                original = getattr(self, attr)
                if original:
                    setattr(
                        self,
                        attr,
                        wrap_char(original, self._theme.junction_color),
                    )

    def get_string(self, **kwargs) -> str:
        """Get the string representation of the table.

        Returns the fully formatted table as a string. If a theme is applied,
        the output will include ANSI color codes and end with a reset code.

        Args:
            **kwargs: Optional arguments passed to PrettyTable.get_string().

        Returns:
            String representation of the table.
        """
        result = super().get_string(**kwargs)

        # Append final reset code if theme is active
        if self._theme is not None:
            result += RESET_CODE

        return result
