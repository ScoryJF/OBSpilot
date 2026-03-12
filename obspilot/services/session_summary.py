"""
Résumé de session OBSpilot.

Fournit un snapshot léger et en lecture seule de l'état courant
en combinant les informations de Session, SlideDeck et OBSClient.

Utilisable pour : affichage statut, diagnostics, recommandations futures.

Ce module doit rester simple et sans effet de bord.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Optional


@dataclass(slots=True)
class SessionSummary:
    """Snapshot léger de l'état courant de l'application."""

    # OBS
    obs_connected: bool = False
    recording_active: bool = False
    recording_paused: bool = False

    # Slides
    current_slide_index: Optional[int] = None
    total_slides: int = 0
    expose_loaded: bool = False

    # Layout
    layout: Optional[str] = None

    # Scène OBS
    current_scene: Optional[str] = None


def build_session_summary(session, slide_deck=None, obs_client=None) -> SessionSummary:
    """
    Construit un SessionSummary à partir des objets applicatifs.

    Parameters
    ----------
    session : models.session.Session
    slide_deck : models.slide_deck.SlideDeck | None
    obs_client : obs_client.OBSClient | None

    Returns
    -------
    SessionSummary
    """
    summary = SessionSummary()

    # --- OBS
    if obs_client is not None:
        summary.obs_connected = obs_client.is_connected

        rec_status = obs_client.get_record_status()
        if rec_status:
            summary.recording_active = bool(rec_status.get("active", False))
            summary.recording_paused = bool(rec_status.get("paused", False))

        summary.current_scene = obs_client.get_current_scene()

    # --- Session
    if session is not None:
        summary.current_slide_index = session.current_slide
        layout = session.layout
        if layout is not None:
            summary.layout = layout.name

    # --- Slides
    if slide_deck is not None:
        summary.total_slides = len(slide_deck)
        summary.expose_loaded = slide_deck.is_expose

    return summary


def summary_to_dict(summary: SessionSummary) -> dict:
    """Convertit un SessionSummary en dictionnaire."""
    return {f.name: getattr(summary, f.name) for f in fields(summary)}


def format_summary(summary: SessionSummary) -> str:
    """Retourne un résumé lisible par un humain."""
    lines = []

    # Connexion OBS
    conn = "connecté" if summary.obs_connected else "déconnecté"
    lines.append(f"OBS : {conn}")

    if summary.current_scene:
        lines.append(f"Scène : {summary.current_scene}")

    # Enregistrement
    if summary.recording_active:
        state = "en pause" if summary.recording_paused else "en cours"
        lines.append(f"Enregistrement : {state}")
    else:
        lines.append("Enregistrement : inactif")

    # Layout
    if summary.layout:
        lines.append(f"Layout : {summary.layout}")

    # Slides
    if summary.total_slides > 0:
        idx = summary.current_slide_index
        idx_display = idx + 1 if idx is not None else "?"
        source = "exposé" if summary.expose_loaded else "dossier"
        lines.append(f"Slide : {idx_display}/{summary.total_slides} ({source})")
    else:
        lines.append("Slides : aucune chargée")

    return "\n".join(lines)
