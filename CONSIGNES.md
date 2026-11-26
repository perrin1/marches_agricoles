# TP 2 — Prix et flux sur les marchés agricoles

**Phase :** 2 — Données & analyse · **Tâche :** analyse exploratoire, aucun modèle
**Outil :** Jupyter · **Durée estimée :** 8 à 12 h
**Livrable :** notebook d'analyse + rapport de synthèse de 2 pages

---

## 1. Contexte

Un observatoire des marchés suit les prix de cinq produits vivriers sur douze marchés,
du 1ᵉʳ janvier 2021 au 31 décembre 2025. Les relevés proviennent d'enquêteurs de terrain :
la collecte est manuelle, les conventions varient d'un marché à l'autre, et certaines
périodes sont manquantes.

On te demande une analyse exploratoire qui réponde à trois questions :

1. Comment les prix ont-ils évolué sur cinq ans, par produit et par marché ?
2. Quels facteurs sont associés aux variations de prix ?
3. Quelles zones sont les plus exposées aux hausses ?

> Aucun modèle prédictif dans ce TP. On évalue la rigueur de l'analyse, la qualité des
> graphiques et la justesse des conclusions.

---

## 2. Objectifs pédagogiques

1. nettoyer un jeu de données issu d'une collecte manuelle ;
2. harmoniser des unités de mesure traditionnelles non standardisées ;
3. manipuler des séries temporelles : `resample`, moyennes glissantes, saisonnalité ;
4. distinguer une tendance réelle d'un artefact de composition ;
5. **reconnaître et démontrer un paradoxe de Simpson** ;
6. comprendre pourquoi une moyenne non pondérée peut être trompeuse ;
7. produire des graphiques qui portent une conclusion, pas seulement des données.

---

## 3. Le défi central : le paradoxe de Simpson

Le jeu contient une relation entre le **volume échangé** et le **prix au kilogramme**.

Si tu calcules la corrélation sur l'ensemble des données, **produit par produit**, tu
obtiens une relation **positive** — entre +0,17 et +0,34 selon le produit. Conclusion
apparente : « les gros marchés tirent les prix vers le haut ».

Si tu calcules la même corrélation **à l'intérieur de chaque marché**, elle est
**négative** dans onze ou douze marchés sur douze selon le produit : quand l'offre
augmente, le prix baisse. C'est la loi de l'offre et de la demande, et c'est le
comportement réel.

> Calcule toujours **par produit**. Mélanger cinq produits dont les prix de référence vont
> de 210 à 560 FCFA/kg ajoute une seconde variable de confusion et brouille tout.

L'inversion vient d'une variable de confusion : les marchés à fort volume sont les marchés
urbains, où le coût de la vie et les marges sont plus élevés. La comparaison entre marchés
mélange deux effets distincts.

**Ce que tu dois produire :**

- **D1.** La corrélation globale volume / prix, avec son nuage de points.
- **D2.** La corrélation par marché, les douze coefficients dans un tableau.
- **D3.** Un graphique unique qui montre l'inversion : nuage coloré par marché, avec la
  droite de régression globale et les douze droites par marché.
- **D4.** Une explication écrite de la variable de confusion, en cinq lignes maximum.

### Le corollaire : la moyenne nationale est fausse

Le « prix national » publié par l'observatoire est la **moyenne simple** des douze prix de
marché. Or les marchés ne pèsent pas le même volume : le plus gros traite environ quarante
fois le volume du plus petit.

- **D5.** Calcule la série du prix national en moyenne simple, puis en **moyenne pondérée
  par les volumes**. Superpose les deux courbes.
- **D6.** Sur l'année 2024, les deux méthodes donnent des **tendances de signe opposé**
  pour au moins un produit. Trouve lequel, et explique.

> ⚠️ Un rendu qui conclut sur la relation volume / prix sans avoir vu l'inversion est
> plafonné à 13 sur 20. C'est l'erreur que ce TP existe pour t'apprendre à éviter.

---

## 4. Les données

```bash
python generer_donnees.py
```

Produit `data/releves_marches.csv` — environ 29 000 lignes.

Voir `DICTIONNAIRE.md` pour le détail des colonnes et des unités traditionnelles.

---

## 5. Consignes

### Partie A — Audit et nettoyage (4 points)

- **A1.** Taux de valeurs manquantes par colonne. Les manquants sont-ils aléatoires, ou
  concentrés sur certains marchés et certaines périodes ? Produis une carte de chaleur
  marché × mois des données manquantes.
