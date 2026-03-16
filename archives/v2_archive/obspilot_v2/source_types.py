"""Types de sources OBS (Windows)."""

SOURCE_TYPES: dict[str, str] = {
    "Capture d'écran": "display_capture",
    "Capture de fenêtre": "window_capture",
    "Navigateur": "browser_source",
    "Image": "image_source",
    "Vidéo/Media": "ffmpeg_source",
    "Texte (GDI+)": "text_gdiplus",
    "Webcam": "dshow_input",
    "Capture audio entrée": "wasapi_input_capture",
    "Capture audio sortie": "wasapi_output_capture",
    "Couleur unie": "color_source_v3",
}
