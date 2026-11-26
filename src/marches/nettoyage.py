"""Audit et nettoyage — partie A."""

from __future__ import annotations

import re
import unicodedata

import numpy as np
import pandas as pd

from marches import config

__all__ = [
    "auditer_manquants",
    "canoniser",
    "convention_des_dates",
    "detecter_doublons",
    "harmoniser_produits",
    "nettoyer",
    "neutraliser_sentinelles",
    "parser_dates",
    "resoudre_doublons",
    "taux_manquants_par_marche_mois",
]

#  A3 — Les dates


_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y")


def convention_des_dates(serie: pd.Series) -> dict[str, object]:
    """Détermine si le format à slash est jour/mois ou mois/jour, par la preuve. """
    texte = serie.astype(str).str.strip()
    slash = texte[texte.str.contains("/", na=False)]
    if slash.empty:
        return {"format_slash": None, "lignes": 0}

    morceaux = slash.str.split("/")
    premier = pd.to_numeric(morceaux.str[0], errors="coerce")
    second = pd.to_numeric(morceaux.str[1], errors="coerce")

    return {
        "lignes": int(len(slash)),
        "max_premier": int(premier.max()),
        "max_second": int(second.max()),
        "format_slash": "%d/%m/%Y" if premier.max() > 12 else "%m/%d/%Y",
        "preuve": (
            f"{int((premier > 12).sum())} valeur(s) ont un premier composant > 12 : "
            "ce ne peut pas être un mois."
        ),
    }


def parser_dates(serie: pd.Series) -> pd.Series:
    """Convertit les trois formats en une seule série de dates.
    """
    texte = serie.astype(str).str.strip()
    resultat = pd.Series(pd.NaT, index=serie.index, dtype="datetime64[ns]")
    for format_date in _FORMATS:
        manquants = resultat.isna()
        if not manquants.any():
            break
        resultat[manquants] = pd.to_datetime(
            texte[manquants], format=format_date, errors="coerce"
        )
    return resultat



#  A4 — Les produits



def canoniser(texte: object) -> str:
    """Réduit un libellé à sa forme comparable : sans accent, minuscule, sans espace double."""
    sans_accent = (
        unicodedata.normalize("NFKD", str(texte))
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    return re.sub(r"[\s_]+", " ", sans_accent).strip().lower()


def harmoniser_produits(df: pd.DataFrame, *, colonne: str = "nom_produit") -> pd.DataFrame:
    """Ajoute la colonne `produit`, code canonique parmi les cinq attendus."""
    sortie = df.copy()
    nettoye = sortie[colonne].map(canoniser)
    sortie["produit"] = nettoye.map(config.SYNONYMES)

    inconnus = sorted(set(nettoye[sortie["produit"].isna()]))
    if inconnus:
        raise ValueError(
            f"Libellés de produit non reconnus : {inconnus}. "
            "Complète config.SYNONYMES plutôt que de les ignorer."
        )
    return sortie



#  A5 — Les sentinelles



def neutraliser_sentinelles(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Convertit les colonnes numériques et remplace les sentinelles par `NaN`.
    """
    sortie = df.copy()
    comptes: dict[str, int] = {}

    for colonne in config.COLONNES_NUMERIQUES:
        sortie[colonne] = pd.to_numeric(sortie[colonne], errors="coerce")
        valeurs = config.SENTINELLES.get(colonne, ())
        masque = sortie[colonne].isin(valeurs)
        comptes[colonne] = int(masque.sum())
        sortie.loc[masque, colonne] = np.nan

    return sortie, comptes



#  A1 — L'audit



def auditer_manquants(
    df: pd.DataFrame, comptes_sentinelles: dict[str, int] | None = None
) -> pd.DataFrame:
    """Taux de données absentes par colonne, sentinelles comprises."""
    comptes_sentinelles = comptes_sentinelles or {}
    lignes = []
    for colonne in df.columns:
        serie = df[colonne]
        vide = serie.isna()
        if serie.dtype == object:
            vide = vide | (serie.astype(str).str.strip() == "")
        sentinelles = comptes_sentinelles.get(colonne, 0)
        total = int(vide.sum()) + sentinelles
        lignes.append(
            {
                "colonne": colonne,
                "vides": int(vide.sum()),
                "sentinelles": sentinelles,
                "manquant": total,
                "taux_%": round(100 * total / len(df), 2),
            }
        )
    return pd.DataFrame(lignes).sort_values("manquant", ascending=False, ignore_index=True)


def taux_manquants_par_marche_mois(
    df: pd.DataFrame, *, colonne: str = "prix_unitaire"
) -> pd.DataFrame:
    """Tableau marché × mois du taux d'absence
    """
    travail = df.copy()
    travail["mois"] = travail["date"].dt.to_period("M").astype(str)
    return travail.pivot_table(
        index="marche",
        columns="mois",
        values=colonne,
        aggfunc=lambda x: float(x.isna().mean()),
        dropna=False,
    )



#  A2 — Les doublons



_CLE_RELEVE = ("date", "marche", "produit")


def detecter_doublons(df: pd.DataFrame) -> dict[str, object]:
    """Décrit les doublons sans encore rien supprimer."""
    exacts = df.duplicated(keep="first")
    tailles = df.groupby(list(_CLE_RELEVE), dropna=False)["prix_unitaire"].transform("size")
    en_groupe = df[tailles > 1]

    prix_differents = (
        en_groupe.groupby(list(_CLE_RELEVE))["prix_unitaire"].nunique(dropna=False) > 1
    ).sum()

    return {
        "lignes_identiques": int(exacts.sum()),
        "identifiants_repetes": int(df["releve_id"].duplicated().sum()),
        "lignes_en_groupe_multiple": int(len(en_groupe)),
        "groupes_multiples": int(en_groupe.groupby(list(_CLE_RELEVE)).ngroups),
        "groupes_a_prix_divergents": int(prix_differents),
    }


def resoudre_doublons(df: pd.DataFrame) -> pd.DataFrame:
    """Ramène le jeu à une ligne par (date, marché, produit).

    Règle retenue : **médiane du prix, médiane du volume, première valeur pour
    le reste.
    """
    cles = list(_CLE_RELEVE)
    autres = [c for c in df.columns if c not in cles]

    agregations: dict[str, object] = {}
    for colonne in autres:
        if colonne in ("prix_unitaire", "volume_kg", "temperature_moy"):
            agregations[colonne] = "median"
        else:
            agregations[colonne] = "first"

    return (
        df.sort_values(cles + ["releve_id"])
        .groupby(cles, dropna=False, as_index=False)
        .agg(agregations)
    )


def nettoyer(brut: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    """Applique A3, A4, A5 puis A2, et renvoie le jeu propre avec son journal."""
    journal: dict[str, object] = {"lignes_entree": len(brut)}

    etape = brut.copy()
    journal["convention_dates"] = convention_des_dates(etape["date_releve"])
    etape["date"] = parser_dates(etape["date_releve"])
    journal["dates_non_parsees"] = int(etape["date"].isna().sum())

    etape = harmoniser_produits(etape)
    etape, comptes = neutraliser_sentinelles(etape)
    journal["sentinelles"] = comptes

    journal["doublons"] = detecter_doublons(etape)
    propre = resoudre_doublons(etape)

    journal["lignes_sortie"] = len(propre)
    journal["lignes_supprimees"] = len(brut) - len(propre)
    return propre, journal