"""Smoke tests pour obspilot v3."""


def test_version():
    """Le package expose la version 3.0.0."""
    import obspilot

    assert hasattr(obspilot, "__version__")
    assert obspilot.__version__ == "3.0.0"


def test_main_function_exists():
    """La fonction main() est importable."""
    from obspilot.app import main

    assert callable(main)


def test_modules_importable():
    """Les modules principaux v3 sont importables."""
    from obspilot.models.session import ContentSource, LayoutMode, Session
    from obspilot.models.slide_deck import SlideDeck, SlideItem
    from obspilot.obs_client import OBSClient

    assert OBSClient is not None
    assert Session is not None
    assert LayoutMode is not None
    assert ContentSource is not None
    assert SlideDeck is not None
    assert SlideItem is not None
