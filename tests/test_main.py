"""Tests for package metadata and the local entry point."""

from main import main
from regin import __version__


def test_package_version_is_declared() -> None:
    assert __version__ == "1.0.0"


def test_local_entry_point_is_callable() -> None:
    assert callable(main)
