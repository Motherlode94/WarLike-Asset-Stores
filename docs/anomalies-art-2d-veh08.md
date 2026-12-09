# Notes — lot art-2d-veh08 (VEH.08, civil aircraft)

- **Échelles des masters.** L'assemblage des atlas d'un grand modèle à 64 px/m dépasse la mémoire de la machine de production (processus tué par le noyau). Les masters de plusieurs modèles sont donc à 32 px/m, et ceux des avions de ligne à 16 px/m.
  - 32 px/m (un seul jeu, pages Engine identiques) : planeur, jet d'affaires, cargo, avion régional à réaction, turbopropulseur régional, hélicoptère utilitaire.
  - 16 px/m : avion de ligne et gros-porteur.
  - Engine affiche chaque modèle à sa taille physique grâce à pixelsPerMeter (#665). `sceneScale` reste une simple métadonnée.
- **Business jet : hauteur.** Le rendu de profil mesure 5,97 m, alors que le `metadata.json` déclare 6,252 m (écart de 4,5 %). La longueur concorde (18,72 m pour 18,716 m). Les sprites suivent la géométrie réelle du GLB ; les bornes déclarées sont à vérifier par Claude 3D.
