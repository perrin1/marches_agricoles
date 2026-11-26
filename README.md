# Prix et flux sur les marchés agricoles

Analyse exploratoire de 33 090 relevés de prix, collectés manuellement sur
douze marchés et cinq produits vivriers, du 1ᵉʳ janvier 2021 au 31 décembre
2025.

La question centrale du travail n'est pas « comment les prix évoluent-ils »
mais **« à quelles conditions un chiffre tiré de ces relevés veut-il dire
quelque chose »**. Les données sont issues d'une collecte de terrain : trois
formats de date, cinq unités de vente dont une qui change de masse selon le
produit, des valeurs absentes encodées en numérique, et un marché dont l'unité
réelle a changé sans que personne ne l'écrive.

> Données **synthétiques**. Les relations sont réalistes, aucune conclusion
> réelle ne doit en être tirée.

## Prérequis

Python **3.12 ou plus**.

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # Linux/macOS : source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Générer les données

À faire avant la première exécution : les fichiers sources pèsent 2,2 Mo et ne
sont pas versionnés.

```powershell
python generer_donnees.py
```

## Exécuter l'analyse

Les notebooks se lisent dans l'ordre. Chacun reprend le fichier produit par le
précédent, dans `data/intermediaire/`.

```powershell
jupyter notebook notebooks/
```

| Notebook | Produit | Consomme |
|---|---|---|
| `01_audit.ipynb` | `releves_propres.parquet` | `data/brut/releves_marches.csv` |
| `02_unites.ipynb` | `releves_prix_kg.parquet` | le précédent |
| `03_temporel.ipynb` | `serie_mensuelle_produit.parquet` | `releves_prix_kg` |
| `04_simpson.ipynb` | les tableaux de `data/final/` | `releves_prix_kg` |
| `05_variables.ipynb` | `releves_enrichis.parquet` | `releves_prix_kg` |
| `06_synthese.ipynb` | les tableaux de `data/final/` et 8 figures | `releves_enrichis` |

## Où se trouve chaque partie du barème

Le code d'analyse vit dans `src/marches/`, les notebooks l'appellent et
commentent les résultats. Cette séparation permet de réutiliser le nettoyage
dans les cinq notebooks sans le recopier, et de le tester.

| Partie | Fonctions | Notebook |
|---|---|---|
| **A1** taux de manquants | `nettoyage.auditer_manquants`, `taux_manquants_par_marche_mois` | 01, cellules 5-7 |
| **A2** doublons | `nettoyage.detecter_doublons`, `resoudre_doublons` | 01, cellule 10 |
| **A3** trois formats de date | `nettoyage.convention_des_dates`, `parser_dates` | 01, cellule 3 |
| **A4** libellés de produits | `nettoyage.canoniser`, `harmoniser_produits` | 01, cellule 9 |
| **A5** valeurs sentinelles | `nettoyage.neutraliser_sentinelles` | 01, cellule 11 |
| **A6** saisies en FCFA/tonne | `unites.detecter_saisies_en_tonne` | 02, cellule 5 |
| **B1-B2** conversion, tine variable | `unites.masses`, `unites.convertir` | 02, cellules 3 et 8 |
| **B3** contrôle de cohérence | `unites.convertir` (journal) | 02, cellule 9 |
| **C1** séries mensuelles | `analyse.serie_mensuelle` | 03, cellule 2 |
| **C2** saisonnalité | `analyse.indice_saisonnier`, `mois_de_soudure_observes` | 03, cellules 3-4 |
| **C3** moyennes glissantes | `analyse.moyennes_glissantes` | 03, cellule 5 |
| **C4** périodes manquantes | `analyse.comparer_traitements_des_trous` | 03, cellules 8-9 |
| **C5** choc de prix | `analyse.detecter_chocs` | 03, cellules 6-7 |
| **D1-D2** corrélations | `simpson.correlations_globales`, `correlations_par_marche` | 04, cellules 3-7 |
| **D3** graphique de l'inversion | `graphiques.nuage_simpson` | 04, cellule 10 |
| **D5** moyenne simple/pondérée | `simpson.prix_national`, `poids_des_marches` | 04, cellules 15-18 |
| **D6** tendances opposées | `simpson.tendances_par_methode` | 04, cellule 20 |
| **E** cinq variables + une inventée | `variables.enrichir`, `ajouter_tension_offre` | 05 |
| **E** piège enquêteur | `variables.estimer_biais_enqueteur` | 05, cellule 25 |
| **F1** huit graphiques commentés | `graphiques` | 06, cellules 3 à 18 |
| **F2** classement des marchés | `synthese.classement_expose`, `comparer_deux_marches` | 06, cellules 21 à 32 |
| **F3-F4** rapport de deux pages | — | `rapports/synthese.md` |

