"""Colorful tables with ANSI escape sequences for borders and text."""
from __future__ import annotations

from typing import Optional

from .prettytable import PrettyTable

# ANSI reset code to restore default terminal colors
RESET_CODE = "\x1b[0m"


class Theme:
    """A theme defines colors and characters for table borders.

    Colors are ANSI color codes (e.g., "31" for red, "\x1b[31m" for pre-formatted).
    Empty strings mean no color. Characters define the border appearance.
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
    ):
        self.default_color = default_color
        self.vertical_color = vertical_color
        self.horizontal_color = horizontal_color
        self.junction_color = junction_color
        self.vertical_char = vertical_char
        self.horizontal_char = horizontal_char
        self.junction_char = junction_char

    @staticmethod
    def format_code(code: str) -> str:
        """Convert an ANSI color code string to a full escape sequence.

        Args:
            code: A plain number string like "34", a pre-formatted escape like "\x1b[34m",
                  or empty/whitespace for no color.

        Returns:
            The formatted ANSI escape sequence, or empty string.
        """
        code = code.strip()
        if not code:
            return ""
        if code.startswith("\x1b["):
            return code
        return "\x1b[{}m".format(code)


class Themes:
    """Registry of predefined themes."""

    DEFAULT = Theme()
    OCEAN = Theme(
        default_color="36",  # Cyan
        vertical_color="34",  # Blue
        horizontal_color="32",  # Green
        junction_color="35",  # Magenta
    )


class ColorTable(PrettyTable):
    """A PrettyTable subclass that supports colored borders via themes.

    The theme controls ANSI colors for borders and junctions. Output includes
    a final reset code to restore terminal defaults.
    """

    def __init__(self, theme: Optional[Theme] = None, **kwargs):
        """Initialize a ColorTable.

        Args:
            theme: The color theme to apply. Defaults to Themes.DEFAULT (no colors).
            **kwargs: Passed to PrettyTable.__init__().
        """
        super().__init__(**kwargs)
        self.theme = theme or Themes.DEFAULT

    @property
    def theme(self) -> Theme:
        """The current color theme."""
        return self._theme

    @theme.setter
    def theme(self, value: Theme) -> None:
        """Set the color theme."""
        self._theme = value

    def get_string(self, **kwargs) -> str:
        """Return the table as a colored string.

        Applies theme colors to border characters and appends a reset code.

        Args:
            **kwargs: Passed to PrettyTable.get_string().

        Returns:
            The formatted table string with ANSI colors.
        """
        # Temporarily override border characters with colored versions
        original_chars = {
            "vertical_char": self.vertical_char,
            "horizontal_char": self.horizontal_char,
            "junction_char": self.junction_char,
        }

        # Apply theme colors
        self.vertical_char = self._apply_color(self.theme.vertical_char, self.theme.vertical_color)
        self.horizontal_char = self._apply_color(self.theme.horizontal_char, self.theme.horizontal_color)
        self.junction_char = self._apply_color(self.theme.junction_char, self.theme.junction_color)

        try:
            # Get the base string
            result = super().get_string(**kwargs)
            # Apply default color to the entire output if specified
            if self.theme.default_color:
                default_escape = Theme.format_code(self.theme.default_color)
                result = default_escape + result
            # Always append reset
            result += RESET_CODE
            return result
        finally:
            # Restore original characters
            for key, value in original_chars.items():
                setattr(self, key, value)

    def _apply_color(self, char: str, color: str) -> str:
        """Apply color to a border character.

        Args:
            char: The border character.
            color: The ANSI color code.

        Returns:
            The character wrapped with color escape and reset.
        """
        if not color:
            return char
        escape = Theme.format_code(color)
        return "{}{}{}".format(escape, char, RESET_CODE)
