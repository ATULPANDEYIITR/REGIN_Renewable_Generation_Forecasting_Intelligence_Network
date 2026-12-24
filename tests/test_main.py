"""Tests for package metadata and the local entry point."""

from regin import __version__
from main import main


def test_package_version_is_declared() -> None:
    assert __version__ == "1.0.0"


def test_local_entry_point_is_callable() -> None:
    assert callable(main)