## Vérifications

```powershell
python -m ruff check src
python -m pytest
```

## Organisation

```
marches_agricoles/
├── data/
│   ├── brut/              relevés d'origine — lecture seule, jamais modifiés
│   ├── intermediaire/     sorties de nettoyage (.parquet)
│   └── final/             tableaux prêts à publier
├── src/marches/
│   ├── config.py          chemins, unités, règles métier
│   ├── chargement.py      lecture du brut
│   ├── nettoyage.py       partie A
│   ├── unites.py          partie B et A6
│   ├── analyse.py         partie C
│   ├── simpson.py         partie D
│   ├── variables.py       partie E
│   └── graphiques.py      figures
├── notebooks/             l'analyse et son interprétation
├── rapports/figures/      figures exportées
└── tests/
```

**Règle tenue dans tout le projet :** `data/brut/` n'est jamais modifié. Une
correction produit un nouveau fichier dans `intermediaire/`. Le jour où une
règle de nettoyage doit changer, l'original est intact.

## Résultats principaux

### Le nettoyage n'est pas une formalité

| Anomalie | Volume | Effet si ignorée |
|---|---|---|
| Sentinelles `-999` sur la température | 409 lignes | moyenne annoncée à **18,7 °C** au lieu de 31,6 |
| Unité de vente non mise à jour (Save) | 847 lignes | prix affiché à **5 276** FCFA/kg au lieu de 639 |
| Saisies en FCFA par tonne | 62 lignes | corrélations d'ensemble réduites à 0,02 |
| Second code produit (`gari_blanc`) | 658 lignes | un sixième produit fantôme sur six mois |
| Doublons et quasi-doublons | 275 lignes | 0,8 % de relevés comptés deux fois |

### Le paradoxe de Simpson

| Produit | Corrélation volume/prix, ensemble | À l'intérieur des marchés | Marchés négatifs |
|---|---|---|---|
| gari | **+0,86** | −0,49 | 12 / 12 |
| igname | **+0,67** | −0,60 | 12 / 12 |
| mais | **+0,65** | −0,75 | 12 / 12 |
| niebe | **+0,81** | −0,52 | 12 / 12 |
| riz_local | **+0,88** | −0,41 | 12 / 12 |

La variable de confusion est le caractère urbain du marché : Dantokpa traite
seize fois le volume de Materi parce qu'il dessert une agglomération, et ses
prix y sont plus élevés parce que le coût de la vie l'est aussi.

### La moyenne nationale publiée est fausse

Dantokpa pèse **25,4 %** du volume échangé et compte pour **8,3 %** dans la
moyenne simple. Materi pèse 1,6 % et compte pour 8,3 % également.

Conséquence mesurée sur le niébé en 2024 : **+14 FCFA/kg/an en moyenne simple,
−146 en moyenne pondérée par les volumes.** Les deux chiffres sont exacts et
répondent à deux questions différentes.

### Les pièges secondaires

| Piège | Trouvé |
|---|---|
| Marché ayant changé d'unité | **Save**, janvier 2021 → juin 2022, bascule au 1ᵉʳ juillet 2022 |
| Produit sous deux codes | **gari_blanc**, 3 janvier → 29 juin 2023 |
| Fermeture dominicale | **Banikoara, Materi, Nikki** — 0 % de relevés le dimanche |
| Trou de collecte | **Kandi**, mai à septembre 2022 |
| Choc de prix | **Igname**, avril à novembre 2023, **+37,6 %** corrigé de la tendance |
