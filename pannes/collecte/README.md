# Collecte continue des pannes d'électricité (Laurentides)

Santé Québec Laurentides, Direction de santé publique.

Ce dossier contient le programme qui va chercher en continu les pannes d'Hydro-Québec et met à jour la carte
[pannes_historique_laurentides.html](../pannes_historique_laurentides.html).

## Fonctionnement

| Étape | Fréquence | Workflow | Ce qu'il fait |
|---|---|---|---|
| Collecte | aux 10 min | `.github/workflows/pannes-collecte.yml` | Lit les pannes en cours (données ouvertes d'Hydro-Québec), garde celles de la zone des Laurentides et les ajoute à la branche `donnees-pannes`. |
| Reconstruction | 1 fois par jour (vers 4 h 37) | `.github/workflows/pannes-reconstruction.yml` | Regroupe les instantanés en pannes, estime leur durée, les rattache aux municipalités et réécrit `pannes/donnees/pannes_data.js`, lu par la carte. |

Les deux workflows se lancent aussi à la main : onglet **Actions** du dépôt, choisir le workflow, puis **Run workflow**.

## Où sont les données

- **Branche `donnees-pannes`** (séparée de `main` pour ne pas déclencher GitHub Pages aux 10 minutes) :
  - `instantanes/AAAA-MM-JJ.csv` : une ligne par panne de la zone et par instantané;
  - `journal/AAAA-MM.csv` : une ligne par exécution (version lue, nombre de pannes, erreurs). Les instantanés sans panne y sont aussi notés, ce qui sert à estimer la fin des pannes et la couverture.
- **`pannes/donnees/` sur `main`** :
  - `evenements_amorce_hydro_qc.csv` et `couverture_amorce_hydro_qc.json` : l'historique du 7 mai au 3 décembre 2026, reconstitué à partir de l'archive publique [hydro_qc](https://github.com/hdoyle21/hydro_qc) (instantanés aux 90 min environ). Fichiers figés;
  - `municipalites_rss15.geojson` : limites des 93 municipalités de la RSS 15;
  - `pannes_data.js` : fichier généré, ne pas modifier à la main.

## Scripts

- `collecte.py` : bibliothèque standard Python seulement. `python collecte.py --dossier <données>`.
- `reconstruire.py` : bibliothèque standard Python seulement. Voir `--help`.

Source : [Hydro-Québec, Pannes et interruptions (données ouvertes)](https://donnees.hydroquebec.com/explore/dataset/pannes-interruptions/), licence CC BY-NC 4.0.

## À surveiller

- **GitHub peut retarder ou sauter des exécutions planifiées** aux heures de pointe. Le journal permet de le voir, et la carte marque les jours peu couverts.
- **GitHub désactive les workflows planifiés d'un dépôt public après 60 jours sans activité.** La mise à jour quotidienne de `main` devrait suffire à l'éviter. Si la collecte s'arrête, réactiver le workflow dans l'onglet Actions.
- **Changement de format de l'API d'Hydro-Québec** (actuellement `v3_0`) : le journal affichera alors des lignes « erreur ». Il faudra ajuster l'adresse `BASE` dans `collecte.py`.
- La zone de collecte est un rectangle englobant la RSS 15, avec une marge (variable `BBOX` dans `collecte.py`). L'attribution précise aux municipalités se fait à la reconstruction.
