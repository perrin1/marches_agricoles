# -*- coding: utf-8 -*-
"""TP2 — Génère data/releves_marches.csv

Contient volontairement :
  - un paradoxe de Simpson volume/prix (global positif, négatif dans chaque marché)
  - une divergence de signe 2024 entre moyenne simple et moyenne pondérée (niébé)
  - trois formats de date, unités de vente traditionnelles, sentinelles, doublons,
    erreurs d'unité, fermetures dominicales, deux codes pour un produit, etc.

Usage :
    python generer_donnees.py
    python generer_donnees.py --verifier   # contrôle les pièges après génération
"""
from __future__ import annotations

import argparse
import csv
import os
import random
from datetime import date, timedelta

RNG = random.Random(771104)
ICI = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ICI, "data")
SORTIE = os.path.join(DATA, "releves_marches.csv")

DEBUT, FIN = date(2021, 1, 1), date(2025, 12, 31)

# marché : (urbanite 0-1, volume_base kg/jour)  -> volume x40 entre extrêmes
MARCHES = {
    "Dantokpa":      (1.00, 42000), "Bohicon":   (0.78, 30000),
    "Parakou":       (0.74, 26000), "Glazoue":   (0.52, 16000),
    "Djougou":       (0.48, 13000), "Natitingou":(0.44, 10000),
    "Come":          (0.36,  8000), "Save":      (0.32,  6500),
    "Nikki":         (0.24,  5000), "Banikoara": (0.20,  4200),
    "Kandi":         (0.16,  3600), "Materi":    (0.08,  3000),
}

# produit : (prix ref FCFA/kg, amplitude saison, mois de soudure)
PRODUITS = {
    "mais":     (210, 0.30, [5, 6, 7]),
    "niebe":    (560, 0.18, [6, 7]),
    "riz_local":(430, 0.12, [7, 8]),
    "igname":   (290, 0.26, [3, 4, 5]),
    "gari":     (340, 0.15, [6, 7]),
}

VARIANTES = {
    "mais": ["mais", "maïs", "MAIS", "Mais ", "maIs"],
    "niebe": ["niebe", "niébé", "NIEBE", "nieb", "Niébé"],
    "riz_local": ["riz_local", "Riz local", "RIZ LOCAL", "riz local"],
    "igname": ["igname", "Igname", "IGNAME", "ignam"],
    "gari": ["gari", "Gari", "GARI", "gari "],
}

# unité de vente : masse en kg (la tine varie selon le produit)
UNITES = {"kg": None, "sac": 100.0, "bassine": 18.0, "botte": 2.5, "tine": "variable"}
TINE_KG = {"mais": 13.0, "niebe": 15.0, "riz_local": 14.0, "igname": 20.0, "gari": 11.0}

UNITE_MARCHE = {
    "Dantokpa": "kg", "Bohicon": "sac", "Parakou": "sac", "Glazoue": "tine",
    "Djougou": "tine", "Natitingou": "bassine", "Come": "kg", "Save": "tine",
    "Nikki": "bassine", "Banikoara": "tine", "Kandi": "bassine", "Materi": "botte",
}
FERME_DIMANCHE = {"Materi", "Banikoara", "Nikki"}
ENQ_AVANT_NEGO = {"ENQ-07", "ENQ-11"}
ENQUETEURS = [f"ENQ-{i:02d}" for i in range(1, 15)]

FMT_DATE = [
    lambda d: d.strftime("%Y-%m-%d"),
    lambda d: d.strftime("%d/%m/%Y"),
    lambda d: d.strftime("%d-%m-%Y"),
]

# Paramètres du paradoxe
# Intra-marché : offre abondante -> prix bas  (pente NÉGATIVE)
BETA_INTRA = 0.30
# Inter-marchés : les marchés urbains (gros volumes) sont plus chers (pente POSITIVE)
GAIN_URBAIN = 2.40


def _saison(produit: str, m: int) -> float:
    ref, ampl, soudure = PRODUITS[produit]
    return 1.0 + (ampl if m in soudure else -ampl * 0.35)


def _tendance(produit: str, d: date) -> float:
    an = d.year - 2021 + (d.timetuple().tm_yday / 366)
    base = 1.0 + 0.052 * an                       # inflation ~5 %/an
    if produit == "igname" and date(2023, 4, 1) <= d <= date(2023, 11, 30):
        base *= 1.38                               # choc à dater (C5)
    return base


