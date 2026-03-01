"""Smoke tests pour obspilot.app."""

import importlib


def test_version():
    """Le package expose une version."""
    import obspilot

    assert hasattr(obspilot, "__version__")
    assert obspilot.__version__ == "2.0.0"


def test_main_function_exists():
    """La fonction main() est importable."""
    from obspilot.app import main

    assert callable(main)


def test_windows_importable():
    """Toutes les fenêtres sont importables depuis le package windows."""
    from obspilot.windows import (
        ConnectionWindow,
        ScenesWindow,
        SourcesWindow,
        ActionsWindow,
        CreateSceneWindow,
        CreateSourceWindow,
    )

    assert ConnectionWindow is not None
    assert ScenesWindow is not None
    assert SourcesWindow is not None
    assert ActionsWindow is not None
    assert CreateSceneWindow is not None
    assert CreateSourceWindow is not None
