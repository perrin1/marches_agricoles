"""Analyse temporelle — partie C.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = [
    "comparer_traitements_des_trous",
    "detecter_chocs",
    "glissements_annuels",
    "indice_saisonnier",
    "mois_de_soudure_observes",
    "moyennes_glissantes",
    "pente_annuelle",
    "serie_mensuelle",
]



#  C1 — Série mensuelle



def serie_mensuelle(
    df: pd.DataFrame,
    *,
    valeur: str = "prix_kg",
    par: str = "produit",
    agregation: str = "median",
) -> pd.DataFrame:
    """Tableau mois × modalité, agrégé par médiane.

    """
    travail = df.dropna(subset=[valeur]).copy()
    travail["mois"] = travail["date"].dt.to_period("M")
    tableau = travail.groupby([par, "mois"])[valeur].agg(agregation).unstack(0)
    tableau.index = tableau.index.to_timestamp()
    return tableau.sort_index()



#  C2 — Saisonnalité



def indice_saisonnier(serie: pd.Series) -> pd.Series:
    """Indice multiplicatif par mois de l'année, base 1.

    """
    cadre = pd.DataFrame({"valeur": serie.dropna()})
    cadre["annee"] = cadre.index.year
    cadre["mois"] = cadre.index.month
    niveau_annuel = cadre.groupby("annee")["valeur"].transform("median")
    return (cadre["valeur"] / niveau_annuel).groupby(cadre["mois"]).median()


def mois_de_soudure_observes(serie: pd.Series, *, combien: int = 3) -> list[int]:
    """Les mois où le prix est le plus haut, lus dans les données seules."""
    return sorted(indice_saisonnier(serie).nlargest(combien).index.tolist())



#  C3 — Moyennes glissantes



def moyennes_glissantes(
    serie: pd.Series, *, fenetres: tuple[int, ...] = (3, 12)
) -> pd.DataFrame:
    """Série brute et ses moyennes glissantes.
    """
    sortie = pd.DataFrame({"brut": serie})
    for fenetre in fenetres:
        centre = fenetre >= 12
        sortie[f"mm{fenetre}"] = serie.rolling(
            fenetre, center=centre, min_periods=max(2, fenetre // 2)
        ).mean()
    return sortie



#  C5 — Chocs



def glissements_annuels(tableau: pd.DataFrame) -> pd.DataFrame:
    """Variation sur douze mois, colonne par colonne.

    """
    return tableau / tableau.shift(12) - 1.0


def detecter_chocs(
    tableau: pd.DataFrame, *, seuil: float = 0.20, duree_min: int = 3
) -> list[dict[str, object]]:
    """Repère les écarts durables au glissement annuel habituel.
    """
    glissements = glissements_annuels(tableau)
    normal = float(glissements.stack().median())
    chocs: list[dict[str, object]] = []

    for produit in tableau.columns:
        serie = glissements[produit].dropna()
        anormal = serie > seuil
        if not anormal.any():
            continue

        # Découpage en plages consécutives de mois anormaux.
        groupes = (anormal != anormal.shift()).cumsum()[anormal]
        for _, indices in anormal[anormal].groupby(groupes):
            mois = indices.index
            if len(mois) < duree_min:
                continue
            brut = float(serie.loc[mois].median())
            chocs.append(
                {
                    "produit": str(produit),
                    "debut": mois.min().strftime("%Y-%m"),
                    "fin": mois.max().strftime("%Y-%m"),
                    "duree_mois": int(len(mois)),
                    "glissement_median_%": round(100 * brut, 1),
                    "tendance_de_fond_%": round(100 * normal, 1),
                    "amplitude_corrigee_%": round(100 * ((1 + brut) / (1 + normal) - 1), 1),
                }
            )

    return sorted(chocs, key=lambda c: -float(c["amplitude_corrigee_%"]))



#  C4 — Les périodes manquantes



def comparer_traitements_des_trous(
    df: pd.DataFrame, *, valeur: str = "prix_kg"
) -> pd.DataFrame:
    """Compare quatre façons de traiter une période sans collecte. 
    * `ignorer` — la moyenne nationale est calculée sur les marchés présents.
      Elle change de composition en cours de route : si le marché absent est
      bon marché, le pays paraît s'enchérir sans qu'aucun prix n'ait bougé.
    * `interpoler` — on invente une valeur pour le marché absent. La courbe
      est lisse, mais elle contient des prix que personne n'a relevés.
    * `reporter` — on prolonge la dernière valeur connue. Aucune invention,
      mais une tendance figée pendant cinq mois.
    * `panel_constant` — on ne garde que les marchés présents sur **toute** la
      période. La composition ne change jamais ; on perd un marché.
 
    """
    travail = df.dropna(subset=[valeur]).copy()
    travail["mois"] = travail["date"].dt.to_period("M")

    par_marche = travail.groupby(["mois", "marche"])[valeur].median().unstack()
    complet = par_marche.columns[par_marche.notna().all()]

    resultat = pd.DataFrame(
        {
            "ignorer": par_marche.mean(axis=1),
            "interpoler": par_marche.interpolate(limit_direction="both").mean(axis=1),
            "reporter": par_marche.ffill().bfill().mean(axis=1),
            "panel_constant": par_marche[complet].mean(axis=1),
        }
    )
    resultat.index = resultat.index.to_timestamp()
    resultat.attrs["marches_complets"] = list(complet)
    resultat.attrs["marches_incomplets"] = [
        c for c in par_marche.columns if c not in complet
    ]
    return resultat


def pente_annuelle(serie: pd.Series) -> float:
    """Pente d'une régression linéaire, en unité par an. 
    """
    propre = serie.dropna()
    if len(propre) < 3:
        return float("nan")
    jours = (propre.index - propre.index[0]).days.to_numpy(dtype=float)
    pente, _ = np.polyfit(jours, propre.to_numpy(dtype=float), 1)
    return float(pente * 365.25)