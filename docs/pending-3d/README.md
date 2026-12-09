# Collections 3D livrées, rendus 2D / 2.5D à faire (prochaine session)

Ces lots n'ont pas été démarrés : la production du 8 décembre 2026 a été close avant eux. Les transmissions de Claude 3D sont conservées telles quelles, avec leurs références et leurs SHA-256.

| Lot | Collection | Branche Engine · commit |
|---|---|---|
| VEH.09 | (non transmis à Claude 2D) | `art-3d-veh09` |
| VEH.10 | rail-expansion (15) | `art-3d-veh10` · `abf0a2874799ad30b67b4ff65239ccda3f019f28` |
| VEH.11 | military-expansion (15) | `art-3d-veh11` · `acdef0abab7fbb9e99336ef66619147b78bda7b1` |
| VEH.12 | sci-fi-vehicles (15) | `art-3d-veh12` · `c871c525d5b760aae88883a531c991355a6d2529` |
| Kit 2 | originals-kit2 (38, refonte en cours, 7 encore dans l'ancien style) | `art-3d-kit2-style` |

Pipeline à utiliser : `scripts/sprite-bake/` (`bake_masters.py`, `catalog_masters.py`, `verify_masters.py`, `certify-lot-in-engine.mjs`), un lot par branche `art-2d-<lot>`.

À prévoir pour ces lots :
- VEH.10 : rendus avec et sans chargement (nœuds `Coal`, `Load`, `Cargo`).
- VEH.12 : rendu « en vol » des engins à sustentation (champ `hover`), qui reste une décision 2D.
