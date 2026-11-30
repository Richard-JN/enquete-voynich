# Enquête Voynich

Page interactive qui présente les résultats à date de l'enquête sur la structure du texte du manuscrit de Voynich (Beinecke MS 408). Le projet ne déchiffre rien : il mesure, compare à des modèles nuls et à des langues de contrôle, et trie les hypothèses.

**Conclusion à date.** Le texte ressemble à un procédé à règles appliqué à la main, pas à une langue écrite mot pour mot. **Question ouverte :** chiffre qui cache un texte, ou charabia produit avec soin selon des règles ?

## Contenu

| Fichier | Rôle |
|---|---|
| `index.html` | La page (HTML, CSS et JS sans dépendance ni étape de compilation) |
| `data/resultats.json` | Tous les chiffres affichés par la page |

## Mettre à jour les chiffres

La page lit `data/resultats.json` au chargement. Pour publier de nouveaux résultats, il suffit de remplacer les valeurs de ce fichier en gardant les mêmes clés ; aucune modification du HTML n'est nécessaire. Les clés principales : `signature`, `langues`, `ordre_glyphes`, `regimes`, `bifolio`, `blocs`, `pistes`, `correction`, `limites`, `meta`.

## Voir la page en local

```
python3 -m http.server
```

puis ouvrir http://localhost:8000 (l'ouverture directe du fichier ne permet pas de charger le JSON).

## Publication

GitHub Pages, branche `main`, dossier racine.
