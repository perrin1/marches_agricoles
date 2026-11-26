"""Harmonisation des unités de vente — partie B, et A6.
 
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from marches import config

__all__ = [
    "convertir",
    "detecter_changement_unite",
    "detecter_saisies_en_tonne",
    "masses",
    "prix_kg_naif",
    "reference_par_produit",
]
 
_SEUIL_ANOMALIE = 2.5
 
_SEUIL_TONNE = 100.0



#  B1, B2 — Masse d'une unité de vente


def masses(df: pd.DataFrame) -> pd.Series:
    """Masse en kilogrammes de l'unité de vente de chaque ligne.
    """
    fixes = df["unite_vente"].map(config.MASSES_UNITE)
    variables = df["produit"].map(config.MASSE_TINE)
    return pd.Series(
        np.where(df["unite_vente"] == "tine", variables, fixes),
        index=df.index,
        dtype="float64",
    )


def prix_kg_naif(df: pd.DataFrame) -> pd.Series:
    """Prix au kilogramme en croyant la colonne `unite_vente` sur parole."""
    return df["prix_unitaire"] / masses(df)


def reference_par_produit(df: pd.DataFrame) -> pd.Series:
    """Prix au kilogramme de référence, par produit.
    """
    naif = prix_kg_naif(df)
    bas, haut = config.PLAGE_PRIX_KG
    plausibles = naif.between(bas, haut)
    return naif[plausibles].groupby(df.loc[plausibles, "produit"]).median()



#  A6 — Saisies en francs par tonne



def detecter_saisies_en_tonne(
    df: pd.DataFrame, reference: pd.Series | None = None
) -> pd.Series:
    """Marque les lignes dont le prix est mille fois trop élevé.
    """
    reference = reference if reference is not None else reference_par_produit(df)
    rapport = prix_kg_naif(df) / df["produit"].map(reference)
    return (rapport > _SEUIL_TONNE).fillna(False)


def detecter_changement_unite(
    df: pd.DataFrame,
    reference: pd.Series | None = None,
    *,
    seuil: float = _SEUIL_ANOMALIE,
) -> list[dict[str, object]]:
    """Repère un marché dont l'unité déclarée ne correspond pas à l'unité réelle.
    """
    reference = reference if reference is not None else reference_par_produit(df)

    travail = df.assign(
        rapport=prix_kg_naif(df) / df["produit"].map(reference),
        mois=df["date"].dt.to_period("M"),
    )
    travail = travail[travail["rapport"] < _SEUIL_TONNE]

    par_mois = travail.groupby(["marche", "mois"])["rapport"].median().unstack()
    suspects: list[dict[str, object]] = []

    for marche, serie in par_mois.iterrows():
        anormaux = serie[serie > seuil].dropna()
        if anormaux.empty:
            continue

        periode = travail[(travail["marche"] == marche) & (travail["mois"].isin(anormaux.index))]
        apres = travail[(travail["marche"] == marche) & (~travail["mois"].isin(anormaux.index))]

        niveau_apres = float(apres["rapport"].median()) if not apres.empty else 1.0
        facteur = float(periode["rapport"].median()) / niveau_apres
        masse_reelle = float(masses(periode).median()) * facteur
        unite_reelle = min(
            config.MASSES_UNITE, key=lambda u: abs(config.MASSES_UNITE[u] - masse_reelle)
        )

        suspects.append(
            {
                "marche": str(marche),
                "unite_declaree": periode["unite_vente"].iloc[0],
                "mois_anormaux": int(len(anormaux)),
                "debut": str(anormaux.index.min()),
                "fin": str(anormaux.index.max()),
                "bascule": str(anormaux.index.max() + 1),
                "rapport_median": round(float(anormaux.median()), 2),
                "niveau_apres_bascule": round(niveau_apres, 2),
                "masse_estimee_kg": round(masse_reelle, 1),
                "unite_reelle": unite_reelle,
            }
        )

    return suspects




def convertir(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    """Ajoute `prix_kg`, après correction des deux anomalies d'unité.

    """
    journal: dict[str, object] = {}
    sortie = df.copy()

    reference = reference_par_produit(sortie)
    journal["reference_par_produit"] = reference.round(1).to_dict()

    # --- A6 : saisies en FCFA/tonne
    en_tonne = detecter_saisies_en_tonne(sortie, reference)
    journal["saisies_en_tonne"] = int(en_tonne.sum())
    sortie.loc[en_tonne, "prix_unitaire"] = (
        sortie.loc[en_tonne, "prix_unitaire"] / config.FACTEUR_TONNE
    )
    sortie["corrige_tonne"] = en_tonne
    suspects = detecter_changement_unite(sortie, reference)
    journal["unites_incoherentes"] = suspects

    sortie["unite_reelle"] = sortie["unite_vente"]
    for cas in suspects:
        bascule = pd.Period(str(cas["bascule"])).to_timestamp()
        touche = (sortie["marche"] == cas["marche"]) & (sortie["date"] < bascule)
        sortie.loc[touche, "unite_reelle"] = cas["unite_reelle"]
        cas["lignes_corrigees"] = int(touche.sum())

    # --- B1, B2 : conversion -------
    corrige = sortie.assign(unite_vente=sortie["unite_reelle"])
    sortie["masse_unite_kg"] = masses(corrige)
    sortie["prix_kg"] = sortie["prix_unitaire"] / sortie["masse_unite_kg"]

    # --- B3 : contrôle de cohérence
    bas, haut = config.PLAGE_PRIX_KG
    hors_plage = ~sortie["prix_kg"].between(bas, haut) & sortie["prix_kg"].notna()
    journal["hors_plage"] = int(hors_plage.sum())
    journal["part_hors_plage_%"] = round(100 * hors_plage.mean(), 2)
    journal["prix_kg_par_marche"] = (
        sortie.groupby("marche")["prix_kg"].median().round(1).to_dict()
    )

    return sortie, journal