"""
Repères de présentation (cues).

Un repère est un marqueur simple associé à une slide, indiquant
une action ou un moment important dans la présentation.

Exemples : changer de layout, activer la caméra, marquer une pause.

Ce module est sans effet de bord.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CueType(Enum):
    """Types de repères disponibles."""

    MARKER = "marker"            # Repère générique
    LAYOUT_CHANGE = "layout"     # Changement de layout suggéré
    CAMERA_TOGGLE = "camera"     # Activer/désactiver caméra
    PAUSE = "pause"              # Moment de pause suggéré


# Couleurs et icônes par type (pour l'affichage)
_CUE_COLORS: dict[CueType, str] = {
    CueType.MARKER: "#64b5f6",       # bleu
    CueType.LAYOUT_CHANGE: "#ab47bc",  # violet
    CueType.CAMERA_TOGGLE: "#66bb6a",  # vert
    CueType.PAUSE: "#ffa726",          # orange
}

_CUE_ICONS: dict[CueType, str] = {
    CueType.MARKER: "●",
    CueType.LAYOUT_CHANGE: "◧",
    CueType.CAMERA_TOGGLE: "◉",
    CueType.PAUSE: "❚❚",
}

# Libellés par défaut (utilisés quand label est vide)
_CUE_DEFAULT_LABELS: dict[CueType, str] = {
    CueType.MARKER: "Repère",
    CueType.LAYOUT_CHANGE: "Changer le layout",
    CueType.CAMERA_TOGGLE: "Basculer la caméra",
    CueType.PAUSE: "Marquer une pause",
}


@dataclass(frozen=True, slots=True)
class SlideCue:
    """Un repère associé à une slide."""

    cue_type: CueType
    label: str = ""


def cue_color(cue: SlideCue) -> str:
    """Retourne la couleur d'affichage d'un repère."""
    return _CUE_COLORS.get(cue.cue_type, "#888")


def cue_icon(cue: SlideCue) -> str:
    """Retourne l'icône d'affichage d'un repère."""
    return _CUE_ICONS.get(cue.cue_type, "●")


def cue_label(cue: SlideCue) -> str:
    """Retourne le libellé effectif d'un cue (label ou défaut)."""
    if cue.label:
        return cue.label
    return _CUE_DEFAULT_LABELS.get(cue.cue_type, cue.cue_type.value)


def format_cue(cue: SlideCue) -> str:
    """Retourne le repère sous forme lisible."""
    return f"{cue_icon(cue)} {cue_label(cue)}"


def format_slide_cues(cues: list[SlideCue], slide_index: int | None = None) -> str:
    """Formate les repères d'une slide pour affichage."""
    if not cues:
        return ""
    header = "Repères" if slide_index is None else f"Repères (slide {slide_index + 1})"
    lines = [header]
    for c in cues:
        lines.append(f"  {format_cue(c)}")
    return "\n".join(lines)


def format_driving_notes(
    current_cues: list[SlideCue],
    next_cues: list[SlideCue] | None = None,
    current_index: int | None = None,
    next_index: int | None = None,
) -> str:
    """
    Formate les notes de conduite pour le tooltip copilote.

    Affiche les instructions de la slide courante et, si disponibles,
    un aperçu des instructions de la slide suivante.
    """
    parts = []

    if current_cues:
        header = "Notes de conduite"
        if current_index is not None:
            header = f"Notes de conduite (slide {current_index + 1})"
        lines = [header]
        for c in current_cues:
            lines.append(f"  {cue_icon(c)} {cue_label(c)}")
        parts.append("\n".join(lines))

    if next_cues:
        header = "▸ Slide suivante"
        if next_index is not None:
            header = f"▸ Slide suivante ({next_index + 1})"
        lines = [header]
        for c in next_cues:
            lines.append(f"  {cue_icon(c)} {cue_label(c)}")
        parts.append("\n".join(lines))

    return "\n\n".join(parts)


class CueSheet:
    """
    Collection de repères indexés par position de slide.

    Usage :
        sheet = CueSheet()
        sheet.add(0, SlideCue(CueType.MARKER, "Introduction"))
        sheet.add(3, SlideCue(CueType.PAUSE, "Questions"))
        cues = sheet.get(0)  # [SlideCue(...)]
    """

    def __init__(self):
        self._cues: dict[int, list[SlideCue]] = {}

    def add(self, slide_index: int, cue: SlideCue):
        """Ajoute un repère à une slide."""
        if slide_index not in self._cues:
            self._cues[slide_index] = []
        self._cues[slide_index].append(cue)

    def remove(self, slide_index: int, cue: SlideCue) -> bool:
        """Retire un repère. Retourne True si trouvé et retiré."""
        if slide_index not in self._cues:
            return False
        try:
            self._cues[slide_index].remove(cue)
            if not self._cues[slide_index]:
                del self._cues[slide_index]
            return True
        except ValueError:
            return False

    def clear_slide(self, slide_index: int):
        """Supprime tous les repères d'une slide."""
        self._cues.pop(slide_index, None)

    def clear_all(self):
        """Supprime tous les repères."""
        self._cues.clear()

    def get(self, slide_index: int) -> list[SlideCue]:
        """Retourne les repères d'une slide (liste vide si aucun)."""
        return list(self._cues.get(slide_index, []))

    def has_cue(self, slide_index: int) -> bool:
        """True si la slide a au moins un repère."""
        return slide_index in self._cues and len(self._cues[slide_index]) > 0

    def all_indices(self) -> set[int]:
        """Retourne les indices de slides qui ont des repères."""
        return set(self._cues.keys())

    def __len__(self) -> int:
        """Nombre total de repères."""
        return sum(len(v) for v in self._cues.values())

    def to_dict(self) -> dict:
        """Sérialise pour persistance future."""
        return {
            str(k): [{"type": c.cue_type.value, "label": c.label} for c in v]
            for k, v in self._cues.items()
        }

    @classmethod
    def from_dict(cls, data: dict) -> CueSheet:
        """Reconstruit depuis un dict sérialisé."""
        sheet = cls()
        for key, cues in data.items():
            idx = int(key)
            for item in cues:
                cue_type = CueType(item["type"])
                sheet.add(idx, SlideCue(cue_type, item.get("label", "")))
        return sheet
