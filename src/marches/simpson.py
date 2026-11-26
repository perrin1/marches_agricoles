""" partie D.

"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = [
    "correlations_globales",
    "correlations_par_marche",
    "droites",
    "poids_des_marches",
    "prix_national",
    "resume_inversion",
    "tendances_par_methode",
]

_COLONNES = ("prix_kg", "volume_kg")


def _exploitables(df: pd.DataFrame) -> pd.DataFrame:
    return df.dropna(subset=list(_COLONNES))



#  D1 — La corrélation globale

def correlations_globales(df: pd.DataFrame, *, methode: str = "pearson") -> pd.Series:
    """Corrélation volume / prix au kilogramme,
    """
    exploitables = _exploitables(df)
    return exploitables.groupby("produit").apply(
        lambda groupe: groupe["prix_kg"].corr(groupe["volume_kg"], method=methode),
        include_groups=False,
    )



#  D2 — La corrélation à l'intérieur de chaque marché

def correlations_par_marche(df: pd.DataFrame, *, methode: str = "pearson") -> pd.DataFrame:
    """Tableau produit × marché des corrélations volume / prix."""
    exploitables = _exploitables(df)
    return (
        exploitables.groupby(["produit", "marche"])
        .apply(
            lambda groupe: groupe["prix_kg"].corr(groupe["volume_kg"], method=methode),
            include_groups=False,
        )
        .unstack()
    )


def resume_inversion(df: pd.DataFrame, *, methode: str = "pearson") -> pd.DataFrame:

    globales = correlations_globales(df, methode=methode)
    par_marche = correlations_par_marche(df, methode=methode)

    return pd.DataFrame(
        {
            "corr_globale": globales.round(3),
            "corr_intra_mediane": par_marche.median(axis=1).round(3),
            "corr_intra_min": par_marche.min(axis=1).round(3),
            "corr_intra_max": par_marche.max(axis=1).round(3),
            "marches_negatifs": par_marche.lt(0).sum(axis=1),
            "marches": par_marche.notna().sum(axis=1),
        }
    )



#  D3 — Les droites à superposer

def droites(df: pd.DataFrame, produit: str) -> dict[str, tuple[float, float]]:

    exploitables = _exploitables(df)
    exploitables = exploitables[exploitables["produit"] == produit]

    resultat: dict[str, tuple[float, float]] = {}
    pente, origine = np.polyfit(exploitables["volume_kg"], exploitables["prix_kg"], 1)
    resultat["__global__"] = (float(pente), float(origine))

    for marche, groupe in exploitables.groupby("marche"):
        if len(groupe) < 3 or groupe["volume_kg"].nunique() < 2:
            continue
        pente, origine = np.polyfit(groupe["volume_kg"], groupe["prix_kg"], 1)
        resultat[str(marche)] = (float(pente), float(origine))

    return resultat

#  D5 — Moyenne simple contre moyenne pondérée

def poids_des_marches(df: pd.DataFrame) -> pd.DataFrame:
    """Part de chaque marché dans le volume total échangé."""
    volumes = _exploitables(df).groupby("marche")["volume_kg"].sum().sort_values(ascending=False)
    return pd.DataFrame(
        {
            "volume_total_kg": volumes.round(0),
            "part_%": (100 * volumes / volumes.sum()).round(1),
            "part_cumulee_%": (100 * volumes.cumsum() / volumes.sum()).round(1),
        }
    )


def prix_national(
    df: pd.DataFrame, *, produit: str | None = None, frequence: str = "M"
) -> pd.DataFrame:
    """Série du prix national
    """
    exploitables = _exploitables(df)
    if produit is not None:
        exploitables = exploitables[exploitables["produit"] == produit]

    exploitables = exploitables.assign(
        periode=exploitables["date"].dt.to_period(frequence)
    )

    simple = (
        exploitables.groupby(["periode", "marche"])["prix_kg"]
        .median()
        .groupby("periode")
        .mean()
    )
    ponderee = exploitables.groupby("periode").apply(
        lambda groupe: float(np.average(groupe["prix_kg"], weights=groupe["volume_kg"])),
        include_groups=False,
    )

    sortie = pd.DataFrame({"simple": simple, "ponderee": ponderee})
    sortie["ecart"] = sortie["ponderee"] - sortie["simple"]
    sortie.index = sortie.index.to_timestamp()
    return sortie


#  D6 — Les tendances de signes opposés

def _pente_annuelle(serie: pd.Series) -> float:
    propre = serie.dropna()
    if len(propre) < 3:
        return float("nan")
    jours = (propre.index - propre.index[0]).days.to_numpy(dtype=float)
    pente, _ = np.polyfit(jours, propre.to_numpy(dtype=float), 1)
    return float(pente * 365.25)


def tendances_par_methode(
    df: pd.DataFrame, *, annee: int | None = None, frequence: str = "M"
) -> pd.DataFrame:
    """Pente annuelle du prix national, par produit et par méthode.
    """
    travail = df if annee is None else df[df["date"].dt.year == annee]

    lignes = []
    for produit in sorted(travail["produit"].dropna().unique()):
        national = prix_national(travail, produit=produit, frequence=frequence)
        pente_simple = _pente_annuelle(national["simple"])
        pente_ponderee = _pente_annuelle(national["ponderee"])
        lignes.append(
            {
                "produit": produit,
                "pente_simple": round(pente_simple, 1),
                "pente_ponderee": round(pente_ponderee, 1),
                "ecart": round(pente_ponderee - pente_simple, 1),
                "signes_opposes": bool(pente_simple * pente_ponderee < 0),
            }
        )

    return pd.DataFrame(lignes).set_index("produit")