def _divergence_2024(produit: str, marche: str, d: date) -> float:
    """Niébé 2024 : les petits marchés montent, les gros baissent."""
    if produit != "niebe" or d.year != 2024:
        return 1.0
    prog = (d - date(2024, 1, 1)).days / 365.0
    gros = MARCHES[marche][1] >= 10000              # 6 marchés = ~85 % du volume
    return (1.0 - 0.17 * prog) if gros else (1.0 + 0.21 * prog)


def generer() -> list[dict]:
    lignes, idx = [], 0
    jours = (FIN - DEBUT).days + 1

    for marche, (urb, vol_base) in MARCHES.items():
        for produit in PRODUITS:
            ref = PRODUITS[produit][0]
            for k in range(0, jours, 3):           # relevé tous les 3 jours
                d = DEBUT + timedelta(days=k)
                if marche in FERME_DIMANCHE and d.weekday() == 6:
                    continue                        # piège n°3 : fermeture
                if RNG.random() < 0.06:
                    continue                        # absence réelle
                if marche == "Kandi" and date(2022, 5, 1) <= d <= date(2022, 9, 30):
                    continue                        # trou de collecte

                # Soudure = offre rare : le volume baisse quand le prix saisonnier monte
                vol = vol_base * RNG.uniform(0.80, 1.25) / _saison(produit, d.month)
                ecart_relatif = vol / vol_base - 1.0

                prix_kg = (ref * _saison(produit, d.month) * _tendance(produit, d)
                           * _divergence_2024(produit, marche, d)
                           * (1.0 + GAIN_URBAIN * urb)          # ↑ inter-marchés
                           - BETA_INTRA * ref * ecart_relatif    # ↓ intra-marché
                           + RNG.gauss(0, ref * 0.030))
                prix_kg = max(prix_kg, ref * 0.35)

                unite = UNITE_MARCHE[marche]
                if marche == "Save" and d < date(2022, 7, 1):
                    unite = "sac"                   # piège n°1 : changement non tracé
                masse = TINE_KG[produit] if unite == "tine" else (UNITES[unite] or 1.0)
                prix_unitaire = round(prix_kg * masse, 1)

                enq = RNG.choice(ENQUETEURS)
                if enq in ENQ_AVANT_NEGO:
                    prix_unitaire = round(prix_unitaire * 1.09, 1)   # piège n°4

                code = produit
                if produit == "gari" and date(2023, 1, 1) <= d <= date(2023, 6, 30):
                    code = "gari_blanc"             # piège n°2 : second code
                nom = RNG.choice(VARIANTES.get(code, [code]))

                lignes.append({
                    "releve_id": f"R{idx:06d}",
                    "date_releve": RNG.choice(FMT_DATE)(d),
                    "marche": marche,
                    "nom_produit": nom,
                    "unite_vente": UNITE_MARCHE[marche],   # pas mis à jour pour Save
                    "prix_unitaire": prix_unitaire,
                    "volume_kg": round(vol, 1),
                    "temperature_moy": round(RNG.uniform(24, 39), 1),
                    "enqueteur_id": enq,
                })
                idx += 1

    # Sentinelles
    for l in RNG.sample(lignes, 340):
        l["prix_unitaire"] = -1
    for l in RNG.sample(lignes, 260):
        l["volume_kg"] = 0
    for l in RNG.sample(lignes, 410):
        l["temperature_moy"] = -999
    # Erreurs d'unité : saisie en FCFA/tonne
    for l in RNG.sample([x for x in lignes if x["prix_unitaire"] != -1], 62):
        l["prix_unitaire"] = round(float(l["prix_unitaire"]) * 1000, 1)
    # Doublons exacts + quasi-doublons
    for _ in range(180):
        lignes.append(dict(RNG.choice(lignes)))
    for _ in range(95):
        q = dict(RNG.choice(lignes))
        if q["prix_unitaire"] not in (-1,):
            q["prix_unitaire"] = round(float(q["prix_unitaire"]) * RNG.uniform(0.93, 1.07), 1)
            q["releve_id"] = f"R9{RNG.randint(10000, 99999)}"
            lignes.append(q)
    # Manquants
    for l in RNG.sample(lignes, 520):
        l["enqueteur_id"] = ""
    for l in RNG.sample(lignes, 300):
        l["temperature_moy"] = ""

    RNG.shuffle(lignes)
    return lignes


