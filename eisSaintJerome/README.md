# EIS Saint-Jérôme — Portrait du secteur Ouest

Appli Leaflet autonome (un seul fichier HTML) qui présente les caractéristiques actuelles du
secteur Ouest de Saint-Jérôme, en appui à la phase de prospection d'une évaluation d'impact
sur la santé (EIS).

**Voir l'appli :** https://eranlorob-dotcom.github.io/CISSSLAURENTIDES/eisSaintJerome/

![Aperçu](apercu.png)

## Contenu

| Fichier | Rôle |
|---|---|
| `index.html` | L'appli (données intégrées, Leaflet 1.9.4 par CDN) |
| `secteur_ouest.geojson` | Périmètre du secteur Ouest (≈ 5,45 km²) |
| `indicateurs_AD_secteur_ouest.csv` | Indicateurs par aire de diffusion (AD) touchant le secteur |

## Ce que montre l'appli

- Le périmètre du secteur et les 5 aires de diffusion dont au moins 5 % de la superficie est dans le secteur, colorées selon 13 indicateurs (tenure, âge, revenu, défavorisation, température de surface, canopée, accès aux parcs, etc.).
- Les moyennes du secteur, **pondérées** : par la population pour les indicateurs démographiques, socio-économiques et d'accès ; par la superficie pour la température de surface et la canopée. Les quintiles de défavorisation sont présentés en répartition de la population, pas en moyenne.
- Les arrêts exo (départs par jour, circuit 312 sur demande), les lieux sensibles (écoles, CPE, organismes) et les commerces alimentaires (OpenStreetMap, juillet 2026).
- Fond de carte : carte gouvernementale du Québec par défaut, orthophotos du Québec en option.

## Limites

- Le périmètre a été numérisé à partir de la carte « Limite du secteur d'intervention » du *Concept d'aménagement du secteur Ouest* (Ville de Saint-Jérôme et Atelier Urbain, juin 2025, p. 8). Précision estimée : 50 à 70 m. À remplacer par le fichier officiel de la Ville.
- La population du secteur est estimée au prorata de la superficie des AD ; une bonne partie du secteur est industrielle ou boisée.
- Les valeurs d'une AD couvrent toute l'AD, y compris la partie hors du secteur.
- L'école primaire L'Étincelle ne figure pas encore dans la couche des lieux sensibles.

## Sources

Applis de la DSP dans ce dépôt (`logements/`, `vulnerabilitecc/`, `330300/`, `pleinair/`, `PMD/`, `alimentation/`) ·
Statistique Canada, recensement 2021 · ISQ, projections de ménages · exo · OpenStreetMap · Gouvernement du Québec ·
Santé Québec Laurentides — Direction de santé publique · Mise à jour 2026-12-05
