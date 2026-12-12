# WAR Sprite Baker (Store side) — pipeline générique 2D / 2.5D depuis les modèles maîtres GLB

Un seul pipeline, pour toutes les familles de maîtres d'Engine (militaire, civil, agricole, ferroviaire, naval, aérien, science-fiction, structures) : tout dossier `assets/free/warlike/<collection>/metadata.json` de schéma `warlike.master-models.v1` est pris en charge, sans code par famille.

| Étape | Script | Rôle |
|---|---|---|
| Planification (sans navigateur) | `plan_all.py` | Planifie tous les maîtres : couches, clips, nombre de captures, échelles atteignables ; liste ceux qui ne tiennent pas à 64 px/m |
| Cuisson | `bake_masters.py <id>…` | Plan de captures, appel de `bake-frames.mjs` (Sprite Baker d'Engine, #661), masques R/G/B/blanc, atlas, pivots, sockets, `<id>.sprites2d.json` |
| Capture | `bake-frames.mjs` | Chromium + Sprite Baker d'Engine : une image RGBA par vue, direction, clip, instant, plus la passe de masque |
| Contrôle interne | `verify_masters.py <collection>` | SHA, fichiers, clips, limites Engine, tailles affichées |
| **Certification indépendante** | `verify_bake.py` | Compare les images au GLB avec un second moteur (voir ci-dessous) |
| Reproductibilité | `verify_bake.py --determinism A B` | SHA-256 de chaque fichier de deux cuissons |

## Ce que le pipeline couvre
Profil droit et gauche, vue de dessus et isométrique 2:1 en 8 directions ; échelle maître 64 px/m et pages Engine 32 px/m (mêmes pixels) ; états intact, `damaged-light` et détruit ; un calque par pièce montée qui tourne ou se lève seule (tourelle, rotor, radar, mât, grue…), 16 caps pour les rotations autour de la verticale ; tous les clips de `metadata.json` (écoutilles, rampes, portes, hélices, roues, bras…) sans liste par famille ; cellule commune par calque et par vue, marge de 2 px, cadre calculé sur la portée maximale de tous les clips ; image identique stockée une fois ; masque `R,G,B = Paint1,Paint2,Paint3`, blanc = Insignia ; pivot au sol, sockets recalculés depuis les nœuds du GLB ; identifiants et SHA-256 du GLB dans le manifeste.

## Palettes (WAR.RECOVERY.02)
`<id>.sprites2d.json` → `palettes.colours` reprend, nom pour nom, les palettes de `metadata.json` (factions, terrains, usure, teintes) et `palettes.defaults` les couleurs de base des matériaux du GLB : la feuille est autodescriptive dans la boutique, sans lire Engine. Aucune image par palette.

## Certification indépendante (`verify_bake.py`)
```
WARLIKE_ENGINE=<Engine> python3 scripts/sprite-bake/verify_bake.py --out <racine de cuisson> --report <dossier> <id>…
```
Identité (SHA du manifeste = metadata.json = fichier GLB), atlas (taille, séquences, cellules non vides, ≤ 4096 px), absence de troncature (aucun pixel visible, alpha > 24, sur le bord d'une cellule), transparence, pivots uniques, 32 px/m = 64 px/m divisé par deux, fidélité (silhouette du GLB reprojetée avec les formules de la caméra d'Engine et rastérisée par le CPU, comparée à l'alpha du sprite ; planches GLB | sprite | différence), couleur des zones de masque contre les couleurs du GLB, clips annoncés et mouvement visible. Seuils internes dans le script (`THRESH`).

## Limites connues
- Le Sprite Baker d'Engine (SB.01) capture au plus 2048 × 2048 px par image et refuse tout modèle qui dépasse le cadre. Les modèles trop grands reçoivent donc un maître à 32 ou 16 px/m : voir `plan_all.py`. Un maître à 64 px/m pour ces modèles demande une capacité côté Engine (capture par tuiles).
- SB.01 n'accepte que les matériaux PBR sans texture.
- `WARLIKE_OUT=<dossier>` écrit hors du dépôt (pilotes, certification) ; `WARLIKE_SKIP` et `WARLIKE_FORCE_PPM` existent déjà.

## BAKER.03 — Master atlas tuilé haute résolution (production)

Le module `large_atlas.py` accepte les mêmes unités de clips que
`bake_masters.write_pages` et crée un nouveau dossier autonome contenant
`atlas.json` (schéma `warlike.tiled.master-atlas.v1`) et des pages PNG RGBA
avec leurs pages de masques. Cellule logique ≤ 8192 px par côté, tuiles
≤ 2048 px, pages ≤ 4096 px et limite d'octets vérifiée séparément pour les
images et masques. Les tuiles identiques sont dédupliquées, les frames
identiques réutilisées, les sockets conservés par instant. Les pixels
transparents sont conservés sans perte. Les pages sont écrites dans un
dossier temporaire avant publication, sans écraser un lot existant.

```python
from large_atlas import write_master_atlas, reconstruct_frame
manifest = write_master_atlas("pilot-master", units, cell=(5000, 3000),
                              pivot=(2500, 2300), pixels_per_meter=64)
rgba, mask = reconstruct_frame("pilot-master", 0)
```

Le reconstructeur contrôle les empreintes des pages et des tuiles.
Tests : `python3 scripts/sprite-bake/test_large_atlas.py` (Pillow).
Ce format est **réservé aux maîtres de production**, pas à l'importateur
Engine V1. La génération actuelle, le catalogue et les atlas V1 restent
inchangés. BAKER.04 devra relier la planification, les captures BAKER.01
et ce stockage, puis produire et vérifier les variantes Engine à 32 px/m
sans contourner leurs budgets. Les clips trop grands pour une page V1
nécessitent un contrat runtime distinct ; ne pas annoncer leur support
avant certification. Aucun des 38 modèles n'est régénéré par ce commit.


## BAKER.04b — Pilote intégré, opt-in

Depuis deux checkouts à jour (Engine avec BAKER.02, Store avec BAKER.04a) :

```sh
WARLIKE_HD_PILOT=1 WARLIKE_ENGINE=/path/to/Engine WARLIKE_OUT=/path/to/new-pilot python3 scripts/sprite-bake/bake_masters.py <id>
python3 scripts/sprite-bake/test_baker04b.py
```

Le pilote exige des IDs explicites et une destination inexistante hors des deux dépôts.
Les collections standard utilisent 64 px/m pour les maîtres et 32 px/m pour
les variantes V1 (les collections à échelle supérieure conservent leur standard).
Le plan refuse une capture supérieure à 8192 px, sans redimensionnement silencieux.
Les maîtres sont enregistrés séparément dans `master-atlases/` et référencés par
`masterAtlases` ; chaque frame stockée est reconstruite pour contrôler les empreintes.
Les variantes classiques restent dans les champs historiques du manifeste V1.
Le pilote refuse un clip ou une page excédant les dimensions ou budgets V1 ;
il ne découpe pas automatiquement un clip en plusieurs pages runtime.
La publication du dossier pilote intervient seulement après succès de tout le lot.
Le mode historique demeure par défaut. Ne pas publier les pilotes au catalogue/R2
avant certification ; masques texturés, captures réelles, performances, import
Store/Library/Engine et export restent à vérifier.


## BAKER.04c — Régénération des 38 modèles (staging)

Sur une machine de production avec deux checkouts Git à jour, les dépendances
Python (Pillow, NumPy), Node et Chromium Playwright d'Engine installées :

```sh
python3 scripts/sprite-bake/test_regenerate_hd.py
python3 scripts/sprite-bake/regenerate_hd.py --engine /path/to/Engine --out /path/to/new-batch
# Examiner batch.json : 38 IDs uniques et les deux commits sources.
python3 scripts/sprite-bake/regenerate_hd.py --engine /path/to/Engine --out /path/to/new-batch --execute
```

Le premier appel utilise le plan historique pour isoler les maîtres sous 64 px/m.
Il refuse une liste différente de 38 références ou un plan incomplet.
Le second traite chaque référence en isolation, reprend les dossiers déjà produits
après contrôle, et consigne les erreurs et empreintes SHA-256 dans report.json.
Les dossiers en erreur restent à examiner ; ne pas les effacer automatiquement.
Les fichiers sont uniquement en staging et ne modifient ni catalogue ni R2.
Le statut staged signifie contrôles structurels passés, pas certification visuelle.
Le vérificateur indépendant historique suppose des atlas maîtres V1 ; il doit être
adapté aux maîtres tuilés avant BAKER.05, faute de quoi des contrôles peuvent être
ignorés ou échouer. Les masques PBR texturés non certifiés restent refusés.


## BAKER.05 — Vérification indépendante des maîtres tuilés

```sh
python3 scripts/sprite-bake/test_verify_tiled.py
WARLIKE_ENGINE=/path/to/Engine python3 scripts/sprite-bake/verify_bake.py --out /path/to/batch/models/<id> --report /path/to/evidence/<id> <id>
```

Le vérificateur identifie les maîtres tuilés via masterAtlases et compare
chaque frame référencée avec la variante V1 correspondante : pixels RGBA,
dimensions, limites PNG, pivots, sockets, timing, séquences et couverture des
masques. La reconstruction vérifie les empreintes des tuiles utilisées.
Le contrôle indépendant de silhouette CPU et d'animation utilise les variantes
runtime ; les anciens atlas conservent leur chemin historique.
Les preuves de skinning et de matériaux texturés/alpha ne sont pas fournies
par le rasteriseur CPU : ces cas échouent explicitement en mode tuilé.
La vérification de couverture n'établit pas l'identité des classes RGB.
Même un résultat structurel OK conserve publicationReady=false : les preuves
PBR, masques, import dans Store/Library, Play, export Web et performances
restent nécessaires. Aucun modèle réel n'a été exécuté dans ce changement.
