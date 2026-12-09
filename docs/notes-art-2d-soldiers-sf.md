# Notes — lot art-2d-soldiers-sf (42 soldats des forces spéciales)

- **Source.** Branche Engine `art-3d-soldier-weapons` @ `b93dede2`, avec les soldats armés WPN.01 et le `metadata.json` (warlike.master-models.v1). Les GLB des soldats armés de `main` et de `special-units` ne sont pas utilisés.
- **Périmètre.** Commando, sniper, recon, breacher, freefall et jtac, pour chacune des 7 factions, soit 42 soldats sur les 231 du fichier.
- **Pose statique.** Vues profil, dessus et ISO en pose Idle à 0 s, et non dans la T-pose du rig. Les sockets (mains, tête, dos, hanches, arme, sangle) suivent les vraies poses de chaque clip.
- **Clips.** Les 15 clips du corps sont rendus : Idle, Walk, Run, Sprint, Jump, Crouch, Sit, Attack, Aim, Carry, Interact, Death, Climb, Sling, Unsling. Les 10 clips `Face_*` sont exclus : le visage ne fait que quelques pixels à 64 px/m.
- **Masques.** R, G et B correspondent à Camo1, Camo2 et Camo3 ; le blanc correspond à Camo4 (champ `recolourable` du metadata). Le Store propose les trois premiers comme emplacements de recoloration.
- **Un seul état.** Les soldats n'ont ni version endommagée ni épave.
- **Dimensions.** Les tailles du metadata sont celles de la T-pose. `verify_masters.py` ne compare donc que la hauteur en vue de profil, à 6 % près ; antennes et sacs sont compris.
- **Volume.** 537 Mo pour 42 soldats : 18 vues, 15 clips, masters 64 px/m et pages Engine 32 px/m.
