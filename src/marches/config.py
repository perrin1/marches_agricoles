"""Constantes et chemins du projet. """

from __future__ import annotations

from pathlib import Path
from typing import Final

# --- Chemins ---------------------------------------------------------------
# config.py est dans src/marches/, la racine est donc deux niveaux au-dessus.
RACINE: Final[Path] = Path(__file__).resolve().parents[2]

DOSSIER_DATA: Final[Path] = RACINE / "data"
BRUT: Final[Path] = DOSSIER_DATA / "brut"
INTERMEDIAIRE: Final[Path] = DOSSIER_DATA / "intermediaire"
FINAL: Final[Path] = DOSSIER_DATA / "final"
RAPPORTS: Final[Path] = RACINE / "rapports"
FIGURES: Final[Path] = RAPPORTS / "figures"

FICHIER_BRUT: Final[Path] = BRUT / "releves_marches.csv"


def preparer_dossiers() -> None:
    for dossier in (INTERMEDIAIRE, FINAL, FIGURES):
        dossier.mkdir(parents=True, exist_ok=True)


COLONNES_NUMERIQUES: Final[tuple[str, ...]] = (
    "prix_unitaire",
    "volume_kg",
    "temperature_moy",
)

SENTINELLES: Final[dict[str, tuple[float, ...]]] = {
    "prix_unitaire": (-1.0,),
    "volume_kg": (0.0,),
    "temperature_moy": (-999.0,),
}

# --- Produits
PRODUITS: Final[tuple[str, ...]] = ("mais", "niebe", "riz_local", "igname", "gari")

SYNONYMES: Final[dict[str, str]] = {
    "mais": "mais",
    "nieb": "niebe",
    "niebe": "niebe",
    "riz local": "riz_local",
    "igname": "igname",
    "ignam": "igname",
    "gari": "gari",
    "gari blanc": "gari",
}

MOIS_SOUDURE: Final[dict[str, tuple[int, ...]]] = {
    "mais": (5, 6, 7),
    "niebe": (6, 7),
    "riz_local": (7, 8),
    "igname": (3, 4, 5),
    "gari": (6, 7),
}

MASSES_UNITE: Final[dict[str, float]] = {
    "kg": 1.0,
    "sac": 100.0,
    "bassine": 18.0,
    "botte": 2.5,
}

MASSE_TINE: Final[dict[str, float]] = {
    "mais": 13.0,
    "niebe": 15.0,
    "riz_local": 14.0,
    "igname": 20.0,
    "gari": 11.0,
}

PLAGE_PRIX_KG: Final[tuple[float, float]] = (150.0, 2400.0)

FACTEUR_TONNE: Final[float] = 1000.0
