# Anomalies — lot art-2d-veh05 (VEH.05, construction)

## warlike-construction-cement-mixer: rendered height ≠ metadata height

- **Mesure.** Le rendu du GLB maître (pose Idle, identique à la pose de repos) mesure 4,28 m de haut en vue de profil, à 64 comme à 32 px/m. `metadata.json` indique 4,102 m (bornes `max.y`). La longueur concorde : 10,08 m mesurés pour 10,075 m déclarés.
- **Côté sprites.** Rien n'est faussé : les images suivent la géométrie réelle du GLB. `verify_masters.py` signale cet écart de 4 %.
- **Hypothèse.** Une pièce haute, probablement la goulotte ou la trémie, n'est pas incluse dans les bornes du master.
- **À vérifier par Claude 3D :** les bornes et la taille du `metadata.json` de ce modèle.

## warlike-construction-mobile-crane : master à 32 px/m

À 64 px/m, la flèche est si longue que l'assemblage des atlas (Python, 4 Go) dépasse la mémoire de la machine de production. Le master et les pages Engine sont donc à 32 px/m, en un seul jeu. Engine affiche la grue à sa taille physique (#665).
