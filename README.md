# Suivi des prix POE2 (G2G)

Relève toutes les 5 minutes le prix de la Divine Orb, de l'Exalted Orb et de la Chaos Orb
(serveur Conquerors of Wraeclast Standard) sur G2G, et affiche leur évolution.

- `collect.py` : le relevé (lancé par `.github/workflows/releve.yml`).
- `dashboard.html` : le tableau de bord, publié sur GitHub Pages.
- Branche `donnees` : l'historique (`data/prix.csv`, `data/data.json`).
