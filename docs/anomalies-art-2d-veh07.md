# Notes — lot art-2d-veh07 (VEH.07, emergency vehicles)

- **Mât du camion de secours (MastRaise) en vue de dessus.** Le Sprite Baker d'Engine place sa caméra du dessus à une distance fixe au-dessus du pivot. Le mât déployé (6,2 m) la dépassait, ce qui donnait l'erreur « Model pose exceeds fixed capture frame ». Correction côté 2D, dans `bake_masters.py` : pour les vues de dessus, le pivot est relevé au point le plus haut atteint par le modèle. Vu d'en haut, ni l'image, ni l'ancrage, ni les sockets ne changent. Toutes les images sont maintenant rendues.
- **Grande échelle (ladder-truck).** À 64 px/m, l'assemblage des atlas dépassait la mémoire de la machine. Le master et les pages Engine sont donc à 32 px/m, en un seul jeu, et Engine affiche l'engin à sa taille physique (#665).
