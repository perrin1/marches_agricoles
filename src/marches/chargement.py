"""Lecture du fichier source. """

from __future__ import annotations

from pathlib import Path

import pandas as pd

from marches import config

__all__ = ["charger_brut"]


def charger_brut(chemin: Path | None = None) -> pd.DataFrame:
    chemin = chemin or config.FICHIER_BRUT
    if not chemin.exists():
        raise FileNotFoundError(
            f"{chemin} introuvable."
        )
    return pd.read_csv(chemin, dtype=str, keep_default_na=False, na_values=[""])