- **A2.** Doublons exacts et quasi-doublons (même marché, même produit, même jour, prix
  différent). Décide d'une règle de résolution et justifie-la.
- **A3.** La colonne `date_releve` mélange **trois formats**. Parse-la correctement.
  Attention : `03/04/2023` est ambigu — déduis la convention de l'ensemble de la colonne.
- **A4.** Harmonise `nom_produit` : casse, accents, espaces, synonymes
  (`mais` / `maïs` / `MAIS`, `nieb` / `niébé`…).
- **A5.** Valeurs sentinelles encodées en numérique : `prix_unitaire = -1`,
  `volume_kg = 0` quand la donnée est absente, `temperature_moy = -999`.
- **A6.** Erreurs d'unité sur `prix_unitaire` : une soixantaine de lignes sont saisies en
  **francs CFA par tonne** au lieu du franc par unité de vente. Repère-les et corrige.

### Partie B — Harmonisation des unités (3 points)

Les prix ne sont pas exprimés dans la même unité de vente selon le marché.

- **B1.** Convertis tout en **FCFA par kilogramme**, à l'aide de la table de conversion du
  dictionnaire (sac, tine, bassine, botte, kilogramme).
- **B2.** La masse d'une `tine` **varie selon le produit** — c'est un volume, pas une masse.
  Gère ce cas correctement.
- **B3.** Après conversion, vérifie la cohérence : les prix au kilogramme doivent se situer
  dans des plages comparables entre marchés. Si un marché reste aberrant, cherche pourquoi.

### Partie C — Analyse temporelle (3 points)

- **C1.** Série mensuelle du prix moyen par produit, sur cinq ans.
- **C2.** Décompose la saisonnalité : le prix du maïs suit-il le calendrier agricole ?
  Identifie les mois de soudure.
- **C3.** Moyennes glissantes 3 et 12 mois. Que révèle l'écart entre les deux ?
- **C4.** Les périodes manquantes : comment les traites-tu dans une série temporelle, et
  quel effet a ton choix sur la tendance affichée ?
- **C5.** Y a-t-il un choc identifiable sur l'un des produits ? Date-le et décris-le.

### Partie D — Le défi central (3 points)

Voir la section 3. Les six livrables **D1 à D6**.

### Partie E — Ingénierie de variables (3 points)

Crée au moins **cinq** variables dérivées, dont obligatoirement :

- `prix_kg` — le prix normalisé ;
- `ecart_prix_national` — écart du marché à la moyenne pondérée nationale ;
- `volatilite_30j` — écart-type glissant du prix ;
- `indice_saison` — position dans le calendrier agricole ;
- `prix_relatif_produit` — prix du marché rapporté à la médiane du produit.

Ajoute **une variable de ton invention** et démontre qu'elle apporte de l'information.

### Partie F — Synthèse et restitution (4 points)

- **F1.** Six graphiques minimum, chacun avec une phrase d'interprétation. Un graphique
  sans conclusion écrite ne compte pas.
- **F2.** Classement des marchés par exposition aux hausses de prix, avec ta méthode.
- **F3.** Rapport de synthèse de **deux pages maximum**, destiné à un décideur non
  technique : trois constats, leurs chiffres, leurs limites.
- **F4.** Une section « ce que ces données ne permettent pas de conclure ». Elle est notée.

---

## 6. Barème

| Partie | Points |
|---|---|
| A — Audit et nettoyage | 4 |
| B — Harmonisation des unités | 3 |
| C — Analyse temporelle | 3 |
| **D — Défi central (Simpson)** | **3** |
| E — Ingénierie de variables | 3 |
| F — Synthèse et restitution | 4 |
| **Total** | **20** |

---

## 7. Pièges secondaires

Non annoncés dans les parties. À toi de les trouver.

1. Un marché a changé d'unité de vente de référence **en cours de période**, sans que la
   colonne `unite_vente` soit mise à jour sur les premiers mois.
2. Un produit apparaît sous deux codes différents pendant six mois.
3. Les relevés du dimanche sont systématiquement absents sur trois marchés — ce n'est pas
   une donnée manquante au sens habituel, c'est une fermeture. Le traitement n'est pas le
   même.
4. Deux enquêteurs saisissent les prix avant négociation, les autres après. La colonne
   `enqueteur_id` permet de le détecter.

---

## 8. Pour aller plus loin

- Construis un indice de prix à la consommation local, pondéré par un panier type.
- Teste si les chocs de prix se propagent entre marchés voisins, et avec quel décalage.
- Cartographie les marchés avec `folium` et colore-les par volatilité.
