# Pipeline de reproduction — Enquête Voynich

Ce pipeline reproduit, de bout en bout, les mesures du dossier de projet qui reposent sur des travaux déjà publiés. Cette première version couvre la mesure 1 : l'ordre quasi fixe des glyphes (alphabet à 12 cases de Zattera). Il ne déchiffre rien et ne traduit rien : il caractérise la structure du texte et dit ce que chaque test exclut ou laisse ouvert.

```bash
cd pipeline
pip install -r requirements.txt      # numpy, pyphen
python run_all.py                    # quelques secondes ; écrit ../data/results/
python -m pytest -q tests            # tests de non-régression
python run_all.py m1_slots           # une seule mesure
```

Les données brutes sont téléchargées depuis les adresses GitHub brutes listées dans `data_manifest.tsv`, puis vérifiées par empreinte SHA-256. Une empreinte différente signale que la source amont a changé. Tous les tirages aléatoires partent de la graine `20261130` : deux exécutions donnent des CSV identiques à l'octet près (vérifié).

## Règles communes

* **Transcription** : EVA Landini-Stolfi, transcripteur Takahashi (`;H`). Contrôles avec Currier (`;C`) et Friedman (`;F`) du même fichier.
* **Nettoyage** (`voynich/ivtff.py`) : commentaires `<!…>` retirés ; `<->` et `<$>` séparent les mots ; `!` (remplissage) retiré ; `.` et `,` séparent les mots. Un mot qui contient `?`, `*`, `%` ou un caractère hors de a-z est écarté.
* **Glyphes** : `ch`, `sh`, `cth`, `ckh`, `cph`, `cfh` comptent pour un seul glyphe.
* **Texte** : « paragraphe » = lignes dont le type commence par P (34 410 mots). « Texte courant » = P + C + R, c'est-à-dire avec les cercles et les rayons (36 735 mots, proche des 36 829 du dossier). Les étiquettes (L) sont exclues.
* **Méthode du dossier** : chaque détecteur est d'abord validé sur un témoin dont on connaît la réponse. Chaque résultat est comparé à un modèle nul et à des langues de contrôle (latin de César ; italien, allemand et tchèque tirés de listes de fréquence), à taille d'échantillon égale.

## Résultats et écarts avec le dossier

Les écarts sont donnés tels quels. Aucun chiffre du dossier n'a été ajusté pour coller.

### Mesure 1 — ordre quasi fixe des glyphes (`m1_*`)

**Nouveauté : la table exacte de Zattera.** Elle se trouve dans son code (`SlotAlphabet.java`, dépôt v4j). Elle est traduite telle quelle, avec les « poussées à droite » et la règle des mots coupés en deux. Le dossier utilisait une table reconstituée à la main.

| Quantité | Dossier | Pipeline |
|---|---|---|
| Mots conformes (réguliers + coupés en deux) | 94 % (79,3 + 14,7) | **96,1 %** (83,1 + 13,0), IC 95 % par pages [95,8 ; 96,5] |
| Référence Zattera | 97 % | 96,1 % (texte courant : 95,7 %) |
| Langue A / B | 91,5 / 95,4 | 94,9 / 96,9 |
| Scribe 1 / 2 | 89,9 / 96,1 | 95,4 / 97,3 |
| Herbier / biologique | 90,5 / 97,7 | 95,0 / 98,3 |
| Transcriptions Currier / Friedman | — | 96,0 / 96,1 |

* **Témoins** : des mots générés case par case sont conformes à 100 %. Les mêmes mots mélangés ne le sont plus qu'à 47 %. Le détecteur fonctionne.
* **Modèles nuls** : glyphes mélangés dans chaque mot, 45 % ; glyphes tirés au hasard, 39 %.
* **Langues de contrôle** : la table est propre au Voynich, donc on ne peut pas l'appliquer telle quelle aux langues. On compare plutôt un indice de préséance : la part des paires de glyphes d'un même mot qui suivent leur ordre dominant. Voynich 0,88 ; latin 0,66 ; italien 0,67 ; tchèque 0,69 ; allemand 0,70 ; ordre mélangé, environ 0,51 pour tous.
* **Ce que ça exclut et ce que ça laisse ouvert** : l'ordre interne des mots est bien plus contraint que dans les langues testées. Mais le chiffre Naibbe (réimplémenté) atteint 97,9 % de conformité et un indice de 0,89. Un procédé manuel suffit donc à produire cet ordre.
* **Écart** : avec la table exacte, la conformité monte de 2 points et les écarts entre groupes se resserrent (A/B : 2 points au lieu de 4 ; scribes 1/2 : 2 points au lieu de 6). Le classement des groupes reste le même. La limite « table reconstituée, 94 % au lieu de 97 % » du dossier est donc levée en grande partie. Les 0,9 point restants viennent probablement du corpus ou du nettoyage, sans vérification à ce stade.

## Fichiers de sortie (`data/results/`)

Tous les JSON contiennent un bloc `meta` (mesure, date UTC, graine, révision git, paramètres) et une liste `dossier_comparison` (`quantity`, `dossier`, `pipeline`). Les pourcentages sont en %, les distances entre 0 et 1.

| Fichier | Contenu | Colonnes principales |
|---|---|---|
| `index.json` | Liste des mesures, fichiers, contrôle des empreintes, comparaisons au dossier | — |
| `m1_slots.json` | Synthèse, nuls, témoins, Naibbe, autres transcripteurs | `voynich.conform_pct`, `nulls.*`, `witnesses.*` |
| `m1_slots_groups.csv` | Conformité par langue, scribe et section | `group_type, group, label, n_pages, n_tokens, regular_pct, separable_pct, unstructured_pct, conform_pct, ci95_low, ci95_high, dossier_conform_pct` |
| `m1_precedence.csv` | Indice de préséance par corpus | `corpus, n_tokens, precedence_index, shuffled_null, excess_over_null` |

## Limites connues

* Notre Naibbe est une réimplémentation : les probabilités des tables et le découpage en 1 ou 2 lettres sont des hypothèses documentées dans `corpora.py`. Il n'a pas le contrôle d'ambiguïté de l'original.
* Les langues de contrôle sont modernes (listes de fréquence), sauf le latin. Leurs mots sont tirés au hasard selon leur fréquence, donc sans texte suivi.
* Les sources amont sont lues sur des branches qui peuvent bouger. Le manifeste d'empreintes signale tout changement.

## Licences et sources

`voynich/glyphs.py` traduit en Python la logique de `SlotAlphabet.java` (M. Zattera, dépôt v4j, licence Apache 2.0). Les données appartiennent à leurs auteurs : Landini, Stolfi, Takahashi et al. pour la transcription ; Greshko pour les tables Naibbe ; CLTK/Tesserae pour César ; H. Dave pour FrequencyWords.
