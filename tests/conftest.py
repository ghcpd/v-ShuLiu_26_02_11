"""Compatibility shim: expose pytest.lazy_fixture via pytest-lazy-fixtures."""
from __future__ import annotations

try:
    from pytest_lazy_fixtures import lf as lazy_fixture
    import pytest
    if not hasattr(pytest, "lazy_fixture"):
        pytest.lazy_fixture = lazy_fixture
except ImportError:
    pass
