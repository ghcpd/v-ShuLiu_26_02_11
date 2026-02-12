"""Tests for the colortable module — colorful tables and themes."""
from __future__ import annotations

import ast
import inspect
import re
from pathlib import Path

import pytest

from prettytable import PrettyTable


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def row_prettytable():
    """A plain PrettyTable with city data."""
    t = PrettyTable()
    t.field_names = ["City name", "Area", "Population", "Annual Rainfall"]
    t.add_row(["Adelaide", 1295, 1158259, 600.5])
    t.add_row(["Brisbane", 5905, 1857594, 1146.4])
    t.add_row(["Darwin", 112, 120900, 1714.7])
    t.add_row(["Hobart", 1357, 205556, 619.5])
    t.add_row(["Sydney", 2058, 4336374, 1214.8])
    t.add_row(["Melbourne", 1566, 3806092, 646.9])
    t.add_row(["Perth", 5386, 1554769, 869.4])
    return t


@pytest.fixture
def row_colortable():
    from prettytable.colortable import ColorTable

    t = ColorTable()
    t.field_names = ["City name", "Area", "Population", "Annual Rainfall"]
    t.add_row(["Adelaide", 1295, 1158259, 600.5])
    t.add_row(["Brisbane", 5905, 1857594, 1146.4])
    t.add_row(["Darwin", 112, 120900, 1714.7])
    t.add_row(["Hobart", 1357, 205556, 619.5])
    t.add_row(["Sydney", 2058, 4336374, 1214.8])
    t.add_row(["Melbourne", 1566, 3806092, 646.9])
    t.add_row(["Perth", 5386, 1554769, 869.4])
    return t


@pytest.fixture
def color_theme():
    from prettytable.colortable import Theme

    return Theme(
        default_color="31",
        vertical_color="32",
        horizontal_color="33",
        junction_color="34",
    )


# ---------------------------------------------------------------------------
# Functional tests — Theme.format_code
# ---------------------------------------------------------------------------

class TestFormatCode:
    def test_basic(self):
        from prettytable.colortable import Theme
        assert Theme.format_code("31") == "\x1b[31m"

    def test_prefix(self):
        from prettytable.colortable import Theme
        assert Theme.format_code("\x1b[35m") == "\x1b[35m"

    def test_escapes(self):
        from prettytable.colortable import Theme
        assert Theme.format_code("\033[41m") == "\x1b[41m"
        assert Theme.format_code("\u001b[41m") == "\x1b[41m"

    def test_empty(self):
        from prettytable.colortable import Theme
        assert Theme.format_code("") == ""

    def test_stripped(self):
        from prettytable.colortable import Theme
        assert Theme.format_code("\t\t     \t") == ""

    def test_multiple(self):
        from prettytable.colortable import Theme
        assert Theme.format_code("30;42") == "\x1b[30;42m"
        assert Theme.format_code("\x1b[30;42m") == "\x1b[30;42m"


# ---------------------------------------------------------------------------
# Functional tests — ColorTable behaviour
# ---------------------------------------------------------------------------

class TestColorTable:
    def test_themeless(self, row_prettytable, row_colortable):
        """A ColorTable with no custom theme should produce the same visible
        content as a plain PrettyTable (ignoring ANSI reset codes)."""
        from prettytable.colortable import RESET_CODE
        assert (
            row_colortable.get_string().replace(RESET_CODE, "")
            == row_prettytable.get_string()
        )

    def test_theme_setter(self, color_theme):
        """Setting a theme via constructor or property should yield the same state."""
        from prettytable.colortable import ColorTable

        table1 = ColorTable(theme=color_theme)
        table2 = ColorTable()
        table2.theme = color_theme

        assert table1.theme == table2.theme

        dict1 = table1.__dict__.copy()
        dict2 = table2.__dict__.copy()
        # Lambdas / functions can't be compared by value
        for key in ("_sort_key",):
            dict1.pop(key, None)
            dict2.pop(key, None)
        assert dict1 == dict2

    def test_ocean_theme_has_color_codes(self):
        """Rendering with the OCEAN theme should embed ANSI escape sequences."""
        from prettytable.colortable import ColorTable, Themes

        t = ColorTable(theme=Themes.OCEAN)
        t.field_names = ["A", "B"]
        t.add_row([1, 2])
        s = t.get_string()
        assert "\x1b[" in s

    def test_colortable_is_prettytable_subclass(self):
        from prettytable.colortable import ColorTable
        assert issubclass(ColorTable, PrettyTable)


# ---------------------------------------------------------------------------
# Engineering-quality checks
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TestEngineeringQuality:
    """These tests verify that the delivery includes proper documentation and
    type-annotation hygiene — they are part of the acceptance criteria."""

    def test_changelog_mentions_colortable(self):
        """CHANGELOG should mention the new color-table feature."""
        changelog = (PROJECT_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        assert re.search(
            r"(?i)(ColorTable|colortable|color.?table)", changelog
        ), "CHANGELOG.md does not mention the new ColorTable feature"

    def test_readme_mentions_colortable(self):
        """README should document the ColorTable usage."""
        readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
        assert re.search(
            r"(?i)(ColorTable|colortable|color.table)", readme
        ), "README.md does not document ColorTable"

    def test_colortable_module_has_docstrings(self):
        """Public classes in colortable.py should have docstrings."""
        from prettytable.colortable import ColorTable, Theme

        for cls in (ColorTable, Theme):
            assert cls.__doc__ is not None, f"{cls.__name__} is missing a docstring"

    def test_public_api_has_type_annotations(self):
        """Key public methods/properties in colortable should have type annotations."""
        src = (PROJECT_ROOT / "src" / "prettytable" / "colortable.py").read_text(
            encoding="utf-8"
        )
        tree = ast.parse(src)

        # Collect function defs inside classes
        issues = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Skip private helpers
                if node.name.startswith("_") and node.name != "__init__":
                    continue
                if node.returns is None and node.name != "__init__":
                    issues.append(f"{node.name}() missing return type annotation")

        assert not issues, "Missing type annotations:\n" + "\n".join(issues)
