"""Figures partie F, et le graphique central de la partie D.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from marches import simpson

__all__ = ["nuage_simpson", "prix_national_compare", "style_par_defaut"]


def style_par_defaut() -> None:
    """Réglages communs à toutes les figures du projet."""
    plt.rcParams.update(
        {
            "figure.dpi": 110,
            "axes.grid": True,
            "grid.alpha": 0.3,
            "axes.titlesize": 11,
            "axes.labelsize": 9,
            "legend.fontsize": 8,
        }
    )


#  D3 — Le graphique qui montre l'inversion


def nuage_simpson(
    df: pd.DataFrame,
    produit: str,
    *,
    ax: Axes | None = None,
    echantillon: int | None = 4000,
    graine: int = 11,
) -> Axes:
    """Nuage volume / prix,
    """
    donnees = df.dropna(subset=["prix_kg", "volume_kg"])
    donnees = donnees[donnees["produit"] == produit]
    pentes = simpson.droites(df, produit)

    if ax is None:
        _, ax = plt.subplots(figsize=(11, 6))

    affiche = (
        donnees.sample(echantillon, random_state=graine)
        if echantillon and len(donnees) > echantillon
        else donnees
    )

    marches = sorted(donnees["marche"].unique())
    couleurs = plt.colormaps["tab20"](np.linspace(0, 1, len(marches)))

    for couleur, marche in zip(couleurs, marches, strict=True):
        points = affiche[affiche["marche"] == marche]
        ax.scatter(
            points["volume_kg"], points["prix_kg"],
            s=6, alpha=0.35, color=couleur, linewidths=0, label=marche,
        )
        if marche in pentes:
            pente, origine = pentes[marche]
            bornes = np.array(
                [donnees.loc[donnees["marche"] == marche, "volume_kg"].min(),
                 donnees.loc[donnees["marche"] == marche, "volume_kg"].max()]
            )
            ax.plot(bornes, pente * bornes + origine, color=couleur, lw=2)

    pente, origine = pentes["__global__"]
    bornes = np.array([donnees["volume_kg"].min(), donnees["volume_kg"].max()])
    ax.plot(
        bornes, pente * bornes + origine,
        color="black", lw=3, ls="--",
        label=f"ensemble (pente {pente:+.4f})",
    )

    ax.set_xlabel("volume échangé dans la journée (kg)")
    ax.set_ylabel("prix (FCFA / kg)")
    ax.set_title(
        f"{produit} — la droite d'ensemble monte, les douze droites de marché descendent"
    )
    ax.legend(ncol=2, markerscale=2.5, loc="upper left", framealpha=0.9)
    return ax

#  D5 — Les deux prix nationaux

def prix_national_compare(
    national: pd.DataFrame,
    *,
    titre: str = "",
    ax: Axes | None = None,
    tendances: bool = True,
) -> Axes:
    if ax is None:
        _, ax = plt.subplots(figsize=(12, 4.8))

    ax.plot(national.index, national["simple"], lw=1.8, label="moyenne simple (12 marchés à poids égal)")
    ax.plot(national.index, national["ponderee"], lw=2.2, label="moyenne pondérée par les volumes")

    if tendances:
        jours = (national.index - national.index[0]).days.to_numpy(dtype=float)
        for colonne, style in (("simple", ":"), ("ponderee", "--")):
            valide = national[colonne].notna()
            pente, origine = np.polyfit(jours[valide], national.loc[valide, colonne], 1)
            ax.plot(
                national.index, pente * jours + origine,
                style, lw=1.6, color="black" if colonne == "ponderee" else "grey",
                label=f"tendance {colonne} : {pente * 365.25:+.0f} FCFA/kg/an",
            )

    ax.set_ylabel("FCFA / kg")
    ax.set_title(titre)
    ax.legend()
    return ax


def enregistrer(figure: Figure, chemin) -> None:
    figure.savefig(chemin, bbox_inches="tight")
    plt.close(figure)


__all__.append("enregistrer")