def verifier(lignes: list[dict]) -> None:
    import statistics as st

    def corr(xs, ys):
        n = len(xs)
        if n < 3:
            return float("nan")
        mx, my = st.fmean(xs), st.fmean(ys)
        num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
        dx = sum((a - mx) ** 2 for a in xs) ** 0.5
        dy = sum((b - my) ** 2 for b in ys) ** 0.5
        return num / (dx * dy) if dx and dy else float("nan")

    propres = [l for l in lignes
               if l["prix_unitaire"] not in (-1,) and float(l["prix_unitaire"]) < 200000
               and float(l["volume_kg"]) > 0]
    # prix/kg approximatif pour le contrôle
    def pkg(l):
        u = UNITE_MARCHE[l["marche"]]
        base = l["nom_produit"].strip().lower().replace("ï", "i").replace("é", "e")
        prod = next((p for p in PRODUITS if base.startswith(p[:4])), "mais")
        masse = TINE_KG[prod] if u == "tine" else (UNITES[u] or 1.0)
        return float(l["prix_unitaire"]) / masse

    def prod_de(l):
        base = l["nom_produit"].strip().lower().replace("ï", "i").replace("é", "e")
        return next((p for p in PRODUITS if base.startswith(p[:4])), "mais")

    print("\n  PARADOXE DE SIMPSON — corrélation volume / prix_kg")
    print(f"  {'produit':<12} {'global':>8}   {'marchés négatifs':>17}")
    ok = 0
    for prod in PRODUITS:
        sub_p = [l for l in propres if prod_de(l) == prod]
        g = corr([float(l["volume_kg"]) for l in sub_p], [pkg(l) for l in sub_p])
        neg = 0
        for m in MARCHES:
            sub = [l for l in sub_p if l["marche"] == m]
            c = corr([float(l["volume_kg"]) for l in sub], [pkg(l) for l in sub])
            neg += c < 0
        marque = "OK" if (g > 0.15 and neg >= 11) else "--"
        ok += marque == "OK"
        print(f"  {prod:<12} {g:+8.3f}   {neg:>10}/12   {marque}")
    print(f"  -> paradoxe net sur {ok}/5 produits")

    # Divergence 2024 sur le niébé
    def tendance_niebe(pondere: bool) -> float:
        par_sem = {}
        for l in propres:
            if not l["nom_produit"].strip().lower().startswith("nieb"):
                continue
            d = l["date_releve"]
            an = d[:4] if "-" in d and len(d.split("-")[0]) == 4 else d[-4:]
            if an != "2024":
                continue
            mois = (d[5:7] if len(d.split("-")[0]) == 4 else d[3:5])
            par_sem.setdefault(mois, []).append((pkg(l), float(l["volume_kg"])))
        mois_tries = sorted(par_sem)
        vals = []
        for mo in mois_tries:
            arr = par_sem[mo]
            if pondere:
                tot = sum(v for _, v in arr)
                vals.append(sum(p * v for p, v in arr) / tot if tot else 0)
            else:
                vals.append(st.fmean([p for p, _ in arr]))
        return vals[-1] - vals[0] if len(vals) >= 2 else 0.0

    s = tendance_niebe(False)
    p = tendance_niebe(True)
    print(f"\n  Niébé 2024 — tendance moyenne SIMPLE   : {s:+.1f} FCFA/kg")
    print(f"  Niébé 2024 — tendance moyenne PONDÉRÉE : {p:+.1f} FCFA/kg")
    print(f"  -> signes opposés : {'OUI' if s * p < 0 else 'NON'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verifier", action="store_true")
    a = ap.parse_args()

    os.makedirs(DATA, exist_ok=True)
    lignes = generer()
    with open(SORTIE, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=",")
        w.writeheader()
        w.writerows(lignes)
    print(f"Généré : {SORTIE}")
    print(f"  {len(lignes)} lignes × {len(lignes[0])} colonnes")
    if a.verifier:
        verifier(lignes)
