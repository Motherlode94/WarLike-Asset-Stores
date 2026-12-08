# Anomalie WarLike Engine : le pivot JSON des feuilles de sprites est ignoré à l'import

- **Responsable de la correction :** ChatGPT (WarLike Engine). Côté Store, rien n'est modifié dans Engine.
- **Constatée sur :** Engine `main` d7e31220 (« build(runtime): rebuild player bundle and manifests »), dans Chrome via Playwright.
- **Reproduction :** `scripts/sprite-bake/repro-engine-json-pivot.mjs`.
  - Le script renvoie le code 1 tant que l'anomalie est présente, et 0 une fois corrigée.

## Reproduire

```
WARLIKE_ENGINE=<checkout Engine> WARLIKE_STORE=<checkout Store> node scripts/sprite-bake/repro-engine-json-pivot.mjs
```

Le script crée deux feuilles `warlike.animated.sprites.v1` directement dans le navigateur, sans dépendre d'aucun asset :

- `child-pivot` : cases de 64 × 32. Le JSON déclare `"pivot": {"x": 0.25, "y": 0.75}`, soit le point (16, 24), marqué d'une croix rouge.
- `parent-socket` : cases de 80 × 40, avec un socket `mount` en (40, 20) sur chaque frame.

Il importe ensuite les deux zips par l'entrée d'Engine « Importer mes sprites PNG (ou une feuille WarLike ANIMATED) ». Enfin, il attache l'enfant au socket `mount` avec Sprite Socket 2D (`applySpriteSockets2d`).

## Comportement attendu

- **À l'import** (`js/core/animated-sprites.js`, `animatedSpriteObject`) : le pivot du JSON est reporté sur l'objet, soit `spriteRenderer2d.pivotX = 0.25` et `spriteRenderer2d.pivotY = 0.75`.
  - Engine sait déjà gérer ce pivot : `js/core/sprite-pivot-2d.js` contient `spritePivotUnit2d` et `setSpritePivot2d`.
- **Au rendu et à la rotation :** l'objet tourne autour de ce point.
- **Avec Sprite Socket 2D :** le point (16, 24) de l'enfant se pose exactement sur le socket, ici en (240, 220).
- **Valeurs à reprendre :** les bornes 0..1 du pivot et le pivot par défaut au centre (0.5, 0.5) quand le JSON n'en a pas restent inchangés.

## Comportement obtenu

Résultat du script sur d7e31220 :

| | valeur |
|---|---|
| pivot du JSON | `{x: 0.25, y: 0.75}` |
| `spriteRenderer2d` après import | absent (`null`) |
| pivot utilisé par Engine (`spritePivotUnit2d`) | `{x: 0.5, y: 0.5}`, soit le centre de la case |
| socket `mount` (monde) | (240, 220) |
| point du pivot JSON après attache | (224, 228) |
| écart | **17,9 px** |

C'est le centre de la case qui est posé sur le socket, et non le pivot déclaré. La rotation se fait aussi autour du centre.

## Conséquence et contournement actuel côté Store (conservé)

Les pièces montées baked depuis les GLB maîtres (tourelles, rotors, mâts, radars, etc.) sont recadrées symétriquement autour de leur nœud pivot. Leur pivot JSON vaut donc (0.5, 0.5), à 1 px près, et Engine les place correctement malgré l'anomalie.

- **Vérification :** `verify_masters.py` contrôle ce centrage à 1 px près pour chaque page de pièce.
- **Validation en navigateur :** `validate-lot-in-engine.mjs` mesure un écart de 0 px entre la pièce et son socket `mount_<pièce>`.

Coût de ce contournement : les cases des pièces sont plus grandes que nécessaire, avec une marge transparente du côté opposé au débord. Le pivot JSON des pages de base (point au sol) reste exact et documenté dans `warlikeOriginals.pivotPx`. Il est simplement ignoré par Engine à l'import.

Une fois Engine corrigé :

1. le script de reproduction renvoie 0 ;
2. le recadrage serré des pièces pourra être rétabli dans `bake_masters.py`, dans la branche `if ly not in ("base", "static", "destroyed")`.
