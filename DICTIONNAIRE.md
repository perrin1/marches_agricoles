# Dictionnaire des données — TP2

**Fichier :** `data/releves_marches.csv` · séparateur `,` · UTF-8
**Dimensions :** 33 090 lignes × 9 colonnes · **Période :** 01/01/2021 → 31/12/2025

> ⚠️ Données **synthétiques**. Les relations sont réalistes mais aucune conclusion réelle
> ne doit en être tirée.

---

## Colonnes

| Colonne | Type | Description | Pièges |
|---|---|---|---|
| `releve_id` | texte | `R000000`… | **Non unique** : 180 doublons exacts + 95 quasi-doublons (`R9xxxxx`) |
| `date_releve` | texte | Date du relevé | **Trois formats** : `AAAA-MM-JJ`, `JJ/MM/AAAA`, `JJ-MM-AAAA` |
| `marche` | texte | 12 marchés | Propre |
| `nom_produit` | texte | 5 produits | Casse, accents, espaces, abréviations. Et un **second code** temporaire |
| `unite_vente` | texte | Unité de référence du marché | **Pas mise à jour** pour un marché qui a changé |
| `prix_unitaire` | nombre | Prix dans l'unité de vente | Sentinelle `-1` (340 lignes) · 62 lignes en **FCFA/tonne** |
| `volume_kg` | nombre | Volume échangé ce jour-là, en kg | Sentinelle `0` (260 lignes) |
| `temperature_moy` | nombre | Température moyenne (°C) | Sentinelle `-999` (410) · vide (300) |
| `enqueteur_id` | texte | `ENQ-01` à `ENQ-14` | Vide sur 520 lignes |

---

## Les marchés

| Marché | Unité de vente | Volume moyen (kg/relevé) |
|---|---|---|
| Dantokpa | kg | ~42 000 |
| Bohicon | sac | ~30 000 |
| Parakou | sac | ~26 000 |
| Glazoue | tine | ~16 000 |
| Djougou | tine | ~13 000 |
| Natitingou | bassine | ~10 000 |
| Come | kg | ~8 000 |
| Save | tine | ~6 500 |
| Nikki | bassine | ~5 000 |
| Banikoara | tine | ~4 200 |
| Kandi | bassine | ~3 600 |
| Materi | botte | ~3 000 |

Rapport de volume entre le plus gros et le plus petit : **14×**.
Les six premiers représentent environ **85 % du volume total** — c'est la clé de la
partie D5/D6.

---

## Table de conversion des unités

| Unité | Masse en kg |
|---|---|
| `kg` | 1 |
| `sac` | 100 |
| `bassine` | 18 |
| `botte` | 2,5 |
| `tine` | **variable selon le produit** |

### La tine — un volume, pas une masse

| Produit | kg par tine |
|---|---|
| `mais` | 13,0 |
| `niebe` | 15,0 |
| `riz_local` | 14,0 |
| `igname` | 20,0 |
| `gari` | 11,0 |

> `prix_kg = prix_unitaire / masse_unite`. Pour les marchés en tine, la masse dépend du
> produit de la ligne.

---

## Les produits

| Code canonique | Variantes rencontrées | Prix de référence | Mois de soudure |
|---|---|---|---|
| `mais` | `maïs`, `MAIS`, `Mais `, `maIs` | ~210 FCFA/kg | mai, juin, juillet |
| `niebe` | `niébé`, `NIEBE`, `nieb`, `Niébé` | ~560 | juin, juillet |
| `riz_local` | `Riz local`, `RIZ LOCAL`, `riz local` | ~430 | juillet, août |
| `igname` | `Igname`, `IGNAME`, `ignam` | ~290 | mars, avril, mai |
| `gari` | `Gari`, `GARI`, `gari ` | ~340 | juin, juillet |

---

## Ce que contient le jeu — sans dire où

Les quatre pièges secondaires de la section 7 des consignes sont bien présents. Voici
seulement de quoi vérifier que tu les as trouvés :

| Piège | Volume concerné |
|---|---|
| Marché ayant changé d'unité de vente en cours de période | 1 marché, 18 premiers mois |
| Produit sous deux codes | 1 produit, 6 mois en 2023 |
| Fermeture dominicale systématique | 3 marchés, toute la période |
| Enquêteurs relevant le prix avant négociation | 2 enquêteurs sur 14, surcote ~9 % |

Et deux éléments de structure à repérer dans la partie C :

| Élément | Indice |
|---|---|
| Un trou de collecte complet | 1 marché, 5 mois en 2022 |
| Un choc de prix daté | 1 produit, environ 8 mois en 2023, amplitude ~+38 % |

---

## Ordres de grandeur attendus après nettoyage

| Contrôle | Valeur attendue |
|---|---|
| Lignes restantes après dédoublonnage | ~32 800 |
| Prix au kg, toutes lignes propres | 150 à 2 400 FCFA/kg |
| Corrélation globale volume/prix par produit | **+0,17 à +0,34** |
| Corrélation par marché | **négative sur 11 ou 12 marchés** |
| Tendance niébé 2024, moyenne simple | **positive** |
| Tendance niébé 2024, moyenne pondérée | **négative** |

Si tes chiffres s'écartent nettement de ces ordres de grandeur, c'est que le nettoyage ou
la conversion d'unités comporte une erreur. Reprends avant de modéliser.
