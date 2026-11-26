"""Classement des marchés et mesure de son incertitude  partie F2. """

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = [
    "classement_expose",
    "comparer_groupes",
    "composantes_exposition",
    "indice_exposition",
    "surcout_soudure_par_marche",
]

COMPOSANTES = ("croissance_%_an", "surcout_soudure_%", "choc_max_%", "volatilite_%")


def _croissance_annuelle(groupe: pd.DataFrame) -> float:
    """Taux de croissance annuel du prix, en pourcentage.
    """
    serie = groupe.set_index("date").resample("ME")["prix_kg"].median().dropna()
    if len(serie) < 6:
        return float("nan")
    jours = (serie.index - serie.index[0]).days.to_numpy(dtype=float)
    pente, _ = np.polyfit(jours, np.log(serie.to_numpy(dtype=float)), 1)
    return float(pente * 365.25 * 100)


def _choc_maximal(groupe: pd.DataFrame) -> float:
    serie = groupe.set_index("date").resample("ME")["prix_relatif_produit"].median()
    glissement = (serie / serie.shift(12) - 1).dropna()
    return float(glissement.max() * 100) if len(glissement) else float("nan")


def composantes_exposition(df: pd.DataFrame) -> pd.DataFrame:
    saison = (
        df.groupby(["marche", "en_soudure"])["prix_relatif_produit"].median().unstack()
    )
    return pd.DataFrame(
        {
            "croissance_%_an": df.groupby("marche").apply(
                _croissance_annuelle, include_groups=False
            ),
            "surcout_soudure_%": 100 * (saison[True] / saison[False] - 1),
            "choc_max_%": df.groupby("marche").apply(_choc_maximal, include_groups=False),
            "volatilite_%": df.groupby("marche")["volatilite_30j_%"].median(),
        }
    )


def indice_exposition(df: pd.DataFrame) -> pd.Series:
    composantes = composantes_exposition(df)[list(COMPOSANTES)]
    return composantes.rank(pct=True).mean(axis=1).rename("indice_exposition")


def classement_expose(
    df: pd.DataFrame, *, tirages: int = 200, graine: int = 7
) -> pd.DataFrame:
    reference = indice_exposition(df)
    alea = np.random.default_rng(graine)

    rangs = []
    for _ in range(tirages):
        echantillon = df.sample(len(df), replace=True, random_state=int(alea.integers(1e9)))
        rangs.append(indice_exposition(echantillon).rank(ascending=False))

    tableau = pd.DataFrame(rangs)
    return pd.DataFrame(
        {
            "indice": reference.round(3),
            "rang": reference.rank(ascending=False).astype(int),
            "rang_median": tableau.median().round(1),
            "rang_min": tableau.min().astype(int),
            "rang_max": tableau.max().astype(int),
        }
    ).sort_values("rang")


def surcout_soudure_par_marche(
    df: pd.DataFrame, *, tirages: int = 150, graine: int = 3
) -> pd.DataFrame:
    alea = np.random.default_rng(graine)
    lignes = {}

    for marche, groupe in df.groupby("marche"):
        tirage = []
        for _ in range(tirages):
            echantillon = groupe.sample(
                len(groupe), replace=True, random_state=int(alea.integers(1e9))
            )
            saison = echantillon.groupby("en_soudure")["prix_relatif_produit"].median()
            if True in saison.index and False in saison.index:
                tirage.append(100 * (saison[True] / saison[False] - 1))
        lignes[str(marche)] = (
            float(np.mean(tirage)),
            float(np.percentile(tirage, 2.5)),
            float(np.percentile(tirage, 97.5)),
        )

    return (
        pd.DataFrame(lignes, index=["surcout_%", "ic_bas", "ic_haut"])
        .T.sort_values("surcout_%", ascending=False)
        .round(1)
    )


def comparer_groupes(
    df: pd.DataFrame,
    *,
    nombre_de_gros: int = 6,
    tirages: int = 200,
    graine: int = 3,
) -> dict[str, object]:
    volumes = df.groupby("marche")["volume_kg"].sum().sort_values(ascending=False)
    gros = set(volumes.index[:nombre_de_gros])
    travail = df.assign(
        groupe=np.where(df["marche"].isin(gros), "gros marchés", "petits marchés")
    )

    def surcout(donnees: pd.DataFrame) -> pd.Series:
        saison = (
            donnees.groupby(["groupe", "en_soudure"])["prix_relatif_produit"]
            .median()
            .unstack()
        )
        return 100 * (saison[True] / saison[False] - 1)

    observe = surcout(travail)
    alea = np.random.default_rng(graine)
    ecarts = []
    for _ in range(tirages):
        echantillon = travail.sample(
            len(travail), replace=True, random_state=int(alea.integers(1e9))
        )
        valeurs = surcout(echantillon)
        ecarts.append(float(valeurs["petits marchés"] - valeurs["gros marchés"]))

    ecarts_array = np.array(ecarts)
    bas, haut = np.percentile(ecarts_array, [2.5, 97.5])
    return {
        "gros_marches": sorted(gros),
        "surcout_gros_%": round(float(observe["gros marchés"]), 1),
        "surcout_petits_%": round(float(observe["petits marchés"]), 1),
        "ecart_points": round(float(ecarts_array.mean()), 2),
        "ic95": (round(float(bas), 2), round(float(haut), 2)),
        "conclusion_robuste": bool(bas > 0),
    }


def comparer_deux_marches(
    df: pd.DataFrame,
    marche_a: str,
    marche_b: str,
    *,
    tirages: int = 600,
    graine: int = 11,
) -> dict[str, object]:
    alea = np.random.default_rng(graine)

    def surcout(groupe: pd.DataFrame) -> float:
        saison = groupe.groupby("en_soudure")["prix_relatif_produit"].median()
        return float(100 * (saison[True] / saison[False] - 1))

    a = df[df["marche"] == marche_a]
    b = df[df["marche"] == marche_b]

    ecarts = []
    for _ in range(tirages):
        ecarts.append(
            surcout(a.sample(len(a), replace=True, random_state=int(alea.integers(1e9))))
            - surcout(b.sample(len(b), replace=True, random_state=int(alea.integers(1e9))))
        )

    ecarts_array = np.array(ecarts)
    bas, haut = np.percentile(ecarts_array, [2.5, 97.5])
    return {
        "marches": (marche_a, marche_b),
        "ecart_points": round(float(ecarts_array.mean()), 2),
        "ic95": (round(float(bas), 2), round(float(haut), 2)),
        "part_positive_%": round(100 * float((ecarts_array > 0).mean()), 1),
        "conclusion_robuste": bool(bas > 0),
    }


__all__.append("comparer_deux_marches")
