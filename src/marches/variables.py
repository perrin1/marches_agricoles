"""Ingénierie de variables : partie E.

Cinq variables sont imposées par l'énoncé, une sixième est de notre
invention. Toutes suivent la même règle : **une variable dérivée doit
répondre à une question que la variable brute ne sait pas poser.**

`volume_kg` dit combien de kilos sont passés sur le marché. Il ne dit pas si
c'est beaucoup *pour ce marché, à cette saison* — et c'est pourtant cette
question-là qui détermine le prix. D'où `tension_offre`, dont la partie D a
montré la nécessité : comparer des volumes bruts entre marchés, c'est comparer
des tailles de ville.

Chaque fonction ajoute une colonne et renvoie un nouveau DataFrame.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from marches import config

__all__ = [
    "ajouter_ecart_prix_national",
    "ajouter_indice_saison",
    "ajouter_prix_relatif_produit",
    "ajouter_tension_offre",
    "ajouter_volatilite",
    "corriger_biais_enqueteur",
    "enrichir",
    "estimer_biais_enqueteur",
]

#  E1 — Prix relatif au produit

def ajouter_prix_relatif_produit(df: pd.DataFrame) -> pd.DataFrame:
    """`prix_relatif_produit` — prix de la ligne rapporté à la médiane du produit.

    Rend les cinq produits comparables sur une même échelle. Sans cette
    normalisation, toute statistique calculée sur plusieurs produits à la fois
    est dominée par le niébé, deux fois et demie plus cher que le maïs : on
    croirait mesurer un comportement de marché alors qu'on mesure une
    composition de panier.
    """
    sortie = df.copy()
    mediane = sortie.groupby("produit")["prix_kg"].transform("median")
    sortie["prix_relatif_produit"] = sortie["prix_kg"] / mediane
    return sortie

#  E2 — Écart au prix national

def ajouter_ecart_prix_national(df: pd.DataFrame, *, frequence: str = "M") -> pd.DataFrame:
    """`prix_national` et `ecart_prix_national` — distance à la moyenne pondérée.

    La référence est la moyenne **pondérée par les volumes**, pas la moyenne
    simple : la partie D a montré que la seconde donne le même poids à un
    marché qui traite 42 tonnes par jour et à un autre qui en traite 3. Un
    écart mesuré contre une référence fausse serait faux deux fois.

    L'écart est donné en valeur absolue et en pourcentage. Le second est le
    seul des deux qui se compare entre produits.
    """
    sortie = df.copy()
    sortie["periode"] = sortie["date"].dt.to_period(frequence)

    exploitables = sortie.dropna(subset=["prix_kg", "volume_kg"])
    national = exploitables.groupby(["produit", "periode"]).apply(
        lambda groupe: float(np.average(groupe["prix_kg"], weights=groupe["volume_kg"])),
        include_groups=False,
    )
    national.name = "prix_national"

    sortie = sortie.merge(
        national, left_on=["produit", "periode"], right_index=True, how="left"
    )
    sortie["ecart_prix_national"] = sortie["prix_kg"] - sortie["prix_national"]
    sortie["ecart_prix_national_%"] = 100 * sortie["ecart_prix_national"] / sortie["prix_national"]
    return sortie.drop(columns="periode")

#  E3 — Volatilité

def ajouter_volatilite(df: pd.DataFrame, *, jours: int = 30) -> pd.DataFrame:
    """`volatilite_30j` — écart-type glissant, en pourcentage du niveau.

    Fenêtre en **jours calendaires** et non en nombre de relevés : trois
    marchés ferment le dimanche et un quatrième a cessé de collecter pendant
    cinq mois. Une fenêtre de trente lignes couvrirait des durées très
    différentes selon le marché, et la volatilité des uns ne serait pas
    comparable à celle des autres.

    Normaliser par la moyenne de la fenêtre rend la mesure comparable entre
    produits : 40 FCFA d'écart-type n'ont pas le même sens sur du maïs à 460
    et sur du niébé à 1 220.
    """
    sortie = df.sort_values("date").copy()
    fenetre = f"{jours}D"

    groupes = sortie.groupby(["marche", "produit"], group_keys=False)
    ecart_type = groupes.apply(
        lambda groupe: groupe.set_index("date")["prix_kg"]
        .rolling(fenetre, min_periods=3)
        .std()
        .to_numpy(),
        include_groups=False,
    )
    moyenne = groupes.apply(
        lambda groupe: groupe.set_index("date")["prix_kg"]
        .rolling(fenetre, min_periods=3)
        .mean()
        .to_numpy(),
        include_groups=False,
    )

    sortie[f"volatilite_{jours}j"] = np.concatenate(ecart_type.to_list())
    moyennes = np.concatenate(moyenne.to_list())
    with np.errstate(invalid="ignore", divide="ignore"):
        sortie[f"volatilite_{jours}j_%"] = 100 * sortie[f"volatilite_{jours}j"] / moyennes
    return sortie.sort_index()

#  E4 — Indice de saison

def ajouter_indice_saison(df: pd.DataFrame) -> pd.DataFrame:
    """`indice_saison` et `en_soudure` — position dans le calendrier agricole.

    Deux variables plutôt qu'une, parce qu'elles ne servent pas à la même
    chose. `en_soudure` est un drapeau tiré du calendrier agricole connu : il
    permet de comparer ce qu'on observe à ce qu'on attendait. `indice_saison`
    est **estimé sur les données elles-mêmes**, par la médiane du rapport de
    chaque mois à sa médiane annuelle ; il mesure l'amplitude réelle, qui
    diffère d'un produit à l'autre — 1,52 pour le maïs, 1,05 pour le gari.

    Garder les deux permet de dire si les données confirment le calendrier,
    plutôt que de le supposer.
    """
    sortie = df.copy()
    sortie["mois_num"] = sortie["date"].dt.month

    sortie["en_soudure"] = [
        mois in config.MOIS_SOUDURE.get(produit, ())
        for produit, mois in zip(sortie["produit"], sortie["mois_num"], strict=True)
    ]

    annuel = sortie.groupby(["produit", sortie["date"].dt.year])["prix_kg"].transform("median")
    rapport = sortie["prix_kg"] / annuel
    indice = rapport.groupby([sortie["produit"], sortie["mois_num"]]).transform("median")
    sortie["indice_saison"] = indice
    return sortie

#  E5 — La variable inventée : la tension d'offre

def ajouter_tension_offre(df: pd.DataFrame) -> pd.DataFrame:
    """`tension_offre` — rareté du jour, rapportée à la normale du marché.

    **Définition.** Médiane du volume de ce marché pour ce mois de l'année,
    divisée par le volume du jour. Elle vaut 1 quand la journée est normale,
    dépasse 1 quand l'offre est plus rare que d'habitude, descend en dessous
    quand elle est abondante.

    **Pourquoi elle est nécessaire.** `volume_kg` mêle deux informations : la
    taille du marché et la rareté du jour. La partie D a montré que la
    première écrase la seconde — d'où une corrélation d'ensemble positive
    (+0,65 à +0,88) opposée aux corrélations internes (−0,41 à −0,75). En
    divisant par la norme du marché, la taille disparaît et seule la rareté
    reste. Le mois de l'année est inclus dans la norme pour que la saison ne
    soit pas comptée deux fois.

    **Ce qu'elle apporte, mesuré.** Avec `volume_kg`, les corrélations
    d'ensemble et internes sont de signes contraires pour les cinq produits —
    aucune conclusion n'est transportable d'un niveau à l'autre. Avec
    `tension_offre`, elles sont **de même signe partout**. Et sur le prix
    relatif à l'intérieur du marché, la corrélation passe de −0,11 à **+0,45**,
    soit quatre fois plus d'information pour une variable construite à partir
    des deux mêmes colonnes.

    **Ses limites.** Elle est indéfinie quand le volume manque, et instable
    sur un marché qui aurait moins de quelques relevés par mois. Elle suppose
    aussi que la norme mensuelle est stable sur cinq ans, ce qui serait faux
    pour un marché en croissance rapide.
    """
    sortie = df.copy()
    norme = sortie.groupby(["marche", sortie["date"].dt.month])["volume_kg"].transform("median")
    with np.errstate(invalid="ignore", divide="ignore"):
        sortie["tension_offre"] = norme / sortie["volume_kg"]
    sortie.loc[~np.isfinite(sortie["tension_offre"]), "tension_offre"] = np.nan
    return sortie

#  Piège n°4 — Le biais d'enquêteur

def estimer_biais_enqueteur(df: pd.DataFrame) -> pd.DataFrame:
    """Mesure la surcote propre à chaque enquêteur.

    Chaque relevé est rapporté à la médiane de son triplet marché × produit ×
    mois. Ce rapport neutralise tout ce qui n'est pas l'enquêteur : le niveau
    du marché, le produit, la saison, la tendance. Ce qui reste lui est
    imputable.

    Deux enquêteurs sur quatorze ressortent à +7,9 % quand les douze autres
    sont à ±0,3 %. L'écart n'est pas graduel, il est franc : ce n'est pas une
    sévérité variable, ce sont deux pratiques différentes — prix relevé avant
    négociation contre prix relevé après.
    """
    travail = df.dropna(subset=["prix_kg", "enqueteur_id"]).copy()
    travail["mois"] = travail["date"].dt.to_period("M")

    reference = travail.groupby(["produit", "marche", "mois"])["prix_kg"].transform("median")
    travail["rapport"] = travail["prix_kg"] / reference

    resume = travail.groupby("enqueteur_id")["rapport"].agg(["median", "count"])
    resume["surcote_%"] = ((resume["median"] - 1) * 100).round(1)
    return resume.sort_values("surcote_%", ascending=False)


def corriger_biais_enqueteur(
    df: pd.DataFrame, *, seuil_pourcent: float = 3.0
) -> tuple[pd.DataFrame, list[str]]:
    """`prix_kg_ajuste` — prix ramené à la pratique majoritaire.

    On ne supprime pas les relevés des deux enquêteurs concernés : ils sont
    justes, simplement mesurés à un autre moment de la transaction. On les
    ramène à la convention commune en divisant par leur surcote estimée.

    Le seuil de 3 % est large à dessein. Les douze enquêteurs réguliers sont
    à moins de 0,5 % ; tout ce qui dépasse 3 % relève d'une autre pratique,
    pas du bruit d'échantillonnage.
    """
    biais = estimer_biais_enqueteur(df)
    suspects = biais[biais["surcote_%"].abs() > seuil_pourcent]

    sortie = df.copy()
    sortie["prix_kg_ajuste"] = sortie["prix_kg"]
    for enqueteur, ligne in suspects.iterrows():
        touche = sortie["enqueteur_id"] == enqueteur
        sortie.loc[touche, "prix_kg_ajuste"] = sortie.loc[touche, "prix_kg"] / ligne["median"]

    return sortie, [str(e) for e in suspects.index]

#  Enchaînement

def enrichir(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    """Ajoute les six variables dérivées et renvoie le journal de construction.

    L'ordre suit les dépendances : le prix ajusté du biais d'enquêteur est
    calculé en dernier, pour que les références qui servent à l'estimer soient
    déjà consolidées.
    """
    journal: dict[str, object] = {"colonnes_entree": len(df.columns)}

    sortie = ajouter_prix_relatif_produit(df)
    sortie = ajouter_ecart_prix_national(sortie)
    sortie = ajouter_volatilite(sortie)
    sortie = ajouter_indice_saison(sortie)
    sortie = ajouter_tension_offre(sortie)
    sortie, suspects = corriger_biais_enqueteur(sortie)

    journal["enqueteurs_corriges"] = suspects
    journal["colonnes_sortie"] = len(sortie.columns)
    journal["variables_ajoutees"] = [
        c for c in sortie.columns if c not in df.columns
    ]
    journal["taux_renseigne"] = {
        colonne: round(100 * sortie[colonne].notna().mean(), 1)
        for colonne in journal["variables_ajoutees"]
    }
    return sortie, journal
